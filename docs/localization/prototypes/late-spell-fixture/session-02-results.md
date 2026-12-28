# Session 02 — Test32b LateAudit CoffresObjets live audit (28 December 2026)

**Result: all six planned cases plus both Teefa gear activations observed at dispatch; zero candidate hits.** This is a focused second session on a different diagnostic ROM from [Session 01](../dynamic-catalogue-audit/session-01-results.md), not a general all-controls pass. No ROM changes, allocation or reclamation.

## Journal identity and integrity

- Script version: 2.0-late. Variant: item-chests. SHA-1 `16e16515df68eb888692c18eaf169eaa954cf28a` matches the exact LateAudit item-chest fixture.
- User-supplied journal SHA-256: `0beddf75b70b754d2f49f0be2ce1ae20f7e96503cf8a0240ce5c560454ef9c0e` (83 lines).
- One initializer, one successful-load notice, 61 consecutive summaries from frame 0 to 18,000 inclusive at 300-frame intervals; all region counters monotonic. No reset, state load, mapping error or candidate hit. The final periodic summary defines the observation boundary.
- Fixture begin/done both at frame 1,090, levels 1 and 60 respectively, one occurrence each. The fixture was observed to initialize once within this trace; repeated entry behavior was previously tested in a bounded model.

## Observed paths

| Actor | Source | Effect ID (hex) | Effect dispatch frame | Announcement frame |
|---|---|---|---:|---:|
| Rooks | Learned spell | $22 | 5,665 | 5,744 |
| Sylph | Learned spell | $03 | 7,629 | 7,631 |
| Teefa | Learned spell | $17 | 9,486 | 9,488 |
| Rooks | Weapon $0F | $1E | 10,558 | 10,559 |
| Rooks | Shield $5A | $14 | 11,531 | 11,589 |
| Teefa | Weapon $1D | $02 | 12,433 | 12,434 |
| Teefa | Accessory $60 | $41 | 14,461 | 14,462 |
| Rooks | Learned spell (canonical upper boundary) | $4D | 16,891 | 16,893 |

Four distinct ordinary cast announcements; five gear announcements covering all four target gear IDs, and nine effect dispatches covering eight distinct spell IDs. The ninth dispatch and fifth gear announcement appear as increments between summaries at frames 15,900 and 16,200; the script suppresses repeated-ID detail, so their exact identities are not inferred. All planned ID associations appear in detailed markers. The equipment markers match the native activation mappings documented in the fixture README. The journal confirms dispatch and announcement paths, not numerical success or visual correctness of effects. No learning-resolver call was observed.

## Observed region counts

| Region | Reads | Opcode alerts |
|---|---:|---:|
| old_cards | 0 | 0 |
| old_items | 0 | 0 |
| old_spells | 0 | 0 |
| new_cards | 0 | 0 |
| new_items | 0 | 0 |
| new_spells | 2,642 | 0 |
| spell_record_0 | 0 | 0 |
| spell_records_78_81 | 0 | 0 |
| spell_flags | 100 | 0 |

First spell control: frame 4,808, bus $89:F316, physical ROM offset $04F316, CPU context $87:FC2C. Protected flag first read at the same frame, bus $85:EA6D, physical offset $02EA6D, CPU context $87:A1AB. The first summary with 1/3 active controls is at frame 5,100. `CONTROLS_INCOMPLETE` remains expected because neither cards nor consumable-name control was reopened in this session. Session 01 independently exercised all three controls on its exact ROM. Do not merge the summary counters of distinct ROM hashes into one trace. The special records and flags remain protected; none of the special records was observed, and no special ID was forced into the learned lists.

## Next gate

- No further repetition of the six targeted cases is needed for dispatch coverage unless visual/effect issues are reported.
- Cross-check the static reference inventory and unclassified data, including computed addressing, possible instruction-operand fetches and DMA context. Assess each candidate range independently, preserving the special records and flags. No inference of global unreachability from these two coverage-limited sessions.
- Propose a narrowly bounded release only when remaining references have been dispositioned and independent regression evidence is sufficient. Until then all three spans remain reserved.

**Ledger: 2,141 bytes reserved, 0 bytes reclaimed, 0 bytes allocated.**

### Tester follow-up

Arnaud confirmed no visual defect in the tested scenarios (28 December 2026). This complements the logged dispatch evidence; it does not validate unobserved routes. Proceed to [residual reference review and Test33](../release-review/README.md).
