# Test07 – Status emulator validation (2026-12-19)

Private diagnostic ROM SHA-256:
`819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`.

Tester explicitly approved the fluidity ("C'est parfait en termes de fluidité."). Adopt Test07 as the preferred timing for subsequent localization research; this is not production-release approval.

## Observed recording

RASnes9X 1.2, 1920 × 1000, approximately 28 seconds at 30 captured frames/s. The recording shows the Status screen throughout:
- Rooks: level 60, EXP 65535, HP and MP 999/999, four attributes 255. Three independent long diagnostic equipment names scroll; attack/defense/magic defense/critical values stay 250/188/100/7%.
- Around 14.4–14.6 s the selection switches to Teefa. Her ordinary short equipment names remain stationary, with 143/168/50/3% displayed.
- Around 16.6–16.8 s the selection returns to Rooks; the long names restart and scroll again, with the original stats.
- The already-known initial sidebar values from the fixture are not fixed by this timing-only test.

Frame comparisons (absolute 8-bit luma difference >15) in stable spans 0–13 s and 18–28 s: the upper status region (610 × 560 capture pixels) has at most 0.049% changed pixels between successive captured frames; the numeric stat crop (182 × 242) has 0% by that threshold. Most detected movement steps in the lower names match a shift of four capture pixels (approximately one native pixel); occasional nine-pixel shifts are consistent with capture sampling. The recording is consistent with the intended slower cadence, not a direct measurement of native frame timings. Character switching retains the native staggered upper/lower redraw (~0.17–0.20 s here).

## Conclusion and limits

Accept STEP=2 and WAIT=120 as preferred timing. No extra memory was introduced over Test06. Test05/06 supplied equipment-menu evidence; this recording independently validates Test07 Status, not a new Test07 equipment-command or pagination run. Equip/unequip/discard, page changes, save/reload and real-hardware performance still require appropriate regression testing before production integration. Fixture cheats must remain private and excluded from production; RA disabled and saves separate. No upstream or main branch change.
