# Seal of Rimsala — localization engine research for maintainer review

**Status: experimental, through Test18c (21 December 2026).**  
**Target:** SoR 3.1b9, baseline commit `0201d9be52201fba3535e429dc4696cf88d9732a`.  
**Research snapshot:** `e73d6911584aaa7f7d9e9ecff6f306f00e74c28b`.

This work is intended as a contribution for Sarah's consideration, building on her existing hack, disassembly, variable-width font and translation template. It is not a request to merge every experiment as-is, nor a release or a claim that the original engine needs replacing.

## 1. Objective

Enable faithful French localization (and potentially other languages) without forcing translators to abbreviate names solely to fit legacy fixed-size records. Preserve the game's visual identity, numeric IDs, gameplay rules, progression, existing save schema and attribution. A key design principle is to separate **text storage**, **name lookup**, **screen layout** and **gameplay state**.

The original fixed-width equipment records have 16 payload bytes plus terminator; spells have 21 payload bytes plus terminator. Items and other name families have their own strides. The engine already renders variable-width glyphs, but expanding the tables alone would invalidate ID-to-record arithmetic, overwrite tightly packed scratch buffers and create visual collisions. True unlimited text is not a realistic promise on the SNES; the goal is to remove unnecessary authoring limits while retaining explicit, tested pixel and memory budgets.

## 2. Changes and evidence

