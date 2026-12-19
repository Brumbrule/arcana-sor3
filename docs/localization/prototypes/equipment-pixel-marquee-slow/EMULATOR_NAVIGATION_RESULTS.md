# Test07 – Equipment navigation regression (2026-12-19)

Private diagnostic ROM SHA-256: `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`.

Reviewed two RASnes9X 1.2 recordings: 11:07:56 (31.30 s, 943 frames) and 11:09:10 (18.36 s, 554 frames), both 1920 × 1000 and approximately 30 fps. Visual review used one-second contact sheets; this is not exhaustive frame-by-frame instrumentation.

- First recording: Equipment opens from the dungeon menu; character selection changes; all three inventory pages are visited in both directions. Page 1 contains the three long Rooks diagnostic names and Teefa's staff, page 2 contains Teefa's other equipment and two shields, page 3 contains the remaining mithril shield. The pagination cursor changes correctly and red item selection is below the corresponding two-line record. Gray rules remain between occupied entries. No persistent stale text is visible when switching to the single-entry page or back to denser pages.
- The scrolling lower panel remains available across page changes. Rooks' values remain 250/188/100/7%. The menu exits to the dungeon/menu display normally.
- Second recording: repeated opening/closing and character switching. Teefa's short equipment names and 143/168/50/3% appear; Rooks' long names and 250/188/100/7% return; the empty equipment panel for the spirit uses native dash placeholders. Reopening Equipment restores the appropriate rows and initial scrolling. No persistent text corruption was observed in the sampled images.

Navigation, cursor, character switching and menu reopen tests pass visually. This is complementary to the previous Test07 Status recording. Equipment mutations (equip/unequip/discard), inventory compaction after discard, and save/reload must still be tested; native hardware timing remains unverified. No production/main or upstream changes. Keep the fixture private, RA disabled and saves separate.
