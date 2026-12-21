#!/usr/bin/env python3
"""Exercise all shop list loaders after geometry-only edits."""
from build_text_alignment import *
import test_shop_items_trade as tit
import test_shop_items as tsi
import test_shop_trade as tet
import test_shop_sell as tes
tit.EMPTY=tsi.EMPTY=tes.EMPTY=tet.sell.EMPTY=NEW_EMPTY
before=Path(sys.argv[1]).read_bytes()
after,report=build(before)
counts=[0]*4
for n in range(1,49):
    inv=[(i%17)+1 if i<n else 0 for i in range(48)]
    for p in range((n+2)//3):
        tit.check_page(after,inv,p);counts[0]+=1
for n in range(49):
    inv=[(i%17)+1 if i<n else 0 for i in range(48)]
    for p in range(12):
        tsi.check_sale_page(after,inv,p);counts[1]+=1
for n in range(33):
    inv=[(((255,0,5,6,7,8)[i%6])<<8)|((i*3)%120+1) if i<n else 0xff00 for i in range(32)]
    for p in range(8):
        tes.check_page(after,inv,p);counts[2]+=1
    for p in range((n+2)//3):
        tet.check_page(after,inv,p);counts[3]+=1
    for i in range(n):
        c=tet.CPU(after,inv);c.wr(0x18a1,i);c.run(0x83D9A3)
        assert c.rd(0x09a3)==6*(i//3) and c.rd(0x1885)==i and c.rd(0x188d)==i%3
# Confirm shared cursor selections at all local rows and text baseline match.
assert read(after,et.CURSOR,14)==bytes.fromhex('01 03 04 03 00 80 2e 01 80 4a 01 80 66 01')
assert read(after,buy.CURSOR,11)==bytes.fromhex('01 02 04 02 00 80 2e 01 80 64 01')
assert read(after,0x88C490,27)==read(before,0x88C490,27)
print(f'PASS: {counts} pages (item trade, item sale, equipment sale, equipment trade), 528 equipment-trade selection restores.')
tit.check_regression(after)
print(report)
