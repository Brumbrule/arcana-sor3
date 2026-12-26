# Test31b — successful trade footer clear

## Observed regression

26 December 2026, Test31 CoffresObjets: after successful item and
equipment exchanges the old Money label and digits remained clipped
above the new one-line Money footer. A new menu redraw removed them.
The amount itself updated. This path is identical in Test30 and Test31,
so not a consequence of zero-filling the obsolete item names.
The earlier expanded one-line black backdrop exposes pixels from
the former two-line trade footer. The restore graphic does not clear
the text buffer.

## Minimal correction

Both success events ($83:C40A equipment, $83:C6A7 items) call the native
one-line Money text at $88:CCE3 using parser 1. Redirect only their low
pointer words to $88:C53D, a verified unused 32-byte span before
$88:C560. Prefix the native footer with the existing native list-clear
operation (set normal text color, clear current window): 06 0D 0C.
Copy the original one-line footer locally from the exact input ROM;
the original remains intact. No nested script call: numeric formatting
uses the same one-level return slot.

Opcode 0C uses the native selected-buffer clear ($80:A52A,
$80:BE07) and queues tile update ($80:BF82). Parser 1 is 18×17 tiles:
4,896 bytes at $7E:4910–5C2F; parser 0's lower box is not cleared.
The original native money value and cursor placement are retained.
No new RAM, no layout change, no trade logic, fixture, statistics,
inventory, dungeon or palette changes. 32 allocated ROM bytes,
0 reclaimed, 40 changed bytes including event pointers and checksum.
The disabled legacy item and card areas remain reserved.

## Verification

Run locally with exact private Test31 inputs:

    python build_trade_footer.py PRIVATE_TEST31.sfc PRIVATE_TEST31B.sfc
    python test_trade_footer.py PRIVATE_TEST31.sfc PRIVATE_TEST31_ITEMS.sfc

Per variant: 512 bounded buffer-model cases, 1,080 native equipment
transaction instruction executions (620 success / 442 insufficient /
18 prohibited), 153 native item transaction instruction executions
(98 / 46 / 9). All passed. Exact changed-byte allowlist, native clear
routine code, original footer, diagnostic catalogue and checksums
verified. Offline HTML output matched Python byte-for-byte, rejecting
invalid input and preserving original input.

| Exact output | SHA-256 |
| --- | --- |
| Test31b | 7b29109cd5dd042a753bd9c618a1300a4aef508eca163c5a44d25b8ff7bd2793 |
| Test31b CoffresObjets | 89556e9dea90112cd34f1de9f3b5e754b69a43e65f35bd9170c52540faf59ddf |

Bounded tests do not emulate PPU, event timing or the full game.
Live check required: perform a successful trade of items and equipment
and verify the old amount no longer appears above Money, the correct
new amount is present and the merchant can continue. Check the
transition back into Trade; refusal and cancellation should behave
as before. No full ROM distributed or committed.

### Live observations — 26 December 2026

Tester confirmed Trade OK in Test31b CoffresObjets; video showed
successful equipment and consumable exchanges with a clean Money
footer and correct updates. Sell still showed remnants of the
preceding list behind the Money footer at offer and after sale.
This is a distinct, pre-existing path using the same old one-line
script. Test31c reuses the already allocated clear-and-Money script
for sale offer, sale success and common weapon/item merchant main
entry. See ../shop-sale-footer/README.md. Trade live pass recorded;
Sell correction awaits live confirmation.
