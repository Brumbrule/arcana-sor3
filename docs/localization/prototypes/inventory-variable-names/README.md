# Equipment inventory experiment — full name in two-line rows (Test02)

Research branch only, based on the validated chest-success prototype
[Test01](../variable-names/README.md) and its
[emulator observations](../variable-names/EMULATOR_RESULTS.md).
Requires the user's own exact headerless SoR 3.1b9 ROM. The generated
ROM and saves remain private. No active build files or upstream PR.

## Design decision

The original 8-row inventory has a 29-byte WRAM record per row, with
color, 7 padded owner characters, tab to x=46, and a 17-byte
equipment name. Each row represents one slot. Simply copying a longer
name would overwrite the neighboring row and/or wrap into its text.

Retain the window, owner, color, cursor sprites, character selection,
inventory capacity (32 equipment words), equipment IDs and stats.
Instead use 4 entries per visible page, 8 possible pages, and reserve
two text lines per entry. Use 90 modeled VWF pixels per name line,
consistent with the widest baseline equipment name (89 pixels).
Names which fit are read directly from the Test01 canonical name
table. Longer names have a build-generated display-specific variant
with a newline and x=46 tab. All strings remain NUL-terminated;
the builder rejects names which cannot fit two lines rather than
truncating them or silently writing outside the window. This is
a layout constraint, not a 16-byte storage constraint.

This prototype migrates the **upper equipment list only**. The lower
equipment/stat panel at $1697 etc., the Status/menu/shop and all other
readers still display the legacy short names. The three Test01 chest
messages and both earlier trim fixes are unchanged. No general
word-wrap, scrolling-name engine or unlimited UI length is claimed.

## Engine path and memory

The original three-pass Load_Equipment_menu ($87A23E) first generates
the color bytes, then the owner name and tab, then copies the fixed
equipment name. Preserve the first two passes, reduce their loop
limits to 4 rows (7 owner bytes verified in the base records), and
replace the third pass only. Native pointer writer at $87F560 uses
the equipment ID (low byte of $1419,X; high byte ownership ignored)
to choose the new ROM-backed display pointer. Retain the 29-byte
row pitch and existing RAM locations; no new RAM is allocated.

| Offset within each row at $15AF + row * 29 | Contents |
|---|---|
| 0–1 | Original $06 color command |
| 2–8 | Original 7-byte owner name |
| 9–10 | Original $08 $2E absolute X tab |
| 11 | NUL, terminates owner text subroutine |
| 12–13 | ROM display offset |
| 14–15 | $88 $00 (24-bit pointer bank + harmless zero for word read) |
| 16–28 | Not used in this experiment |

The old root script at $88CBCD still sets up the same window and
header. Explicit cursor positions ($01 $04 y), y=18,46,74,102,
reserve two 14-pixel lines for each slot. A root-level $10 call
renders the color/owner/tab row subroutine, whose new NUL terminator
returns immediately. A root-level $14 indirect call reads the
24-bit ROM display pointer from row+12. The two calls are sequential,
not nested: the original interpreter has only one return slot.
Long name variants use $0D $08 $2E before the second text line.
The final root terminator prevents reading the leftover old bytes.
The new script is 80 bytes and fits inside the original script.
The cursor underline moves to the bottom of the reserved row pair;
short names intentionally occupy the first line only.

Test01's ROM pool contains canonical names and chest display scripts.
Test02 appends 325 bytes at $88F89F: a 121 x 16-bit display pointer
table and three additional wrapped strings. Checked FF space,
bank bounds, exact base hash and old bytes; no claim that these
addresses remain free in later versions.

## Pagination changes

Page offset table at $87F540: 0,4,8,12,16,20,24,28.
Keep selection indices 0–3 for commands; indices 4–7 for rows.
The same offsets are used by navigation/next-slot check,
Get_Equipment_ID (equip/unequip/discard), both current and stored-page
sort, color/owner loading and the empty-page check. The last row
stops down navigation; the next/previous page routine wraps at 7
instead of 3, preserving existing empty-page skipping logic.
No inventory word order, capacity or save field is changed by
the production-like experiment.

