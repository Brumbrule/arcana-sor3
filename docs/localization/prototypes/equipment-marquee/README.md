# Test05 — automatic character-step equipment marquees (private debug fixture)

An isolated alternative to Test04's four-line name budget, starting
from the exact emulator-validated Test03 debug fixture. The three
equipment names occupy the original three rows to the left of stats.
Retain four entries per upper inventory page, native gray separators,
font, colors, cursor, original numeric/icon stat script and stat logic.

This is **character-boundary stepping**, not pixel-smooth scrolling.
Each viewport contains the maximal suffix prefix that fits 96 VWF
pixels, and successive frames delete one leading character until the
last character can be seen. Short names do not move. Each slot has
its own frame index and countdown. Dwell at start and end for 120
eligible polling iterations; advance every 8 iterations in between.
The one-frame native menu delay suggests about 2 s and 0.13 s
respectively at 60 Hz, but emulator timing is not yet measured.

For diagnostic purposes only, the three already-equipped best items
are renamed, without changing their IDs, ownership or statistics:
- 15: Lame du soleil céleste
- 58: Armure du gardien céleste
- 90: Bouclier du roi des cieux

Canonical, inventory display, and chest script pointers for those
three IDs are updated together, using the existing canonical/variant
architecture. The three previous test shields remain pre-stocked.
These are experimental names, not translation choices.

## Implementation and memory

- $87A34A: replace the legacy three-name copy passes, keeping both
  original character-selection entry paths and native fourth name/stats
  routine at $87A38F.
- $1697..$16CA: original three 17-byte name fields. Reuse 12 bytes
  each for current pointer, count, list pointer, index and countdown,
  plus 2-byte dirty flag at $16A3. No new persistent RAM allocation.
- $84E000: 1,987-byte frame table with 121 records and four-byte
  ROM frame references. Short strings reuse the canonical name pool.
  Precompute only the visible substrings for names longer than 96
  VWF pixels. No direct VRAM/DMA modifications or extra VRAM allocation.
- $87F680 (76 bytes), $87F780 (78 bytes), $87F840 (153 bytes):
  initialize names/state, wrap native menu B-button input check,
  and advance/load frame pointers.
- Bank 81 B polling references $819CDB (character selection),
  $819DBE (equipment list), $819B2D (status): replace only the
  function pointers, leave script operand and decision unchanged.
  Each native input loop already waits one frame. Native B input
  check runs first and retains its exact result/registers/flags.
  Skip updates on B press or while lower text parser is active.
  Save/restore event DP scratch; schedule native text parser
  ($80A688) for lower window index 0 only when a viewport changes.
- $88E5D0: original script, three name opcodes $10 -> $14 only.
  All icon/stat commands byte-identical. Native lower-panel clear
  and redraw, no per-frame rendering when names are stationary.
  The native compositor's real redraw speed/flicker is untested.
- Source structure cross-checked against SarahShinespark's
  arcana-disassembly bank_00.asm and bank_01.asm at
  e9f82636f06fca1aa90efd061892843ab9864b0c; byte assertions are
  against the exact b9 user ROM, not assumed disassembly bytes.

## Build and verification

Requires the prior sibling prototypes and the private headerless b9 ROM
(SHA-256 fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc).

```sh
python build_marquee.py /path/to/private-base.sfc /path/to/output
python test_marquee.py /path/to/private-base.sfc
```

Debug Test05 SHA-256:
`a4cefdc5cfbd9d60438fad0f8f35c1ddc2f7c22a76e5a12d1f3798be3ddfaaed`.

The limited opcode/script model checks all 121 IDs in all three slots,
1000 polling iterations with three independently scrolling names,
43 scheduled redraws, initial/final dwell, start wrap, short/empty/invalid
stationary names, busy/B input guards, preservation of native input
results and DP scratch, exact buffer bounds, parser registration,
unchanged stat commands and unrelated ROM, checksum. The actual
SNES text rendering/frame cadence has NOT been executed.

## Emulator test

Open Equipment immediately after starting the private fixture. Wait
at least 10 seconds without pressing buttons, verify all three names
advance and restart, no flicker or cursor/stat corruption, then
navigate normally, switch character, equip a different shield, exit
with B, and repeat in Status. A short video or sequential screenshots
are useful. No production merge or ROM committed. Disable RA and use
separate saves. If scroll is too jerky or text refresh flickers, revisit
native renderer clipping/tile updates before attempting pixel-smooth
scrolling.
