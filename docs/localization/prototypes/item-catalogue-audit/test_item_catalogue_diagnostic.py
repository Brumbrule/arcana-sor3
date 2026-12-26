#!/usr/bin/env python3
"""Exercise all migrated item-name consumers with the old table zero-filled."""
from build_item_catalogue_diagnostic import *
import itertools
base=Path(__file__).resolve().parent.parent
for p in ('battle-items','battle-magic','field-items','shop-items-trade','shop-items','item-acquisition'):
    sys.path.insert(0,str(base/p))
import test_battle_items as battle
import test_field_items as field
import test_shop_items as shop
import test_shop_items_trade as trade
import test_item_acquisition as chest

# Test16g expanded the separator; the older Test15/16 models need the current
# empty-string pointer. No other expected semantics are changed.
shop.EMPTY=trade.EMPTY=0x88C4AA

def verify(prior,patched,report):
    assert read(patched,START,360)==bytes(360)
    assert read(patched,GUARD,64)==read(prior,GUARD,64)
    assert read(patched,TABLE,476)==read(prior,TABLE,476)
    assert read(patched,shop.EMPTY,1)==b'\0'
    battle.check(prior,patched,report)
    field.verify(patched)
    # Highlight-before-selection preview uses this low-bank alias (Test17b).
    assert read(patched,0x8193B8,3)==bytes.fromhex('11 c9 08')
    trade.check_regression(patched)
    pages=restores=navigations=values=transactions=0;results=[0,0,0]
    for n in range(1,49):
        inv=[i%17+1 if i<n else 0 for i in range(48)]
        for p in range((n+2)//3):
            trade.check_page(patched,inv,p);pages+=1
            if p>0:
                c=trade.CPU(patched,inv,idx=3*p);c.wr(0x09a3,6*p);c.run(0x83D81A)
                assert c.rd(0x09a3)==6*(p-1) and c.rd(0x1885)==3*p-1 and c.rd(0x188d)==2;navigations+=1
            if 3*p+3<n:
                c=trade.CPU(patched,inv,idx=3*p+2);c.wr(0x09a3,6*p);c.run(0x83D832)
                assert c.rd(0x09a3)==6*(p+1) and c.rd(0x1885)==3*p+3 and c.rd(0x188d)==0;navigations+=1
        for i in range(n):
            c=trade.CPU(patched,inv);c.wr(0x18a1,i);c.wr(0x188b,0);c.wr(0x188f,0);c.run(trade.RESTORE)
            assert c.rd(0x09a3)==6*(i//3) and c.rd(0x1885)==i and c.rd(0x188d)==i%3
            assert c.rd(0x188b)==c.rd(0x188f)==0;restores+=1
    for ch in range(5):
        for ident in range(1,18):trade.check_value(patched,ch,ident);values+=1
    for old,slot in itertools.product(range(1,18),range(48)):
        inv=[11]*48;inv[slot]=old;ch=slot%5
        index=(old+slot)%word(patched,shop.NATIVE_STOCK_COUNT+2*ch)
        for coins in (0,500,65535):
            results[trade.check_trade(patched,inv,slot,ch,index,coins)]+=1;transactions+=1
    for ch in range(5):
        for index,old in itertools.product(range(word(patched,shop.NATIVE_STOCK_COUNT+2*ch)),range(1,18)):
            _,buy,q=trade.stock_price(patched,ch,index);v=word(patched,q+2*old)//2
            threshold=max(0,buy-v);slot=(old+index+ch)%48;inv=[11]*48;inv[slot]=old
            for coins in sorted({max(0,threshold-1),threshold,min(65535,threshold+1)}):
                results[trade.check_trade(patched,inv,slot,ch,index,coins)]+=1;transactions+=1
    print(f'PASS {pages} trade pages, {navigations} navigation, {restores} restores, {values} prices, {transactions} transactions {results}.')
    # The Test29 harness explicitly required the old item catalogue to remain
    # unchanged. Run its actual dispatch and invalid-ID cases independently
    # here, retaining all original semantic assertions without that constraint.
    results=[0,0]
    for ident,alias,dp in itertools.product(range(1,18),(0,0x800000),(0,0x1e00)):
        for n in range(25):
            inv=[1+i%17 if i<n else 0 for i in range(24)]+[0xbb00]*24
            results[chest.check(patched,inv,ident,alias,dp)]+=1
        for slot,empty in itertools.product(range(24),(0,0xff00)):
            inv=[1+i%17 for i in range(24)]+[0xbb00]*24;inv[slot]=empty
            results[chest.check(patched,inv,ident,alias,dp)]+=1
    invalid=0
    for ident,alias,dp in itertools.product((0,*range(18,256),0x100,0x7fff,0xffff),(0,0x800000),(0,0x1e00)):
        c=chest.CPU(patched,[0]*48,0,dp);c.a=ident
        assert c.run(chest.LOADER-alias,near=True)==ident and not c.stack
        assert c.read(chest.BUF)==word(patched,TABLE) and c.read(chest.BUF+2)==0x88
        assert c.lookups==[TABLE] and c.writes==set(range(chest.BUF,chest.BUF+4));invalid+=1
    print(f'PASS {sum(results)} chest dispatches ({results[1]} successes, {results[0]} full), {invalid} invalid/zero name cases.')
    assert word(patched,CHECKSUM)^word(patched,CHECKSUM+2)==65535
    assert sum(patched)&65535==word(patched,CHECKSUM+2)
    print(f'PASS {report["variant"]}: exact diff, unchanged guard and catalogue, correct checksum.')

if __name__=='__main__':
    for p in sys.argv[1:]:
        before=Path(p).read_bytes();mutated=bytearray(before);mutated[42]^=1
        for invalid in (before[:100],mutated):
            try:build(invalid)
            except AssertionError:pass
            else:raise AssertionError('Bad input accepted')
        after,report=build(before);verify(before,after,report)
