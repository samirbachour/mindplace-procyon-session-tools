# Programming MindPlace Procyon: audio modulation, source records and hardware validation

This note preserves the practical findings from the November 29, 2026 session-programming work. It is not a replacement for the official [Procyon Editor manual and support downloads](https://mindplacesupport.com/procyon/).

## 1. Pitch is not the pulse frequency

The working configuration uses equal 180 Hz audible sine carriers on left and right. The desired pulse rate is supplied by amplitude modulation from the red light oscillator, not by subtracting the two carrier frequencies. A 2 Hz pulse should repeat about twice per second; a 1 Hz pulse should repeat once per second.

Select the red oscillator as the modulation source for both audio channels, keep phase at zero, and enable sound. Keep the red oscillator active even when the intended visible color is green or blue and the red light level is zero. Set all active RGB oscillator frequencies to the same target. The square option controls the modulation envelope and light waveform, not the waveform of the underlying 180 Hz tone. The working design uses equal channel volumes.

## 2. Establish a known-good short test first

Use the official Windows Procyon Editor 2.3.00 (the version used in this test). In PC mode, create a single short flat segment (the successful 2 Hz diagnostic used 40 seconds), with no frequency ramp, and verify pitch/modulation/phase in the Editor. Save it through the official Editor with its companion header. Test with the device's brightness and volume low. Compile and transfer using the vendor-supported workflow; confirm actual playback from device memory in SES mode.

Repeat at 1 Hz. Count pulses over a sufficiently long interval rather than judging by pitch: approximately 20 pulses in 10 seconds at 2 Hz or 10 at 1 Hz. Compare the light and audio envelope separately; use an appropriate independent measurement instrument if available. Do not stare at flashing lights or raise the volume to diagnose a fault.

In the historical test, the owner confirmed both rates. Do not infer that the earlier approximately 10 Hz symptom was definitively caused by a particular byte, the ramp length or the serial transfer: its precise cause was not isolated.

## 3. Verified editable file layout

The table describes only the 113-byte PRw record format used by the included generator. Offsets are zero-based. It is an observed compatible encoding, not a firmware or wire-protocol specification.

| Offset(s) | Encoding / meaning |
| --- | --- |
| 0–1 | Little-endian signed 16-bit sequential segment number |
| 2–8 | Seven ASCII bytes for duration, minutes:seconds.tenths (0.5–600 seconds in this generator) |
| 9, 13, 17 | RGB start frequencies, little-endian 32-bit floats |
| 25, 29, 33 | RGB end frequencies, same encoding |
| 21, 37 | Unused white oscillator frequency, 1.0 in this design |
| 41–48 | Light phase fields, zero |
| 49–52, 53–56 | Start/end red, green, blue, white levels |
| 57–64 | DC offset, 127 |
| 65–72 | Duty setting, 127 |
| 73–76 | Waveform codes, 0 sine or 1 square in this generator |
| 77–84 | Four little-endian signed 16-bit active flags (-1 enabled, 0 disabled); red is active |
| 85, 89, 93, 97 | Four carrier endpoints; each 180.0 Hz |
| 101–104 | Left/right start volumes, then left/right end volumes |
| 105–106 | Sound-active flag, signed 16-bit -1 |
| 107–108 | Modulation word, unsigned little-endian 0x0044 |
| 109–112 | Zero in the successful reference |

The accompanying eight-byte PRh header used in this project is the Editor-saved reference `07 94 95 96 97 98 99 9a`. Do not assume it applies to unrelated firmware or file variants. Keep matching base filenames for the .PRw and .PRh pair. The .PRb album file is an ordered ASCII list of PRw filenames, one per line with Windows CRLF. Do not invent an album format or transmit an editable file as a compiled payload.

The source generator rounds frequency endpoints to 0.01 Hz, splits long durations into records no longer than 600 seconds, and preserves continuity of frequency and amplitude across segment boundaries. Frequency transitions in this particular bank last 30 seconds, independent of the 5-second amplitude fades at its beginning and end. Flat sessions contain neither type of ramp.

## 4. Customize using the supplied source

The shipped album builder is deliberately reproducible: it reads the 40 verified original source files in Reference_Input.json and adds eight flat programs. It is not a graphical session editor. To build a different design, make a copy of the source, inspect make_record(), build_session(), amplitude_at() and validate_session() in album/Build_Source/build_album.py, and change the profile/timeline definitions and level policy as needed. The flat session construction in main() is a practical starting point. The waveform flag and header are reused from the verified reference. A new level policy also requires updated validation invariants; the bundled validator specifically expects the original 255 peak levels for its flat sessions. Use the official Editor for custom level adjustments or verify a modified generator separately.

Validate frequency, duration, color activation, modulation and volume on each segment. For each new design, first produce a short test at a low programmed level or low hardware setting; save, compile and transfer with the official Editor before creating a long session. Do not use arbitrary frequencies or exposure levels as medical or therapeutic prescriptions.

## 5. Troubleshoot without destroying the working bank

| Symptom | Check |
| --- | --- |
| Lights work but sound is absent | Sound-active flag, both volume fields, headphone connection, hardware volume dial, and modulation source. |
| Audible pulse seems unchanged while light rate changes | Distinguish 180 Hz carrier from the pulse envelope; verify both channels follow an enabled red oscillator at the intended frequency and phase; use a flat 1/2 Hz diagnostic and the official Editor. |
| Wrong pulse shape | Check waveform fields and verify sine vs square refers to the envelope, not the carrier. |
| Device program numbers differ | Inspect PRb order and the new session map; 000 is a separate built-in random program. |
| Source file looks correct, stored playback differs | Save/compile in the official Editor, check transfer completion, read the bank back, compare addresses and compiled bytes. |
| No compatible connection | Use official USB driver, check the Editor/device communication settings, and follow the manufacturer manual; do not guess serial commands or flash firmware. |

Back up your current bank before any transfer. Test standalone playback only after returning to SES mode. Verification of a source file and a byte-for-byte memory readback do not replace direct measurement of audio and optical output.

## 6. Evidence from the successful installation

Official Editor 2.3.00 compiled 48 sessions and 514 segments to a 6,244-byte payload. The subsequent device archive and both audits matched every compiled byte, all session addresses and the ordered table. See the included installation record, JSON audit reports and compiled/readback evidence in album/Transfer_Audit/. The owner confirmed the preceding short 1 Hz and 2 Hz tests, but the full-length programs were not all separately measured.

The names in the original custom session bank are descriptive only, and no health or cognitive effects were established by these engineering tests.
