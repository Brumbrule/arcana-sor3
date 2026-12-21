# Test12b — polish equipment-buy list

Isolated delta from exact Test12. The user's Test12 recording confirmed long
names, prices, browsing, a cash purchase for 500 GP (balance to 0 GP), and
subsequent equipping of the matching ID. The underline was under the first
line, rather than both lines. Cancel on the second row was not conclusively
observed. Sale and trade are still outside this experiment.

- Private equipment cursor table $83F440: only the two Y bytes change,
  from $20/$56 to $2E/$64 (+14 native pixels). Existing event and trade-cancel
  restore paths use the same table.
- Root $88C2D8: add one 17-dash gray separator at X=20, Y=47, between
  the first price (Y=34) and next name (Y=60); restore white ($0D) before
  drawing names/prices. Native font/color controls, no new glyph assets.
  Draw before names/prices to minimize compositor interference. Use only
  verified FF space immediately following Test12's 46-byte script.
- 24 additional ROM bytes, unchanged 2 MiB size, no new persistent WRAM
  or VRAM allocation. Original money footer, name/price coordinates, stock,
  transactions, text tables, other shop screens and inventory unchanged.
- Narrow tests: 40 pages/80 entries, cursor configs and return pointers,
  all original buy loader checks and byte invariance outside edited ranges.
  No actual SNES timing/rendering validation; repeat Galia browsing and
  cancel on second row in the emulator.

Reproduce with exact private Test12:

    python build_shop_polish.py PRIVATE_TEST12.sfc PRIVATE_TEST12b.sfc
    python test_shop_polish.py PRIVATE_TEST12.sfc

Output SHA-256: ff13d5c84228ab9ee50ad92815aeed0c9829d33d00599b292b59750ac4c8737d.
