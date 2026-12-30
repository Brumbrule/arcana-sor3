# Test36 — separate all-three-controls runtime session

User supplied the v1.4-guarded-card-trial log for the exact item-chests variant, SHA-1 `feb40ac9be281842d3ee2c8fdaef433b100636ad`. Log SHA-256 `434faaf147a668b67e43fd661911b93196c2688f49db5749385b5fdc81624da0` (raw log not published). The initialization and first card-control context differ from the village checkpoint, so this is a separate monitor session, not a continuous extension of session 01.

45 summaries from frame 0 to 13200 at exact 300-frame intervals; first all-three-active summary at frame 12000. First card read frame 1895 ($85:FC22, CPU context $85:FC0E); spell read frame 8940 ($89:F35B, context $87:FEB5); item read frame 11854 ($88:C600, context $87:FBC3). All reported summaries retain zero old-region and pilot hits, mapping errors, reset/load events.

| Final counter | Value |
|---|---:|
| Canonical cards reads | 1741 |
| Canonical items reads | 32 |
| Canonical spells reads | 1497 |
| Total canonical reads | 3270 |
| Pilot reads / execs | 0 / 0 |
| Old catalogue hits (all regions) | 0 |
| Mapping errors | 0 |
| Cast entry / canonical | 1 / 1 |
| Cast native / invalid | 0 / 0 |
| Spell flags reads | 62 |
| Credits terminator reads | 0 |
| Spell record 0 / records 78–81 reads | 0 / 0 |
| Trade lookup / OOB | 0 / 0 |
| Positive controls | 3 / 3 |

Final status NO_HIT_SO_FAR. One canonical cast announcement at frame 9234 (ID $03). Card types and details of combat outcomes are not inferred from catalogue-read counters; tester expressly confirmed two types used in combat and no visual or behavioral anomaly. The individual village card checkpoint was already recorded separately (593 reads without hits). 

The 32-byte pilot is validated for the observed test routes, not all game states or all possible consumers. No new credit display, all spell-ID, later-chapter, special spell record, or Trade boundary coverage is claimed. No ROM change, no new allocation; 32 experimentally occupied, 2109 unallocated trial-eligible, zero production-reclaimed. Keep the candidate read/exec audit and rollback available. Next proposed separate trial: complete the remaining 56 bytes of the old card catalogue, with the reserved terminator unchanged.
