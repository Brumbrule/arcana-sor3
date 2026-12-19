# Inventory separators — Test03 (research only)

Follow-up to Test02 variable-length equipment names. Based on the user's
request for a visual separator consistent with the existing game style.
Retains the original VWF font and the same gray text control used in the
equipment list. No new graphics, palette, font, item IDs, sorting,
equipment logic, or save format changes.

- 4 two-line entries per page, 8 pages; 32 slots total, unchanged from Test02.
- Render 22 native hyphens in gray between two adjacent occupied entries.
  No rule at the bottom of a page or beside an empty/invalid slot.
- Use three previously-unused 4-byte pointer fields at row offset 16,
  with the original 29-byte row stride. Test02 pointer loader's RTL
  becomes JMP to a new 71-byte boundary pass, which returns with RTL.
- The root script grows from 80 to 101 bytes, so it is relocated rather
  than overwriting the original script's 90-byte allocation. Update
  the eight verified equipment-specific event-script references in bank 81.
- Draw separators before the names because the VWF compositor can clear
  glyph background rectangles. The actual hyphen bitmap has ink at row
  4 only, so origin y=40,68,96 gives ink y=44,72,100, between the
  respective text boxes (last pixel y=43,71,99; next start y=46,74,102).
  The previous names/owners are subsequently drawn normally. The existing
  red selection underline and bottom statistics panel are unchanged.
- ROM allocation: $88F9E4 dashed subroutine, $88F9FD empty subroutine,
  $88F9FE root; $87F600 boundary pass; no changes to base font.
- Debug fixture still pre-stocks the three shields and best equipment
  for rapid checking. Never use the fixture with RetroAchievements,
  production saves or a production patch.

Build and test against a private headerless SoR 3.1b9 ROM:

```sh
python build_inventory_separators.py /path/to/private-base.sfc /path/to/output
python test_inventory_separators.py /path/to/private-base.sfc
```

The previous sibling prototypes must be available. The base SHA-256 is
`fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc`.
The private debug Test03 SHA-256 is
`1d4d40af1831c386fbf6d31f65df460bbe5304d795d29f6df5de96a05b37d2ef`.
No ROM is committed. Static/limited opcode tests pass in both debug and
non-debug builds across all 16 occupancy patterns for each page, with
exact WRAM write bounds, invalid-ID fallback, root references and
unchanged unrelated ROM bytes. Test02 regression tests also pass.
These are not full emulator tests.

Emulator validation pending: screenshot four occupied entries on page 2,
one on page 3 (no separators), and move the red cursor over the two-line
entries; confirm no clipped letters, visual overlap or unexpected rules.
The lower equipment panel continues to display legacy short names.
