# Test20 — battle spell selection (research)

> **Test20b follow-up:** the original Test20 arrow enum stated below was incorrect, as verified in the live test. The actual native mapping is 0 both, 1 right only, 2 left only, 3 neither. The follow-up also restores the text origin and adds conditional gray separators. See [Test20b visual polish and validation](POLISH_TEST20B.md). This README otherwise records the historical Test20 experiment.

Starts from the emulator-tested Test19b (private SHA-256 `863c4dbccb7fcfb712a3b0720f617d4ec30f29945dc51b2be901129c4928824e`). Test19b's normal encounter thresholds and test-stat fixture are retained. The field magic list and cast-announcement path are unchanged.

## Design

The battle command window is four text lines high, rather than the field menu's eight. Two entries per battle page allow each canonical name up to two lines. Keep the native battle cursor state `$09C7,x` as an absolute slot (0–31); its parity gives the displayed row and `slot & $001E` gives the first slot of its page. The native execution and usability routines ($87:BE9E and $87:89C2) consume the absolute slot, so neither the cast-ID calculation, targeting nor MP/effects data require changes. Up/down toggle between the two available slots; left/right move two slots, preserving row when available and falling back to the first slot on an incomplete page. Native event arrow states are retained (0 none, 1 left, 2 both, 3 right). A page whose first slot is empty/invalid is not entered, consistent with normal compact spell lists; no claim is made to support arbitrarily sparse hacked spell lists.

A battle-only bounded slot reader checks index, actor index and ID before catalogue access, using the existing party spell words at `$1459` and catalog at `$89:F2D4` (no new names or storage). The loader reuses two of the native 24-byte scratch records at `$15AF`; the native use-flag colors are retained and empty slots resolve to blank. The renderer uses the same indirect text call mechanism already accepted in field Magic. It uses two native cursor triangle positions (original rows 0 and 2). The native right/left arrows remain on the right, and no new divider is drawn in the compact four-line window to avoid intersecting the native arrow sprites. This is a conservative presentation choice pending live feedback.

- 330 bytes of new helper code in checked FF space at `$87:FD80`–`$87:FEC9`; 34 bytes of new renderer script at `$88:FFD6`–`$88:FFF7` (364 bytes total). No increase in the 2 MiB image, no new persistent WRAM/VRAM.
- Eight three-byte pointer edits confined to the battle Magic event `$85:9B2E` (initial and redraw loader/render/arrow calls, navigation and cursor); no native item or field magic event changes.
- Existing battle guard, cast-ID calculation, spell attributes, catalogue, cast-announcement code, and encounter rate unchanged. No general CPU-time performance improvement claimed.
- New output SHA-256 `34e490329278f3908caf077f0b4b1336af091cd0e3a94320689204bee8da49c9`.

## Reproduction and bounded tests

```
python docs/localization/prototypes/battle-magic/build_battle_magic.py PRIVATE_TEST19B.sfc PRIVATE_TEST20.sfc
python docs/localization/prototypes/battle-magic/test_battle_magic.py PRIVATE_TEST19B.sfc
```

Actual emitted 65C816 instructions executed in a bounded opcode model, including native cast-ID and usability routines: 32,768 loader cases across all low-byte IDs, actors and slots; 128 native cast/guard pairs; 128 cursor coordinates; 12,672 directional/no-key navigation cases; 2,112 arrow states; 41 invalid/sparse/high-byte cases. Verified all catalogue pointers/line widths, exact edit ranges and checksum. The model does not emulate the PPU, full event interpreter or entire combat engine; emulator verification is required. No ROM, private save or original game art/text assets are committed.

## Live tests

1. Open a fresh Test20 session from a new game or copied ordinary in-game save, not a Test19b state captured within a menu or battle.
2. In combat select Magic for Sylph. Confirm two names per page, correct two-line breaks and no clipping or overlap with the triangle or page arrows. Check up/down, right/left, last incomplete page, and no further page after last. Exercise selection on both rows and return from targeting with B.
3. Select and cast on a later page. Confirm announcement matches selected name, target, effects and cost. Verify a disabled/field-only spell remains unavailable when appropriate. Repeat with Rooks/Teefa (test fixture unlocks spells in the dungeon).
4. Return to exploration and check field Magic briefly. Note any freeze or unexpected movement, ideally with a video of the precise menu transition. Do not use the test fixture with RetroAchievements.
