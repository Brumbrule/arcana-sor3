# Test33 — residual reference review and one-byte Trade guard repair

**Current disposition (29 December 2026):** 447 bytes (88 cards + 359 items) eligible for separately guarded supervised trials only; 1,694 spell bytes held. See [item residual follow-up](item-residual-followup/README.md). The initial decision below was 88 bytes eligible and both other regions held.

**Initial decision:** first 88-byte card range is eligible only for a guarded trial allocation; the 359-byte item and 1,694-byte spell ranges remain held. No candidate bytes changed or allocated. Zero bytes released for a production build. The current patch repairs a real alternate entrance into the old item lookup; it is not a new text design. Both Test32b live audit sessions are documented separately. The user expressly reported no visual defect in Session 02 (28 Dec 2026).

## Method and results

Run on the two exact private Test32b images, with the earlier combined catalogue scanner and reference CSV as dependencies:

```sh
python review_residuals.py PRIVATE_TEST32b.sfc --csv residual-review.csv
python review_residuals.py PRIVATE_TEST32b_ITEMS.sfc
python test_trade_guard.py PRIVATE_TEST32b.sfc PRIVATE_TEST32b_ITEMS.sfc
python build_trade_guard.py PRIVATE_TEST32b.sfc PRIVATE_Test33.sfc
texlua test_audit_test33_mock.lua audit_test33_mesen.lua
```

The two inputs independently pass checksum, zero spans, canonical tables and the 32 earlier guards. Both yield the identical 355 raw far-value inventory, 53 exact original-base words (including 19 known instruction operands), 24 external opcode-shaped entries into the inspected retired reader spans, and the same additional card-tail inventory. The attached CSV records every prior raw far-value row and the disposition basis. The JSON report from the script also lists the additional exact-base words, candidate record starts in bank $85, and retired-reader transfers. These scans are intentionally unaligned and do not infer instruction boundaries solely from an opcode-shaped byte. The relative-transfer scan is local-bank only; it is not exhaustive indirect control-flow analysis.

| New review class | Cards | Items | Spells |
|---|---:|---:|---:|
| Confirmed raster bounds | 15 | 0 | 0 |
| Instruction-boundary coincidences | 5 | 24 | 12 |
| Legacy operand (raw far inventory) | 2 | 6 | 0 |
| Historically named likely payload | 21 | 84 | 132 |
| Historically literal db, runtime consumer open | 5 | 5 | 6 |
| Other unchanged raw data context open | 0 | 13 | 17 |
| Modified data context open | 0 | 1 | 2 |
| Adjacent word / event command reviews | 0 | 1 | 4 |
| Total | 48 | 134 | 173 |

Of the 53 original-base 16-bit words, the 19 known operands consist of two card, eleven item and six spell instruction operands; 34 other raw exact words do not establish bank or operand identity. In bank $85, the additional record-aligned word scan finds zero card, three item and nine spell matches excluding candidate spans. The latter twelve remain data-context review work. A data label, unchanged window or historical db directive is not by itself proof of a payload's runtime semantics. In particular, keep the 13 unlabeled sites and other unclassified data under review (the twelve bank $1D sites are within a bank composed entirely of single-byte db directives in the historical disassembly).

## Card tails: additional entry review

The native short card readers retain obsolete tails after the current RTL ($87:9711) and RTS ($87:A941). Half-open inspected spans: $87:9712–9729 and $87:A942–A958. No aligned direct JSL/JML/JSR/JMP into either has been established; the two raw external relative-branch matches are data or another instruction's operand. Additional raw scans of those tail addresses produce 11 far values and seven same-bank words. Four far values are a script word followed by the next opcode ($81:9589, $81:9590, $81:9693, $98:97A9); seven are historical db bytes, not confirmed code entry references. Of seven near words, three are branch-displacement/opcode coincidences, one is PHA/immediate adjacency, and three are true data pointers whose bank is not $87:

| Source word | Apparent target | Actual target / evidence |
|---|---|---|
| $87:83D6 | $87:9712 | $8D:9712; palette lookup at $87:836F and current MVN source $8D at $87:837B |
| $87:98AD | $87:9723 | $88:9723; paired bank at $87:9953, reader $87:988F |
| $87:9A09 | $87:A942 | $88:A942; paired equipment-description bank at $87:9AFB |

