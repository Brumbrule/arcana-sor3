# Test16 — consumable barter display

Private diagnostic delta from exact Test15b, validated visually by the user.
No complete ROM distributed and no main-branch change. Three two-line
consumable names per page, no owner column, same native gray palette as
item purchase/sale and equipment trade. The existing native Money / Trade
Value footer and description path remain unchanged. The native transaction
is immediate on candidate selection if payable; B before selection cancels.

## Implementation

- `$83D878` redirects just the fixed name lookup to canonical item table
  `$88C600`; the first three original pointer records at `$15AF` are used
  for names and two obsolete records at `$15BB` for separators. No new RAM.
- `$83D895`, `$83D822/$83D83A` and `$83D828` reduce the old six rows to
  three. `$83D899` builds occupancy-dependent separators and uses root
  `$88C8E0`; the same `$88CD36` footer and `$83D945` selected-item
  description / half-price value calculation remain native.
- The three item-trade cursor references reuse verified `$83F630`.
  The two failure returns reuse verified `$83D9A3` (absolute candidate
  index divided by three, remainder row, quotient × six byte page).
  The existing Test15b parent-buy cancel routine is unchanged.
- Item-trade entry now uses the native gray palette through the Test15b
  wrapper; the native success event retains yellow. `$83D734` runs only
  after native trade pricing: it changes the previous display-only fixed
  name copy into the canonical pointer in `$15AF`. The original in-place
  inventory replacement starts unchanged at `$83D74B`. The long-name
  equipment barter success script `$88C520` is reused for items.
- No catalogue duplication, stock, price, capacity or rule changes. 170
  bytes of verified pre-existing FF cavities used; size remains 2 MiB.

## Verification

`python test_shop_items_trade.py PRIVATE_TEST15B.sfc`

Focused 65C816 model executed 408 pages (all packed counts 1–48, including
native slots beyond cash purchase capacity), 720 page transitions, 1176
absolute-index restores, 85 native trade-value calculations and 4717
native exchange transactions (3198 successful, 1225 insufficient funds,
294 prohibited). Exact cash threshold and adjacent cash values exercised;
checked saturation, untouched currency/item data on failure and exact slot
replacement on successful trade. Retested 27 purchase pages, 600 cash
purchases, 300 sales pages, 4080 sales/offers and 50 purchase restorations.
This is not full-system emulation: palette, cursor, screen composition and
controller integration need the emulator recording. The native inventory
outside the shop still uses original short English names.

Output SHA256:
3862f1857b5a68b39e3725e4b4707d080d3f38463f42630265d882cfa2dbec34
