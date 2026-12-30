# Test37 — complete guarded card-catalogue runtime session

Exact item-chests Test37, SHA-1 `73efba11c5423246ebaf3837f162278980f095b7`, monitor v1.5-full-card-trial. User-supplied log SHA-256 `476fbe6672b19cb2edafe3e46186d1f0b675ac3b37f92c738434e3566e0fd89c`; raw log not published. 41 summaries, from 0 to 12000 frames in exact 300-frame intervals. First all-three-active summary at frame 7500.

First canonical card read frame 2008 ($85:FC22, CPU context $85:FC0E); spell read frame 5150 ($89:F35B, context $87:FEB5); item read frame 7215 ($88:C600, context $87:FBC3). All reported summaries retain zero old/pilot/extension hits, mapping errors and reset/load events.

| Final counter | Value |
|---|---:|
| Canonical cards reads | 1791 |
| Canonical items reads | 1686 |
| Canonical spells reads | 3031 |
| Total canonical reads | 6508 |
| Pilot reads / execs (88 bytes) | 0 / 0 |
| Extension reads / execs (56-byte subset) | 0 / 0 |
| Old catalogue hits (all regions) | 0 |
| Mapping errors | 0 |
| Cast entry / canonical | 1 / 1 |
| Cast native / invalid | 0 / 0 |
| Spell flags reads | 126 |
| Credits terminator reads | 0 |
| Protected spell record 0 / records 78–81 reads | 0 / 0 |
| Trade lookup / OOB | 0 / 0 |
| Positive controls | 3 / 3 |

Final status NO_HIT_SO_FAR. One canonical cast announcement at frame 5349 (ID $03). Tester explicitly confirmed card shop, inventory and battle tests with no visual or behavioral anomaly. Log counts do not independently establish combat card IDs, consumption or shopping actions. The full 88-byte experimental card marker is validated for observed routes only, not for untested chapters, all possible consumers or production allocation.

No new ROM changes or allocation status change: 88 experimental bytes, 2053 unallocated guarded-trial-eligible, zero production-reclaimed. No credits, special record or Trade OOB coverage claimed. Next proposed trial: 359 old-item catalogue bytes, with protected adjacent terminator preserved, item-specific controls and rollback.
