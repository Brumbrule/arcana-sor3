# Test06 — emulator Equipment screen smoke test

## Fixture and capture

Arcana_SOR_3.1b9_Defilement_Pixel_Test06.sfc (private debug fixture),
SHA-256 d0f610ac4840652948510d0d4b9108ec4b32f99bd6ca26750fa92e7297287aac.
User's RASnes9X recording dated 2026-12-19 10:28:15. 1920×1000,
28.17 s, 849 captured frames (~30.1 fps on average). Video and ROM
not committed.

## Observations

- All three initial long names move smoothly and independently,
  clipped at the left/right boundaries, with no persistent stat/icon
  overlap or apparent flicker in captured frames. The native upper
  list, gray separators and cursor remain legible.
- Upper menu advances to page 2 at about 11.15 s; Rooks equips
  Bouclier du dragon ancestral at about 16.21 s. Ownership marker
  and lower panel update; the long shield name scrolls too.
- Before equip: attack 250, defense 188, magic defense 100, crit 7%.
  After equip: 250, 178, 25, 7%. Matches Test03/05 expected values.
- Known fixture-only initial sidebar HP/MP/LV mismatch remains.
- Thresholded luma comparison of all 849 decoded frames: stable
  intervals 0–8.5 s and 18–28.16 s have no >1.5% differences in
  upper panel or lower numeric/icon region. Upper differences
  <=0.151%, lower stats <=0.257% in these intervals. Significant
  changes correspond to the page change and equip action.
- Adjacent captured frames during scrolling most often differ by
  ~9 recorded pixels (approximately two native pixels at the
  video scale), occasionally ~4–5 or ~13. This is consistent with
  one native pixel per ~60 Hz update sampled at ~30 fps.
  Large discontinuities occur at intended wrap.
- Measured start/end dwell ~1.0 s, not the two seconds estimated
  from Test05. Initial weapon repeats about every 2.33 s
  (21 pixels of travel plus two 1 s holds); armor ~2.73 s,
  shield ~2.57 s. New dragon shield cycle ~2.94 s. These
  observations are consistent with ~60 eligible polls/s in Test06,
  likely because it does not rerun and wait on the native parser
  during scrolling; no inference about host PC power is needed.
  If a slower cadence is desired, STEP=2 and WAIT=120 are plausible
  parameters for ~30 pixels/s and ~2 s dwell; not yet tested.

## Assessment

Equipment pixel-scroll smoke test passed, including equipping a
different long shield. Actual frame-time/CPU headroom on real hardware,
uncaptured frames, Status screen, character switching, navigation
regression and subjective readability remain unverified. No upstream
or production changes.
