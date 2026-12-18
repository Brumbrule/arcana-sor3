# Variable-length equipment name prototype — chest success messages only

Baseline: SoR 3.1b9, upstream commit `0201d9be52201fba3535e429dc4696cf88d9732a`.
Research only; not included in the game build. Requires the user's own exact
headerless b9 ROM. Do not publish the ROM, saves, screenshots or generated
name pool. This is a private diagnostic fixture, not a gameplay release.
No upstream PR has been opened.

## Problem and proposed direction

The original 121 equipment entries (IDs 0–120) are 17-byte records at
`$85D67D`: 16 bytes of text/space padding plus NUL. Increasing that stride
would break readers and potentially memory layouts. The existing text
interpreter can already call a NUL-terminated ROM text subroutine with
opcode `$10` followed by a 24-bit address; `$00` returns to the caller.
It has a single return slot, so these name subroutines must not nest calls.

This prototype adds a canonical pointer table and a separate acquisition
script pointer table. It deliberately tests one caller without changing
the fixed name table layout, inventory ID format, equipment stats, save
layout, or other consumers. The successful chest message no longer reads its
name from the legacy RAM buffer. The original short-name loader still runs
before inventory insertion, providing the legacy text for the full-inventory
path. This is intentional for the first experiment; later migrations can
remove the redundant copy when all relevant paths are audited.

## Addresses and execution

| SoR SNES address | Role |
|---|---|
| $87A87E–$87A886 | Original TXA; JSR Load_Equipment_name; JSR Add_Equipment_to_inventory; BEQ full; unchanged |
| $87A887 | Only successful-equipment-acquisition JMP changes from `4C 00 A9` to `4C 00 F5` |
| $87F500 | New native helper; 16-bit A/X/Y, same bank JMP |
| $88E800 | 121 x 16-bit canonical name offsets, bank $88 |
| $88E8F2 | 121 x 16-bit success script offsets, bank $88 |
| $88E9E4 onward | NUL-terminated variable-length names plus scripts and display-only variants |
| $888F9F | Existing text window setup subroutine, not modified |
| $87A8F5 | Existing Setup_Text_Parser, not modified |
| $87A900 | Existing Sub_Item_Acquired, retained as fallback |
| $87A8DF | Existing equipment-full path, not modified |

Exact b9 bytes are checked. The Add_Equipment_to_inventory routine at
$87AA3D saves the ID into direct-page $20 and returns A=1 on success,
A=0 on failure; no intervening code overwrites $20 before the new hook.
The helper preserves the selected script pointer across the same
two original side-effect calls (sound effect 10 and update-treasure
tracker) via PHA/PLA. No new WRAM address, save field or buffer is allocated.
The caller already uses the DP $00/$02 text pointer interface.

Assembly equivalent (builder emits the checked binary):

```asm
    LDA $20
    CMP #$0079          ; 121 entries, IDs 0..120
    BCS .fallback
    ASL A
    TAX
    LDA.l $88E8F2,X    ; 16-bit script offset
    PHA
    LDA #$000A
    JSL $809C47        ; Play_SFX
    JSL $9885D2        ; Update_treasure_tracker
    PLA
    STA $00
    LDA #$0088
    STA $02
    JMP $A8F5          ; Setup_Text_Parser
.fallback:
    JMP $A900          ; legacy successful-acquisition routine
```

The bounds check is only for our table lookup: the legacy code already
ran, so it does not repair malformed equipment IDs globally.

Scripts use the existing setup call (`10 9F 8F 88`), text prefix,
`10 <name pointer>`, punctuation, pause `7F`, then NUL.
The canonical name index is prepared for future callers; this
experiment indexes the acquisition script at runtime and its name
pointer is resolved at build time. For a name needing explicit
word-wrap, the script points to a display-specific NUL string that
contains newline controls instead of changing the canonical name.
No added fixed per-name byte stride. All used ROM ranges were checked
to be FF in the exact baseline, not necessarily reserved in later
versions. One bank-local pool is intentionally capped before $88FFFF
to avoid cross-bank reads; lack of space raises an error, not truncation.

The builder reads b9's VWF width table at $80AC34, uses a conservative
138-pixel line budget (widest existing equipment success message) and
the four-line message-window height. It places long names below
"Found" and wraps only at word boundaries. Oversized messages are
rejected rather than cut silently. This is build-time, chest-specific
layout, **not** a new general-purpose runtime word-wrap/pagination engine.
Only one-byte ASCII and the Latin-1 E0–FF encoding range are accepted;
only the actually tested accented character é is known from prior
emulation to render correctly. The visual width and layout remain
subject to in-game validation.

