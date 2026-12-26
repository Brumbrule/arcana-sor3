#!/usr/bin/env python3
"""Check footer geometry, the restored DMA sentinel and relocated loader."""
import itertools
from build_shop_cards_footer import *
from test_shop_cards_wrap import page_run,move,CPU,Base,check_page
from test_shop_cards import purchase
from build_shop_cards_polish import HOOKS
from test_shop_cards_polish import check_event

def blank():
    return {(x,y):'decor' for y in range(2,19) for x in range(32)}
def rect(rom,t,a):
    for xy in footprint(read(rom,a,7)):t[xy]='black'
def restore(rom,t):
    for mode,c,src,dst in parse_dma(read(rom,NEW_RESTORE,17)):
        for p in range(dst-0x400,dst-0x400+c//2):t[p%32,p//32]='black' if mode==1 else 'decor'
def expect(t,list_on):
    for x in range(3,12):
        assert all(t[x,y]==('black' if list_on else 'decor') for y in range(2,15))
        assert t[x,15]=='decor'
    assert all(t[x,y]=='black' for x in range(32) for y in range(16,19))

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    assert read(before,NEW_RESTORE+16,1)==b'\xf4'
    assert read(after,NEW_RESTORE+16,1)==b'\xff'
    # Previously validated shop DMA callers still reference the exact
    # restored descriptor, including all eight buy/return paths.
    for a in (0x83C1F7,0x83C287,0x83C36E,0x83C3FD,0x83C496,0x83C52A,0x83C608,0x83C69A):
        assert read(before,a,3)==read(after,a,3)==ptr(NEW_RESTORE&0x7fffff)
    for _ in range(10):
        t=blank();rect(after,t,NEW_FOOTER);expect(t,False)
        rect(after,t,NEW_LIST);expect(t,True)
        # Page changes and successful purchases leave the backdrop intact.
        for _ in range(8):expect(t,True)
        restore(after,t);expect(t,False)
        # Mending has a distinct native list rectangle.
        rect(after,t,0x83E77C);assert all(t[x,y]=='black' for x in range(32) for y in range(16,19))
        restore(after,t);expect(t,False)
    n=m=roots=0
    for dp,alias,offset in itertools.product((0,0x1e00),(0,0x800000),range(0,0x20,2)):
        for idx,entry in [(0,wrap.ENTRY),(2,wrap.ENTRY),(4,wrap.ENTRY),(6,wrap.ENTRY),
          (1,wrap.NEXT),(3,wrap.NEXT),(5,wrap.NEXT),(2,wrap.PREV),(4,wrap.PREV),(6,wrap.PREV)]:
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
    for a,command,palette in HOOKS:
        if a==0x83C097:command=command[:4]+ptr(NEW_RESTORE)
        for alias in (0,0x800000):check_event(after,a,command,palette,alias)
    results=[0,0,0];desc=0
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
    print(f'PASS 10 footer cycles, 8 existing restore callers, {n} loader/transition runs, {m} directional inputs, {roots} root handoffs, 8 palette events, {desc} descriptions, {sum(results)} purchase runs {results}.')
    print(rep)
if __name__=='__main__':main()
