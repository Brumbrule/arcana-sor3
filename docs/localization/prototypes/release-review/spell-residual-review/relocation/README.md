# Test35 — repair adjacent credits terminator and residual spell contexts

The user expressly confirmed **no visual or behavioral anomaly** in the [Test34 17-cast live session](../session-01-live-casts.md). Its targeted valid-ID path is validated, but the latest static follow-up discovered an independent credits-region overlap. No candidate bytes allocated; production reclamation remains zero.

## 1. Confirmed overlap, previously not tested visually

A credits graphics descriptor at $81:BEE6 (8 bytes, unchanged in both variants) specifies a 1,024-byte output and source $89:F027. A private earlier Test07 (SHA-256 `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`) contains a 686-byte, 214-command stream ending with FF at $89:F2D4. The newer spell catalogue had been placed from **that same address**, overwriting the terminator. All 685 preceding compressed bytes agree with the private reference; Test34 reads beyond the intended stream boundary under the native compressed grammar. A user-visible credits defect was not observed, so this is a confirmed structural issue, not a reported visual symptom.

Test35 restores only the known terminator and shifts the directory and its strings exactly one byte forward. The generator copies from the user's Test34 locally; no names, graphics bytes or ROM payload are bundled. Canonical addresses become:

| | Test34 | Test35 |
|---|---|---|
| Credits terminator | overwritten $89:F2D4 | $89:F2D4 = FF |
| 78-pointer table start | $89:F2D4 | $89:F2D5 |
| Empty sentinel | $89:F370 | $89:F371 |
| Pool last NUL (inclusive) | $89:F8A1 | $89:F8A2 |

The four real long indexed table operands at $87:FAEA, FC29, FD67, FEB2 move to $89:F2D5. Critical: the combat setup compares the empty sentinel at $87:FED0, which also moves from F370 to F371. Other raw word/long occurrences are not blindly changed. Valid 0–77 names (including empty ID 0) remain byte-identical; each pointer increases by one. Test34 native fallbacks, invalid-ID clamp, learning flags, old candidate fill, dungeon/encounter logic and test fixture choices remain unchanged. The pool consumes one additional prior FF padding byte beyond its old end, outside all candidate ranges. ROM size remains 2 MiB. The checksum pair is updated. 1,444 changed bytes per variant (mostly moving existing data), not 1,444 added or newly occupied bytes.

## 2. Residual static audit

The last open catalogue hit $91:FF14 is inside a fully bounded actual dungeon graphics stream, not a spell lookup. The live $83:8888 code loads bank from $83:82B4,X and word from $83:8270,X, setting the destination and calling $80:8762. Area index 8 pairs $83:8278 and $83:82BC; source $91:FBA8, 1,108 compressed bytes through $91:FFFB, 1,936 output bytes counted, 213 commands. The four remaining FF bytes are not needed by this stream. No rendering, asset copying, or output reconstruction.

The actual $83:802B paired table reader also establishes the four main dungeon graphic streams using table $83:8050 and bank table $83:8094. Their ending FF belongs to the stream (historical next-label boundaries had pointed at those FF bytes). A paired spell-graphics loader at $87:834D similarly encloses $8D:E086. Historical map and sprite stream framing is bounded (but not an independent proof of a current callsite). The repaired credits stream contains the hit $89:F202.

Of 51 old catalogue hits previously historical-only/open, 28 are now in eight verified bounded compressed streams plus one map stream (nine total, including the two historical-only framing cases), 13 are at the same relative offset +$AB within distinct 200-byte tileset event blocks whose actual pointer table entries are verified, and one ($9E:98BA) crosses the APU packet header/payload boundary. This packet loader verification reads only lengths and bounds; no sound/music output or asset reproduction. Nine historical context-only locations remain (six Kanji-region and three historical palette-region sources). The earlier 12 instruction, three word and one event contexts stay recorded. Thus 42 of the 51 remaining catalogue locations have stronger structural context, including the last earlier open hit, but the audit still does not claim exhaustive runtime control-flow or all consumers. No tail code declared free.

## 3. Reproduction and tests

