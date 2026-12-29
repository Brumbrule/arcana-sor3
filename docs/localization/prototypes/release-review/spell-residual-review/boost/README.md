# Test34 — one-shot test party preparation via Mesen

**Diagnostic-only helper; no change to the Test34 ROM or read-only audit.** Arnaud reported that his test save has no usable equipment/spells. Use a disposable save or make a separate backup before preparing the party. Do not use this helper for RetroAchievements or for a normal playthrough.

## Instructions

1. Load either exact Test34 variant. Make a separate backup save/state. Stop the previous audit script temporarily.
2. In Mesen 2.1.1 load and run `preparer_test34_mesen.lua`. Check `BOOST_READY`.
3. Return to Galia if already in a dungeon, then enter the first dungeon with Rooks, Sylph and Teefa. The script runs once at the native Dungeon_Enter entry point, with the original area/party guard. It does not initialize in an arbitrary active menu or battle.
4. Check `BOOST_DONE`, open the status/magic menus, and use the read-only `audit_test34_mesen.lua` for the actual tests. Stop the preparation script; restarting it explicitly rearms it. If the HUD is stale, reopen the menu or let normal gameplay refresh it. The status menu and actual action should show the prepared state. If `BOOST_ERROR` or `BOOST_REFUSED`, restore the backup before proceeding.

The previous [late audit fixture](../../../late-spell-fixture/README.md) already used the same six high-end equipment IDs and stat values through a ROM wrapper; this helper does not require the user to build a new ROM or start a level-1 save. A current level 1–60 is accepted for a one-time application. The earlier guard restricted to area/party remains identical. The unmodified ROM entry is at $83:E254, physical $01E254, with exact Test34 hook bytes `AD 73 15 0A`. Mesen API read/write16 with physical snesWorkRam avoids I/O/ROM/SRAM writes ([Mesen Lua API documentation](https://github.com/SourMesen/Mesen2/blob/master/UI/Debugger/Documentation/LuaDocumentation.json)).

## Deliberate writes

178 specific 16-bit WRAM words; values independently compared with the prior fixture's expected map on both private Test34 images. Level 60; attributes 255; HP/MP diagnostic fields 999; valid native progression spell lists (Rooks 13, Sylph 7, Teefa 12); six high-end equipped entries. Gear slots and equipment bag are **replaced intentionally**, as are learned spell lists. GP, consumable inventory, cards, event/chest flags and ROM remain untouched. Snapshot + readback verification with best-effort rollback on write failure; if verification fails restore the backup. No hooks are installed for continuous stat freezing; repeat entrance, reset or state-load in same script instance will not reapply after success.

## Validation

```sh
texlua test_preparer_mock.lua preparer_test34_mesen.lua expected_map.lua
```

22 mock cases and two fail-closed checks passed: both ROM identities, 1/3/59/60 level, original area/party, invalid levels, mirrored callback dispatch, exact 178-word map, no further writes on repeat entry, rollback when simulated write throws, rejection of wrong hash and mapping. The mock tests the Lua API contract and writes, not live emulation or raster refresh. The Mesen live result remains to be confirmed by the user. No new ROM patch, allocation, or reclamation; the candidate ledger remains unchanged.
