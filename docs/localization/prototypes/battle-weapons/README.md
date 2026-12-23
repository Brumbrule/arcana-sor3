# Test22 — battle Weapons, shared pixel marquee (research)

Based on emulator-accepted private Test21 (SHA-256
`6b443a395f767cbca41f895a5f439733a6ea06d23fc9047d28653268d4f7d42f`).

## Design and ROM budget

Weapons differs from Magic and Items: it is the existing three-equipment
statistics panel with a native vertical selection for usable equipment
powers. The battle event at `$85:9C59` already calls `$87:A33C` to initialize
that panel, including the shared compact-marquee state, and renders the
same `$88:E5D0` script as Status/Equipment. It also retains the fourth
statistic row and existing cursor positions. There is no paginated list.

The missing step is the idle polling call. Route the second native input
check (B/cancel, mask `$8000`) at `$85:9C93` to the existing `$87:F780`
wrapper, already validated for the field equipment and status panels. The
first A/confirm check, the two frame waits, native selection/targeting,
weapon/shield ability guard `$87:8493`, event flow and stat calculations
remain unchanged. The wrapper consumes the original mask via `$80:A00F`,
preserves the native return and registers, and updates existing name pixels
only while the renderer is idle and the original geometry/transfer/stack
guards pass. It uses the same 2-poll pixel speed and 120-poll end dwell.
No relaxed guards, new temporary RAM, duplicated strings, font rasters or
code. If live combat geometry differs, the wrapper fails closed rather than
writing an incompatible window; live verification is essential.

No new separator or page triangles are added: all three name/stat rows
must remain visible and are separated by the native 14-pixel row spacing;
adding lines here would risk overlaying a glyph or a stat. This is a
purposeful layout decision rather than another two-row pagination scheme.

**Allocation:** 0 newly allocated ROM bytes. One 3-byte event-call operand
and the 4-byte SNES header checksum are rewritten. The private ROM remains
2,097,152 bytes (2 MiB / 16 Mbit). All other bytes—including the existing
compact renderer, shared 120-name diagnostic catalogue, earlier menu
changes and normal encounter threshold—are unchanged. This is reuse of
existing code, not a measured frame-time or free-space gain.

## Reproduction and tests

```sh
python docs/localization/prototypes/battle-weapons/build_battle_weapons.py PRIVATE_TEST21.sfc PRIVATE_TEST22.sfc
python docs/localization/prototypes/battle-weapons/test_battle_weapons.py PRIVATE_TEST21.sfc
```

Output SHA-256:
`0d20196f141345755d40ba91aae1c5daa3bb5b6e5e165c9f037d5c6579e9d056`.

PASS: 363 actual Weapons entry/name initializations (all 121 IDs in each
of three slots); 1,440 pixel comparisons against a separate native-glyph
model, including mid/end/reset frames; 360 simultaneous mixed polls with
15,494 simulated NMI clobbers; 10 busy/input/geometry/transfer/stack guard
cases; 1,452 unchanged native equipment-power selection cases, all three
rows and four character indexes. Exact byte diff and checksum checks pass.
The local HTML generator independently reproduces the exact binary and
rejects altered/truncated sources. Tests execute the actual emitted
instructions with native input polling stubbed, not a full SNES emulator
or battle-event/PPU integration test. No ROM, native artwork or save
is committed.

## Live validation

1. Start the generated Test22 from a fresh session or copied ordinary
   save, not a save state taken inside Test21 menus or battles.
2. In combat select Weapons for Rooks and wait 10–15 seconds. Check all
   three long names scroll independently at the accepted speed, the
   stats remain stationary, and no display corruption occurs.
3. Move the red cursor up/down, cancel with B and reopen. Check names
   restart correctly and that the native A confirmation still works.
4. If possible, activate the power of the test sword or shield; verify
   normal targeting and announcement/effect. Armor without a power must
   remain ineligible. Repeat with Teefa if practical, then open Items or
   Magic and check no stale rendering. No encounter-rate changes.


### Live feedback (2026-12-23)

The tester reported the Weapons panel looked good and asked about consistency
with the field panel. The recording at ~10 s shows the three scrolling
equipment names and stationary statistics. The shared compact field
Status/Equipment statistics panel likewise has no dashed row separators
(the separators belong to the separate, two-line paginated inventory list).
Keep the shared compact layout unchanged.

At ~20 s the event reads "Rooks raised the Armageddon II!" and at ~24 s
"Sylph recovered 61 HP." This is not a spell-selection regression: the
equipment name and the activated spell are different. In the unmodified
USA ROM, SoR 3.1b9, Test21 and Test22, equipment ID 15 maps to spell ID
`$1E` at `$85:E2C7+15`. In SoR this spell is Healing Water All (category 2,
group targeting, base power 60); Armageddon is the separate offensive
spell ID `$17` (category 0, group targeting, base power 200).
The original SoR source explicitly sets equipment 15 to `!HPResA`.
Leave all gameplay associations untouched. The displayed battle activation
announcement still uses the short legacy equipment name rather than the
diagnostic long name visible in Weapons, so the activation-message
localization path remains a separate follow-up.

Status: initial live visual feedback positive; healing behavior explained
by existing data. Full live coverage is not yet asserted.
