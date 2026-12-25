# Test24 — combat Arcana and elemental card-use announcements (research)

Accepted Test23 input SHA-256:
`2d4e115aa7144dc366f3a3462a47366f7ffdbf0afe9b71de3ca4d048e964933b`.

## Residual fixed-name audit

The existing fixture has eight card-name entries (blank plus IDs 1–7) at
`$85:F038`, addressed using an 11-byte stride. ID 7 has a longer final
record. These consumers were confirmed against both the exact private
Test23 bytes and the reference disassembly (low-bank aliases):

| Consumer | Fixed-name access | Status |
| --- | --- | --- |
| Battle Arcana list | `$85:F6CD` | Test24 pointed catalogue |
| Elemental card-use announcement | `$85:F665` | Test24 same catalogue |
| Inventory Cards preview/list | `$87:96F0`, `$87:970A` | [Test25](../field-cards/README.md), live validation pending |
| Card name in chest acquisition and other callers | `$87:A933`, `$87:A942` | [Test26](../card-acquisition/README.md), live test pending |
| Card shop list | `$83:E001`, `$83:E00D` | Untouched, future work |

An additional byte-pattern candidate in the event stream at `$81:D9E3`
needs interpretation before claiming exhaustive coverage. A raw pattern
scan is not a complete control-flow analysis; direct references to
individual names and other aliases also need a final audit. References:
[bank 05 source](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_05.asm#L15338-L15450),
[bank 07 inventory](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3321-L3354),
[bank 07 acquisition](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5732-L5755),
[bank 03 shop](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm#L15277-L15307).

## Design

No change to the native four-row pagination, cursor, inventory layout,
quantity selection (one to three elemental cards), count check, debit,
compaction, card effects or battle state machine. Existing arrow event
and navigation routines remain unchanged. The four native 29-byte name
scratch slots at `$15AF/$15CC/$15E9/$1606` now contain a four-byte far
pointer rather than a copied string. Stock text in `$1623/$1640/$165D/$167A`
still comes from the original routine. The original menu root script is
copied locally, its four name calls become indirect opcode `$14`, origin
is reset, and the stock column moves from pixel 86 to pixel 114. Names
start at pixel 20. The native elemental card announcement uses the same
lookup and pointer at `$1598`, leaves quantity `$16DB` and selected card
IDs alone, explicitly resets X, and removes invisible trailing actor
phrase padding. Native wording and punctuation are derived from the
private input, never bundled in the repo.

Variable-length NUL strings are indexed by stable IDs using an eight-entry
pointer catalogue at `$85:FC20` and a shared guarded lookup at `$85:FC00`.
The seven diagnostic labels (13–16 bytes) are longer than the old
10-byte field; they are test data, not final translation choices.
Unrecognized IDs select the empty name; this does not make invalid gameplay
IDs safe in native effect routines. Names are **not byte-stride limited**
in these consumers, but the four-row layout still has a physical pixel
budget: name X 20, four-pixel minimum gap before column 114, quantity
ending at or before pixel 134. Maximum fixture name width 89 pixels. A
word-wrapped two-row or scrolling design would be a separate change if
final card translations require wider labels. No evidence that it is
necessary for the final seven names; prefer keeping native selection and
uniform count alignment for this phase. Field and shop copies continue
using the original catalogue until migrated, so different labels in those
screens are expected. No claim of global arbitrary-length support.

New ROM allocation **249 bytes**: 15-byte lookup, 126-byte catalogue,
77-byte menu root and 31-byte announcement. Code changes in existing
instruction slots are additional replacements, not allocation. No new
persistent WRAM/VRAM; image remains 2 MiB. No performance gain asserted.

## Reproduction and bounded tests

```sh
python docs/localization/prototypes/battle-cards/build_battle_cards.py PRIVATE_TEST23.sfc PRIVATE_TEST24.sfc
python docs/localization/prototypes/battle-cards/test_battle_cards.py PRIVATE_TEST23.sfc
```

Output SHA-256:
`ded4130e8c94f06d8b7edd0ef4299b28b44f0d6a8a8b13867e26036f0eadc838`.

PASS: 18,387 executed loader scenarios (both pages, every row, ordinary
quantities 1–9, all nonzero low-byte IDs, and compact/partial/empty
inventory cases) and 774 executed announcement scenarios (quantity 1–3
and all low IDs plus 16-bit range edges). Check exact pointer selection,
quantity, scratch writes, unchanged inventory, native handlers, font
width bounds, checksum and exact permitted ROM differences. The full
text parser, graphics and battle events are not simulated. The native
navigation, amount selection, arrows and effect routines are byte-for-byte
unchanged in the exact private ROM. The separate local HTML builder was
checked byte-for-byte against the Python output and rejects wrong-size
and changed ROMs.

## Live validation and pause point

1. Start Test24 from a fresh test session or copied ordinary save (not
   Test23 state within a menu/battle). Keep the normal encounter rate.
2. Select Rooks's Arcana, page both directions, check stock column,
   cursor alignment, arrows, and names. Test a partial/last page if possible.
3. Choose an elemental card, cancel the amount chooser, then use one
   and three cards. Verify message, stock decrement, actual expected
   effect and return to normal battle menu.
4. Check Magic, Items and Weapons briefly. Nonbattle card names are
   intentionally unchanged in this build.

**Historical status at initial Test24 delivery:** automated checks passed;
live validation was pending. See the Test24b section below for the current
checkpoint and the remaining three confirmed noncombat consumers/event candidate. Research branch only; no ROM, native
artwork, saves, video or original message script committed.

## Test24b — cursor synchronization (24 December 2026)

Live Test24 report: user accepted the rest of the combat card prototype,
but reported the red selection triangle appeared too early. The supplied
video shows it repositioning over the outgoing battle command text before
the replacement card list becomes visible (approximately 6.50–6.65 s).
This is the only requested correction. Test24b is a narrowly scoped
follow-up, not a change to card effects, stock, names, arrows, encounters,
or the text engine's global speeds.

At `$85:F978`, initial list entry and cancel return now enter a local
frame-yielding event routine before native cursor positioning and reveal.
At `$85:F996`, the native page-navigation result 2 dispatches through the
same readiness logic, but only hides the cursor if text is still pending.
Result 1 (vertical movement/no input) remains unchanged. At `$85:F9BC`,
the amount chooser checks readiness before revealing its native cursor;
when no redraw is pending the original one-tick input cadence is retained.

A seven-byte 65816 leaf at `$85:FE00` reads the text channel zero countdown
`$10B1` and pending tile extent `$111F`. The native text terminator clears
the first; the native tile-transfer routine clears the second when the
last data is queued. The event scripts yield one game tick per poll, and
one extra tick after readiness to allow the final transfer to become
visible. A 30-poll watchdog returns control if readiness never arrives;
this intentionally avoids an indefinite menu freeze even if a future
renderer changes its completion behavior. If the watchdog expires, the
cursor may precede the text again rather than trapping the player.
The event loop uses a balanced native three-byte stack record; no new
persistent RAM is allocated. Native cursor positioning, arrow scripts,
selection, count and use logic remain byte-for-byte unchanged.

Reference: bank 00 `$0090FA/$00911E/$009772` (bounded event loops),
`$00A68C/$00A858` (text channel start/end), `$00BFB7–$00C01E` (tile extent
and transfer), and bank 05 `$05F95F–$05F9CA` (Arcana events).

ROM allocation: **88 bytes** (7 CPU code, 81 event script), plus existing
slot replacements and header checksum. Total Test24 family allocation
337 bytes; still 2 MiB. No new persistent RAM; not a performance claim.

```sh
python docs/localization/prototypes/battle-cards/build_battle_cards_cursor.py PRIVATE_TEST24.sfc PRIVATE_TEST24b.sfc
python docs/localization/prototypes/battle-cards/test_battle_cards_cursor.py PRIVATE_TEST24.sfc
```

Output SHA-256:
`db1944a40fedf86e58408bce19a247db3b3310ddc5b6061b5ac5ec539cdf42f9`.

PASS: 3,888 bounded event executions over synthetic parser and transfer
completion schedules (including stalled flags) verify cursor visibility,
quantity and page continuations, bounded recovery, balanced loop stack,
native unchanged code, exact ROM diff and header checksum. Browser-local
patch generator matches the Python output and rejects altered/truncated
inputs. These are not full emulator or VRAM timing tests.

**Pause checkpoint — Test24b accepted (24 December 2026).** User confirmed
that the cursor correction is good in RASnes9X after supplying a Test24b
recording. This supersedes the pending live-validation status above;
Test24b is the current user-accepted baseline. No code change in this
validation commit. Next: evaluate the three remaining confirmed noncombat
card-name consumers (inventory, acquisition messages, shop) and investigate
the additional event candidate, one consumer at a time after the user's
pause. The recording and private ROM are not included in the repository.

**25 December 2026 follow-up:** [Test25](../field-cards/README.md) migrates
the field inventory and preview to the shared card catalogue. Automated
checks passed; emulator validation pending. Test24b remains the accepted
baseline until Test25 is accepted. Acquisition and shop paths remain
unmigrated; the additional event reference candidate needs inspection.
