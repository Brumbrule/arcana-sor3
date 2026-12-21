#!/usr/bin/env python3
"""Model shop background tile rows and verify unaffected list code."""
from build_money_footer import *
from build_separator_cursor import NEW_EMPTY
base=Path(__file__).resolve().parent.parent
for p in ('shop-items-trade','shop-items','shop-trade-page','shop-sell-page'):
    sys.path.insert(0,str(base/p))
import test_shop_items_trade as it
import test_shop_items as si
import test_shop_trade as et
import test_shop_sell as se
it.EMPTY=si.EMPTY=se.EMPTY=et.sell.EMPTY=NEW_EMPTY
before=Path(sys.argv[1]).read_bytes();after,report=build(before)
def blank():return {(x,y):'decor' for x in range(32) for y in range(2,19)}
def rectangle(tiles,addr):
    for t in footprint(read(after,addr,7)):tiles[t]='black'
def restore(tiles,addr,n):
    for mode,count,src,dst in parse_dma(read(after,addr,n)):
        for p in range((dst-0x400),(dst-0x400)+count//2):
            tiles[(p%32,p//32)]='black' if mode==1 else 'decor'
def expect(tiles,kind):
    for x in range(7,25):
        if kind=='trade':
            assert all(tiles[(x,y)]=='black' for y in range(2,14))
            assert tiles[(x,14)]=='decor'
            assert all(tiles[(x,y)]=='black' for y in range(15,19))
        else:
            assert all(tiles[(x,y)]=='black' for y in range(16,19))
            assert tiles[(x,15)]=='decor'
            if kind=='buy':assert all(tiles[(x,y)]=='black' for y in range(2,15))
            else:assert all(tiles[(x,y)]=='decor' for y in range(2,16))
# Enter shop, buy, trade, cancel, buy again, return to merchant, repeat.
for cycle in range(10):
    t=blank();rectangle(t,NEW_FOOTER);expect(t,'main')
    rectangle(t,PURCHASE_FRAME);expect(t,'buy')
    restore(t,NATIVE_RESTORE,9);rectangle(t,TRADE_FRAME);restore(t,TRADE_RESTORE,17);expect(t,'trade')
    restore(t,NEW_RESTORE,17);rectangle(t,PURCHASE_FRAME);expect(t,'buy')
    restore(t,NEW_RESTORE,17);expect(t,'main')
print('PASS: footer geometry through repeated main, buy, trade, cancel, return paths.')
for n in range(1,49):
    inv=[(i%17)+1 if i<n else 0 for i in range(48)]
    for p in range((n+2)//3):it.check_page(after,inv,p)
for n in range(1,33):
    inv=[(((255,0,5,6,7,8)[i%6])<<8)|((i*3)%120+1) if i<n else 0xff00 for i in range(32)]
    for p in range((n+2)//3):et.check_page(after,inv,p)
print('PASS: 408 consumable trade and 187 equipment trade pages.')
it.check_regression(after)
print(report)
