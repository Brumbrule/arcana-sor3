# Test05 emulator observations — December 19, 2026

User-provided RASnes9X video of the private debug fixture, ~11.71 s,
355 recorded video frames (variable timestamps). The recording shows
the Equipment menu with Rooks selected and all three long diagnostic
equipment labels simultaneously.

- All three full diagnostic names remain legible across two lines in
  the upper list, with the three prior gray boundaries and fourth
  occupied row unchanged.
- Lower equipment names move independently at character boundaries,
  reach their final substring, dwell, and restart at their beginning.
  The staggered cycles are clearly visible.
- Stats remain attack 250, defense 188, magic defense 100, critical 7%.
  Frame-by-frame thresholded-luminance comparison in the stats region
  found no significant (>1.5% changed pixels) changes from a stable
  sample; maximum difference from the first frame was ~0.34%.
  The similarly measured upper list also remained stable (~0.30% max).
  These small differences are consistent with video compression.
- No blank lower panel or disappearing stats observed in any recorded
  frame. This cannot exclude transient flicker between captured frames.
- Approximate consecutive character-step intervals measured from
  recorded frame timestamps are 0.26–0.30 s, not the originally
  estimated 0.13 s. Full dwell intervals observed range around
  2.3–3.63 s, longer/variable compared with the nominal 2 s estimate.
  The menu polling cadence and actual native renderer cost have not
  been isolated. Tune delay constants only after deciding readability.

Conclusion: automatic three-name character-step marquee concept
validated in the recorded idle Equipment view. It is not pixel-smooth;
the name fragments advance by a whole character and stop on
potentially partial words. No performance profiling yet.
Status screen, control/navigation, character switch, re-equip,
discard/unequip, and save/reload are not shown in this video.
No upstream or production merge. ROM/video not committed.
