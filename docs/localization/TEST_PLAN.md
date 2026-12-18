# Localization test plan

**Research only — not a patch.** Baseline: Seal of Rimsala 3.1b9, `0201d9be52201fba3535e429dc4696cf88d9732a`. Reference disassembly: `e9f82636f06fca1aa90efd061892843ab9864b0c` (original Arcana, not the hack). Addresses below use the FastROM alias ($80–$9F) for SoR where appropriate; original disassembly addresses use $00–$1F. IPS comparison is static, not an emulator trace.

**Status: planned emulator tests, not executed in emulator.** Static record inventory and the deterministic trailing-space model are completed. Follow-up model: 849 source/synthetic records, 6,792 copy checks, all passing; see [COMMON_STRING_ROUTINES.md](COMMON_STRING_ROUTINES.md) and `tests/test_string_padding.py`. No compiled ROM, test saves or screenshots generated. Use a legally obtained local ROM and the official build procedure ([README.md L7-L19](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/README.md#L7-L19)); do not publish a ROM or user saves.

## Baselines

- Record exact unheadered ROM digest, base patch digest, chosen Asar/Asar 2 version, release and test build digests, emulator/version, trace settings and seed/save/checkpoint IDs.
- Compare release 3.1b9 and a clean source rebuild (if reproducible; document any differences). Confirm fresh boot and standard progress. 3.0 reference is separate; never apply b9 addresses blindly to another build.
- Verify static IPS reference finding by disassembling actual selected reader ranges; trace reached instructions from every context.

## Static / build checks

| Test ID | Input / procedure | Expected |
|---|---|---|
| S01 | Table IDs and row counts including first/last empty/reserved entries | Every valid ID maps to correct text; no record shift |
| S02 | 14/15/16/17/20/21/22/24/32-byte synthetic names, empty, single and double trailing spaces | Legacy comparison recorded; proposed path reads only valid string, preserves meaningful interior spaces; deterministic termination |
| S03 | French accents, apostrophe, guillemets, œ/Œ, Ÿ, punctuation; unsupported characters | Each approved glyph is exactly encoded/rendered; unsupported characters fail with location |
| S04 | Equal byte lengths, radically different VWF widths (e.g. repeated i vs W) | Pixel measurement differs; overflow handled by actual layout, not byte heuristic |
| S05 | Missing NUL, invalid ID, bank-end strings and overly long text | Safe bounded failure or explicit build error, never out-of-bounds read/write |
| S06 | Every org/pad/assert/incbin and generated region incl. optional patches | No overlap, verified LoROM addresses/paired bank pointers and assertions |
| S07 | Original vs translated save/ID/gameplay schema | No numeric IDs, inventory format, battle/save logic or attribution changes |

## Emulator matrix (each affected context with English baseline and boundary-length synthetic French strings)

| Test ID | Context | Check |
|---|---|---|
| E01 | Equipment bag, equip/unequip/change gear, all four internal slots; empty/first/last IDs | Correct row/cursor/text; stats intact; no memory writes beyond proven bounds |
| E02 | Weapon/armor/amulet detail menu field AND battle | Long label does not overwrite icon or ATP/DEF/MDEF/crit columns; values and selection identical |
| E03 | Buy/sell/compare gear, equip in shop, full inventory, confirmation/failure | Shop item ID, quantities, gold, price, buyer and cursor unchanged |
| E04 | Equipment obtained from chest and spellcasting gear in combat | Correct name, message, effect and event; no adjacent text corruption |
| E05 | Item bag / field/battle item lists / shop / pickup / use | Correct item, quantities, valid/invalid status, healing result, description |
| E06 | Spell list field/battle, cast, learning, description, no MP, enemy cast | Name and spell ID correct, caster/target, power/MP/accuracy, no corrupted adjacent lines |
| E07 | Card inventory, purchase, call/use/recovery and description | Correct IDs, counts, elements, target and menu navigation |
| E08 | Enemy groups, same enemy A–H suffix, target display, attacks/death/status and multiple simultaneous names | Unambiguous correct names/suffixes, no RAM collision |
| E09 | Status screens, party/spirit names, race/condition/element/job text, healer, location names on map/save | No clipping with adjacent labels/stat values; original UI behavior unchanged |
| E10 | Descriptions, town/treasure/combat scripts, story scenes | Explicit control codes, dynamic vars, color, input, cursor, timing, page and line breaks intact |
| E11 | Intro, all chapter splashes, epilogue, credits | Correct text/layout/timing; all original credits preserved |
| E12 | Save/load across sections, restart, transitions, full/empty inventories | Inventory IDs, values, events, progression remain identical for same actions |
| E13 | Regression of updated b9 hotkeys/call behavior | No reintroduction of b8 control code |
| E14 | RAM write guards and watchpoints at $1581/$1598/$15AF, $1697/$16A8/$16B9/$16CA and $16DB–$16ED | Only intended bytes written; name copy must not overwrite live neighbors or change numeric stats |
| E15 | RA-compatible logic comparison using matched game checkpoints and official recognized revision | Compare relevant observed addresses, timers, event IDs and state; verify recognition separately with authorized testing. No guarantee of acceptance or support. |

## Evidence per run

For every test, record build digest, emulator, starting state and steps, exact expected vs actual output, screenshot/trace or memory dump (without distributing copyrighted ROM), pass/fail, and follow-up issue. Test English and French separately. A static model is not emulator evidence.

## Review checklist

- [ ] All reached readers mapped and verified against b9 ROM.
- [ ] Safe ROM regions and live WRAM ownership confirmed.
- [ ] ABI and parser/formatting opcodes preserved or deliberately migrated.
- [ ] Boundary-length, accents and pixel tests pass.
- [ ] No changes to gameplay, save data or achievement-relevant state unless explicitly approved.
- [ ] Maintainer can reproduce review/build/test from documented instructions.
- [ ] User approval before any upstream PR.
