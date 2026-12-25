#!/usr/bin/env python3
"""Regression checks with actual game direct page ($1E00) and palette events."""
from build_shop_cards_polish import *
from test_shop_cards_wrap import CPU,Base,page_run,move,check_page
from test_shop_cards import purchase
import itertools

def check_event(rom,entry,command,palette,alias):
    # Model actual script jump / palette / displaced native call / resume
    # as in the previous consumable-shop palette regression tests.
    pc=entry-alias;calls=[];color=None
    for _ in range(4):
        code=read(rom,pc,1)[0]
        if code==0x1a:
            pc=(pc&0xff0000)|word(rom,pc+1)
        elif read(rom,pc,4)==GRAY[:4]:
            c=read(rom,pc,10);assert c==palette
            addr=int.from_bytes(c[4:7],'little');dest=0x420+2*c[7];n=word(rom,pc+8)
            assert dest==0x424 and n==2
            color=word(rom,addr);calls.append('palette');pc+=10
        else:
            assert read(rom,pc,len(command))==command;calls.append('native');pc+=len(command)
    assert pc==entry+len(command)-alias and calls==['palette','native']
    assert color==(0x4631 if palette==GRAY else 0x03ff)

def main():
    before=Path(sys.argv[1]).read_bytes();after,report=build(before)
    # Reproduce the actual Test27b bug. Real D=$1E00, absolute RAM $0000
    # holds unrelated content (not $E050). The old branch chooses two rows,
    # reads a nonexistent eighth stock entry and writes a ghost price.
    c=CPU(before,[0]*8,selection=6,page=12,row=0,dp=0x1e00)
    c.run(wrap.ENTRY)
    assert c.rw(0x1e00)==(wrap.CHOICES&65535)+12
    assert c.rw(wrap.SCRIPT_PTR)==(ROOT4&65535)
    assert any(p==wrap.CHOICES+14 for p,n in c.reads)
    ghost=c.rw(wrap.QTY+2)
    assert ghost==49066,ghost
    # Opposite polarity: unrelated absolute RAM $0000 happens to contain
    # E050 while actual page is 1. New code cannot be fooled by either case.
    c=CPU(after,[0]*8,selection=0,page=0,row=0,dp=0x1e00)
    c.wr(0,0xe050);c.writes.clear();c.run(wrap.ENTRY);check_page(c,0)
    assert c.rw(0)==0xe050
    pages=moves=roots=0
    for dp,alias,offset in itertools.product((0,0x1e00),(0,0x800000),range(0,0x20,2)):
        for idx,entry in [(0,wrap.ENTRY),(2,wrap.ENTRY),(4,wrap.ENTRY),(6,wrap.ENTRY),
          (1,wrap.NEXT),(3,wrap.NEXT),(5,wrap.NEXT),(2,wrap.PREV),(4,wrap.PREV),(6,wrap.PREV)]:
            page_run(after,idx,entry,alias,offset,dp);pages+=1
    for dp,idx,button,alias in itertools.product((0,0x1e00),range(7),(0x400,0x800),(0,0x800000)):
        move(after,idx,button,alias,dp);moves+=1
    for dp,event,idx,alias in itertools.product((0,0x1e00),(0x83C045,0x83C074,0x83C089),(0,2,4,6),(0,0x800000)):
        c=CPU(after,[0]*8,selection=idx,page=4*(idx//2),row=idx%2,dp=dp)
        c.run(wrap.ENTRY-alias);c.event=b'\0'+read(after,event+3,4);c.wr(dp+0x10,0)
        renderer_addr=int.from_bytes(read(after,event,3),'little')
        assert renderer_addr in (wrap.RENDER,wrap.RENDER&0x7fffff)
        assert c.run(renderer_addr)==1 and c.rw(dp+0x10)==4
        assert c.rw(dp)==((ROOT3 if idx==6 else ROOT4)&65535) and c.rw(dp+2)==0x88
        roots+=1
    for a,command,palette in HOOKS:
        for alias in (0,0x800000):check_event(after,a,command,palette,alias)
    # Exact visible script shape: no divider or second name/price on final
    # page, same row commands, white after gray, no additional parser nesting.
    assert read(after,ROOT4,len(root(2)))==root(2)
    assert read(after,ROOT3,len(root(1)))==root(1)
    assert root(2).count(NEW_DASHES)==1 and b'-' not in root(1)
    assert root(2).count(wrap.row(0))==root(2).count(wrap.row(1))==1
    assert root(1).count(wrap.row(0))==1 and wrap.row(1) not in root(1)
    assert bytes([1,0,wrap.SEPARATOR_Y,6,0x0e])+NEW_DASHES+b'\x06\x0d' in root(2)
    # Native price and purchase logic is unchanged. Rerun prior complete
    # purchase/description matrix, including full inventory and low funds.
    results=[0,0,0];desc=0
    for idx,alias in itertools.product(range(7),(0,0x800000)):
        ident=wrap.IDS[idx];price=word(after,wrap.PRICES+2*ident);other=(ident%7)+1
        c=Base(after,[0]*8,selection=idx);assert c.run(wrap.DESC-alias)==0
        assert c.desc==word(before,0x87975B+2*ident)|(word(before,0x87976D+2*ident)<<16);desc+=1
        stocks=[[0x900|other]*8,[0x900|ident]*8,[0]*8]
        for rownum in range(8):
            for qty in range(1,10):
                v=[0x900|other]*8;v[rownum]=qty*256|ident;stocks.append(v)
            v=[0x900|ident]*8;v[rownum]=0;stocks.append(v)
            v=[0x900|other]*8;v[0]=0;v[rownum]=0x800|ident;stocks.append(v)
        for v,coins in itertools.product(stocks,(0,price-1,price,price+1,65535)):results[purchase(after,idx,v,coins,alias)]+=1
    assert word(after,0x80ffdc)^word(after,0x80ffde)==65535 and sum(after)&65535==word(after,0x80ffde)
    print(f'REPRODUCED Test27b ghost price {ghost} with D=$1E00; corrected Test27c selects one row and ignores unrelated absolute RAM.')
    print(f'PASS {pages} page/loader runs; {moves} directional inputs; {roots} event root selections; 8 palette event paths; {desc} descriptions; {sum(results)} native purchase executions, success/broke/full {results}.')
    print(report)
if __name__=='__main__':main()
