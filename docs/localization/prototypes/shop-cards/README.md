# Test27 — shared card names in the healer shop

Accepted private Test26 input SHA-256:
`e25007ab4c092884b5428c35d18f46d0d686cd6803031916681beb272ab5a10c`.
The exact optional Test26 diagnostic-chests input
`edaff4ff53b85f74391221350970de234cd44bf9c62fac5b33f2bce88b008e38`
is also accepted. It restores only those three temporary chest content
fields and verifies the checksum and hash of the normalized Test26 base.
Both inputs produce the same Test27 build; the input file is untouched.

## Design

The existing healer store uses a far-pointer text command (`$14`) for
names at `$88:E033` and `$88:E081`, so no root, cursor, or window redesign
is required. Preserve the native 4 + 3 stock rows, positions, price beneath
each name and existing descriptions. The measured widest diagnostic name
is 89 pixels (fits at X=6 in conservative 104-pixel budget); each padded
four-digit price plus GP fits on its own line at X=10. As in other card
surfaces this supports variable length storage within the physical menu
width, not arbitrary future names beyond the width budget.

Replace 60 bytes inside the existing 62-byte loader slot
`$83:DFE8–E025`. The native common setup (`$83:DFD9`) still sets input and
seven-entry count; its previous/next handlers (`$83:DFAE`, `$83:DFC6`)
are unchanged. Both high/low bank aliases reach the same physical code.
Set the row count from native cursor page offset (0 = four, 8 = three).
Read each native ID and price into existing four-byte name-pointer / price
slots. Recover the ID from the doubled price index and call the existing
far lookup `$85:FC0F`, then write its 16-bit pointer and bank `$85`.
No fixed record offset multiplication. Preserve the native DB setup and
restore (`PEA $8083`, `PLB`, final `PLB`), direct-page source pointer,
16-bit registers and balanced stack. A/X values after the loader are not
an interface contract: its event callers immediately invoke the renderer.
The final page no longer reads or writes an invisible eighth entry.

The native seventh choice intentionally overlaps the first price word
and evaluates to ID 5 in this exact input; preserve that layout and the
actual seven-ID sequence (1,2,3,4,6,7,5) and prices (10,10,10,10,30,350,100).
There is no card resale path in this healer menu. The native purchase
routine `$83:E060`, GP debit, full/insufficient-money refusal, cap 9,
matching-stack priority, selection description, other shops, battle,
field inventory, acquisition, map, encounters and old catalogue are
byte-identical in the normal variant. Page/ID validity is a gameplay
precondition; this is not corrupt-save recovery.

**ROM allocation: 0 new bytes**. 60 in-place code bytes and checksum;
two remaining obsolete loader bytes unreachable from the event entry are
left intact and not counted as reclaimed. No new persistent WRAM/VRAM.
Image remains 2 MiB. No measured CPU speed claim. The legacy 11-byte card
catalogue is not erased: reference audit (including an apparent pointer
in undecoded data at `$81:D9E3` and unreachable old code) remains a
separate task before reclaiming it safely.

References: [bank 03, shop event and native routines](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm#L10558-L10733), [bank 03, loader and purchase](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm#L15255-L15390), [bank 08, shop roots](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_08.asm#L4979-L5080).

## Reproduction and bounded checks

```sh
python docs/localization/prototypes/shop-cards/build_shop_cards.py PRIVATE_TEST26.sfc PRIVATE_TEST27.sfc
python docs/localization/prototypes/shop-cards/test_shop_cards.py PRIVATE_TEST26.sfc
```

Output SHA-256 (both input variants):
`6e282fadd3dbff32c8d5b5660510c1fa0e11259ed6ef39ddb8a23989987f2cfd`.

PASS per input: 128 actual page/transition runs (both ROM bank aliases,
16 native cursor object offsets), 14 selection description executions and
6,370 native purchase executions (3,402 success, 2,548 insufficient funds,
420 full). 6,512 executions per base, 13,024 total across both supported
inputs. Checked exact read trace (no fourth row on last page), pointer/price,
stack/DB, scratch writes, selection, inventory and GP, native description
pointer, exact ROM diff and header checksum. Both variants of the local HTML
generator match Python byte-for-byte, reject altered/truncated input and
keep source untouched. These are bounded instruction-level tests, not
full-system SNES testing or a guarantee of screen rendering/timing.

## Live test (pending)

- Visit the healer, select buying cards. Check pages 1 and 2, return to 1,
  native cursor and descriptions; names should all use the shared catalogue.
- Purchase a card; verify GP and quantity in Inventory > Cards. In a fresh
  diagnostic stock (six stacks of 9, two empty), buy one full-stack card to
  create a new stack and buy a second copy to increase the new stack to 2.
- Buy a different full-stack card to fill all eight slots. Attempt a third
  card type with its existing stack at 9; verify refusal and unchanged GP.
- Discard one unit of that last type, then buy again; verify refill and GP.
- If convenient, verify an ordinary shop and inventory/battle cards remain
  unaffected. For this test use a new game or disposable compatible save,
  not a state attached to the prior fixture ROM. Not for RetroAchievements.

## Live observation — 25 Dec 2026 (Test27)

Partial pass; **not ready for sign-off**. In the 71.9-second emulator
recording, both native pages (4 + 3 entries) are reachable and returning
to page 1 works. Visible prices and selection descriptions agree with
the intended cards on both pages. Five 10-GP purchases are consistent
with the recorded balance of 50,000 → 49,960 → 49,950 GP. At ~51 s the
field inventory displays Wind ×2, Earth ×1, Water ×1, with empty slots;
shop exit and re-entry are also visible.

Rendering defect: the far-pointer names are clipped by the actual
visible shop column on both pages (e.g. "Carte des ve", "Carte de ter",
"Carte de bru", "Amulette d'a", "Carte du san"). The prices and
underline stay in their native column. The previous width estimate was
not sufficient to establish actual visible rendering; the pixel/VRAM
window boundaries and text placement must be measured and the layout
corrected before acceptance, while preserving the original presentation.
The field inventory displays the corresponding complete names.

The live recording starts with empty card slots, so the full-inventory
refusal, full-stack allocation, and discard/refill scenario remain
pending in the emulator; the instruction-level test results above
remain valid. Do not reclaim the legacy card catalogue at this stage.

No ROMs, original game graphics, saves or videos are committed.
