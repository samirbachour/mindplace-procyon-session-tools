#!/usr/bin/env python3
"""Build Samir's 48-session Procyon album from a verified source snapshot.

The input JSON retains the original PRw bytes and their manifest hashes. This
script produces editable PRw files; MindPlace's official Editor must compile
and transfer them. A source audit is not a measurement of physical output.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import struct
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

RECORD_SIZE = 113
ALBUM_NAME = "Procyon_48_Short_Ramps_2026-11-29"
FREQUENCY_RAMP_TICKS = 300  # 30 seconds; source duration units are tenths.
FADE_TICKS = 50            # Five-second beginning/end amplitude fades.
FREQUENCY_START = (9, 13, 17)
FREQUENCY_END = (25, 29, 33)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def round_hz(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def round_level(value: float) -> int:
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def duration_ticks(record: bytes) -> int:
    minutes, rest = record[2:9].decode("ascii").strip().split(":")
    return int(Decimal(minutes) * 600 + Decimal(rest) * 10)


def encode_duration(ticks: int) -> bytes:
    if not 5 <= ticks <= 6000:
        raise ValueError(f"Segment outside supported duration range: {ticks}/10 s")
    minutes, rem = divmod(ticks, 600)
    seconds, tenths = divmod(rem, 10)
    result = f"{minutes:2d}:{seconds:02d}.{tenths}".encode("ascii")
    assert len(result) == 7
    return result


def source_blocks(raw: bytes) -> tuple[list[dict], list[int]]:
    if len(raw) % RECORD_SIZE:
        raise ValueError("Source length is not a whole number of PRw records")
    blocks, palette = [], [0, 0, 0]
    elapsed = 0
    for index, offset in enumerate(range(0, len(raw), RECORD_SIZE), 1):
        record = raw[offset:offset + RECORD_SIZE]
        if struct.unpack_from("<h", record, 0)[0] != index:
            raise ValueError("Unexpected source segment numbering")
        start_values = [round_hz(struct.unpack_from("<f", record, p)[0]) for p in FREQUENCY_START]
        end_values = [round_hz(struct.unpack_from("<f", record, p)[0]) for p in FREQUENCY_END]
        if len(set(start_values)) != 1 or len(set(end_values)) != 1:
            raise ValueError("Source color frequencies are not synchronized")
        ticks = duration_ticks(record)
        if ticks < FREQUENCY_RAMP_TICKS:
            raise ValueError("An original block is shorter than the chosen frequency ramp")
        blocks.append({"startTicks": elapsed, "endTicks": elapsed + ticks,
                       "startHz": start_values[0], "endHz": end_values[0]})
        for channel in range(3):
            active = struct.unpack_from("<h", record, 77 + 2 * channel)[0]
            if active:
                palette[channel] = max(palette[channel], record[49 + channel], record[53 + channel])
        elapsed += ticks
    peak = max(palette)
    if not peak:
        raise ValueError("Source has no visible color channel")
    palette = [round_level(value * 255 / peak) for value in palette]
    for previous, following in zip(blocks, blocks[1:]):
        if previous["endHz"] != following["startHz"]:
            raise ValueError("Unexpected source frequency discontinuity")
    return blocks, palette


def make_record(index: int, ticks: int, start_hz: float, end_hz: float,
                start_rgb: list[int], end_rgb: list[int], start_volume: int,
                end_volume: int, palette: list[int], waveform: int) -> bytes:
    """Encode only the verified 113-byte editable-file format, not firmware code."""
    record = bytearray(RECORD_SIZE)
    struct.pack_into("<h", record, 0, index)
    record[2:9] = encode_duration(ticks)
    for offset in FREQUENCY_START:
        struct.pack_into("<f", record, offset, round_hz(start_hz))
    for offset in FREQUENCY_END:
        struct.pack_into("<f", record, offset, round_hz(end_hz))
    for offset in (21, 37):
        struct.pack_into("<f", record, offset, 1.0)  # Unused white oscillator.
    record[41:49] = bytes(8)                       # All light phases zero.
    record[49:53] = bytes(start_rgb + [0])
    record[53:57] = bytes(end_rgb + [0])
    record[57:65] = bytes([127] * 8)               # Normal waveform baseline.
    record[65:73] = bytes([127] * 8)               # Approximately 50% duty.
    record[73:77] = bytes([waveform] * 4)
    active = [True, palette[1] > 0, palette[2] > 0, False]
    for channel, enabled in enumerate(active):
        struct.pack_into("<h", record, 77 + 2 * channel, -1 if enabled else 0)
    for offset in (85, 89, 93, 97):
        struct.pack_into("<f", record, offset, 180.0)
    record[101:105] = bytes([start_volume, start_volume, end_volume, end_volume])
    struct.pack_into("<h", record, 105, -1)        # Audio enabled.
    struct.pack_into("<H", record, 107, 0x0044)    # Both ears follow red, phase zero.
    # Bytes109..112 remain zero, matching the successful reference tests.
    return bytes(record)


def amplitude_at(tick: int, total: int, palette: list[int], flat: bool) -> tuple[list[int], int]:
    if flat:
        fraction = 1.0
    elif tick < FADE_TICKS:
        fraction = tick / FADE_TICKS
    elif tick > total - FADE_TICKS:
        fraction = (total - tick) / FADE_TICKS
    else:
        fraction = 1.0
    return [round_level(v * fraction) for v in palette], round_level(255 * fraction)


def build_session(blocks: list[dict], palette: list[int], waveform: int,
                  flat: bool) -> tuple[bytes, list[dict], list[dict]]:
    total = blocks[-1]["endTicks"]
    records, timeline, transitions = [], [], []
    for block in blocks:
        start, finish = block["startTicks"], block["endTicks"]
        changing = block["startHz"] != block["endHz"]
        ramp_end = start + FREQUENCY_RAMP_TICKS if changing else start
        cuts = {start, finish}
        if changing:
            cuts.add(ramp_end)
            transitions.append({"startSeconds": start / 10, "endSeconds": ramp_end / 10,
                                "startHz": block["startHz"], "endHz": block["endHz"]})
        if not flat:
            cuts.update(t for t in (FADE_TICKS, total - FADE_TICKS) if start < t < finish)
        # All original blocks are at most 600 seconds, but preserve this bound
        # explicitly for future input snapshots too.
        cuts.update(range(start + 6000, finish, 6000))
        ordered = sorted(cuts)

        def frequency_at(tick: int) -> float:
            if not changing or tick >= ramp_end:
                return block["endHz"]
            fraction = (tick - start) / FREQUENCY_RAMP_TICKS
            return round_hz(block["startHz"] + fraction * (block["endHz"] - block["startHz"]))

        for begin, end in zip(ordered, ordered[1:]):
            start_hz, end_hz = frequency_at(begin), frequency_at(end)
            start_rgb, start_volume = amplitude_at(begin, total, palette, flat)
            end_rgb, end_volume = amplitude_at(end, total, palette, flat)
            records.append(make_record(len(records) + 1, end - begin, start_hz, end_hz,
                                       start_rgb, end_rgb, start_volume, end_volume, palette, waveform))
            timeline.append({"startSeconds": begin / 10, "endSeconds": end / 10,
                             "startHz": start_hz, "endHz": end_hz,
                             "kind": "ramp" if start_hz != end_hz else "hold",
                             "amplitudeStartRGB": start_rgb, "amplitudeEndRGB": end_rgb,
                             "volumeStart": start_volume, "volumeEnd": end_volume})
    return b"".join(records), timeline, transitions


def validate_session(raw: bytes, info: dict) -> None:
    total = 0
    previous_frequency, previous_rgb, previous_volume = None, None, None
    for index, offset in enumerate(range(0, len(raw), RECORD_SIZE), 1):
        r = raw[offset:offset + RECORD_SIZE]
        assert struct.unpack_from("<h", r, 0)[0] == index
        ticks = duration_ticks(r); assert 5 <= ticks <= 6000; total += ticks
        start = [struct.unpack_from("<f", r, p)[0] for p in FREQUENCY_START]
        end = [struct.unpack_from("<f", r, p)[0] for p in FREQUENCY_END]
        assert len(set(start)) == 1 and len(set(end)) == 1
        assert all(0.1 <= x <= 75.0 for x in start + end)
        assert all(math.isclose(x, round_hz(x), abs_tol=1e-5) for x in start + end)
        assert previous_frequency is None or previous_frequency == start[0]
        assert previous_rgb is None or previous_rgb == list(r[49:52])
        assert previous_volume is None or previous_volume == r[101]
        previous_frequency, previous_rgb, previous_volume = end[0], list(r[53:56]), r[103]
        assert r[41:49] == bytes(8) and r[57:73] == bytes([127] * 16)
        assert r[73:77] == bytes([info["waveformCode"]] * 4)
        assert struct.unpack_from("<h", r, 77)[0] == -1
        assert struct.unpack_from("<h", r, 83)[0] == 0 and r[52] == r[56] == 0
        assert all(struct.unpack_from("<f", r, p)[0] == 180 for p in (85, 89, 93, 97))
        assert r[101] == r[102] and r[103] == r[104]
        assert struct.unpack_from("<h", r, 105)[0] == -1
        assert struct.unpack_from("<H", r, 107)[0] == 0x0044 and r[109:113] == bytes(4)
        if info["flat"]:
            assert math.isclose(start[0], info["frequencyHz"], abs_tol=1e-5) and start == end
            assert list(r[49:52]) == list(r[53:56]) == info["peakRGB"]
            assert r[101:105] == bytes([255] * 4)
    assert total == round(info["durationSeconds"] * 10)
    assert len(raw) // RECORD_SIZE == info["segments"]
    if not info["flat"]:
        assert raw[49:52] == bytes(3) and raw[101:103] == bytes(2)
        assert raw[-RECORD_SIZE + 53:-RECORD_SIZE + 56] == bytes(3)
        assert raw[-RECORD_SIZE + 103:-RECORD_SIZE + 105] == bytes(2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("Reference_Input.json"))
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name(ALBUM_NAME))
    args = parser.parse_args()
    source = json.loads(args.input.read_text())
    header = base64.b64decode(source["verifiedHeaderBase64"])
    assert header.hex() == "079495969798999a"
    args.output.mkdir(parents=True, exist_ok=True)
    sessions, all_data = [], {}
    originals = source["sessions"]
    assert len(originals) == 40
    for item in originals:
        old = item["metadata"]
        raw = base64.b64decode(item["rawBase64"])
        if sha256(raw) != old["sha256"]:
            raise ValueError(f"Original source hash mismatch: {old['filename']}")
        blocks, palette = source_blocks(raw)
        waveform = 0 if old["waveform"] == "Sine" else 1
        data, timeline, transitions = build_session(blocks, palette, waveform, False)
        name = old["name"].replace('\\"', '"')
        profile_name = name.rsplit(" - ", 1)[0]
        info = {"consoleNumber": old["consoleNumber"], "machineIndex": old["consoleNumber"] - 1,
                "name": name, "profileName": profile_name, "filename": old["filename"],
                "waveform": old["waveform"], "waveformCode": waveform, "color": old["color"],
                "flat": False, "durationSeconds": blocks[-1]["endTicks"] / 10,
                "durationMinutes": blocks[-1]["endTicks"] / 600, "segments": len(timeline),
                "peakRGB": palette, "lightPeak": 255, "audioPeak": 255,
                "carrierHz": 180, "sourceSha256": sha256(raw),
                "sourceFilename": old["filename"], "sha256": sha256(data),
                "experimental": old.get("experimental", False), "medicalTreatment": False,
                "frequencyTransitions": transitions, "timeline": timeline}
        assert info["durationMinutes"] == old["durationMinutes"]
        sessions.append(info); all_data[info["filename"]] = data

    for first_number, hz, minutes, color, palette in (
            (41, 7.83, 30, "green", [0, 255, 0]),
            (43, 2.0, 60, "red", [255, 0, 0]),
            (45, 4.0, 60, "red", [255, 0, 0]),
            (47, 1.0, 60, "red", [255, 0, 0])):
        total_ticks = minutes * 600
        blocks = [{"startTicks": t, "endTicks": min(t + 6000, total_ticks),
                   "startHz": hz, "endHz": hz} for t in range(0, total_ticks, 6000)]
        for waveform in (0, 1):
            number = first_number + waveform
            wave_name = "Sine" if waveform == 0 else "Square"
            hz_name = f"{hz:g}"
            filename = f"{number:02d}_Flat_{hz_name.replace('.', '')}Hz_{minutes}_{wave_name}.PRw"
            data, timeline, transitions = build_session(blocks, palette, waveform, True)
            info = {"consoleNumber": number, "machineIndex": number - 1,
                    "name": f"Flat {hz_name} Hz - {wave_name}", "profileName": f"Flat {hz_name} Hz",
                    "filename": filename, "waveform": wave_name, "waveformCode": waveform,
                    "color": color, "flat": True, "frequencyHz": hz,
                    "durationSeconds": total_ticks / 10, "durationMinutes": minutes,
                    "segments": len(timeline), "peakRGB": palette, "lightPeak": 255,
                    "audioPeak": 255, "carrierHz": 180, "sha256": sha256(data),
                    "experimental": False, "medicalTreatment": False,
                    "frequencyTransitions": transitions, "timeline": timeline}
            sessions.append(info); all_data[filename] = data

    assert [s["consoleNumber"] for s in sessions] == list(range(1, 49))
    for info in sessions:
        data = all_data[info["filename"]]
        validate_session(data, info)
        (args.output / info["filename"]).write_bytes(data)
        (args.output / info["filename"]).with_suffix(".PRh").write_bytes(header)
    for sine, square in [(sessions[i], sessions[i + 20]) for i in range(20)] + [
            (sessions[i], sessions[i + 1]) for i in range(40, 48, 2)]:
        a, b = bytearray(all_data[sine["filename"]]), bytearray(all_data[square["filename"]])
        for off in range(0, len(a), RECORD_SIZE):
            a[off + 73:off + 77] = bytes(4); b[off + 73:off + 77] = bytes(4)
        assert a == b, f"Sine/square pair differs outside waveform: {sine['consoleNumber']}"

    manifest = {"title": "Procyon 48 Short Ramps and Flat Sessions", "buildDate": "2026-11-29",
                "album": ALBUM_NAME + ".PRb", "sessionCount": 48,
                "segmentCount": sum(s["segments"] for s in sessions),
                "settings": {"frequencyTransitionSeconds": 30, "rampedSessionAmplitudeFadeSeconds": 5,
                             "flatSessionFrequencyRamps": False, "flatSessionAmplitudeFades": False,
                             "carrierHzBothEars": 180, "audioPeak": 255, "dominantLightPeak": 255,
                             "audioModulation": "Both ears follow red oscillator, zero phase",
                             "waveformMeaning": "Light waveform and amplitude envelope of the sine-tone carrier",
                             "dcOffset": 127, "dutyCycle": 127,
                             "frequencyPrecisionHz": 0.01,
                             "timingPolicy": "Original block start times and total durations preserved; every changing block reaches its endpoint after 30 seconds and holds thereafter.",
                             "levelPolicy": "Original maximum-level color peak ratios retained; fixed programmed body levels with 5-second entry/exit fades in 001-040; fully constant levels in 041-048.",
                             "roundingNote": "Frequency endpoints and 5-second split points rounded to 0.01 Hz; the first 30-second transition has two continuous linear pieces at the fade boundary."},
                "numbering": {"builtInRandom": "000", "sineProfiles": "001-020", "squareProfiles": "021-040",
                              "flatPairs": {"7.83Hz30min": [41, 42], "2Hz60min": [43, 44],
                                            "4Hz60min": [45, 46], "1Hz60min": [47, 48]}},
                "sourceReference": source["provenance"], "sessions": sessions,
                "validation": "Editable-source invariants passed; physical playback and official-compiler/device readback verification are separate steps."}
    (args.output / "Manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    # The legacy Windows Editor expects one filename per text line. Match the
    # original album's Windows line endings instead of inheriting host defaults.
    (args.output / (ALBUM_NAME + ".PRb")).write_bytes(
        ("\r\n".join(s["filename"] for s in sessions) + "\r\n").encode("ascii"))
    order = ["Procyon 48 Short Ramps: console session order", "000 = built-in random session", ""]
    order += [f"{s['consoleNumber']:03d} | {s['name']} | {s['durationMinutes']:g} min | {s['color']}"
              + (f" | constant {s['frequencyHz']:g} Hz" if s["flat"] else " | 30-second frequency transitions") for s in sessions]
    (args.output / "Session_Order.txt").write_text("\n".join(order) + "\n")
    readme = """# Procyon 48 Short Ramps and Flat Sessions

