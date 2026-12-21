#!/usr/bin/env python3
"""Focused 65C816 model. Executes list, pager, price footer, restore and transaction; graphics calls not emulated."""
from build_shop_items_trade import *
import test_shop_items as prev
from test_shop_items import CPU


def pointer(rom,ident):return 0x880000|word(rom,TABLE+2*ident)
def stock_price(rom,ch,index):
    p=0x830000|word(rom,items.NATIVE_STOCK+2*ch);q=0x830000|word(rom,items.NATIVE_PRICE+2*ch)
    ident=word(rom,p+2*index);return ident,word(rom,q+2*ident),q

def check_page(rom,inv,p):
    count=max(i+1 for i,v in enumerate(inv) if v);c=CPU(rom,inv);c.wr(0x09a3,6*p);c.writes.clear()
    assert c.run(0x83D845)==1 and c.rd(0x1883)==count and c.ptr(0)==(ROOT&0x7fffff)
    for i in range(3):
        idx=3*p+i;ident=inv[idx] if idx<len(inv) else 0
        assert c.ptr(NAME_BUF+4*i)==pointer(rom,ident),(p,i,ident)
    for i in range(2):assert c.ptr(SEP_BUF+4*i)==(DASH if count>=3*p+i+2 else EMPTY)
    allowed=set(range(0,4))|{0x29,0x2a,0x39,0x3a,0x1883,0x1884}|set(range(NAME_BUF,NAME_BUF+20))
    assert c.writes<=allowed,(c.writes-allowed)
    assert [c.rd(0x13b9+2*i) for i in range(48)]==inv
    return c

def check_value(rom,ch,ident):
    # Start at the native price-only tail after the description renderer.
    c=CPU(rom,[0]*48);c.wr(0x1573,ch);c.wr(4,2*ident);c.writes.clear()
    assert c.run(0x83D970)==1
    p=0x830000|word(rom,items.NATIVE_PRICE+2*ch)
    assert c.rd(0x16DB)==word(rom,p+2*ident)//2
    assert c.ptr(0)==0x08CD00
    assert c.writes<=set(range(0,4))|{0x16DB,0x16DC}
    return c.rd(0x16DB)

def check_trade(rom,inv,slot,ch,index,coins):
    old=inv[slot];new,buy,table=stock_price(rom,ch,index);value=word(rom,table+2*old)//2
    c=CPU(rom,inv,idx=slot);c.wr(0x1573,ch);c.wr(0x189f,index);c.wr(0x1559,coins);c.writes.clear()
    result=c.run(0x83D6D0);expected=2 if old==17 else 1 if coins+value<buy else 0
    assert result==expected,(ch,slot,old,new,coins,value,buy,result,expected)
    if expected:
        assert c.rd(0x1559)==coins and [c.rd(0x13b9+2*i) for i in range(48)]==inv
        assert c.writes<=set(range(0,10))
    else:
        assert c.rd(0x1559)==min(65535,coins+value-buy)
        assert c.rd(0x13b9+2*slot)==new and all(c.rd(0x13b9+2*i)==v for i,v in enumerate(inv) if i!=slot)
        assert c.ptr(NAME_BUF)==pointer(rom,old)
        assert c.writes<=set(range(0,10))|{0x1559,0x155A,0x13b9+2*slot,0x13ba+2*slot}|set(range(NAME_BUF,NAME_BUF+4))
    return result

