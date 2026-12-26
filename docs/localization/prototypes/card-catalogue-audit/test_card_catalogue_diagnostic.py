#!/usr/bin/env python3
"""Regression of all five migrated paths with the retired table zero-filled.
Runs bounded instruction harnesses, not a full SNES emulator."""
from build_card_catalogue_diagnostic import *
import itertools
base=Path(__file__).resolve().parent.parent
for p in ('battle-cards','field-cards','card-acquisition','shop-cards-wrap','shop-cards-polish','shop-cards'):
    sys.path.insert(0,str(base/p))
import test_battle_cards as battle
import test_field_cards as field
import test_card_acquisition as acquisition
from test_shop_cards_wrap import page_run,move,CPU,Base
from test_shop_cards import purchase
from build_shop_cards_footer import wrap,ROOT3,ROOT4

def main():
    before=Path(sys.argv[1]).read_bytes()
    after,report=build(before)
    assert read(after,START,SIZE+1)==bytes(SIZE+1)
    battle.verify(before,after,report)
    field.verify(before,after,report)
    acquisition.verify(before,after,{**report,'fixture':False})
    n=m=roots=desc=0
    for dp,alias,offset in itertools.product((0,0x1e00),(0,0x800000),range(0,0x20,2)):
        for idx,entry in [(0,wrap.ENTRY),(2,wrap.ENTRY),(4,wrap.ENTRY),(6,wrap.ENTRY),(1,wrap.NEXT),(3,wrap.NEXT),(5,wrap.NEXT),(2,wrap.PREV),(4,wrap.PREV),(6,wrap.PREV)]:
            page_run(after,idx,entry,alias,offset,dp);n+=1
    for dp,idx,button,alias in itertools.product((0,0x1e00),range(7),(0x400,0x800),(0,0x800000)):
        move(after,idx,button,alias,dp);m+=1
    for dp,event,idx,alias in itertools.product((0,0x1e00),(0x83C045,0x83C074,0x83C089),(0,2,4,6),(0,0x800000)):
        c=CPU(after,[0]*8,selection=idx,page=4*(idx//2),row=idx%2,dp=dp)
        c.run(wrap.ENTRY-alias);c.event=b'\0'+read(after,event+3,4);c.wr(dp+0x10,0)
        renderer_addr=int.from_bytes(read(after,event,3),'little')
        assert c.run(renderer_addr)==1 and c.rw(dp+0x10)==4
        assert c.rw(dp)==((ROOT3 if idx==6 else ROOT4)&65535) and c.rw(dp+2)==0x88
        roots+=1
    results=[0,0,0]
    for idx,alias in itertools.product(range(7),(0,0x800000)):
        ident=wrap.IDS[idx];price=wrap.word(after,wrap.PRICES+2*ident);other=(ident%7)+1
        c=Base(after,[0]*8,selection=idx);assert c.run(wrap.DESC-alias)==0
        assert c.desc==wrap.word(before,0x87975B+2*ident)|(wrap.word(before,0x87976D+2*ident)<<16);desc+=1
        stocks=[[0x900|other]*8,[0x900|ident]*8,[0]*8]
        for rownum in range(8):
            for qty in range(1,10):
                v=[0x900|other]*8;v[rownum]=qty*256|ident;stocks.append(v)
            v=[0x900|ident]*8;v[rownum]=0;stocks.append(v)
            v=[0x900|other]*8;v[0]=0;v[rownum]=0x800|ident;stocks.append(v)
        for v,coins in itertools.product(stocks,(0,price-1,price,price+1,65535)):results[purchase(after,idx,v,coins,alias)]+=1
    print(f'PASS: shop: {n} loader/transition runs, {m} directional inputs, {roots} root handoffs, {desc} descriptions, {sum(results)} purchase runs {results}.')
if __name__=='__main__':main()
