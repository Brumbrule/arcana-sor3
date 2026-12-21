#!/usr/bin/env python3
"""Focused 65C816 model for actual emitted sale paths; no full SNES emulation."""
from build_shop_sell import *
import struct
class CPU:
    def __init__(self,rom,inv,page):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.s=[];self.a=self.x=self.y=0;self.c=self.z=False;self.writes=set();self.product=0
        for i,v in enumerate(inv):self.wr(0x1419+2*i,v)
        self.wr(0x103f,0);self.wr(0x09a3,8*page);self.writes.clear()
    def rd(self,p):
        if p==0x4216:return self.product
        assert 0<=p<=len(self.ram)-2,hex(p);return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):
        if p==0x4202:self.product=(v&255)*(v>>8);return
        assert 0<=p<=len(self.ram)-2,hex(p);struct.pack_into('<H',self.ram,p,v&65535);self.writes.update((p,p+1))
    def run(self,pc):
        def f(n):
            nonlocal pc
            v=int.from_bytes(read(self.rom,pc,n),'little');pc+=n;return v
        def nz(v):self.z=v==0;return v
        def cmp(v,b):self.c=v>=b;self.z=v==b
        def adc(v):
            n=self.a+v+int(self.c);self.c=n>65535;self.a=nz(n&65535)
        for _ in range(600):
            op=f(1)
            if op==0x4c:pc=0x830000|f(2)
            elif op==0x64:self.wr(f(1),0)
            elif op==0xac:self.y=nz(self.rd(f(2)))
            elif op==0xbe:self.x=nz(self.rd(f(2)+self.y))
            elif op==0xa0:self.y=nz(f(2))
            elif op==0xa9:self.a=nz(f(2))
            elif op==0xa5:self.a=nz(self.rd(f(1)))
            elif op==0xad:self.a=nz(self.rd(f(2)))
            elif op==0xbd:self.a=nz(self.rd(f(2)+self.x))
            elif op==0xbf:
                p=f(3)+self.x;self.a=nz(self.rd(p) if p<0x2000 else word(self.rom,p))
            elif op==0x29:self.a=nz(self.a&f(2))
            elif op==0x09:self.a=nz(self.a|f(2))
            elif op==0xc9:cmp(self.a,f(2))
            elif op==0xe0:cmp(self.x,f(2))
            elif op==0xc0:cmp(self.y,f(2))
            elif op in (0x90,0xb0,0xf0,0xd0,0x80):
                d=f(1)
                if {0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]:pc+=d if d<128 else d-256
            elif op==0xe6:p=f(1);self.wr(p,nz((self.rd(p)+1)&65535))
            elif op==0x1a:self.a=nz((self.a+1)&65535)
            elif op==0x3a:self.a=nz((self.a-1)&65535)
            elif op==0xeb:self.a=(self.a>>8)|((self.a&255)<<8);nz(self.a&255)
            elif op==0x18:self.c=False
            elif op==0x69:adc(f(2))
            elif op==0x79:adc(self.rd(f(2)+self.y))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=nz((2*self.a)&65535)
            elif op==0x4a:self.c=bool(self.a&1);self.a=nz(self.a>>1)
            elif op==0xaa:self.x=nz(self.a)
            elif op==0xda:self.s.append(self.x)
            elif op==0xfa:self.x=nz(self.s.pop())
            elif op==0x48:self.s.append(self.a)
            elif op==0x68:self.a=nz(self.s.pop())
            elif op==0x99:self.wr(f(2)+self.y,self.a)
            elif op==0x8d:self.wr(f(2),self.a)
            elif op==0xe8:self.x=nz((self.x+1)&65535)
            elif op==0xc8:self.y=nz((self.y+1)&65535)
            elif op==0x6b:assert not self.s;return self.a
            else:raise AssertionError((hex(pc-1),hex(op)))
        raise AssertionError('no RTL')
    def ptr(self,p):return int.from_bytes(self.ram[p:p+3],'little')