This album contains 48 custom sessions. Console 000 is the built-in random program.
Sessions 001-020 are sine versions; 021-040 are their matching square versions.
Existing session lengths and the start times of frequency changes are retained.
Each frequency transition takes 30 seconds. Sound and light fade in over the
first 5 seconds and out over the last 5 seconds in sessions 001-040.

Flat sessions have no frequency ramps or programmed amplitude fades:

- 041/042: 7.83 Hz, 30 minutes, green, sine/square.
- 043/044: 2 Hz, 60 minutes, red, sine/square.
- 045/046: 4 Hz, 60 minutes, red, sine/square.
- 047/048: 1 Hz, 60 minutes, red, sine/square.

The temporary 40-second diagnostic programs previously at 045/046 are replaced
by the final 4 Hz pair. Consult the new session guide before selecting a program.

Both audio carriers remain 180 Hz, with matching zero-phase pulse envelopes.
The programmed audio and dominant-color peaks are 255; physical controls set
the actual sound volume and light intensity. Mixed colors retain their original
peak ratios. DC offset and duty are 127, matching the successful test waveform.
The underlying audible carrier is sine-shaped; Sine/Square refers to its pulse
envelope and the light waveform.

Frequency values are rounded to 0.01 Hz. The first 30-second frequency transition
is split at 5 seconds to implement the amplitude fade; its two frequency pieces
meet continuously at the rounded split value. Manifest.json contains every
exact segment endpoint, frequency transition, duration, level, and source hash.