Private Test34 inputs only; private Test07 is used solely to verify the exact restored compressed-stream bytes.

```sh
python build_spell_relocation.py PRIVATE_TEST34.sfc PRIVATE_TEST35.sfc
python test_spell_relocation.py PRIVATE_TEST07.sfc PRIVATE_TEST34.sfc PRIVATE_TEST34_ITEMS.sfc
python audit_resolved_contexts.py PRIVATE_TEST34.sfc
node ../test_html.mjs delivery/Creer_Test35_Arcana.html PRIVATE_TEST34.sfc PRIVATE_TEST35.sfc
texlua test_audit_test35_mock.lua delivery/audit_test35_mesen.lua
texlua test_preparer_mock.lua delivery/preparer_test35_mesen.lua ../boost/expected_map.lua
```

All 65,536 cast identifier outputs per variant (131,072 total) match Test34 after normalizing the one-byte canonical pointer relocation; 78 names byte-identical, original compressed stream byte-identical and count framing correct, candidate/raw-reference scanner results identical, protected records and flags unaffected. The model checks actual cast helper instructions, not a complete SNES emulator or rendered credits. HTML is byte-exact for both outputs and rejects corrupted/truncated inputs. Mesen Lua mock validates 19 callbacks and separate protected credits terminator count; booster optional, identical allowlisted WRAM preparation (22 mock cases and two fail-closed checks).

| Variant | SHA-256 | SHA-1 |
|---|---|---|
| Normal | dc4ecf02d6f5f06f6e6d8d4b1c4470153f8f03c1d99e0bb770402e378f09548a | 0256499b2f56a1658be9465c5eae3a5efe434a76 |
| Item-chests | 56dfec49682bf67c31683e37f2eb41b0240e0ee08f8268bc28384b2603cf8729 | be38ef5434e6e0ec68a66f815f4a6dca4c46b360 |

## 4. Targeted live validation

Generate Test35 from the exact current Test34, keep the same variant, and use the ordinary compatible save outside menus or combat. Keep a backup. If needed, use the optional one-shot Test35 party preparer at Galia entry as documented previously; it deliberately replaces equipment and learned lists, not GP/cards/consumables. Start the new read-only Test35 monitor afterward. Open Rooks/Teefa/Sylph magic lists, change pages, cast one or two spells in battle and one field spell if available. A natural level-up is optional, not necessary to repeat the whole prior session. Do not replay all chapters just for credits. The byte-exact structural credit repair is verified but not newly visually observed; if credits become available normally, check them. Return the final CAD_SUMMARY and visual observations.

Disposition: 447 eligible guarded trials, 1,694 held until the shifted catalogue gets targeted live verification and residual risk is reviewed. No production reclamation, no candidate allocation. The one byte cost is outside candidate spans.


**Test35 targeted runtime session, 30 December 2026:** [Session 01](session-01-live.md): 8,400 frames, 3,158 shifted canonical spell reads, 130 protected spell-flag reads, 5/5 canonical cast paths, no obsolete catalogue hits, mapping errors or invalid cast markers. One of three controls active as expected in the focused spell session. Visual confirmation pending; credits not rendered in this test. 447 trial-eligible bytes, 1,694 held; zero allocation or production reclamation.


## Test35 confirmation and guarded trial disposition — 30 December 2026

Tester expressly confirmed no visual or behavioral anomaly in the targeted Test35 session. Together with the preceding static and live evidence, this supports promoting the 1,694 retired spell-name bytes at $85:E356–E9F3 to **guarded trial eligibility only**. All three retired catalogue ranges are now eligible for separately supervised trials (2,141 bytes total: 88 cards + 359 items + 1,694 spells). No bytes are allocated or production-reclaimed. Nine historical label-only spell catalogue contexts remain, so this is not exhaustive proof of all consumers; credits have not been newly observed visually. Before actual reuse, use an exact-hash, independently reversible experimental build, specify ownership and size, protect neighbouring terminators/special records/flags and retain the candidate read/exec audit. Stop and investigate any unexpected access or regression. No ROM modified by this signoff.
