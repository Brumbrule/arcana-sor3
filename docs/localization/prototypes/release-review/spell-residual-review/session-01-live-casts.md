# Test34 — targeted live cast-announcement session (29 December 2026)

User-provided Mesen diagnostic log (SHA-256 `d43b8009f8a0739989b9513843a3c1735d8dd79ba4f6460f531a48e1a11adeb5`). Exact authorized item-chests Test34 SHA-1 `24cb459e4d4b16486b37d23c1228f7a7c5e7da15`; monitor `1.2-cast-guard`, physical SNES PRG ROM. The raw private log is not bundled.

## Results

93 summary samples (start + 92 periodic, frames 0 through 27,600, interval 300). All counts consistent and monotonic; no reset, state load, mapping error, candidate hit or invalid cast marker in any sample.

| Last sampled counter | Count |
|---|---:|
| old cards read/exec | 0/0 |
| old items read/exec | 0/0 |
| old spells read/exec | 0/0 |
| new cards read | 0 |
| new items read | 64 |
| new spells read | 9,604 |
| protected spell flags read | 418 |
| protected spell record 0 read | 0 |
| protected spell records 78–81 read | 0 |
| cast entry | 17 |
| cast canonical | 17 |
| cast native | 0 |
| cast invalid | 0 |
| Trade lookup / out-of-range | 0 / 0 |

First four logged canonical markers: frames 1121, 2937, 3691, 4748, IDs $17, $43, $16, $39. Later details are intentionally capped by the monitor, not missing counter observations. Exactly 17 observed entries follow the canonical helper path. Dispatch observation is not proof of damage/healing, MP deduction, visual rendering, caster or completion. No protected special path observed and none intentionally forced. Active controls 2/3 (items and spells); cards were not exercised in this session, explaining `CONTROLS_INCOMPLETE` rather than a failure. Do not treat this as new all-catalogue or all-character live coverage. Optional test-party preparation is a separate script; this log does not include its BOOST_DONE marker, so no claim of its execution.

**Decision:** targeted valid-ID announcement-path live check passes on the item-chests variant. No further repeat of the same spell session is necessary absent a visual/behavioral problem. Visual validation pending user report; special/fallback and late story paths not observed; residual historical contexts and $91:FF14 remain to be reviewed. Candidate disposition unchanged: 447 bytes eligible for guarded trials only, 1,694 held, zero allocated and zero production-reclaimed. No new ROM change.


**User follow-up:** expressly reported no visual or behavioral anomaly. Targeted Test34 live check is accepted. A later independent static review discovered and repaired a credits stream terminator overlap in [Test35](relocation/README.md); the credits were not covered by this gameplay test.