def check_page(rom,inv,p):
    cpu=CPU(rom,inv,p);original=bytes(cpu.ram);visible=inv[4*p:4*p+4];count=sum(bool(v&255) for v in visible)
    assert cpu.run(0x83DA8F)==(count+1 if count else 0)
    assert cpu.rd(0x1885)==1 and cpu.rd(0x1883)==(count+1 if count else 0)
    for i,v in enumerate(visible):
        ident=v&255;own=v>>8;name_ptr=0x880000|word(rom,NAME_TABLE+2*ident)
        assert cpu.ptr(NAME_BUF+4*i)==name_ptr and cpu.ram[NAME_BUF+4*i+3]==0
        assert cpu.ptr(OWNER_BUF+4*i)==0x05D625+8*(0 if own==255 else own+1)
        assert cpu.ptr(COLOR_BUF+4*i)==0x08CCD9
    for i in range(3):assert cpu.ptr(SEP_BUF+4*i)==(DASH if count>=i+2 else EMPTY)
    assert cpu.ram[0x1419:0x1459]==original[0x1419:0x1459]
    allowed={0,1,0x1883,0x1884,0x1885,0x1886}|set(range(NAME_BUF,NAME_BUF+28))|set(range(OWNER_BUF,OWNER_BUF+16))|set(range(COLOR_BUF,COLOR_BUF+16))
    assert cpu.writes<=allowed,(cpu.writes-allowed)
    return cpu

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    cases=offers=0
    for n in range(33):
        inv=[(((255,0,5,6,7,8)[i%6])<<8)|((i*3)%120+1) if i<n else 0xff00 for i in range(32)]
        for p in range(8):
            check_page(after,inv,p);cases+=1
        # Native wrap/skip-empty in $83DC0D/$83DC2A: unchanged except steps.
        if n:
            valid=list(range((n+3)//4));assert len(valid)<=8
            for p in valid:
                for d in (-1,1):
                    q=(p+d)%8
                    while not any(v&255 for v in inv[4*q:4*q+4]):q=(q+d)%8
                    assert q==valid[(valid.index(p)+d)%len(valid)]
    # Exercise every ID in each row, each page, and selected offer CPU path.
    for ident in range(1,COUNT):
        for i in range(32):
            inv=[0xff01]*32;inv[i]=0x0000|ident;p=i//4;row=i%4
            cpu=check_page(after,inv,p);cpu.wr(0x1885,row+1);cpu.writes.clear()
            result=cpu.run(0x83DCAB);assert cpu.rd(0x189f)==2*i
            assert cpu.ptr(OFFER_PTR)==0x880000|word(after,NAME_TABLE+2*ident)
            assert result==(1 if ident in (13,14) else 0)
            if not result:assert cpu.rd(0x16DB)==cpu.rd(0x18A1)==word(before,0x85DE86+2*ident)//2
            assert cpu.writes<=set(range(OFFER_PTR,OFFER_PTR+4))|{0x189f,0x18a0,0x16db,0x16dc,0x18a1,0x18a2}
            assert all(cpu.rd(0x1419+2*k)==v for k,v in enumerate(inv));offers+=1
    assert read(after,ROOT,len(root(before)))==root(before) and read(after,OFFER,len(offer()))==offer() and read(after,REFUSE,len(refuse()))==refuse()
    assert read(after,CURSOR,17)==bytes.fromhex('01 04 04 05 00 80 3c 01 80 58 01 80 74 01 80 90 01')
    assert read(after,OFFER_CURSOR,11)==bytes.fromhex('02 01 00 02 00 52 cd 00 85 cd 00')
    # Actual sale/updating money and unequipping, item sale, barter, buy,
    # stock, price table and shared name storage remain byte-identical.
    for a,n in [(0x83DD50,0x9b),(0x83C8A9,0x153),(0x83DB19,0xf4),(0x83DC5F,0x4c),(0x83DCF9,0x57),(0x83C17B,0x59d),(0x83D215,0x879),(0x88C2D8,70),(0x88E800,0x17FF),(0x85DE86,2*COUNT),(0x83E70C,29),(0x83E6A1,11)]:
        # D215..DA8D ends immediately before equipment sale loader.
        assert read(before,a,n)==read(after,a,n),hex(a)
    allowed={i for a,n,_ in rep['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    assert len(after)==len(before) and sum(after)&65535==word(after,0x80FFDE)
    print(f'PASS {cases} page/count cases; {offers} ID/slot sale selections; canonical name/owner pointers, conditional separators, price, prohibited IDs, bounded writes; original transaction code and other shop paths unchanged.')
    print(rep)
if __name__=='__main__':main()