| Address | Change |
|---|---|
| $8795E4, $879C9A | Next-slot and selected-ID page offsets |
| $879EDB, $879EF7 | Current and stored-page sort offsets |
| $87A25A, $87A299 | Color and owner pass page offsets |
| $87A4E1 | Empty equipment slot/page offsets |
| $879588 | Selection stop 11 -> 7 |
| $8796BE | Four cursor Y positions: $3A,$56,$72,$8E |
| $87A001, $87A017 | Page wrap 3 -> 7 |
| $87A28E, $87A2E6 | Color and owner bounds: $74 and $76 |
| $87A2ED | JMP $F560 replaces third pass (old code unreachable) |
| $87F540 | 8-word page offsets |
| $87F560 | New 68-byte pointer writer |
| $88CBCD | 80-byte root script |
| $88F89F | Display pointer table and wrapped strings |

Exact b9 binary scans found the old page-offset operand in seven
native locations, including the replaced third pass at $87A2F2
which is unreachable. The old empty-slot offset table has its own
one use. The equipment input loop and cursor handler have a single
matching b9 event pointer each. The native script calling addresses
are unchanged. Equipment menu calls were checked against bank_01
and ROM bytes; stray matching bytes in unrelated compressed data
are not patched. The lower panel's code and ROM script are unchanged.

## Private diagnostic convenience

Retain previous debug-only Galia entry guard, max stats, 50,000 GP,
high-end loadout and reduced encounters. Append three test shield
IDs as unequipped words to the earlier setup: $FF51 at $1425,
$FF56 at $1427, $FF55 at $1429. This creates 9 initial items: four
on page 1, four on page 2, one on page 3. Existing six equipped
items and all test chests remain unchanged. No repeated chest
collection is required. Collecting those chests would add duplicates.
The previous stale sidebar HP/MP display is not addressed; consult
status pane if needed. Start fresh with separate save files and
disable RetroAchievements. The debug flag removes all convenience
changes but does not make the prototype a production patch.

Expected page 2 after entering the dungeon (owner may be gray
depending on character selected):

- Teefa — Garb of Mages
- Teefa — Spirit Bangle
- Petit bouclier / rond
- Bouclier du / dragon ancestral

Page 3: Bouclier de / mithril argenté

Use page arrows to navigate, then select and equip the dragon
shield on Rooks. Expected comparison with Test01: attack 250,
defense 178, magic defense 25, critical 7% (previous defense
188, magic defense 100). The lower panel should show the old
short name, as planned. Try equip/unequip, switching character,
backward page wrap, sorting an item between pages and discarding
a duplicate only in a private save once basic rendering works.
The first round of testing should prioritize page 1/2/3 visual
checks, cursor-to-row correspondence and one equip action.

## Reproduce / verify

```sh
python3 build_inventory_fixture.py /private/own_b9.sfc /private/output
python3 test_inventory_fixture.py /private/own_b9.sfc
```

The previous variable-name and combat builders/tests are sibling
dependencies. Binary tests passed with and without debug: 128
pointer/row samples covering all 121 IDs, 32 empty slots, fallback
for an invalid ID in the new pointer reader only, 32 distinct page
and selection indices, verified native operands, exact 20 bytes
of WRAM writes per four-row pointer pass, stack balance,
display text equivalence with canonical names, line widths,
unchanged Test01 pool/chest paths and lower panel, checksum and
unchanged bytes outside recorded edits. The existing narrow debug
CPU model also verifies the three extra stores and guard.
No whole SNES emulator/PPU execution was available here; actual
menu rendering, input bytecode behavior, save compatibility and
all inventory actions require user emulation. The 2-line layout
may need refinement after visual results. Out-of-range guards do
not repair any old native invalid-ID use in the earlier color pass.

Diagnostic ROM SHA-256:
`dc0bf2c74c299c363db7ed963b6072ed7b3f9e1b2b95cfddfa16eaa7c49d31e2`

## Pinned source references

Original disassembly reference (not exact b9 offsets/data; builder
checks all affected actual bytes):

- [bank_07.asm equipment navigation and cursor](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3063-L3293)
- [bank_07.asm selected equipment / sort](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3988-L4158)
- [bank_07.asm stored-page sort](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4345-L4381)
- [bank_07.asm page cycling](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4516-L4536)
- [bank_07.asm equipment loader](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4829-L4956)
- [bank_07.asm empty-slot check](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5185-L5210)
- [bank_08.asm original equipment root script](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_08.asm#L3482-L3555)
- [bank_00.asm parser, cursor positioning and indirect opcode $14](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm#L5378-L5600)
- [bank_01.asm equipment event script](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_01.asm#L4800-L5250)