Source context: Sarah's original disassembly pinned at [e9f82636f06fca1aa90efd061892843ab9864b0c](https://github.com/SarahShinespark/arcana-disassembly/tree/e9f82636f06fca1aa90efd061892843ab9864b0c), bank_07.asm lines 486–491, 535–546, 3536–3549, 3725, 3834 onward; bank_01.asm lines 3630, 3634, 3805; bank_18.asm line 4172. Current exact bytes independently validate all three paired bank contexts. Six far raw tail-data sites were checked at reference lines listed by the tool, plus $97:FA8E at bank_17.asm line 29124. No ROM payload is included.

This evidence, the original bounded card checks, the prior functional tests and Session 01 positive card reads without candidate hits support a **first supervised trial** of the 88 bytes. The seven raw tail data values and 26 historical catalogue data values are not an exhaustive runtime proof. Do not mark the range available for unrestricted or final allocation. The retained $85:F090 terminator is outside the trial range.

## Item guard finding (Test33)

The raw transfer scan found a genuine branch at $83:D872, not a graphics coincidence. The native index predicate at $83:D86A compares X with $0060 (48 two-byte slots). An index below $0060 fetches the inventory slot, then flows to the current JMP $83:D878 → $83:F820, the canonical variable-length item-name helper. An index at/above $0060 loads 0 then takes the retained BRA +7 to $83:D87B, **skipping** the Test16 hook and entering the obsolete fixed-stride pointer calculation. This can place the zero-filled old catalogue's address in the row buffer. Normal supported pagination should not select an out-of-range slot; neither live trace observed the legacy read, and the user's visual pass stands. The original 408 packed legal-page tests did not establish the explicit out-of-range branch case.

Repair the BRA displacement only: $83:D873 changes 7 → 4, so the zero ID flows into the already present canonical loader at $83:D878. Its existing clamp resolves ID zero to the empty canonical entry. No new code cave, RAM, table, UI, inventory rule, encounters, stat, chest, or price changes. Header checksum/complement recomputed. Three actual differing byte positions per variant (one code, two checksum); permitted diff only the one branch byte and checksum field. 2 MiB remains unchanged. This corrects the residual path; it does not establish that all item sources or indirections are dead.

### Bounded model results

Per variant, 116,416 row checks (232,832 across both):
- 65,536 possible X values, each executing the actual row branch/helper instructions in the small model;
- 96 in-range byte offsets × 256 low-byte IDs × two high-byte values = 49,152 cases; valid and invalid ID clamping, preserved X and writes restricted to the two row pointer words;
- 96 × 18 valid-ID equivalence checks against unmodified Test32b, 1,728 cases;
- explicit failing old branch entry at X=96, 97, 102, 65,535 and corrected canonical path for each (additional checks). No old name pointer read in the corrected modeled path. Both exact outputs also preserve the old zero spans, guards, special records/flags and complete earlier raw-reference inventory; wrong/truncated inputs rejected.
- Offline HTML output verified byte-for-byte against the Python build for both variants; source immutable, wrong/truncated inputs rejected.
- Real Lua runtime mock verifies both exact Test33 SHA-1 hashes, 14 callbacks, mirrors, protected ranges, detail caps, controls, two targeted trade markers and fail-closed behavior.

These tests do not emulate the renderer, DMA, controller, complete transaction state or later story routes. The two remaining raw transfer-shaped far hits into old item code and two event/data-area relative hits (item/spell) are not closed by this change; the script reports them. Native learning and cast fallback JMPs remain valid for the preserved special records. All 82 native spell IDs were checked in a guard-domain/record-interval model; no legal fallback points into IDs 1–77. No exhaustive proof for corrupted state, computed pointers or unobserved story paths is claimed.

| Exact Test33 output | SHA-256 | SHA-1 |
|---|---|---|
| Normal | `7638d28b0ac0481d1ae20592edf8450dba6af9df906014b4e80c4fac496364e3` | `dddfa454868175fb35dc10fb46ee2d0f2d01fbb6` |
| CoffresObjets | `56826ba80c09e41d39718a3cfa8ba57ed35c2dbb9b2672048b8d5a7e9e139f80` | `4e5e685a3a69aab92e2136f5adc135912f9d3f09` |

## Live test (focused, French)

