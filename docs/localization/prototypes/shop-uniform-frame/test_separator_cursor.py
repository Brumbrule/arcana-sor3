#!/usr/bin/env python3
"""Check all four separator loaders; transaction regressions; static geometry."""
from pathlib import Path
import sys
from build_separator_cursor import *
base=Path(__file__).resolve().parent.parent
for p in ('shop-items-trade','shop-items','shop-trade-page','shop-sell-page'):
    sys.path.insert(0,str(base/p))
import test_shop_items_trade as it
import test_shop_items as si
import test_shop_trade as et
import test_shop_sell as se
it.EMPTY=si.EMPTY=se.EMPTY=et.sell.EMPTY=NEW_EMPTY

before=Path(sys.argv[1]).read_bytes()
after,report=build(before)
counts=[0]*4
for n in range(1,49):
    inv=[(i%17)+1 if i<n else 0 for i in range(48)]
    for p in range((n+2)//3):
        it.check_page(after,inv,p);counts[0]+=1
for n in range(49):
    inv=[(i%17)+1 if i<n else 0 for i in range(48)]
    for p in range(12):
        si.check_sale_page(after,inv,p);counts[1]+=1
for n in range(33):
    inv=[(((255,0,5,6,7,8)[i%6])<<8)|((i*3)%120+1) if i<n else 0xff00 for i in range(32)]
    for p in range(8):
        se.check_page(after,inv,p);counts[2]+=1
    for p in range((n+2)//3):
        et.check_page(after,inv,p);counts[3]+=1
assert read(after,DASH,27)==b'\x06\x0e'+b'-'*23+b'\0\0'
assert read(after,NEW_EMPTY,1)==b'\0'
for a in MAIN_ROWS:
    pos=a
    for x,label in CHOICES:
        assert read(after,pos,2+len(label))==b'\x08'+bytes([x])+label
        pos+=2+len(label)
    assert read(after,pos,4)==b'\x7f\0\xff\xff'
assert read(after,MAIN_CURSOR,14)==bytes.fromhex('03 01 01 03 00 3d bf 00 78 bf 00 a6 bf 00')
print(f'PASS {counts} pages (item trade, item sale, equipment sale, equipment trade) – every separator pointer validated.')
it.check_regression(after)
print(report)
