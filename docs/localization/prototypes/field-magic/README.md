# Test18 — field magic list (research)

Test17b was accepted in the user's emulator video: 50,000 GP initialization V2, immediate item preview, pagination, descriptions, discard and native two-underlines selection behavior. Test18 is an independent, narrowly scoped next experiment. It does not modify the combat spell menu or battle message name lookup.

## Reproduce

Use the exact private Test17b image (SHA-256 `ecf16e613bd15d461ad3db644d30ae6e2924a5b8ce474a1145ae3056b3ef36b7`) or its 50,000 GP V2 variant (SHA-256 `91a4aa09aabaf8566fdd0b12073b4f82652df33331ed7dfc0fc37fd02365ba8b`). Both generate the same output, retaining the validated test GP fixture. No ROM or other proprietary game data is committed. Generate locally only.

```sh
python docs/localization/prototypes/field-magic/build_field_magic.py PRIVATE_TEST17B.sfc PRIVATE_TEST18.sfc
python docs/localization/prototypes/field-magic/test_field_magic.py PRIVATE_TEST17B.sfc
python docs/localization/prototypes/field-items/test_field_items.py PRIVATE_TEST18.sfc
```

Output SHA-256: `2d11084454a0512d18e7a84b7227b424dc1c6a0b7478b91ca022cc033604de95`.

## Architecture

- Native 78 fixed-stride spell records at $85:E340 remain intact for other consumers. The local builder creates a new 78-entry variable-length pointer catalogue in the checked FF bank-$89 tail at $89:F2D4 (1,486 bytes including pointers). Names split at word boundaries into at most two lines, each <=120 font-width pixels. Thirteen diagnostic French labels exercise >21-byte names; all other names are derived from the user's ROM. The diagnostic names are not final translations. Oversized names are rejected, not truncated.
- Field-only loader at $87:FC11 (105 bytes) uses the already existing 24-byte scratch records at $15AF and existing gray/empty separator strings. The color pass is native, reduced to four entries. Script at $88:C96F (85 bytes) retains the native pager and uses the validated two-line row/separator coordinates. All five references to the original spell root $88:CB83 are updated; no low-bank alias reference was found in the audited event-bank range.
- Eight pages of four entries preserve all 32 native spell word slots per actor, including swap/reorder destinations. Field description, usability, occupancy, and sorting indexes share the new stride. Page-only rendering computes the absolute byte offset as page*8; local cursor indices remain offset by the two pager arrows.
- The field cast event $85:F34B calls $87:BE9E; the non-$11C1==2 path at $87:BEB5 used a boolean page-to-slot offset. It now calculates page*4 before adding the local row. Its separate branch remains byte-identical. This fixes target identity for later pages without changing spell results, costs, level unlocks, combat menu, or effects.
- 2 MiB ROM size remains unchanged; no additional persistent WRAM or VRAM. Code, script and catalogue occupy 1,676 bytes of formerly FF space. The native field and combat spell lists originally use separate loaders ($87:A199 and $87:886E). No claim that bank-tail space is safe for another base version; exact image guards required.

## Regression scope

Bounded 65C816 model (not a full SNES emulator): 9,984 real name/color/description-index/cost/usability/occupancy checks, 9,856 real cast-ID selections, all 4,096 source/destination reorder combinations across four actors, 2,560 cursor navigation scenarios, 64 pager wrap scenarios. External renderer and graphics-attribute helpers are stubbed; actual graphics and effects have not been emulated. The existing field-item regression suite also passed (432 checks, 576 swaps, 24 discards). The local HTML generator independently reproduced the same SHA-256 from both accepted inputs and rejected edited inputs.

## Next live tests

1. Open Magic outside battle, inspect immediately, choose Rooks and other available actors including Sylph. Test battle-only gray entries versus usable white entries. Walk over two-line names and find actual third/fourth row cursor placement.
2. Use arrows to visit initial and later pages, including wrap. Check description and MP cost. Test crossing a page boundary while reordering two spells, then back out.
3. Cast a usable healing spell from a later page, record actual effect and MP delta; use a copy of the test save, not the normal save. Test a battle-only spell rejection. A fresh game and first dungeon entry activate the existing debug fixture, not a new game progression rule.
4. Open ordinary item/equipment/shops to check visual regressions. Combat spell names are still legacy; do not treat them as a Test18 failure. If field magic is validated, migrate battle list and messages in subsequent stages.

Only the research branch is targeted. No RetroAchievements use or upstream merge before review.
