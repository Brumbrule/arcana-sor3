# Text_to_RAM — combat fixture emulator observations

**Test session:** 2026-12-18 to 2026-12-19, user-local dates.  
**Baseline:** SoR 3.1b9 `0201d9be52201fba3535e429dc4696cf88d9732a`.  
**Fixture source:** [combat-padding prototype](prototypes/combat-padding/COMBAT_FIXTURE.md), last source/docs commit `cf273e012eda90eb6e3d38fa723d204c15c640e4`.

## Isolation and method

Private diagnostic ROMs A and B have identical French test records, convenience equipment/stat/spell/item/encounter changes, prior treasure-tested Truncate_Strings correction, and ROM header checksum fields. They differ **only at $87BE48–$87BE49**: A C9 20, B 89 DF. Recorded fixture hashes:
- A `f77d9c761ef257a6ab94ab79ee0ccf637ecff5c64add9c784d4b4efd75be3142`
- B `a3f143717a724d3cf7988f91bd25b676c78df9d6c7f1eec4e5d1cb1a38072938`

User manually started and played the two fixtures, providing screenshots of each requested combat message. Encounters and player state were not identical. Emulator/version, debugger traces, RAM snapshots and post-run file hashes were not supplied. These are visual outcomes, not full instruction-level or exhaustive regression tests.

## Battle message results

Exact relevant displayed text fragments are transcribed below (ASCII quotes used only for clarity). Names lengths exclude padding, NUL and enemy suffix.

| Scenario | Name length (encoded bytes) | A observed | B observed | Outcome |
|---|---:|---|---|---|
| Sylph, spell 1 | 19 | `Trait de foudre vif.` | `Trait de foudre vif.` | No visible regression |
| Sylph, spell 2 | 20 | `Eclair du vent léger .` | `Eclair du vent léger.` | Extra space removed |
| Sylph, spell 3 | 21 | `Eclair du vent rapide.` | `Eclair du vent rapide.` | No visible regression |
| Enemy defeated, suffix A | 15 | `Limon des caves  A` | `Limon des caves A` | Extra space removed, A retained |
| Enemy defeated, suffix B | 15 | Not tested | `Gobelin de cave B` | Single space, B retained; B-only smoke check |
| Rooks uses three cards | 9 | `3x Carte Air .` | `3x Carte Air.` | Extra space removed; quantity still visible |
| Rooks uses herbs | 18 | `Herbes médicinales` then newline | same | Full name and é render; trailing whitespace is not visually observable before a newline |

The herb-use effect was observed in B (Rooks' sidebar HP increased from 998 to 999 in the screenshots immediately before/after). This supports continued gameplay operation in the tested scenarios, not comprehensive verification of effect formulas or inventory consumption. For the item message it is not possible to confirm removal of trailing padding by screenshot alone. A's enemy suffix double space was also explicitly confirmed by the tester. The exact initial name spelling in these fixtures is diagnostic text, not an approved French localization.

## Convenience layer and other observations

- Shortly after entering the first dungeon in A, the menu reported 50,000 GP, but the sidebar initially still displayed level 1 and starting HP/MP. The Status screen showed Rooks at 60, HP/MP 999/999, Strength/Endurance/Intelligence/Alertness 255, and Armageddon II / Fanas' Armor / Fanas' Shield equipped. Battle screenshots then displayed the level 60 and updated MP/HP as affected values changed (e.g. Sylph MP 991 after first spell). Some sidebar values remained visually stale until their corresponding redraw. This supports a stale sidebar display in this test-only setup, not a confirmed issue in the unmodified game. The convenience setup should be revised to redraw status fields in a future fixture; this is independent of the localization fix. Full Status verification of every character was not provided.
- One introduction screenshot showed partly erased/cut-off text against a fading black background during an initial B launch. The user retried B and reported that it did not recur. It is an intermittent, unresolved observation, not attributable to the text fix based on the present evidence. Comparison against A and unmodified b9, exact input/timing, and repeatability remain unknown. Do not modify the intro based on one screenshot.

## Conclusion and limitations

Combined with [treasure/equipment observations](EMULATOR_PADDING_TEST_RESULTS.md), four visually reproduced padding artifacts have been corrected in their respective tested contexts: equipment acquisition, cast spells, defeated-enemy suffix composition, and card use. The 14/16-byte equipment and 19/21-byte spell controls show no visible regressions. The item message is a visual smoke check only. This establishes encouraging in-game evidence for each of the two proposed instruction substitutions, **not** unrestricted text length, full engine coverage, approval, or production readiness.

Before integration: review ABI/returned carry caveat of Truncate_Strings, confirm copy termination and Y/destination pointer using debugger tests, exercise other callers (enemy attacking/casting, target selection paths, status effect and attribute-change messages, field/menu/shop paths), intentional trailing-space semantics, and adjacent memory. Keep diagnostic convenience code, game ROMs and user screenshots separate from the proposed production patch. No upstream PR has been sent.

Next localization design stage: inventory fixed-field equipment consumers and their RAM buffer bounds, introduce a pointer-based variable-length lookup/copy design and pixel-width-aware rendering for a single equipment path before migrating all contexts. No modifications to active build or default branch without review.
