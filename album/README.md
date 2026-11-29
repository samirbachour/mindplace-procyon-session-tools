# Procyon 48 Short Ramps and Flat Sessions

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

Build provenance: Build_Source/Reference_Input.json retains the verified original PRw bytes
and their original manifest hashes. Build_Source/build_album.py recreates the album from
that snapshot. The official MindPlace Editor must compile and transfer the PRb
album. Source validation is not proof of measured hardware output.

Existing descriptive session names are retained for identification; they are
not a new claim of a medical, cognitive, or other measured outcome.

To regenerate into a separate folder, run:

```text
python Build_Source/build_album.py --input Build_Source/Reference_Input.json --output Rebuilt_Album
```

Installation is complete. See Installation_Record.md and Transfer_Audit/ for
the complete device-readback verification. Procyon_48_Sessions_Device_Readback.PRk
is the current reloadable bank archive. The previous bank backup is retained privately and is not distributed.
