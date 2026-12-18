# Second common text routine — combat fixture (research only)

Baseline: SoR 3.1b9 `0201d9be52201fba3535e429dc4696cf88d9732a`.
Use your own verified headerless b9 ROM (SHA-256 pinned in the builder). Never commit or distribute the game ROM, personal saves, or screenshots. These are private diagnostic copies, not a gameplay release; disable RetroAchievements and use fresh saves.

## Design

Two generated copies both retain the chest-tested `Truncate_Strings` change at `$87A9C1`. A retains legacy `Text_to_RAM` (C9 20 at `$87BE48`); B changes it to 89 DF. The paired binaries differ at exactly those two bytes, including identical header checksum fields (A corrected; B intentionally retained from A). No active runtime source/build includes are modified.

### Test text (not final translations)

| Context | Record length, excluding padding/NUL | Test action | Expected difference |
|---|---:|---|---|
| Spell 1 | 19 | Sylph: Trait de foudre vif | no difference |
| Spell 2 | 20 | Sylph: Eclair du vent léger | A: padding before period; B: no padding |
| Spell 3 | 21 | Sylph: Eclair du vent rapide | no difference |
| Enemy | 15 | Target or attack an enemy with A/B suffix | A: potential double space between name and suffix; B: single space |
| Card 1 | 9 | Rooks: Carte Air | A: one remaining padding byte; B: trimmed |
| Item 11 | 18 | Herbes médicinales | A: one remaining padding byte; B: trimmed |

Names use single-byte encoding (including Latin-1 é, previously observed at E9). Some contexts may independently trim or fit/wrap text; an unchanged screenshot in those contexts is not conclusive about the routine. The card's original Wind Card record contains two NULs; the fixture deliberately uses a single padding space to reproduce the boundary. All 11 ordinary early enemy names (IDs 0–10) are temporarily replaced with 15-byte test names. Enemy suffixes and battle code are unchanged. Spell IDs, spell powers, actual item effects and enemy attributes are unchanged.

## Separate test convenience layer

For the initial party only (Rooks/Sylph/Teefa/empty, leaving Galia), at the native Dungeon_Enter routine `$83E254`, a four-byte JSL replaces LDA $1573; ASL A. The wrapper at `$83F000` saves A/X/Y/P, explicitly checks area and party, invokes a local setup routine at `$83F040`, restores state, and replays the displaced instructions before RTL. Both destinations are verified entirely FF in the exact pinned b9 image; no claim is made that this span is reserved for use in other versions. A/X/Y are 16-bit at the original call site; no DBR change is made. The setup uses explicit 7E bank WRAM writes. It **replaces** the diagnostic party's equipment/item/card lists and spell lists each time the matching party leaves Galia for the dungeon. Do not use any existing save that matters. All these convenience edits are identical in A and B and must never be merged into the localization patch. Re-entering the dungeon refreshes this setup. No later chapter or other party configuration is modified by the hook.

- Level 60, HP/MP/current copies/max 999, base stats 255 for all three active slots. 50,000 GP; all four spirit backup slots are NOT modified (only Sylph active backup is refreshed). The max-level guard in Sub_Levelup_check precedes the patched experience branch.
- Rooks: item IDs 15, 58, 90 (Armageddon II, Fanas' Armor, Fanas' Shield). Teefa: IDs 29, 65, 96 (Spirit Staff, Garb of Mages, Spirit Bangle); highest conventional gear selected based on allowed-character flags and power, not a promise of optimal situational ring effects. Spirits do not use equipment. No rings assigned.
- Test inventory: cards 1–6 x9, herbs x8, flasks, return ring and sleeping bags; all three Sylph lightning spells made available immediately. Other normal spell IDs from upstream spell ID tables are included for convenient testing.
- Normal/high encounter rate increased to 1/6 and 1/3 respectively (instead of 1/20 and 1/4) so encounters remain easy to trigger. All these codes are test-only.

### Source evidence (pinned)

- Original dungeon entry: [bank_03.asm lines 15573–15590](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm#L15573-L15590).
- WRAM and equipment/inventory structure: [all-labels.txt](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/all-labels.txt), [stage_select.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/stage_select.asm).
- Names and stat tables: [names_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm), [spells_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/spells_sor_v3.asm), [equipment_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/equipment_sor_v3.asm), [miscellaneous.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/miscellaneous.asm).
- Call paths in [COMMON_STRING_ROUTINES.md](../../COMMON_STRING_ROUTINES.md); native spell message [bank_07.asm lines 9128–9160](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9128-L9160), enemy suffix [bank_07.asm lines 7367–7486](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7367-L7486).

## Reproduction and status

Run `python3 build_combat_fixture.py /path/to/own_b9.sfc /private/output` and `python3 test_debug_fixture.py /path/to/own_b9.sfc`. Builder checks exact base hash, current code/data bytes, FF space, checksum and exact A/B diff. Test helper simulates only the wrapper/setup opcode subset and checks stack/register preservation, guarded execution (including mismatched party and area), exact 235 intended WRAM word writes and the binary diff. All checks passed on the pinned base. This deliberately limited model is **not a CPU/SNES emulator** and does not establish that the hook runs in gameplay, that all settings are applied correctly or that battle display works. Actual emulator testing is still needed. If level remains at 1 on entry, stop and investigate the guard rather than assume the convenience patch executed.

A SHA-256: `f77d9c761ef257a6ab94ab79ee0ccf637ecff5c64add9c784d4b4efd75be3142`

B SHA-256: `a3f143717a724d3cf7988f91bd25b676c78df9d6c7f1eec4e5d1cb1a38072938`

## Manual procedure

Start a fresh game on each fixture (distinct SRAM filenames, never reuse the normal game save). After reaching the first dungeon with the starting party, check the levels and HP/MP display; equipment and magic lists should contain the specified test loadout. Start combat and select Sylph's three named lightning spells across individual encounters. Use Defend/default non-killing actions for Rooks and Teefa if needed so Sylph gets a turn. Capture cast messages, especially the space before the period. Select an enemy with a visible suffix in a multi-enemy group and capture actual battle message, not just the selection list. If useful, use Carte Air and Herbes médicinales and capture their action messages. Report visual anomalies; do not assume menus use the same common reader. Compare A to B then record remaining memory/flags and regression checks.