## Diagnostic fixture

The three test chest coordinates match the previous treasure fixtures.
The translations are diagnostic examples, not final nomenclature.

| Chest | Balnea 1F position/facing | ID | Long name | Bytes | Expected line widths |
|---|---|---:|---|---:|---|
| 3 | (13,22) south | 81 | Petit bouclier rond | 19 | 32/114 |
| 4 | (13,26) north | 86 | Bouclier du dragon ancestral | 28 | 32/105/58 |
| 5 | (23,30) south | 85 | Bouclier de mithril argenté | 27 | 32/103/49 |

Expected messages (line boundaries):
```text
Found
"Petit bouclier rond".

Found
"Bouclier du dragon
ancestral".

Found
"Bouclier de mithril
argenté".
```

Menus and the full-inventory failure script intentionally still use
the previous 14/15/16-byte short names. Ordinary equipment acquisition
scripts retain the previous wording and use the unpadded English names
from the baseline. Item, card and GP chests retain the old successful
acquisition routine. Both previously tested two-byte padding repairs
are present. The intro is untouched. An optional next regression is a
normal Mage Staff chest in Balnea 2F at (25,22) south.

The debug-only layer reuses the earlier combat prototype wrapper
and setup (level 60, max/current HP/MP 999 in the data, 50,000 GP,
selected high-end equipment, spells and consumables) for the initial
party entering the first dungeon from Galia. The display previously
showed stale HP/MP on some sidebars until action-driven refresh; no
new redraw fix is claimed. Random encounter odds are reduced by
changing the existing divisors to 100 for this fixture. The guard
can reset inventories on repeated Galia exit. Start a fresh game
with separate saves and disable RetroAchievements. The debug hook,
encounter edits, three test chest contents and short legacy overrides
are excluded when calling the builder with debug=False, but that mode
still contains experimental names and is NOT a production patch.

## Reproduce / tests

From this directory:
```sh
python3 build_variable_names.py /private/own_b9.sfc /private/output
python3 test_variable_names.py /private/own_b9.sfc
```

The builder imports the already-documented helper in
[../combat-padding/build_combat_fixture.py](../combat-padding/build_combat_fixture.py).
It verifies base SHA-256, expected old bytes, free spans, string
encoding, terminators, line fit, pool bounds, and recalculates the
ROM header checksum. It records private manifest addresses and widths.

Static/narrow binary checks passed on the pinned base with and without
debug: all 121 canonical strings, pointer routes and actual emitted
acquisition scripts; all lines fit modeled width; four out-of-range
lookup IDs use the legacy fallback; legacy tables/paths and unaffected
bytes are verified. The helper opcode subset is simulated with clobbered
registers and direct-page scratch on native calls. Oversize lines and
messages are rejected. The generated pool occupies 4,255 bytes; the
resulting private diagnostic image remains 2 MiB.
SHA-256: `7e65411a7fab274f277626d02e03b65162edd9c70110c91c6480695a2ed5ea03`.

**Not yet tested in a full SNES emulator.** The binary model is not a
full CPU, PPU, VWF renderer, timer, or gameplay simulation. Actual
emulation must confirm all three chest messages (characters, accents,
newlines, quotes, no corruption), dismiss/continue, inventory identities,
equip/unequip stats, and a normal non-equipment chest. Test a full
equipment inventory before migrating that failure path. Do not infer
global save compatibility or eliminate all text constraints from this
experiment. Next: review results, design safe inventory/status/shop
consumers and window layouts, then consider other name categories
and general runtime wrapping/pagination.

## Pinned source evidence

- [bank_07.asm — chest dispatch / acquisition path](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5600-L5732).
- [bank_07.asm — fixed name reader](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5780-L5827).
- [bank_00.asm — parser setup](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm#L5213-L5243);
  [text opcodes including 00, 0D, 10](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm#L5378-L5600);
  [VWF length](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm#L9160-L9191).
- [names_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm#L216-L340).
- [treasures_shops_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/treasures_shops_sor_v3.asm#L179-L190).
- [Earlier combat fixture](../combat-padding/COMBAT_FIXTURE.md) and
  [common string routines](../../COMMON_STRING_ROUTINES.md).
- Disassembly is a guide to control flow; all patched addresses, original
  instruction bytes, data records and text setup were checked against
  the exact fast-ROM b9 image rather than assuming unmodified vanilla
  text offsets.