Build provenance: Reference_Input.json retains the verified original PRw bytes
and their original manifest hashes. build_album.py recreates this folder from
that snapshot. The official MindPlace Editor must compile and transfer the PRb
album. Source validation is not proof of measured hardware output.

Existing descriptive session names are retained for identification; they are
not a new claim of a medical, cognitive, or other measured outcome.
"""
    (args.output / "README.md").write_text(readme)
    validation = {
        "result": "passed",
        "scope": "Editable session source files; no claim of physical output measurement",
        "referenceInputSha256": sha256(args.input.read_bytes()),
        "generatorSha256": sha256(Path(__file__).read_bytes()),
        "sessionCount": 48,
        "segmentCount": manifest["segmentCount"],
        "sourceByteCount": sum(len(data) for data in all_data.values()),
        "originalSourceHashesChecked": 40,
        "pairedWaveformsChecked": 24,
        "frequencyTransitionCount": sum(len(s["frequencyTransitions"]) for s in sessions),
        "flatSessionCount": 8,
        "checks": [
            "All original PRw bytes match their recorded source hashes.",
            "Original session durations and frequency-change start times are preserved.",
            "Each programmed frequency transition spans 30 seconds.",
            "All records use valid durations and sequential segment numbers.",
            "Frequency, light levels, and audio levels are continuous between records.",
            "All RGB frequencies are synchronized and rounded to 0.01 Hz.",
            "Both audio carriers remain 180 Hz with red modulation and zero phase.",
            "Red oscillator stays active, including sessions with no visible red light.",
            "Unused white output is disabled with zero amplitude.",
            "DC offset and duty are 127; source control flags match the validated design.",
            "Sine/square pairs differ only in their waveform fields.",
            "Flat sessions keep frequency, light levels, and volume constant throughout.",
            "Main sessions start and finish at zero amplitude, with 5-second fades.",
            "Console numbering is sequential from 001 through 048.",
            "The PRb album uses the original Windows CRLF line-ending convention."
        ],
        "requiredExternalVerification": [
            "Compile and upload with the official MindPlace Procyon Editor.",
            "Read the device memory back and compare it with the compiled album.",
            "Distinguish verified stored data from any actual physical-output checks."
        ]
    }
    (args.output / "Validation_Report.json").write_text(json.dumps(validation, indent=2) + "\n")
    print(json.dumps({"albumDirectory": str(args.output), "sessionCount": 48,
                      "segmentCount": manifest["segmentCount"], "validation": "passed",
                      "manifest": str(args.output / "Manifest.json")}, indent=2))


if __name__ == "__main__":
    main()
