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