| Area / stages | Technical change and purpose | Evidence / status |
|---|---|---|
| Shared name trimming (initial A/B fixtures) | Replace two immediate comparisons with same-size BIT instructions so one final padding space before NUL is treated like the existing double-space delimiter. Fix display artifacts without table expansion. | Visually reproduced and corrected in treasure acquisition, spell casting, enemy suffix A and card use. Four changed instruction bytes, no added allocation. Returned carry flag caveat remains open; not ready for unconditional integration. [Technical review](COMMON_STRING_ROUTINES.md), [treasure evidence](EMULATOR_PADDING_TEST_RESULTS.md), [combat evidence](EMULATOR_COMBAT_TEST_RESULTS.md). |
| Equipment lookup / chest success (Test01) | ID-indexed 16-bit offsets in bank $88 to variable-length strings and native text scripts. Keep the legacy fixed table for consumers not yet migrated. Redirect display only, not acquisition logic. | Long names and word wrapping observed in the initial chest and equipment experiments. [Design and builder](prototypes/variable-names/README.md), [emulator results](prototypes/variable-names/EMULATOR_RESULTS.md). |
| Equipment list (Tests02–03) | Reuse existing scratch records for indirect name pointers; four two-line entries per page, eight pages covering the original 32 slots. Native gray dash separators distinguish entries, with cursor and page calculations updated together. | Visual navigation, equip/unequip and discard checks. [Inventory](prototypes/inventory-variable-names/README.md), [separators](prototypes/inventory-separators/README.md). |
| Equipment and Status detail (Tests04–07) | Keep the three name rows separate from stat icons/numbers. Independent horizontal pixel scrolling for long names, static rendering for short ones; retain native drawing and a slower readable cadence (one pixel per two eligible polls, 120-poll end dwell). | Test07 accepted visually for smoothness, character switching, navigation, equip/unequip, discard/compaction; persistence reported by tester and resulting state corroborated. Native rule preventing discard of equipped gear was preserved. [Timing](prototypes/equipment-pixel-marquee-slow/README.md), [validation index](prototypes/equipment-pixel-marquee-slow/EMULATOR_PERSISTENCE_RESULTS.md). |
| Generated catalogues and compact display (Tests08–10) | Generate names by stable ID, measure native font widths, reject over-budget input; replace repeated precomputed pixel-phase strips with one compact 1bpp raster per distinct long label. Share wrapped text between chest and inventory instead of duplicating variants. | Test09 visually matched Test07 scrolling cadence; Test10 produced a full 120-distinct-name stress catalogue in a 2 MiB image. [Generator](prototypes/equipment-name-generator/README.md), [compact renderer](prototypes/equipment-compact-marquee/README.md), [timing comparison](prototypes/equipment-compact-marquee/EMULATOR_RESULTS.md), [shared storage and budget](prototypes/equipment-text-storage/README.md). |
| Equipment chest refusal (Test11) | Migrate the distinct full-inventory message path to the same canonical name pointer. Preserve native failure semantics, success path and inventory limit. | Tested full-name refusal, discard to free a slot, successful collection and equip, as recorded in the next stage. [Implementation](prototypes/chest-full-name/README.md), [follow-up evidence](prototypes/shop-buy-page/README.md). |
| Shop equipment and consumables (Tests12–16g) | Canonical pointers, two-line labels, purchase pages (two entries + price rows), resale pages (four entries), barter pages (three entries + money/trade-value footer). Synchronize selection and restoration with the layouts. Reuse native price/transaction behavior; unify window dimensions, margins, gray separators, red triangle and Money footer. | Incremental visual tests; Test16g accepted as UI checkpoint. Bounded opcode models test page/selection and transaction behavior; not exhaustive live transaction coverage. [Build chronology / scripts](RESEARCH_TESTS_11_17.md), [buy](prototypes/shop-buy-page/README.md), [sell](prototypes/shop-sell-page/README.md), [trade](prototypes/shop-trade-page/README.md), [items](prototypes/shop-items/README.md), [item trade](prototypes/shop-items-trade/README.md). |
| Field consumable inventory (Tests17/17b) | Share the shop's 18-entry catalogue. Four two-line rows and six pages for the existing 24-item acquisition cap; align lookup, use, discard and sorting indexes. Correct a missed low-bank alias reference so preview renders before confirmation. | Test17b accepted in emulator, including preview, pages, descriptions, discard and native selection behavior. [Implementation and alias fix](prototypes/field-items/README.md), [acceptance recorded in Test18 notes](prototypes/field-magic/README.md). |
| Field magic (Tests18/18c) | New 78-entry variable-length spell catalogue for field menus; preserve old combat table. Eight four-entry pages for 32 native spell slots per actor. Update description/use/sort/cast indexing. Separate arrow handling from spell description dispatch; validate cursor, page and spell ID before lookup. Invalid/empty entries use the native clear-description script. | Test18 introduced a stall when highlighting the next-page arrow (before pressing A); speculative Test18b was rejected, not carried forward. Test18c corrected the dispatch and passed targeted emulator tests: forward/back, partial page, multiple party members, descriptions and field healing. [Design](prototypes/field-magic/README.md), [rejected approach](prototypes/field-magic/TEST18B_EMULATOR_RESULT.md), [guard](prototypes/field-magic/TEST18C_OVERVIEW.md), [live validation](prototypes/field-magic/TEST18C_VALIDATION.md). |

## 3. Selected technical points for review

- Padding sites: $87A9C1 and $87BE48, `C9 20` to `89 DF` (8-bit A). Immediate BIT sets Z for $00/$20; unlike CMP it preserves C. Review callers of Truncate_Strings for the changed carry in the single-final-space case before integrating.
- Equipment catalogue: $88E800, 121 records including the empty record. Text is accessed by pointer rather than a fixed-width multiplication in migrated contexts. The shared strings use the native CR opcode at an appropriate word boundary. Legacy table retained for untouched paths.
- Equipment list uses existing scratch records near $15AF and the native parser, including indirect calls. The compact panel renderer uses a 1bpp source raster and generates the visible window instead of storing all shifted frames. Pixel scrolling does not scroll the stat columns.
- Field item preview: $8193B8 points at the low-bank alias of the old root; changing the pointer's low word to $C911 makes all six render references consistent.
- Field magic: separate native field and combat loaders; field-only catalogue at $89F2D4 and loader at $87FC11. Correct later-page cast index to page × 4 plus row. Test18c dispatches page arrows to native navigation descriptions first; valid spell rows retain native description/cost processing. The model tests and builder are in the [field-magic directory](prototypes/field-magic/).

## 4. Measured memory benefit (not a general speed claim)

