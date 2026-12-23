# Test21 — battle Items, shared two-row layout (research)

Based on accepted private Test20b (SHA-256
`ddd1866c191428e106b050092e03864b394596b9ff4b02f0fdceb88157918758`).
Retains its test stats, GP, encounter thresholds, field menus, weapon and card
battle menus. This is a separate incremental stage, not a release build.

## Design

- Reuse the already emulator-accepted battle Magic renderer at $88:8398,
  its conditional 20-dash gray separator and zero-origin reset, and the
  native two-row cursor entry at $87:FE65. The item loader writes the same
  two 24-byte scratch records at $15AF (+0 palette script, +4 name pointer,
  first +8 divider pointer). No new persistent WRAM/VRAM or duplicated
  string catalogue. The two rows use existing names at $88:C600 (18
  entries including zero), already used in shops and field inventory.
- Battle Items now pages in pairs across the existing 24-item acquisition
  limit (12 pages); absolute cursor slot $09C7,x remains unchanged in
  meaning. Adjacent pages use the native arrow case tables $85:996C/9991,
  enum 0 both / 1 right / 2 left / 3 neither. Vertical movement toggles
  only between occupied rows. Page movement preserves the row if occupied
  and falls back to the first slot on an incomplete page. Empty items
  cannot be selected. Normal compact inventory is assumed; arbitrarily
  sparse or over-capacity hacked saves are not supported.
- Item use permission and gray/white palette retain the native battle
  item flag bit 1 at $05:F026 (not the field-menu permission bit).
  The new guarded slot reader bounds the catalogue and permission accesses
  before indexing. The native item selection $87:BB04, ID transfer $87:BAF8,
  discard-on-use $87:8A24 and compaction $87:9F44 are preserved. No changes
  to effects, targeting, cost, inventory capacity or acquisition.
- Four item-use announcement event callers now use a bounded name pointer
  derived from the already determined item ID $18C3, and a 36-byte script
  derived from the user's exact input. The original wording and padding
  are unchanged. The new script resets X origin and uses the existing
  indirect text call. Native result/actor-name routines remain intact.
  If these same event callers are reached from field item use, the
  announcement also uses the full name; check this in the emulator.
- Allocation: 386 new code bytes + 36 script bytes = 422 newly occupied
  ROM bytes, in verified FF regions, unchanged 2 MiB image. Ten battle
  event pointer edits, eight announcement pointer edits, and checksum.
  The original native handlers remain available; the accepted Magic
  renderer/cursor and navigation are not modified. No broad performance
  claim: the gain is common rendering and bounded data access.

## Reproduce / tests

```sh
python docs/localization/prototypes/battle-items/build_battle_items.py PRIVATE_TEST20B.sfc PRIVATE_TEST21.sfc
python docs/localization/prototypes/battle-items/test_battle_items.py PRIVATE_TEST20B.sfc
```

Output SHA-256:
`6b443a395f767cbca41f895a5f439733a6ea06d23fc9047d28653268d4f7d42f`.

PASS: 6,144 emitted loader cases, 6,144 availability/permission checks
(including comparisons with native guard for valid IDs), 96 native
absolute-index/ID-transfer/consumption cases, 96 cursor placements,
7,200 navigation cases, 1,200 arrow cases checked against the actual
native event handlers, 13 empty/invalid/sparse/high-byte edges, 258
announcement pointer cases. Catalogue widths, scratch access, exact edit
ranges and checksum are checked. Local HTML reproduces the exact output
and rejects altered or truncated input. Bounded opcode model only; no
full event/PPU/combat simulation. No ROM, native artwork, private save or
original message script is committed.

## Live validation

1. Start Test21 from a fresh session or copied ordinary save (not a
   Test20b state within a menu/battle). Keep normal encounter rate.
2. In combat select Items with Rooks. Browse first, middle and final
   pages both directions. Check two-line names, red triangle, gray divider,
   disabled item colors, and that no phantom next page appears.
3. Select an available healing item on a later page, cancel targeting
   once, then use it. Check the full announcement, result and actual
   item removed. A gray item must not be usable.
4. Reopen Items after consumption, check final-page redraw, return to
   the main menu, and verify Weapons/Arcana alignment and Magic briefly.
5. If practical, check a healing item used outside combat to exclude a
   regression in the shared announcement event. Remaining empty/one-item,
   full-capacity and all actor/cancel paths can be covered in final
   normal-progression regression.

Status: automated checks passed; see emulator feedback below.

### Emulator feedback — 2026-12-23

Tester reports **RAS** (no issue observed) on Test21 in RASnes9x. Review of sampled frames from the supplied 56-second recording confirms multi-page Items display with two-line item names, gray dashed divider, red selection marker and lateral navigation arrows (including a page with only the left arrow); a full-name item-use announcement for the purified silver vial followed by recovery of Rooks; and return to the battle command flow. No visible text overlap in the sampled frames. This is acceptance of the tested path, not exhaustive coverage of every inventory state or field-use path. The recording is retained privately, not committed.

Status: Test21 accepted for the exercised battle Items path; remaining edge cases deferred to final regression. Next incremental stage: battle Weapons, preceded by ROM space/allocation review.