Générer Test33 en ouvrant le HTML local et en sélectionnant la Test32b exacte **normale ou CoffresObjets** (pas LateAudit). Ne pas redémarrer toute la campagne s'il existe une sauvegarde ordinaire compatible hors d'une routine active. Charger le nouveau script Lua dans Mesen et ouvrir la boutique, acheter si nécessaire, accéder à la proposition de reprise d'un consommable, parcourir jusqu'à la dernière page, revenir et si possible réaliser un échange. Vérifier les noms, le curseur, les séparateurs et le footer. Pas besoin de retester la magie ou les coffres. Copier le journal au prochain CAD_SUMMARY. Le marqueur trade_lookup doit être non nul; trade_oob peut rester nul en navigation légale (le cas hors limites a été volontairement testé dans le modèle). Le statut CONTROLS_INCOMPLETE est attendu en dehors des autres catalogues. Ne pas forcer une sélection invalide ou utiliser une sauvegarde LateAudit pour l'audit de comportement normal.

## Session 03 — focused Test33 runtime evidence (29 December 2026)

[Session 03](session-03-trade.md) records the exact CoffresObjets ROM: 7,500 frames, 4,252 canonical item reads, 24 Trade lookup entries, zero out-of-bounds marker, zero candidate hits or mapping errors. One of three controls active, as intended. No runtime coverage of the abnormal branch; bounded model coverage stands. Tester subsequently reported an intermittent red selection underline blinking at the bottom; not reproduced. Visual validation remains open (transaction confirmation separately pending). No causal link to the guard is established. Remaining item data/entry review is still required; no allocation status changes.

## Ledger

| ROM inclusive | Bytes | Status |
|---|---:|---|
| $85:F038–F08F | 88 | Eligible for guarded trial allocation only (no owner or write yet) |
| $85:EE9A–F000 | 359 | Eligible for guarded trial only (follow-up audit; no owner or write); intermittent cursor defect not reproduced on focused retest |
| $85:E356–E9F3 | 1,694 | Eligible for guarded trial only (Test35 targeted validation; residual historical-only contexts; no owner or write) |
| Total | 2,141 | 0 production-reclaimed, 0 allocated |

For any first actual trial, specify owner, size and addresses, verify exact input and unchanged neighbours, reject overlap, build separate reversible ROM, and run a matched watchpoint/regression pass. If any stale legacy read or unexpected execution occurs, withdraw the trial. A later safe allocator must not treat a zero fill or this provisional classification as an unconditional free-space declaration. The first 88 bytes were not consumed by Test33. No original ROM or private save distributed.

### Trade cursor follow-up

Trigger narrowed to after accepting an exchange. See [focused read-only trace](trade-cursor/README.md), for existing Test33 without ROM changes. Visual issue remains open.

[Session 04](session-04-trade-cursor.md) completes the focused live follow-up: 3 item exchanges, 3 main-menu returns, zero trace errors and no visual recurrence per tester. This is not a confirmed fix. Continue remaining item/spell data-context work; allocation ledger unchanged.

### Item residual review — 29 December 2026

[Static review and reproducible audit](item-residual-review/README.md): both exact Test33 variants passed. 25 descriptor-bounded compressed streams account for 32 of 134 item-name raw references, including 12 of 13 open historical contexts. Three same-bank words are unaligned numeric-table matches; two item and one spell transfer-shaped patterns lie in compressed graphics. Expanded old-reader raw inventory distinguishes the live spell handler at $87:89C2 from the preceding inspected window; no code-tail space is declared free. Other base words, data contexts and indirect entries remain pending. No new ROM or allocation; the 359-byte range remains held.

### Item residual follow-up — 29 December 2026

[Follow-up audit](item-residual-followup/README.md) supersedes the earlier item disposition. Both Test33 variants passed: all four formerly open item base-word contexts fall inside verified audio transfer packets, and the final open shop-data match is within a directly called compressed stream. A further 29 item catalogue matches and all 258 previously pending raw tail matches received reviewed contexts; 21 far matches remain historical payload-label-only, not consumer proof. **The 359-byte range is now eligible for a separately guarded supervised trial, not production release.** Total trial-eligible 447 bytes; 1,694 spell bytes held; 0 allocated/reclaimed. No ROM modification or trial patch. The earlier intermittent visual defect remains not reproduced, no fix claimed.


[Spell residual review and Test34](spell-residual-review/README.md), 29 December 2026: guarded cast-announcement invalid-ID path; 447 bytes trial-eligible, 1,694 held; live validation pending. No candidate bytes allocated or production-reclaimed.

[Targeted Test34 live casts](spell-residual-review/session-01-live-casts.md): 17/17 canonical announcement paths, 9,604 new-spell reads, zero candidate hits or invalid markers. Visual confirmation pending, candidate disposition unchanged.


