# Text-related memory map (initial)

**Research only — not a patch.** Baseline: Seal of Rimsala 3.1b9, `0201d9be52201fba3535e429dc4696cf88d9732a`. Reference disassembly: `e9f82636f06fca1aa90efd061892843ab9864b0c` (original Arcana, not the hack). Addresses below use the FastROM alias ($80–$9F) for SoR where appropriate; original disassembly addresses use $00–$1F. IPS comparison is static, not an emulator trace.

## ROM

Refer to [TEXT_ENGINE_AUDIT.md](TEXT_ENGINE_AUDIT.md) for all 20 name/phrase groups and direct reader candidates. Their occupied ranges are **not free space**. Bank-local 16-bit pointers cannot be redirected across banks without checking their paired bank table or parser calling convention.

| Region/address | Observed use / boundary |
|---|---|
| $80AC2B | Font and widths pointers; [Code/font_relo.asm L2-L5](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/font_relo.asm#L2-L5) |
| $80AC34 | VWF table indexed by glyph code minus $20; [Code/font_relo.asm L37-L65](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/font_relo.asm#L37-L65) |
| $80E1D0 | new_font.bin; $8D833F card font; $979DD0 title graphic; [Code/miscellaneous.asm L25-L28](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/miscellaneous.asm#L25-L28) |
| $85xxxx | Name tables, adjacent stats and other ROM data (see inventory); no in-place expansion assumption |
| $87975B/$8797C7/$8798A3/$8799EF | Description pointer tables; [Code/descriptions_sor_v3.asm L10-L263](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/descriptions_sor_v3.asm#L10-L263) |
| $8890D6–$889291; $889291–$889652 | Description segments with assertions and pads |
| $888D50–$888E00; $889652–$88A5FA; $88A5FA–$88C9F4 | Description blocks bounded by other text; [Code/descriptions_sor_v3.asm L420-L442](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/descriptions_sor_v3.asm#L420-L442), [Code/descriptions_sor_v3.asm L837-L865](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/descriptions_sor_v3.asm#L837-L865), [Code/descriptions_sor_v3.asm L1569-L1572](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/descriptions_sor_v3.asm#L1569-L1572) |
| $88C9F6–$88CA97 | Spirit status script; [Code/detail_expand_v10.asm L34-L85](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L34-L85) |
| $88E3FF and later | RaceTypes, detailed status/equipment text; weapon window must end by $88E6B0; [Code/detail_expand_v10.asm L89-L120](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L89-L120), [Code/detail_expand_v10.asm L249-L283](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L249-L283) |
| $8C9CF8–$8CFAAF | Main story script region (padding to boundary); [Code/story_sor_v3.asm L7-L11](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/story_sor_v3.asm#L7-L11), [Code/story_sor_v3.asm L3021-L3026](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/story_sor_v3.asm#L3021-L3026) |
| $9896DF and other bank-$98 event sites | 24-bit story script references; [Code/story_sor_v3.asm L3056-L3175](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/story_sor_v3.asm#L3056-L3175) |
| $97812B and related $97 ranges | Intro, chapter, crawl scripts; [Code/intro_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/intro_sor_v3.asm) |
| $98CFDE and related $98 ranges | Ending scripts and timing; [Code/epilogue_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/epilogue_sor_v3.asm) |
| $16xxxx / $01xxxx | Credits-specific data / code; [Code/unfuck_credits_sor_v3.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/unfuck_credits_sor_v3.asm) |

A dynamic free-space allocation plan is not yet approved. Asar pads, apparent $FF runs, and ROM expansion alone are insufficient evidence of safe ownership. Audit all org/incbin/pad regions (including optional patches) and bank/ROM mapper/header before allocation.

## WRAM: selected high-risk text temporaries

16-bit CPU addresses below are direct data addresses as used by the routines; verify DBR/mirroring and lifetimes in emulator. These are **context overlays**, not a list of free RAM.

| Address | Observed use / constraint |
|---|---|
| $1580 | Curr_Display, adjacent text formatting; labels.asm |
| $1581, $1598 | Two combat text strings, separated by 23 bytes; enemy suffix appended after copy. Next observed buffer $15AF is also 23 bytes after $1598. Never assume a longer copy fits. |
| $15AF | Shared Text_Display; card list uses row offset 22; item list uses 22 including 2 color-control bytes; spell list uses 24 including 2 color-control bytes. |
| $15AF, $15C7, $15DF | Three spell list offsets at $878176. 24-byte spacing. |
| $15C2, $15C9, $15D6 | Status element, condition/race and job texts; reused by other screens. Element reader has 7-byte stride; condition reader changed to 11-byte RaceTypes in SoR. |
| $15AF–$16A6 (candidate) | Equipment page writes rows into Text_Display, starts Y=$000B, next Y advances from terminator +$0D and loops while Y<$00F8; verify actual row capacity and empty slot behavior. Do not treat entire interval as permanently allocated. |
| $1697–$16A7 | Equipment detail name slot 1 (17 bytes) |
| $16A8–$16B8 | Equipment detail name slot 2 (17 bytes) |
| $16B9–$16C9 | Equipment detail name slot 3 (17 bytes) |
| $16CA–$16DA | Equipment detail name slot 4 (17 bytes; no longer displayed as ring in SoR) |
| $16DB, $16DD, $16DF, $16E1, $16E3 | Reused numeric detail/stat values, not spare bytes. Equipment shows Attack/Defense/Crit/MDef; spell and status reuse these cells. |
| $16E5–$16ED | Other temporary HP/MP/EXP values in status display. |
| $7E6800 | Original font draw routine writes here; map actual tile buffer and DMA limits before changing layout. |

Evidence: [labels.asm](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/labels.asm); [bank_07.asm L185-L222](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L185-L222), [bank_07.asm L3318-L3354](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3318-L3354), [bank_07.asm L1300-L1328](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L1300-L1328), [bank_07.asm L4784-L4811](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4784-L4811), [bank_07.asm L4931-L4954](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4931-L4954), [bank_07.asm L4968-L5041](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4968-L5041), [bank_07.asm L5406-L5538](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5406-L5538), [bank_07.asm L7341-L7486](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7341-L7486); [Code/detail_expand_v10.asm L249-L283](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L249-L283), [Code/detail_expand_v10.asm L496-L581](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L496-L581); [bank_00.asm L9190-L9205](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm#L9190-L9205).

## Rendering

The weapon mini-window script uses opcode $10 to insert names from RAM and opcode $08 to set horizontal cursor position ($68 icons, $71/$72 values). A longer name can collide even if storage is safe. The game already has variable-width glyphs; e.g., i/l = 3, m/w = 8, W = 10 width units in the relocated table. Measure the actual available pixels, prefixes, icon positions and clipping for each context; a glyph-width sum is not yet a verified window budget. No globally safe maximum has been established.

## Current research ledger — Test33, 28 December 2026

The [residual review and Trade guard repair](prototypes/release-review/README.md) supersedes the earlier candidate disposition for controlled trials only. The three retired catalogue ranges still contain diagnostic zeros. $85:F038–F08F (88 bytes) is eligible for a separately guarded trial, with no owner or allocation yet. $85:EE9A–F000 (359 bytes) and $85:E356–E9F3 (1,694 bytes) remain held. Production reclaimed/allocated: zero. Preserve $85:F090, $85:F001, spell record 0, special records 78–81 and flags. Test33 fixes an old out-of-range Trade branch at $83:D873 without using any candidate bytes. Consult the [machine-readable ledger](prototypes/release-review/ledger.json) before any trial.

Test33 focused runtime evidence received 29 December 2026: [Session 03](prototypes/release-review/session-03-trade.md), 7,500 frames, 4,252 item reads, 24 canonical Trade entry markers and zero candidate hits. No live out-of-bounds entry; intermittent red selection underline blinking at bottom reported once, not reproduced; visual validation open and transaction confirmation pending. All candidate dispositions unchanged.

Intermittent underline clarification: after accepted Trade. [Targeted diagnostic](prototypes/release-review/trade-cursor/README.md) observes the transition on unchanged Test33. No allocation change.

[Session 04](prototypes/release-review/session-04-trade-cursor.md): three successful item Trade returns with no visual recurrence and no reported trace errors. Prior intermittent issue remains documented, no fix claimed. All allocation dispositions unchanged.

[Item residual review](prototypes/release-review/item-residual-review/README.md), 29 December 2026: 25 descriptor-bounded compressed streams and 32 classified item catalogue matches; 3 numeric-table crossings and a live spell handler boundary at $87:89C2 confirmed. The 359-byte old item region remains held, not allocated; no new ROM patch.

[Item residual follow-up](prototypes/release-review/item-residual-followup/README.md), 29 December 2026: all four previously open exact item base-word contexts and the last open shop graphics context now have actual bounded consumers; 21 far tail matches remain historical label-only. Current ledger supersedes the earlier item hold: 447 bytes trial-eligible (88 cards + 359 items), 1,694 spell bytes held, 0 allocated and 0 production-reclaimed. No ROM change. No tail code declared free.


[Spell residual review and Test34](prototypes/release-review/spell-residual-review/README.md), 29 December 2026: $87:FD50–FD7F guarded announcement helper (5 padding bytes consumed outside candidate regions); current candidate ledger unchanged, 447 trial-eligible, 1,694 held, zero allocated and zero production-reclaimed. Protected spell fallback records and flags remain reserved. Live validation pending.

[Targeted Test34 live casts](prototypes/release-review/spell-residual-review/session-01-live-casts.md): 17 canonical paths, 9,604 new-spell reads, no candidate accesses, no invalid markers. 447 trial-eligible, 1,694 held, 0 allocated/reclaimed; visual confirmation and residual review pending.


[Test35 — directory relocation](prototypes/release-review/spell-residual-review/relocation/README.md): credits stream terminator $89:F2D4 protected; canonical 78-pointer directory starts $89:F2D5, sentinel $89:F371, inclusive pool end $89:F8A2. Test34 live visual pass confirmed. One padding byte consumed outside candidate spans; 447 trial-eligible, 1,694 held, zero allocated and zero production-reclaimed. Test35 live validation pending.


**Test35 targeted runtime session, 30 December 2026:** [Session 01](prototypes/release-review/spell-residual-review/relocation/session-01-live.md): 8,400 frames, 3,158 shifted canonical spell reads, 130 protected spell-flag reads, 5/5 canonical cast paths, no obsolete catalogue hits, mapping errors or invalid cast markers. One of three controls active as expected in the focused spell session. Visual confirmation pending; credits not rendered in this test. 447 trial-eligible bytes, 1,694 held; zero allocation or production reclamation.


## Test35 confirmation and guarded trial disposition — 30 December 2026

Tester expressly confirmed no visual or behavioral anomaly in the targeted Test35 session. Together with the preceding static and live evidence, this supports promoting the 1,694 retired spell-name bytes at $85:E356–E9F3 to **guarded trial eligibility only**. All three retired catalogue ranges are now eligible for separately supervised trials (2,141 bytes total: 88 cards + 359 items + 1,694 spells). No bytes are allocated or production-reclaimed. Nine historical label-only spell catalogue contexts remain, so this is not exhaustive proof of all consumers; credits have not been newly observed visually. Before actual reuse, use an exact-hash, independently reversible experimental build, specify ownership and size, protect neighbouring terminators/special records/flags and retain the candidate read/exec audit. Stop and investigate any unexpected access or regression. No ROM modified by this signoff.


**Test36 (30 December 2026):** [guarded trial](prototypes/release-review/guarded-trial/README.md) occupies $85:F038–F057 (32 bytes) experimentally with a diagnostic marker, not a game-data consumer. Keep $85:F090 reserved; $85:F058–F08F (56 bytes) plus 359 item and 1,694 spell bytes remain unallocated guarded-trial-eligible (2,109 bytes). 32 experimentally allocated, 0 production-reclaimed. Both exact private inputs round-trip byte-exact. Read/exec monitor follows all old ranges and counts pilot accesses separately without double counting. Runtime validation pending.


**Test36 targeted live pass:** [Session 02](prototypes/release-review/guarded-trial/session-02-live.md): separate monitor run, 13,200 frames, 3/3 positive controls, 3,270 canonical reads (1,741 cards, 32 items, 1,497 spells), one canonical cast, zero legacy/pilot hits or mapping errors. Tester confirmed two card types used in combat and no visual or behavioral anomaly. Guarded trial validated for tested routes, not production release. 32 experimental bytes remain allocated; 2,109 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: remaining 56 old-card bytes.


## Test37 — complete guarded card-catalogue trial

[Trial plan, exact hash-pinned local generator and read-only monitor](prototypes/release-review/guarded-card-extension/README.md). Extend the confirmed Test36 diagnostic allocation by 56 bytes at $85:F058–F08F, preserving the original 32-byte marker and reserved $85:F090 terminator. All 88 card bytes experimentally occupied; 359 item and 1,694 spell bytes still unallocated and trial-eligible (2,053 total). Both private variants show only 56 data bytes + four checksum bytes changed and exact rollback to Test36. No intended runtime consumer or gameplay changes; no production reclamation, live verification pending.


**Test37 targeted live pass:** [Session 01](prototypes/release-review/guarded-card-extension/session-01-live.md): 12,000 frames, 3/3 positive controls, 6,508 canonical reads (1,791 cards, 1,686 items, 3,031 spells), one canonical cast, zero legacy/pilot/extension hits or mapping errors. Tester confirmed card shop, inventory and battle checks without visual or behavioral anomaly. Full 88-byte experimental card allocation passed observed routes, not production release. 88 experimentally allocated, 2,053 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: 359 old-item bytes.


## Test38 — full guarded item-catalogue trial

[Trial plan, exact hash-pinned local generator and read-only monitor](prototypes/release-review/guarded-item-trial/README.md). Extend the confirmed Test37 diagnostic allocation by 359 bytes at $85:EE9A–F000, preserving the original 88 card-marker bytes and reserved $85:F001 / $85:F090 terminators. 447 bytes experimentally occupied; 1,694 spell bytes still unallocated and trial-eligible. Both private variants show only 359 data bytes + four checksum bytes changed and exact rollback to Test37. No intended runtime consumer or gameplay changes; no production reclamation, live verification pending.
