# Test10 — shared wrapped equipment-name storage

Isolated research fixture based on the exact Test09 compact-renderer experiment.
This does not modify the active game build or the default branch. The builder
requires private, exact headerless b9 and Test07 inputs. No ROM, font, save,
or captured video is included here.

## Goal and implementation

Test09 fit 120 long rasters in a *model-only* allocation, but the canonical,
inventory and chest strings/scripts still exceeded their verified ROM pool.
Test10 stores one losslessly wrapped string per distinct name: a single
native CR replaces the word-boundary space when the inventory requires
two lines. The two retained tables in bank 88 point to the shared string and
the chest script, respectively. The duplicate inventory pointer table and
duplicate text variants are eliminated.

The inventory loader points to the shared table. Each root row issues native
opcode 02 with X=46 before the independent indirect call. The original b9
opcode 02 stores both the line origin and current X; native CR resets X to
that origin and advances Y. Owner/name calls remain sequential, and separators
are still drawn first. The chest uses the same string, with a line break
after the discovery prefix when necessary; chest line breaks can be earlier
than before because the shared wrap is limited to the inventory width.
The initial native panel frame remains plain text even for a 91–96px name
that must wrap in the inventory.

The compact pixel-renderer instructions, native panel script and stats
calculation are byte-identical to Test09, including 2-frame pixel steps and
120-frame end pauses. No additional persistent WRAM or VRAM is allocated.
Existing page capacity is still 4 entries × 8 pages; 120 refers to the
equipment catalogue, not the inventory capacity.

## Complete stress build, not a model-only image

The private fixture has 120 distinct long names, including the six previous
diagnostic labels and 114 synthetic French labels distributed across eight
families. The widest is 163px; all fit two 90px lines at word boundaries.
The stress catalogue is intentionally not a final translation.

| Pool | Previous format, same catalogue | Test10 | Available |
|---|---:|---:|---:|
| Text and chest/menu scripts | 12,607 B | 6,004 B | 6,143 B |
| Native first frames | — | 812 B | 2,048 B |
| Compact 1bpp rasters | 446,016 B (Test08 precomputed strips) | 29,316 B | 29,706 B |

The compact raster capacity accounts for the shared bank regions after
first-frame data and metadata. Its 964 bytes of metadata are separate.
Remaining margin: 139 text bytes, 390 raster bytes. ROM size remains
2,097,152 bytes. These budgets prove feasibility for **this catalogue**,
not arbitrary 120 longer/less compressible translations. The generator
refuses overflow or invalid wrapping rather than truncating names.

Build:

    python build_text_storage.py PRIVATE_B9.sfc PRIVATE_TEST07.sfc --stress --debug-full --out PRIVATE_TEST10.sfc
    python test_text_storage.py PRIVATE_B9.sfc PRIVATE_TEST07.sfc

Use --names for JSON decimal equipment IDs and --demo for the six-name
fixture; omit --debug-full for a non-cheat research variant. Omit --out for
a budget report without emitting a ROM. The private stress build uses the
exact Test09 debug scaffold and retains its level, equipment, and 32-slot
fixture. Separate save files and disabled RetroAchievements are required.

## Verification and limitations

Focused interpreter models execute the emitted pointer loader, separator
pass, chest helper and compact renderer; they are not full SNES emulation.
Stress build: 121 chest scripts (including empty ID), 376 menu-page cases
(248 catalogue sweeps and 128 occupancy masks), 363 native-first-frame
checks, 3,954 pixel comparisons, 360 wrap checks. The clean six-name
variant repeats chest/menu/initial tests and includes a 91–96px edge case.
An oversized unbreakable name is rejected. Header checksum matches and
the complete ROM stays at 2 MiB. The exact diagnostic image SHA-256 is
a70403af687f6df5b1e7e361b7e3c9a0272bb13e5ff674276ca6278983036d84.

Pending: user emulator validation of the eight occupied pages, cursor,
separators, equip/unequip, status, and a chest after freeing a slot. No
hardware timing claim. Shops and other legacy fixed-length consumers are
not migrated in Test10. Existing initial sidebar refresh behavior remains
unchanged. No release or upstream pull request is proposed yet.
