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

Positive runtime evidence of the canonical Trade lookup in the repaired exact ROM; no candidate reads/executions observed. The out-of-bounds branch was not exercised in this session; it remains covered by the bounded instruction-model tests, not by live evidence. The log does not prove pagination, transaction success or visual correctness; the tester reports one intermittent visual anomaly (see follow-up below); transaction success is not established by this log. No new claim of card or spell coverage, and no aggregation with previous differently hashed ROMs. No change in allocation/release counts: the 359 item bytes remain held pending residual data/entry review; 88 card bytes remain eligible only for a guarded trial; 1,694 spell bytes held. Production reclaimed/allocated 0.

## Tester follow-up — intermittent selection underline anomaly

The tester subsequently reported that the red selection line appeared at the bottom of the screen and blinked there. Attempts to reproduce it were unsuccessful. The exact action sequence, selected row/page, menu substate and correspondence to a particular log frame are unknown. This is a user-observed visual defect, not inferred from the catalogue watchpoints. The monitor records neither selected row nor cursor drawing/clearing coordinates, so zero legacy reads and zero out-of-bounds Trade markers cannot rule out a cursor placement/state or rendering problem. No causal connection to the Test33 branch change is established. Do not mark the UI fully validated or patch the cursor on this evidence alone. If it happens again, capture the current screen and, if possible, savestate before further input, with the most recent navigation/exchange action. Consider a focused cursor/state trace if repeatable or observed during subsequent tests. Keep all allocation decisions unchanged and do not request a full repeat solely for this intermittent report.

Tester clarification: anomaly occurred **after validating an exchange**. Item/equipment type and exact screen phase remain unknown. [Focused trace](trade-cursor/README.md) is available for the unchanged Test33 ROM. No fix applied without reproducing or isolating the cause.

Focused follow-up: [Session 04](session-04-trade-cursor.md) records three successful consumable trades, complete return captures, normal sampled cursor state and tester report of no recurrence. Intermittent defect remains documented, no patch applied; further repetition not required before residual analysis.
