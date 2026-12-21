# Test19b — emulator observations (2026-12-22)

Reviewed tester-provided 93.375 s video of the named Test19b build in RASnes9X. ROM identity and encounter-rate distribution were not independently measured from the recording. The recorded session uses the diagnostic character-stat fixture.

| Video time | Observed result |
| --- | --- |
| 00:06–00:10 | Rooks field Magic: second-tier healing spell is selected, with cost 24 MP displayed. Cast announcement uses the same full two-line diagnostic name as the field list, with the final period attached; four announcement lines fit the window. |
| 00:12–00:15 | Recovery-result text follows normally and reports 186 HP recovered. The side panel shows 975 MP; this is consistent with a 999 MP fixture minus 24, but its earlier cached display was 30 MP. Actual HP delta is not established by the visible side panel (150 before and after). |
| 00:42–00:44 | Sylph's battle selection list still uses the native short English labels, as intended for this stage. First lightning spell announcement uses the full catalogue name, wrapped across two lines with the final period attached. MP display is 991 afterward. |
| 00:46–00:50 | Damage/defeat and victory-result screens follow, then the dungeon is reached again. |
| 01:18–01:23 | Second lightning spell selected in the native battle list. Sylph has 999 MP before selection and 985 after casting. Announcement has the full second diagnostic name on two lines, with attached punctuation. |
| 01:24–01:33 | Damage/defeat messages, combat completion and return to exploration are visible. |

## Assessment

Observed field and battle cast-announcement paths pass the visual checks: complete long names, line wrapping, punctuation, and transition to result messages. No visible blocking or overflow is evident in the sampled observations. The intentionally unchanged battle selection list and native English result wording are not regressions attributable to this stage. The stat fixture/side-panel refresh issue is separate from announcement rendering.

This supports proceeding to the battle spell selection-list migration as a separate experiment, while retaining this validated intermediate build. Short-name fallback and Rooks casting *in battle* were not explicitly demonstrated in this recording; actual HP recovery delta and normal encounter frequency require separate verification if needed. No ROM, video, save, or original game assets are committed.
