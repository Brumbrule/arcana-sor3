# Test07 – Persistence and regression milestone (2026-12-19)

Private diagnostic ROM SHA-256: `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`.

After being asked to save within the game (not a save state), exit the emulator, restart, reload and verify the inventory, the tester reported "Tout a l'air correct" and supplied a RASnes9X 1.2 recording (11:56:12, 16.06 s, 485 frames).

The recording shows the resulting Equipment screen, not the actual save/write, shutdown, startup or load sequence. The post-reload state is consistent with the end of the earlier discard test: small shield and weapon absent, first page contains two remaining Rooks gear entries and Teefa's staff/garb, second page contains Teefa's bangle and the dragon/mithril shields. Rooks' stats 8/188/100/0%, dash for missing weapon, remaining long equipment names scroll. The two-page navigation and character selection work. Sidebar HP/MP and levels now reflect the diagnostic maxed state. No persistent corruption visible in sampled frames. Save/reload success is tester-reported and visually corroborated by the resulting state, not an independently witnessed SRAM round trip.

## Milestone

- Status and pixel timing: EMULATOR_RESULTS.md.
- Equipment navigation and reopen: EMULATOR_NAVIGATION_RESULTS.md.
- Equip/unequip: EMULATOR_EQUIPMENT_RESULTS.md.
- Discard/compaction and native protection: EMULATOR_DISCARD_RESULTS.md.
- Persistence: this report.

Test07 is the accepted emulator reference for the equipment display prototype and selected timing (STEP=2, WAIT=120). Next research phase: parameterize canonical names/translations and generated render data, audit all equipment IDs and text contexts, confirm the two-line list limits and ROM allocation, test with ordinary non-cheat game progression, and check remaining edge cases including maximum inventory, sorting and hardware compatibility. This milestone does not certify every equipment name or every game context in production. Private debug fixture remains separate, RA disabled, no main/upstream production changes.
