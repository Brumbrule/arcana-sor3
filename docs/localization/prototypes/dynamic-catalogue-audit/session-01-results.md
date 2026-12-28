# Session 01 — Test32b CoffresObjets live audit (28 December 2026)

**Result: first-stage observation passes; the three candidate regions remain reserved.**
No ROM changes or reclamation. This is coverage-limited evidence, not proof of global unreachability.

## Input and integrity

- User-supplied Mesen script journal, script version 1.0.
- ROM variant: item-chests; SHA-1 `8d205e21f9adfcf0fd795c791e3447d7f0e7242f`, matching the expected Test32b fixture.
- Journal SHA-256: `aac416e3210dba3f021a246ed6112d8e9411212002efc1fe0c6f5167ed062945`.
- One initializer, one successful-load notice, 77 consecutive summaries (0–22,800 frames at 300-frame intervals), three first-control records and one protected-record observation.
- No reset, state load, mapping error, or candidate hit recorded; all counters monotonic. The last periodic summary reaches 22,800 emulated frames (about 6 min 20 s at nominal 60 fps, not measured wall-clock time).
- The trace ends on a periodic summary, not a script-ended marker. The reported coverage therefore ends at that checkpoint.

## Observed read / opcode counts

| Region | Reads | Opcode alerts |
|---|---:|---:|
| old_cards | 0 | 0 |
| old_items | 0 | 0 |
| old_spells | 0 | 0 |
| new_cards | 403 | 0 |
| new_items | 1,724 | 0 |
| new_spells | 1,006 | 0 |
| spell_record_0 | 0 | 0 |
| spell_records_78_81 | 0 | 0 |
| spell_flags | 72 | 0 |

Total observed reads in the new name catalogues: **3,133**. The protected spell flags also see 72 reads; this is expected to remain a separate, live region, not part of the reclaimable names. Positive control observations:

| Region | First frame | CPU bus | Physical ROM offset | CPU context (not necessarily exact caller) |
|---|---:|---|---|---|
| new_items | 2,427 | $88:C618 | $044618 | $83:F692 |
| new_cards | 6,378 | $85:FC24 | $02FC24 | $85:FC0E |
| new_spells | 13,516 | $89:F35A | $04F35A | $87:FAED |
| spell_flags | 16,049 | $85:EA4C | $02EA4C | $87:A1AB |

The first summary with 3/3 active controls occurs at frame 13,800. All 31 summaries from frame 13,800 through 22,800 report `NO_HIT_SO_FAR`; all prior summaries report `CONTROLS_INCOMPLETE` while the controls are progressively exercised. None reports a candidate read or execution alert.

## Interpretation and next gate

The live trace confirms actual read activity through all three new pools and no observed residual data/DMA/dummy reads or opcode execution in the 2,141 candidate bytes during this interval. Read callbacks aggregate operation types and do not distinguish DMA. The dynamic record does not enumerate individual IDs or establish which exact game actions took place, so it cannot certify every item, spell, card, late-game pathway, special record, or instruction-operand fetch. Zero opcode counts in the new/protected pools are not execution coverage (only candidate ranges registered opcode callbacks).

Special records 0 and 78–81 have not been observed in this session. Keep all adjacent records and flags protected. The next session should target late-game spell IDs and equipment-triggered effects, including special cases and battle/nonbattle routes as applicable; use a compatible copied save or narrowly scoped fixture if required, while retaining exact ROM identity checks. No need to repeat the first general early-game session solely for the static/dynamic audit.

**Ledger: 2,141 bytes reserved, 0 bytes reclaimed, 0 bytes allocated.**