The most tangible optimization is the storage of the equipment marquee data. On the *same 120-distinct-long-name synthetic catalogue*, documented in Test10:

| Data pool | Earlier representation (budget projection) | Test10 allocated | Reduction |
|---|---:|---:|---:|
| Text and chest/menu scripts | 12,607 B | 6,004 B | 52.4% |
| Pixel representations, excluding metadata | 446,016 B | 29,316 B | 93.4% |

These compare representations for the same stress catalogue, not the size or performance of the original game. The earlier projections do not fit their reserved pools. Test10 builds a full 2,097,152-byte image using checked existing ROM cavities, with 139 bytes left in its text pool and 390 bytes in the raster pool at that stage (later chest work consumes some text margin). Initial native frames occupy 812 B and compact metadata another 964 B, reported separately. The existing inventory limit is still 32 equipment slots; 120 means distinct **catalogue** entries, not simultaneous carried equipment. This is feasibility evidence for the test catalogue, not a guarantee that every future translation fits.

No additional persistent WRAM or VRAM was allocated by these documented rendering designs. Existing scratch storage is reused in specific contexts. This does not establish zero transient overhead or globally reduced CPU time. Real-console timing, worst-case cycle budgets, memory lifetimes, bank occupancy including optional patches, and production safety remain review items.

## 5. What is not yet a production contribution

- The original main branch and active ASM build have not been modified. The research branch contains documentation, local guarded prototype builders and focused tests, including earlier superseded approaches. No upstream PR has been sent. Earlier README files preserve historical status; later validation records supersede their pending test notes for the scenarios actually exercised.
- Python builders use exact previous-stage, private headerless test inputs, check hashes/expected bytes and produce deltas locally. This is not yet a clean single-step Asar integration. Diagnostic names, stock/levels/stats/currency fixtures and ordinary game saves must remain separate from any production changes. Do not distribute ROMs or use diagnostic builds for RetroAchievements.
- The tests include deterministic models executing bounded CPU/script paths and manual RASnes9X observations. Neither is equivalent to exhaustive CPU/PPU/event-engine regression or physical console certification.
- Combat spell/item menus and many other legacy readers remain unmigrated. Field casting feedback still uses an original short spell name in at least one tested case. A one-off intro text anomaly was not reproduced; no demonstrated causal link to the patch. The b8 translation-template drift, full glyph coverage, enemy/card/character/area names and story/layout audit need additional work.
- Save compatibility and achievement eligibility are not certified. Numeric IDs and save schema are intended to be preserved, and specific gameplay paths have been checked, but clean progression, full regression, real-hardware testing and external RetroAchievements recognition must be verified independently.
- Layout and data architecture are proposals for discussion. Two-line fit, available ROM, encodings and parser bank constraints still impose limits. Failure on an over-budget name is preferable to silent truncation or memory corruption.

## 6. Suggested maintainer review order

1. Read this overview and the [audit](TEXT_ENGINE_AUDIT.md), [memory map](MEMORY_MAP.md) and [proposed architecture](PROPOSED_CHANGES.md).
2. If the approach seems useful, review the very small padding correction separately (including ABI/flags).
3. Review the ID-indexed variable-length catalogue and compact renderer as a second independent design decision. Check reserved regions and native parser/memory ownership with maintainer knowledge.
4. Agree the preferred production UI layout, allocation and localization workflow before porting the validated deltas into small readable ASM changes. Exclude cheats, abandoned experiments, and synthetic translations; retain the existing build and credit.
5. Agree regression gates using the [test plan](TEST_PLAN.md); only then propose incremental upstream commits or PRs for the maintainer to review.

Questions for Sarah: Is this direction compatible with the intended SoR architecture and translation workflow? Are there existing engine hooks or unused-space conventions we should prefer? Would the padding correction, pointer tables, layout changes and raster optimization be best reviewed separately? Are there known hardware, optional-patch, save or timing constraints that the experiments have missed?

The desired outcome is collaboration and a maintainable translation-friendly engine, rather than a unilateral change to the original project.
