#!/usr/bin/env python3
"""Narrow CPU/parser models of emitted equipment-buy path; not SNES emulation."""
from build_shop_buy import *
import struct

def simulate_page(rom,stock,page):
    # Starts at actual patched name-lookup entry. DBR=83, DP $00 is native
    # table address; Y=0,2. Emulate emitted helper and original pricing loop.
    ram=bytearray(b'\xa7'*0x2000);stack=[]
    a=x=y=0;c=False;pc=0x83D267
    dp0=(stock+4*page)&0xffff
    def fetch(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little');pc+=n;return v
    def store(p,v):struct.pack_into('<H',ram,p,v)
    for _ in range(120):
        if pc==0x83D294:break
        op=fetch(1)
        if op==0x4c:pc=0x830000|fetch(2)
        elif op==0x98:a=y
        elif op==0x0a:a=(a*2)&65535
        elif op==0xaa:x=a
        elif op==0xda:stack.append(x)
        elif op==0xfa:x=stack.pop()
        elif op==0xb1:
            assert fetch(1)==0;a=word(rom,0x830000|((dp0+y)&65535))
        elif op==0xc9:c=a>=fetch(2)
        elif op==0xa9:a=fetch(2)
        elif op==0x90:
            d=fetch(1)
            if not c:pc+=d if d<128 else d-256
        elif op==0xbf:a=word(rom,fetch(3)+x)
        elif op==0x9d:store(fetch(2)+x,a)
        elif op==0x99:store(fetch(2)+y,a)
        elif op==0xc8:y+=1
        elif op==0xc0:c=y>=fetch(2)
        else:raise AssertionError((hex(pc),hex(op)))
    else:raise AssertionError('no loop exit')
    assert y==4 and not stack
    for i in range(2):
        ident=word(rom,stock+4*page+2*i)
        ptr=int.from_bytes(ram[0x15AF+4*i:0x15B2+4*i],'little')
        assert ptr==0x880000|word(rom,NAME_TABLE+2*ident)
        assert int.from_bytes(ram[0x16DB+2*i:0x16DD+2*i],'little')==word(rom,PRICES+ident*2)
    assert ram[0x15B7:0x15BF]==b'\xa7'*8 and ram[0x16DF:0x16E3]==b'\xa7'*4
    return ram

def render(rom,ram):
    # Check actual root opcodes, coordinates and line budgets.
    r=read(rom,SCRIPT,len(root()));assert r[:7]==b'\x10'+u24(0x88CCBA)+b'\x1c\x02\x14'
    p=7
    for i in range(2):
        assert r[p:p+4]==b'\x01'+bytes([NAME_X,NAME_Y[i]])+b'\x14'
        a=int.from_bytes(r[p+4:p+7],'little');assert a==0x15AF+4*i
        ptr=int.from_bytes(ram[a:a+3],'little')
        s=rom[off(ptr):rom.index(0,off(ptr))]
        for j,L in enumerate(s.split(b'\r')):
            assert NAME_X+width(rom,L)<=124 and NAME_Y[i]+14*j<PRICE_Y[i]
        p+=7
        assert r[p:p+5]==b'\x01'+bytes([PRICE_X,PRICE_Y[i],0x11,0x04])
        a=int.from_bytes(r[p+5:p+8],'little');assert a==0x16DB+2*i
        price=int.from_bytes(ram[a:a+2],'little')
        assert PRICE_X+width(rom,str(price).encode()+b'GP')<=124
        assert r[p+8:p+10]==b'GP'
        p+=10
    assert r[p:]==b'\x10'+u24(0x88CCE3)+b'\0'
    assert PRICE_Y[1]+14<=120

def navigation(rom,n):
    cfg=read(rom,CURSOR,11);assert cfg[:5]==bytes([1,2,4,2,0])
    rows=cfg[1];assert rows==2
    back=word(rom,0x83D21D);last=word(rom,0x83D223);forward=word(rom,0x83D235)
    # Native generic checker returns page events exactly at row boundary;
    # purchase/description use absolute index. Check full ascending and descending path.
    index=local=offset=0
    for k in range(n):
        assert (offset//2+local,index)==(k,k)
        if k+1<n:
            if local==rows-1:offset+=forward;local=0
            else:local+=1
            index+=1
    assert index==n-1
    for k in reversed(range(n)):
        assert (offset//2+local,index)==(k,k)
        if k:
            if local==0:offset-=back;local=last
            else:local-=1
            index-=1
    # Event cancel/failed-purchase helper and trade-cancel mask parity.
    r=read(rom,RESTORE,30);page_mask=int.from_bytes(r[15:17],'little');row_mask=int.from_bytes(r[24:26],'little')
    assert page_mask==word(rom,0x83DA33)==0xFFFE and row_mask==word(rom,0x83DA07)==1
    for k in range(n):
        assert ((k&page_mask)*2)//2+(k&row_mask)==k
        assert cfg[6+(k&row_mask)*3]==0x20+0x36*(k&row_mask)

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    assert len(after)==len(before) and sha(after)==rep['sha256']
    count=0;pages=0
    for ch in range(5):
        stock=0x830000|word(after,SHOP_TABLE+2*ch);n=word(after,SHOP_SIZES+2*ch)
        navigation(after,n)
        for page in range(n//2):
            render(after,simulate_page(after,stock,page));pages+=1
        count+=n
    # Unchanged transaction logic, base shared item and seller routines,
    # original stock tables, prices, reserved debug fixture and Test11 pool.
    for a,n in [(0x83D531,0x55),(0x83D585,0x51),(0x83D5FE,0x158),
                (0x83D385,0x14C),(0x83D2D1,0xB4),(0x83DA3A,0x55),
                (0x83DA8F,0x21A),(0x83E6CD,17),(0x88DF61,78),
                (0x88E800,0x17FF),(0x85DE86,2*COUNT)]:
        assert read(before,a,n)==read(after,a,n),hex(a)
    for a in (0x83C43D,0x83C4E9,0x83C562,0x83C4ED,0x83C566):
        assert read(before,a,3)==read(after,a,3)
    allowed={i for s,n,_ in rep['changes'] for i in range(off(s),off(s)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    assert sum(after)&65535==word(after,0x80FFDE)
    print(f'PASS: {pages} pages; {count} stock entries; forward/back and return masks; native price loop and name pointer; unchanged transaction/other shop bytes.')
    print(rep)
if __name__=='__main__':main()
