# Test29b — disable the dungeon-entry diagnostic reset

During Test29, the player purchased items in Galia but found that the
inventory and GP were replaced upon entering the dungeon. This was an
earlier convenience fixture carried forward from the combat tests, not
a change introduced by the Test29 chest name routine.

The exact Test29 wrapper at `$83:F000` calls the initializer at
`$83:F040` when the initial party leaves Galia. Running it in the
bounded fixture CPU model on a full 24-item purchased inventory and
42,500 GP reproduces the problem: 235 WRAM word writes, 19 predefined
items (5 empty slots) and 50,000 GP.

## Correction

At `$83:E254`, restore the four displaced original bytes
(`LDA $1573; ASL A`) in place of the JSL to the test wrapper. No new ROM
or RAM allocation; 6 actual byte differences including checksum per
variant; wrapper/setup region left reserved, not reclaimed. This
disables all its automatic stat/spell/gear/card/item/GP initialization.
The two separate new-game 50,000 GP initializers remain unchanged.
Normal game initialization/progression is restored on fresh games;
previously overwritten save data cannot be recovered by this patch.

The normal Test29 output retains normal chest contents, and the
CoffresObjets variant retains the three diagnostic contents. The native
item insertion and purchase routines retain their 24-item limit.
The six four-item pages are correct (equipment has eight four-entry
pages). Test29's acquisition messages and all localization edits
are unchanged. The reported blinking-highlight dimension issue
remains pending and is not included in this targeted test unblock.

## Validation

- Old reset reproduced on each exact input.
- 42 restored native prefix/register/flag checks per input; no call
  to the fixture and no memory writes from the restored prefix.
- 300 actual item-insertion dispatch tests per input (full inventory
  and every possible freed slot for the three diagnostic IDs, both
  ROM mirrors and D=$0000/$1E00).
- Exact binary diff, checksum, guard and invalid-input rejection.
- Local HTML generator matches both outputs byte-for-byte, leaves
  the input unchanged and rejects mismatched hashes.

The model does not execute the full subsequent dungeon-entry event
or PPU; the emulator test remains necessary.

| Exact output | SHA-256 |
| --- | --- |
| Test29b | `f3f054bd0863f074ebd3a7b43880a8251bd6081d7df56552c7fabf77f857a817` |
| Test29b CoffresObjets | `e7b21a9f49911cb6f0a20d2a7ede2d870c8e84829f24fac1d07ddb2ad471078f` |

```sh
python build_entry_fixture_cleanup.py PRIVATE_TEST29.sfc PRIVATE_TEST29B.sfc
python test_entry_fixture_cleanup.py PRIVATE_TEST29.sfc PRIVATE_TEST29_ITEMS.sfc
```

Start fresh or use a compatible save before both dungeon entry and chest
opening. Fill 24 item slots (not cards/equipment), note GP and contents,
enter the dungeon, verify preservation, then execute the Test29 chest
refusal/retry/empty-chest test. No ROM distributed.

## Test29c — restore combat strength without resetting purchases

The user reported that normal combat after Test29b was too slow for
chest diagnostics. Re-enable the existing Galia/initial-party wrapper
at `$83:E254`, but replace only the beginning of its reserved setup
at `$83:F040` with a 428-byte debug routine. Its RTS prevents all old
inventory-reset code from running; the remaining reserved bytes are
untouched and not reclaimed.

Restore the earlier diagnostic stat values (level 60, attributes 255,
HP/MP fields 999, EXP threshold 65535) and the earlier diagnostic spell
lists. The wrapper still requires the initial party and Galia exit.
All equipped IDs and purchased consumables, equipment, card counts and
GP are strictly outside the write allowlist. No changes to the encounter
rate, acquisition messages, chest contents, or pending highlight issue.
This is a test-only facility, not release gameplay or permanent code for
unlimited inventory. The user must exit Galia into the dungeon again
to apply it to a compatible save.

Validation per variant: 150 guarded, complete WRAM comparisons with
0–24 occupied consumable slots and differing GP/stock; exactly 134
permitted word addresses on matching party, no writes otherwise; 300
full/refill item-dispatch cases; size, checksum, hash and malformed
input rejection. Both HTML-generated outputs match the Python outputs.
The bounded model is not a full SNES emulator; combat strength and the
native continuation still need in-game verification.

| Exact output | SHA-256 |
| --- | --- |
| Test29c | `1eb754b3916e86cc1669459c78a2bfca7bb14e457b4eeb23a56e14c0ad537848` |
| Test29c CoffresObjets | `c1d73f0444089030340a80b9c5a49341fbc43f7899c7c7d0f0c2683730133082` |

379 actual changed bytes per output, including checksum; no additional
ROM/RAM allocation and no reclaimed space.

```sh
python build_entry_fixture_boost.py PRIVATE_TEST29B.sfc PRIVATE_TEST29C.sfc
python test_entry_fixture_boost.py PRIVATE_TEST29B.sfc PRIVATE_TEST29B_ITEMS.sfc
```

## Emulator follow-up — 2026-12-26

Test29b CoffresObjets, recording 13:02:15 (153 seconds):

- 46,470 GP after purchases, before leaving Galia; 46,483 GP after
  the first dungeon fight. No automatic 50,000 GP reset. The purchased
  consumables remain present after entering the dungeon.
- Chest 4 (Miel de résistance renforcée), full-inventory refusal at approximately
  2:03–2:06. The two-line item name, closing quote, period, and final
  refusal fit the battle/message panel.
- Discard action in the field item list at approximately 2:15;
  successful second chest opening at approximately 2:21; the item is visible on the final
  inventory page at about 2:30. This verifies refusal, retry, and
  insertion on real hardware emulation.
- A third opening of the collected chest was subsequently confirmed by the user on Test29b with a screenshot showing the empty-chest message. The refusal → free slot → acquisition → empty-chest sequence is now emulator-validated.

The user elected to continue with Test29b; Test29c is optional and
has not been emulator-validated. The previously reported blinking
underline issue appears in the earlier Test29 CoffresObjets recording
(11:41:03), in the item and weapon shop purchase lists (shorter,
indented red blinking underline compared with the full-width static
underline). This visual issue remains pending; no ROM changes were
made in this follow-up.
