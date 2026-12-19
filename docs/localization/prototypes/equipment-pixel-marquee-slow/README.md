# Test07 — slower pixel-scroll timing

Timing-only variant of the emulator-tested Test06 diagnostic ROM.
The 2026-12-19 recording showed approximately 60 eligible polls/s,
60 native pixels/s and 1-second holds. For easier reading, Test07
advances one native pixel every two eligible polls and holds for 120
eligible polls at either end (nominally 30 px/s and 2 s at the measured
cadence). These estimates must be validated in the emulator.

Only two immediate operands differ from Test06:

- SNES $87F873 / file offset $03F873: $01 -> $02 (step polls).
- SNES $87F878 / file offset $03F878: $3C -> $78 (hold polls).

The four checksum bytes are recomputed. Pixel strips, font, clipping,
native transfer path, cursor, selection logic, stats, and diagnostic
fixture are otherwise byte-identical. No additional memory allocated.
No changes to the production build or upstream repository.

Build from the exact private Test06 ROM:
```
python build_slow_marquee.py PRIVATE_TEST06.sfc OUTPUT_DIR PRIVATE_BASE_3.1b9.sfc
```

The optional base ROM executes the previous complete regression model
with slower parameters and independently rebuilds the same bytes.
The test passed 121 IDs in three slots, all long-name pixel positions,
750 mixed polls, 134 dirty uploads (previous Test06: 351), and
selection/input/timing guards. The output differs by only six bytes
including checksum and complement.

Output SHA-256:
819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e

Emulator test: compare the slower Equipment cadence with Test06 for
readability, ideally then open Status and switch Rooks/Teefa/Rooks.
Separate saves; RA disabled. Emulator and real-console cadence remain
unverified.
