# Test33 — Session 04 (focused successful Trade cursor follow-up)

Tester reports "plus de bug" after testing the unchanged Test33 CoffresObjets ROM with the targeted cursor monitor. Input was a console text attachment; raw log not committed. SHA-256 of exact attachment: `0aa33e60f0b7b60d4b5769fb6f48207acd032021703be18729b716d312062a3f`. ROM SHA-1 `4e5e685a3a69aab92e2136f5adc135912f9d3f09`. Monitor version 1.0 launched successfully; three actual item-attempt executions and three success-branch reads, followed by every expected phase marker (spawn, thanks, main_wait, main_money, main_setup, main_cursor, main_input). All three captures completed their 180-frame main-input windows.

| Case | Start frame | Absolute selection (hex) | Trade row (0 based) | Last pre-return cursor Y (hex) | Main input marker | First sampled normal frame at main x=$78, y=$BF | End frame | Changed samples / suppressed / errors |
|---|---:|---|---:|---|---:|---:|---:|---|
| 1 | 7253 | 06 | 0 | 2E | 7348 | 7350 | 7528 | 13 / 0 / 0 |
| 2 | 7649 | 01 | 1 | 4A | 7741 | 7744 | 7921 | 10 / 0 / 0 |
| 3 | 8226 | 04 | 1 | 4A | 8328 | 8330 | 8508 | 4 / 0 / 0 |

All three use object slot offset $02 at the event boundaries. Its raw animation-frame field is $FFFF throughout the sampled success/thanks/wait/money/main-setup/main-cursor and first main-input marker snapshots; the original row coordinates are still retained while hidden. After the main cursor setup, it appears in the sampled WRAM state at X=$78/Y=$BF with normal frame $0000, consistent with column 1 of the current native main menu cursor table at $83:E667. The selected offset observed at frame end can be $0012 (current entity context); that is not by itself a different visible cursor. Subsequent captures also include normal navigation into purchase/payment selection, so their phase label is not a claim that the screen stayed on the main menu for all 180 frames. Twenty-seven changed-state samples, none suppressed, no reported mapping error. No full-stop summary was included; each capture has a completed end marker.

## Disposition

Three successful consumable exchange returns and tester visual non-recurrence are positive real-emulator evidence; the targeted monitor works on the item-chests variant. No equipment exchange or last row (row 2) is demonstrated by this particular log. This is a baseline for normal behavior, not proof the intermittent earlier visual report was fixed or impossible (no new ROM patch). Sampling every other frame, raw WRAM fields, and event reads cannot rule out very short transients or OAM/PPU anomalies; no specific root cause established. Keep the issue documented as not reproduced on focused retest; do not require indefinite extra testing. Resume residual-data audit. Allocation states and release counts unchanged: 88 card bytes trial-only eligible; 359 item and 1,694 spell bytes held; zero production reclaimed/allocated.
