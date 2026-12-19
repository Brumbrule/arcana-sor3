# Test07 – Equipment mutation regression (2026-12-19)

Private diagnostic ROM SHA-256: `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`.

Reviewed RASnes9X 1.2 recording 11:14:27, 51.63 s, 1553 frames, 1920 × 1000, approximately 30 fps. Visual review sampled one image per second (52 samples).

| Observed state | Attack | Defense | Magic defense | Critical |
|---|---:|---:|---:|---:|
| Initial Rooks gear | 250 | 188 | 100 | 7% |
| Small shield, ~8 s | 250 | 148 | 0 | 7% |
| Dragon shield, ~12 s | 250 | 178 | 25 | 7% |
| Mithril shield, ~17 s | 250 | 172 | 20 | 7% |
| No shield, ~20 s | 250 | 145 | 0 | 7% |
| No weapon or shield, ~32 s | 8 | 145 | 0 | 0% |
| No equipment, ~36 s | 8 | 50 | 0 | 0% |
| Weapon restored, ~42 s | 250 | 50 | 0 | 7% |
| Armor restored, ~44 s | 250 | 145 | 0 | 7% |
| All initial equipment restored, ~46–51 s | 250 | 188 | 100 | 7% |

The three shields can be selected and equipped with the character owner labels updated. All three original equipment slots can be emptied and restored. Native dash placeholders replace removed names, remaining names continue scrolling, restored long names scroll again, and the original numeric stats are recovered. No persistent stale text or visual corruption seen in sampled frames. Brief upper/lower update staggering is not classified as persistent corruption. No claim of exhaustive per-frame or native console validation.

Equip/unequip passes visually. Discard, inventory compaction, and save/reload remain pending. RA disabled and separate private fixture saves; no production/main or upstream changes.
