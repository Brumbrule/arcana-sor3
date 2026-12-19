# Test09 emulator regression — 20 December 2026

Private Test09 diagnostic fixture SHA-256:
`461847d75a0b5befde5128832b977b79d9b31ffb15da48f2807ddf56bc1f335a`.
The tester submitted a 41.6 s RASnes9X 1.2 screen recording under the Test09
filename. Reference: the accepted 28.1 s Test07 status recording from
19 December. Both were 1920x1000 captures, effectively ~30 captured frames
per second with variable presentation timestamps. The recordings are
private and not committed. The video label does not independently prove
the running ROM's hash.

## Observations

- Status opens from the dungeon menu. Rooks' three long labels scroll
  independently and repeatedly, with no visible corruption, clipping beyond
  the intended name viewport, flicker or stalled name.
- Rooks displays native equipment statistics 250 / 188 / 100 / 7%.
- Character switch to Teefa at ~32 s: the three short names remain
  stationary, with 143 / 168 / 50 / 3%. Return to Rooks at ~34 s restores
  the long labels and original statistics; scrolling resumes.
- The sidebar's starting current values still reflect the previously
  documented diagnostic redraw delay, despite the detailed max status.
  This is not a new compact-renderer issue.

## Timing comparison

Decoded captured frames (845 for Test07 and 1251 for Test09), using
the frame presentation timestamps from ffprobe. Crop the three names
at x650, y718, width440, height180; compare adjacent grayscale row crops
for shifts of 0..14 capture pixels over their center interval (do not
use edge regions or wrap jumps). Group motion into bursts, allowing up
to three duplicate/near-stationary captured frames. Use stable Rooks
sections and avoid character/menu transitions. The elapsed time between
successive full motion bursts is the repeat period. The persistent
stationary segments measure the endpoint dwell approximately.

| Observed metric | Accepted Test07 | Compact Test09 |
|---|---:|---:|
| Weapon repeat period | ~4.66 s | ~4.66 s |
| Armor repeat period | ~5.49 s | ~5.50 s |
| Shield repeat period | ~5.16 s | ~5.17 s |
| Typical endpoint dwell | ~1.97 s | ~1.97 s |
| Typical complete movement duration (weapon) | ~0.70 s | ~0.70 s |
| Typical complete movement duration (armor) | ~1.53 s | ~1.53 s |
| Typical complete movement duration (shield) | ~1.20 s | ~1.20 s |

Sampling/codec quantization and variable capture timing limit precision.
Measurements are consistent with the preserved 2/120 eligible-poll timer
settings. There is no measurable slowdown in this recording. This is
not a cycle-accurate emulator profiler: it cannot prove the absence of
single native 60 Hz frame drops or measure CPU/stack margin on hardware.

## Decision and remaining scope

Accept the compact renderer provisionally as the next research baseline
for name storage, for this tested configuration, while retaining Test07.
The ~93.4% raster-data reduction is demonstrated. Full 120-long-name
graphics allocation passed the model, not an actual 120-name full text
ROM. The full catalog text budget remains unresolved; the separate legacy
shop and other contexts, full-inventory chest response/compaction, and
hardware checks are outstanding. No production patch or upstream merge.
