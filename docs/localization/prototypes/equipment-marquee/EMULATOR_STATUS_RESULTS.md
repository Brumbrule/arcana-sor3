# Test05 — Status screen emulator observations

## Scope

Private diagnostic build: Arcana_SOR_3.1b9_Defilement_Test05.sfc.
SHA-256: a4cefdc5cfbd9d60438fad0f8f35c1ddc2f7c22a76e5a12d1f3798be3ddfaaed.
User recording: RASnes9X, 2026-12-19, 10:08:44; 16.76 seconds, 506 captured video frames (1920×1000). The recording itself and ROM are not committed.

## Observations

- Rooks: the three diagnostic long equipment names scroll independently, including accented glyphs. The upper Status panel remains stable and legible (LV60, 65535 EXP, displayed HP/MP 999/999, four attributes 255). Lower values stay 250 / 188 / 100 / 7%.
- Character selection changes to Teefa at approximately 6.94 s. Her short names (Spirit Staff, Garb of Mages, Spirit Bangle) remain stationary and readable; lower values are 143 / 168 / 50 / 3%.
- Rooks is reselected at about 10.27 s. The three names restart at the beginning and scroll again, with the original lower values restored.
- Upper and lower panes update slightly apart during character selection: lower panel changed at approximately 7.10 s and 10.47 s. Whether this existing-looking sequencing is native behavior has not been compared against an unmodified build.
- No persistent overlap, corruption or flicker was detected in the recorded stable-character intervals. This is not a guarantee about frames between recording samples.
- Known fixture-only limitation remains: sidebar shows initial HP/MP/level values (e.g. Rooks HP150 MP30 LV1) before native refresh, while Status shows diagnostic values.

## Frame-difference spot check

Decoded all 506 frames using FFmpeg. Compared successive grayscale frames thresholded at luma 120 in the upper Status region (x650 y98 w610 h560), lower statistics region (x1100 y710 w182 h242), and lower name region (x650 y710 w450 h190). The only changes above 1.5% in the upper and statistics regions correspond to character transitions. While Rooks is stable (0–6.4 and 10.5–16.7 s), upper differences are at most 0.075%, lower stat differences at most 0.245%; name-region differences reach 19.482% as the names animate. During Teefa's stable display the names show no changes above 1.5%. Character-step changes recur roughly every 0.26–0.30 s during active scrolling.

## Assessment

Status screen smoke test passed for independent character-step animation and switching characters. Existing inventory smoke test documented separately. Pixel-smooth scrolling is a future isolated research step, not validated or implemented by Test05. Emulation performance on the physical console and exhaustive menu/save regression are not established. No upstream or production changes.