def check_regression(rom):
    # Run previous Test15 stock/purchase/sale code on the corrected image.
    counts=[0,0,0]
    for ch in range(5):
        n=word(rom,items.NATIVE_STOCK_COUNT+2*ch)
        for p in range((n+1)//2):prev.check_buy_page(rom,ch,p);counts[0]+=1
        for i in range(n):
            for coins in (0,500,65535):
                for nitems in (0,1,23,24):prev.check_purchase(rom,ch,i,coins,nitems);counts[1]+=1
            c=CPU(rom,[0]*48);c.wr(0x189f,i);c.run(0x83DA3A)
            assert c.rd(0x09a3)==4*(i//2) and c.rd(0x07ab)==(0x2e if i%2==0 else 0x64)
    for n in range(25):
        inv=[i%17+1 for i in range(n)]+[0]*(48-n)
        for p in range(12):prev.check_sale_page(rom,inv,p)
    for ch in range(5):
        for ident in range(1,COUNT):
            for slot in range(24):
                inv=[11]*24+[0]*24;inv[slot]=ident
                for coins in (0,65535):prev.check_sale(rom,inv,slot,ch,coins);counts[2]+=1
    print('PASS: Test15 regression: %d purchase pages; %d purchases; %d sales/offers; 300 sale pages; 50 buy restores.'%tuple(counts))

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    pages=restores=navigations=values=transactions=0;results=[0,0,0]
    # Native trade reads all 48 packed inventory slots, even though regular
    # cash purchases cap at 24. Cover the full native range without widening it.
    for n in range(1,49):
        inv=[(i%17)+1 if i<n else 0 for i in range(48)]
        for p in range((n+2)//3):
            check_page(after,inv,p);pages+=1
            if p>0:
                c=CPU(after,inv,idx=3*p);c.wr(0x09a3,6*p);c.run(0x83D81A)
                assert c.rd(0x09a3)==6*(p-1) and c.rd(0x1885)==3*p-1 and c.rd(0x188d)==2;navigations+=1
            if 3*p+3<n:
                c=CPU(after,inv,idx=3*p+2);c.wr(0x09a3,6*p);c.run(0x83D832)
                assert c.rd(0x09a3)==6*(p+1) and c.rd(0x1885)==3*p+3 and c.rd(0x188d)==0;navigations+=1
        for i in range(n):
            c=CPU(after,inv);c.wr(0x18a1,i);c.wr(0x188b,0);c.wr(0x188f,0);c.run(RESTORE)
            assert c.rd(0x09a3)==6*(i//3) and c.rd(0x1885)==i and c.rd(0x188d)==i%3
            assert c.rd(0x188b)==c.rd(0x188f)==0;restores+=1
    for ch in range(5):
        for i in range(1,COUNT):check_value(after,ch,i);values+=1
    # Every old ID and inventory position, varied stock/chapter/cash.
    for old in range(1,COUNT):
        for slot in range(48):
            inv=[11]*48;inv[slot]=old;ch=slot%5;n=word(after,items.NATIVE_STOCK_COUNT+2*ch);index=(old+slot)%n
            for coins in (0,500,65535):result=check_trade(after,inv,slot,ch,index,coins);results[result]+=1;transactions+=1
    # Every old ID, every stock entry, exact cash threshold + adjacent values;
    # include full inventory and first/last positions as well as overpayment.
    for ch in range(5):
        n=word(after,items.NATIVE_STOCK_COUNT+2*ch)
        for index in range(n):
            for old in range(1,COUNT):
                new,buy,q=stock_price(after,ch,index);value=word(after,q+2*old)//2;threshold=max(0,buy-value)
                slot=(old+index+ch)%48;inv=[11]*48;inv[slot]=old
                for coins in sorted({max(0,threshold-1),threshold,min(65535,threshold+1)}):
                    result=check_trade(after,inv,slot,ch,index,coins);results[result]+=1;transactions+=1
    assert read(after,ROOT,len(root()))==root()
    for a in (0x83C595,0x83C64C,0x83C684):assert read(after,a,3)==event_ptr(CURSOR)
    for a in (0x83C650,0x83C688):assert read(after,a,3)==event_ptr(RESTORE)
    assert read(after,0x83F806,10)==bytes.fromhex('07 40 a1 00 90 95 0d 02 02 00')
    assert read(after,0x83C6B6,10)==bytes.fromhex('07 40 a1 00 8e 95 0d 02 02 00')
    allowed={i for a,n,_ in rep['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    print(f'PASS: {pages} pages, {navigations} page transitions, {restores} selected-index restores, {values} trade-value computations, {transactions} native transactions (successful/insufficient/prohibited={results}).')
    check_regression(after)
    print(rep)
if __name__=='__main__':main()
