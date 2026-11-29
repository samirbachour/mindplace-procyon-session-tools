# MindPlace Procyon Session Tools: 48 custom audio/light sessions and programming guide

A reproducible custom session bank and Python source generator for the MindPlace Procyon Audio Visual Stimulation (AVS) system. Includes editable Procyon Editor files, a complete 48-session album, an installed-device readback archive, a printable two-page session guide, and the programming and troubleshooting findings from a successful November 29, 2026 hardware test.

**This is an independent community project, not official MindPlace software.** The official Windows Procyon Editor is still required to compile and transfer the generated files. No firmware, vendor software, factory session library, or copyrighted audio recording is distributed here.

## Download and install

1. Download the ZIP from [GitHub Releases](https://github.com/samirbachour/mindplace-procyon-session-tools/releases/latest), or use the files in [album/](album/). Extract the entire directory; do not separate the .PRw sessions from their .PRh companions.
2. Obtain the official Procyon Editor, USB driver and Editor manual from [MindPlace Procyon support](https://mindplacesupport.com/procyon/). Editor 2.3.00 was used in the successful test.
3. Back up your existing device album using the Editor before replacing it. The published bank is a full replacement, not an append operation.
4. Connect the Procyon and use PC mode for a short, low-intensity test in the Editor. Follow the vendor manual for album compilation, transfer and archive restoration.
5. Load and compile `album/Procyon_48_Short_Ramps_2026-11-29.PRb` using the official Editor, then transfer the album to device memory. Alternatively, the verified `album/Procyon_48_Sessions_Device_Readback.PRk` is a reloadable bank archive; use the Editor's documented archive restore procedure.
6. Read back the installed bank and verify session count and order. Return the device to SES (session) mode for standalone playback. Begin with the hardware volume and brightness controls low.

See [Programming and troubleshooting](docs/PROGRAMMING.md) before creating your own sessions, and [Session_Order.txt](album/Session_Order.txt) or the [two-page guide](album/Procyon_48_Session_Short_Ramp_Guide.pdf) to choose a session.

## Session bank

| Console number | Contents |
| --- | --- |
| 000 | Built-in random program; not part of the uploaded album |
| 001–020 | Twenty original custom profiles, sine pulse envelopes |
| 021–040 | Matching square pulse envelopes |
| 041/042 | Flat 7.83 Hz, 30 minutes, sine/square |
| 043/044 | Flat 2 Hz, 60 minutes, sine/square |
| 045/046 | Flat 4 Hz, 60 minutes, sine/square |
| 047/048 | Flat 1 Hz, 60 minutes, sine/square |

Sessions 001–040 preserve the original profiles and durations, use 30-second frequency transitions and 5-second entry/exit amplitude fades. Sessions 041–048 have constant frequency and programmed levels, without ramps or fades. Both audio carriers are 180 Hz, amplitude-modulated by the synchronized red oscillator; this is not a left/right binaural difference-frequency design. The underlying tone remains sinusoidal even in the square-envelope sessions.

## The programming breakthrough

Earlier attempts produced audible pulses that seemed to stay near 10 Hz even when the lights changed correctly. The successful method was to use short, fixed-frequency test sessions, save/compile them through the official Editor, and verify playback from device memory before rebuilding the entire bank.

The owner confirmed that the 2 Hz diagnostic played at 2 Hz and the subsequent 1 Hz diagnostic played at 1 Hz. The final bank was compiled with the same verified source encoding and the entire device memory payload was compared against the official compiler output.

Critical details:

- Both ears use the same 180 Hz carrier, with sound enabled, both channels modulated by the red oscillator and zero relative phase.
- Red remains an active oscillator even when its visible light amplitude is zero. Synchronize red, green and blue oscillator frequencies; disable unused white output.
- In the editable 113-byte segment format, the sound modulation control word at byte offset 107 is little-endian `0x0044`; bytes 109–112 are zero. This is the observed working layout, not a general specification of every firmware version.
- Use the official Editor to compile and transfer the album. Merely generating .PRw files or inspecting frequencies does not establish correct playback.
- Do not confuse the carrier pitch with the rate of light flashes or audible amplitude pulses.

The exact cause of the earlier constant-beat symptom was not conclusively isolated. The procedure above is the tested working configuration, not a claim that a single field was proven to cause the fault.

## Generate or customize sessions

Python 3 is required for the editable-file generator; no extra packages are needed for the album build. From the repository root:

```sh
python album/Build_Source/build_album.py --input album/Build_Source/Reference_Input.json --output Rebuilt_Album
```

The generator validates original source hashes, segment numbering, timing, frequency precision, waveform pairs, modulation settings and continuity. The .PRb album list preserves Windows CRLF line endings. The full manifest records exact segment endpoints and levels.

For individual custom sessions, use the official Editor or adapt the generator's `make_record` and `build_session` functions as explained in [the programming notes](docs/PROGRAMMING.md). Treat any changes as unverified until independently tested. The optional PDF generator uses ReportLab, pypdf and DejaVu Sans fonts.

## Verification

| Evidence | Result |
| --- | --- |
| Editable sessions | 48 |
| Source/compiled segments | 514 |
| Official compiler payload | 6,244 bytes |
| Missing or mismatched readback bytes | 0 |
| Session addresses and order | Match |
| 1 Hz and 2 Hz diagnostic playback | Owner-confirmed |
| Every full-length session physically measured | No |

The [installation record](album/Installation_Record.md), [source audit](album/Independent_Source_Audit.json) and [readback verification](album/Transfer_Audit/Readback_Verification.json) document the test. Public distribution removes private workstation paths and the previous bank backup; the verified session binaries, official compiler payload and current bank archive are unchanged. See [publication record](docs/PUBLICATION.md) for hashes and scope.

## Safety and limits

This is a programming and compatibility resource, not medical advice or a medical device. Flashing lights can trigger seizures in susceptible people, and intense light or sound can cause discomfort or hearing damage. Follow the manufacturer's safety guidance. Avoid flashing-light use if you have photosensitive epilepsy or have been advised to avoid it; stop if symptoms occur. Do not use while driving or operating machinery. The files contain a programmed peak level of 255, not a recommended exposure level: start with the hardware controls low, and do not assume long sessions or higher levels are safe. Session labels are retained for identification; they are not evidence of treatment for depression, improved intelligence, psychic abilities or other health or cognitive outcomes.

## License and attribution

The original project code, custom sessions and documentation are made available under the [MIT license](LICENSE). MindPlace and Procyon are trademarks of their respective owners. The official Editor and manufacturer manuals must be obtained separately from the manufacturer.

Maintainer: Samir Bachour.
