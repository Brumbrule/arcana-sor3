# Test04 — variable-length names in the lower equipment panel

Isolated follow-up to the emulator-validated Test03 inventory layout.
The original lower panel is only four text rows tall: three equipped
equipment names on the left, four stats on the right. Use the previously
unused left portion of row four for one extra name line. All original
font, colors, icons, numeric format, x positions, row spacing and
stat calculations remain unchanged. The top list and dashed boundaries
are untouched.

- Replace the three original legacy name-copy passes at $87A34A with a
  JMP to a 126-byte helper at $87F680. Both original entry paths
  ($87A340 and $87A33C) enter the shared helper after obtaining the
  character offset in X. Restore X before returning to $87A38F.
  Preserve the native fourth item copy and stat calculations.
- Fill four 4-byte line pointers at $1697..$16A6; use $16A7..$16A8
  as a wrap-budget flag. All 18 bytes lie inside the prior 51-byte
  three-name buffer. No new WRAM allocation, stat field, save data,
  or item ownership changes.
- 121 eight-byte layout records at $88FA63: first line pointer,
  optional second line pointer, compact fallback pointer and reserve.
  Single-line names reuse the canonical name pool. Long names are
  split between words at <=96 VWF pixels per line; ID 0 uses the
  original 16-hyphen empty equipment placeholder. Invalid IDs
  use the same placeholder in the new name writer.
- All three current long diagnostic names are shields, so valid
  equipment combinations need at most one extra line. As a defensive
  fallback, further long names use verified compact legacy names
  rather than overflowing the panel. This is a physical layout
  limitation, not a canonical string storage limit; additional
  multi-long-name layouts will need separate design work.
- Rewrite shared script at $88E5D0 in place (74 bytes vs original 85),
  using four sequential opcode $14 calls alongside byte-identical
  original stat/icon commands. Six event references unchanged.
- Table and strings use 1,110 bytes of verified FF space, leaving
  the previously allocated Test01/02/03 data and code untouched.
- Debug convenience remains as in Test03, with best gear and three
  long shields pre-stocked. Do not use RetroAchievements or production
  saves. No ROM committed and no production build changes.

## Reproduction

Requires private headerless SoR 3.1b9 ROM with SHA-256
`fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc`,
and all previous sibling prototype builders.

```sh
python build_panel_names.py /path/to/private-base.sfc /path/to/output
python test_panel_names.py /path/to/private-base.sfc
```

Debug Test04 SHA-256:
`ed9865acea8b787b1ef94f5db71b7d5a0032f146326e06d8bb6935be3293f7c5`.

Tests pass for debug and non-debug: 486 slot combinations each,
all 121 IDs in each equipment-name slot, empty/invalid IDs, multi-wrap
fallback, exact WRAM writes, native return path, unchanged stat script
commands, all six event references and original unrelated ROM bytes.
Test03 regression tests pass. These are limited CPU/script models, not
a whole SNES emulator.

## Emulator validation pending

Equip each of the three diagnostic shields in turn. Verify all four
lines on the left and exact expected statistics on the right, and
switch back to the original equipped shield (no ghost continuation).
Check the Status screen as well, because it shares this panel. Test03
upper list separators should remain unchanged.
