# Test33 — Session 03 (focused Trade runtime audit)

Evidence: cumulative Mesen Lua console output pasted by the tester on 29 December 2026. Recorded counts, not a redistributed ROM/save or raw transcript.

- Exact supported variant: item-chests / CoffresObjets.
- SHA-1: `4e5e685a3a69aab92e2136f5adc135912f9d3f09`.
- Monitor: `1.1-trade`, physical_snesPrgRom, read/exec counters.
- Initial summary at frame 0, followed by all 25 periodic summaries in 300-frame increments through frame 7,500. Final available snapshot is the 7,500-frame periodic summary, not a stop event.
- No resets, loads, mapping errors, or candidate-range hits in the provided interval.
- First positive new-item read at frame 1,399 ($88:C618, physical $044618; CPU context $83:F692).
- First Trade marker at frame 5,072 ($83:D878) with X=$0000, $0002, $0004; next reported marker at frame 5,244 with X=$0006. These are entry markers, not counts of successful transactions.
- Final `new_items=4252/0`, `trade_lookup=24`, `trade_oob=0`. Last increases observed by frame 6,600; no new counts in the last three summaries.
- `old_cards=0/0 old_items=0/0 old_spells=0/0 new_cards=0/0 new_spells=0/0 spell_record_0=0/0 spell_records_78_81=0/0 spell_flags=0/0`.
- `active=1/3 status=CONTROLS_INCOMPLETE` is expected for a focused item-only pass.

## Disposition

Positive runtime evidence of the canonical Trade lookup in the repaired exact ROM; no candidate reads/executions observed. The out-of-bounds branch was not exercised in this session; it remains covered by the bounded instruction-model tests, not by live evidence. The log does not prove pagination, transaction success or visual correctness; tester confirmation for this specific session is pending. No new claim of card or spell coverage, and no aggregation with previous differently hashed ROMs. No change in allocation/release counts: the 359 item bytes remain held pending residual data/entry review; 88 card bytes remain eligible only for a guarded trial; 1,694 spell bytes held. Production reclaimed/allocated 0.