**Update:** Test34 user expressly reported no visual or behavioral anomaly. [Test35 directory relocation and residual review](spell-residual-review/relocation/README.md) repairs a confirmed adjacent credits-stream terminator overlap and verifies 42 previously historical/open contexts, including $91:FF14. One extra padding byte consumed outside candidates. 447 trial-eligible, 1,694 held, zero candidate allocation or production reclamation; Test35 live check pending.


**Test35 targeted runtime session, 30 December 2026:** [Session 01](spell-residual-review/relocation/session-01-live.md): 8,400 frames, 3,158 shifted canonical spell reads, 130 protected spell-flag reads, 5/5 canonical cast paths, no obsolete catalogue hits, mapping errors or invalid cast markers. One of three controls active as expected in the focused spell session. Visual confirmation pending; credits not rendered in this test. 447 trial-eligible bytes, 1,694 held; zero allocation or production reclamation.


## Test35 confirmation and guarded trial disposition — 30 December 2026

Tester expressly confirmed no visual or behavioral anomaly in the targeted Test35 session. Together with the preceding static and live evidence, this supports promoting the 1,694 retired spell-name bytes at $85:E356–E9F3 to **guarded trial eligibility only**. All three retired catalogue ranges are now eligible for separately supervised trials (2,141 bytes total: 88 cards + 359 items + 1,694 spells). No bytes are allocated or production-reclaimed. Nine historical label-only spell catalogue contexts remain, so this is not exhaustive proof of all consumers; credits have not been newly observed visually. Before actual reuse, use an exact-hash, independently reversible experimental build, specify ownership and size, protect neighbouring terminators/special records/flags and retain the candidate read/exec audit. Stop and investigate any unexpected access or regression. No ROM modified by this signoff.


## Test36 — first supervised diagnostic allocation

[Trial plan, exact hash-pinned local generator and read-only monitor](guarded-trial/README.md). $85:F038–F057 (32 bytes) now experimentally owned by an original nonzero diagnostic marker; 56 remaining card bytes, 359 item bytes and 1,694 spell bytes still unallocated and trial-eligible (2,109 total). This supersedes prior zero-allocation status for Test36 only; production-reclaimed remains zero. Both private variants have an exactly reversible 36-byte diff (32 + 4 checksum). No intentional consumer, gameplay changes or published ROM; live pass pending.


**Test36 targeted live pass:** [Session 02](guarded-trial/session-02-live.md): separate monitor run, 13,200 frames, 3/3 positive controls, 3,270 canonical reads (1,741 cards, 32 items, 1,497 spells), one canonical cast, zero legacy/pilot hits or mapping errors. Tester confirmed two card types used in combat and no visual or behavioral anomaly. Guarded trial validated for tested routes, not production release. 32 experimental bytes remain allocated; 2,109 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: remaining 56 old-card bytes.


## Test37 — complete guarded card-catalogue trial

[Trial plan, exact hash-pinned local generator and read-only monitor](guarded-card-extension/README.md). Extend the confirmed Test36 diagnostic allocation by 56 bytes at $85:F058–F08F, preserving the original 32-byte marker and reserved $85:F090 terminator. All 88 card bytes experimentally occupied; 359 item and 1,694 spell bytes still unallocated and trial-eligible (2,053 total). Both private variants show only 56 data bytes + four checksum bytes changed and exact rollback to Test36. No intended runtime consumer or gameplay changes; no production reclamation, live verification pending.


**Test37 targeted live pass:** [Session 01](guarded-card-extension/session-01-live.md): 12,000 frames, 3/3 positive controls, 6,508 canonical reads (1,791 cards, 1,686 items, 3,031 spells), one canonical cast, zero legacy/pilot/extension hits or mapping errors. Tester confirmed card shop, inventory and battle checks without visual or behavioral anomaly. Full 88-byte experimental card allocation passed observed routes, not production release. 88 experimentally allocated, 2,053 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: 359 old-item bytes.


## Test38 — full guarded item-catalogue trial

[Trial plan, exact hash-pinned local generator and read-only monitor](guarded-item-trial/README.md). Extend the confirmed Test37 diagnostic allocation by 359 bytes at $85:EE9A–F000, preserving the original 88 card-marker bytes and reserved $85:F001 / $85:F090 terminators. 447 bytes experimentally occupied; 1,694 spell bytes still unallocated and trial-eligible. Both private variants show only 359 data bytes + four checksum bytes changed and exact rollback to Test37. No intended runtime consumer or gameplay changes; no production reclamation, live verification pending.
