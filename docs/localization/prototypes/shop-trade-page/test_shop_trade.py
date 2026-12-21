#!/usr/bin/env python3
"""Focused 65C816 model. Executes patched list, navigation and trade transaction; not full emulator."""
from build_shop_trade import *
import struct
class CPU:
    def __init__(self,rom,inv,idx=0,page=0):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.s=[];self.a=self.x=self.y=0;self.c=self.z=self.n=False;self.writes=set();self.product=self.dividend=self.quot=self.rem=0;self.x8=False
        for i,v in enumerate(inv):self.wr(0x1419+2*i,v)
        self.wr(0x103f,0);self.wr(0x09a3,6*page);self.wr(0x1885,idx);self.wr(0x188d,idx%3);self.writes.clear()
    def rd(self,p):
        if p==0x4216:return self.rem if self.dividend is not None and getattr(self,'division',False) else self.product
        if p==0x4214:return self.quot
        assert 0<=p<=len(self.ram)-2,hex(p);return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v,n=2):
        if p==0x4202:self.product=(v&255)*(v>>8);self.division=False;return
        if p==0x4204:self.dividend=v;return
        if p==0x4206:self.quot,self.rem=divmod(self.dividend,v&255);self.division=True;return
        assert 0<=p<=len(self.ram)-n,hex(p);self.ram[p:p+n]=(v&((1<<(8*n))-1)).to_bytes(n,'little');self.writes.update(range(p,p+n))
    def ptr(self,p):return int.from_bytes(self.ram[p:p+3],'little')
    def long(self,p):return self.rd(p) if p<0x2000 else word(self.rom,p)
    def run(self,pc):
        def f(n):
            nonlocal pc
            v=int.from_bytes(read(self.rom,pc,n),'little');pc+=n;return v
        def nz(v):self.z=v==0;self.n=bool(v&0x8000);return v
        def cmp(v,b):self.c=v>=b;nz((v-b)&65535)
        def adc(v):
            n=self.a+v+int(self.c);self.c=n>65535;self.a=nz(n&65535)
        def sbc(v):
            n=self.a-v-(not self.c);self.c=n>=0;self.a=nz(n&65535)
        for _ in range(1600):
            op=f(1)
            if op==0x4c:pc=0x830000|f(2)
            elif op==0x5c:assert f(3)==0x80A688 and not self.s;return self.a
            elif op==0x9c:self.wr(f(2),0)
            elif op==0x64:self.wr(f(1),0)
            elif op==0xac:self.y=nz(self.rd(f(2)))
            elif op==0xae:self.x=nz(self.rd(f(2)))
            elif op==0xbe:self.x=nz(self.rd(f(2)+self.y))
            elif op==0xa0:self.y=nz(f(1 if self.x8 else 2))
            elif op==0xa2:self.x=nz(f(1 if self.x8 else 2))
            elif op==0xa9:self.a=nz(f(2))
            elif op==0xa5:self.a=nz(self.rd(f(1)))
            elif op==0xa6:self.x=nz(self.rd(f(1)))
            elif op==0xad:self.a=nz(self.rd(f(2)))
            elif op==0xbd:self.a=nz(self.rd(f(2)+self.x))
            elif op==0xbf:self.a=nz(self.long(f(3)+self.x))
            elif op==0xb7:self.a=nz(self.long(self.ptr(f(1))+self.y))
            elif op==0x29:self.a=nz(self.a&f(2))
            elif op==0x09:self.a=nz(self.a|f(2))
            elif op==0xc9:cmp(self.a,f(2))
            elif op==0xc5:cmp(self.a,self.rd(f(1)))
            elif op==0xd9:cmp(self.a,self.rd(f(2)+self.y))
            elif op==0xe0:cmp(self.x,f(2))
            elif op==0xc0:cmp(self.y,f(2))
            elif op in (0x90,0xb0,0xf0,0xd0,0x80,0x10,0x30):
                d=f(1)
                if {0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x80:True,0x10:not self.n,0x30:self.n}[op]:pc+=d if d<128 else d-256
            elif op==0xe6:p=f(1);self.wr(p,nz((self.rd(p)+1)&65535))
            elif op==0xee:p=f(2);self.wr(p,nz((self.rd(p)+1)&65535))
            elif op==0xce:p=f(2);self.wr(p,nz((self.rd(p)-1)&65535))
            elif op==0x1a:self.a=nz((self.a+1)&65535)
            elif op==0x3a:self.a=nz((self.a-1)&65535)
            elif op==0xeb:self.a=(self.a>>8)|((self.a&255)<<8);nz(self.a&255)
            elif op==0x18:self.c=False
            elif op==0x38:self.c=True
            elif op==0x69:adc(f(2))
            elif op==0x6d:adc(self.rd(f(2)))
            elif op==0xe9:sbc(f(2))
            elif op==0xff:sbc(self.long(f(3)+self.x))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=nz((2*self.a)&65535)
            elif op==0x4a:self.c=bool(self.a&1);self.a=nz(self.a>>1)
            elif op==0xaa:self.x=nz(self.a)
            elif op==0x8a:self.a=nz(self.x)
            elif op==0xa8:self.y=nz(self.a)
            elif op==0xda:self.s.append(self.x)
            elif op==0xfa:self.x=nz(self.s.pop())
            elif op==0x48:self.s.append(self.a)
            elif op==0x68:self.a=nz(self.s.pop())
            elif op==0x85:self.wr(f(1),self.a)
            elif op==0x99:self.wr(f(2)+self.y,self.a)
            elif op==0x9d:self.wr(f(2)+self.x,self.a)
            elif op==0x8d:self.wr(f(2),self.a)
            elif op==0x8e:self.wr(f(2),self.x)
            elif op==0x8c:self.wr(f(2),self.y,1 if self.x8 else 2)
            elif op==0xe8:self.x=nz((self.x+1)&65535)
            elif op==0xca:self.x=nz((self.x-1)&65535)
            elif op==0xc8:self.y=nz((self.y+1)&65535)
            elif op==0x88:self.y=nz((self.y-1)&65535)
            elif op==0xe2:assert f(1)==0x10;self.x8=True;self.x&=255;self.y&=255
            elif op==0xc2:assert f(1)==0x10;self.x8=False
            elif op==0x6b:assert not self.s;return self.a
            else:raise AssertionError((hex(pc-1),hex(op)))
        raise AssertionError('no return')

def check_page(rom,inv,p):
    count=sum(bool(v&255) for v in inv);cpu=CPU(rom,inv,idx=min(3*p,count-1),page=p)
    assert cpu.run(0x83D781)==1 and cpu.rd(0x1883)==count and cpu.ptr(0)==(ROOT&0x7fffff)
    for i in range(3):
        v=inv[3*p+i] if 3*p+i<32 else 0xff00;ident=v&255;own=v>>8
        assert cpu.ptr(NAME_BUF+4*i)==0x880000|word(rom,NAME_TABLE+2*ident),(p,i)
        assert cpu.ptr(OWNER_BUF+4*i)==0x05D625+8*(0 if own==255 else own+1)
    for i in range(2):assert cpu.ptr(SEP_BUF+4*i)==(sell.DASH if count>=3*p+i+2 else sell.EMPTY)
    allowed=set(range(0,4))|{0x29,0x2a,0x39,0x3a,0x1883,0x1884}|set(range(NAME_BUF,NAME_BUF+20))|set(range(OWNER_BUF,OWNER_BUF+12))
    assert cpu.writes<=allowed,(cpu.writes-allowed)
    assert [cpu.rd(0x1419+2*i) for i in range(32)]==inv
    return cpu

def check_transaction(rom,inv,slot,ch,new,coins,owner):
    cpu=CPU(rom,inv,idx=slot,page=slot//3);cpu.wr(0x1573,ch);cpu.wr(0x189f,new);cpu.wr(0x1559,coins)
    # Four native party ID entries and all 12 equipment fields initialized.
    for i,b in enumerate((0,5,6,8)):cpu.wr(0x155b+2*i,b)
    for i in range(4):
        for b in (0x1283,0x129b,0x12b3,0x12cb):cpu.wr(b+2*i,0x55)
    cpu.writes.clear();old=inv[slot]&255;stock=0x830000|word(rom,0x83D2DB+2*ch);newid=word(rom,stock+2*new)
    buy=word(rom,0x85DE86+2*newid);sellval=word(rom,0x85DE86+2*old)//2
    result=cpu.run(0x83D5FE)
    expect=2 if old in (13,14) else 1 if coins+sellval<buy else 0
    assert result==expect,(old,newid,coins,sellval,buy,result,expect)
    if expect:
        assert cpu.rd(0x1559)==coins and [cpu.rd(0x1419+2*i) for i in range(32)]==inv
    else:
        assert cpu.rd(0x1559)==min(65535,coins+sellval-buy)
        assert cpu.rd(0x1419+2*slot)==0xff00|newid
        assert all(cpu.rd(0x1419+2*i)==v for i,v in enumerate(inv) if i!=slot)
        assert cpu.ptr(OWNER_BUF)==0x880000|word(rom,NAME_TABLE+2*old)
        field=(0x1283 if old<0x29 else 0x129b if old<0x51 else 0x12b3 if old<0x65 else 0x12cb)
        for i,b in enumerate((0,5,6,8)):
            for f in (0x1283,0x129b,0x12b3,0x12cb):assert cpu.rd(f+2*i)==(0 if owner==b and f==field else 0x55),(i,hex(f),old,owner)
    return result

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    pages=restores=transactions=0; results=[0,0,0]
    for n in range(1,33):
        inv=[(((255,0,5,6,7,8)[i%6])<<8)|((i*3)%120+1) if i<n else 0xff00 for i in range(32)]
        for p in range((n+2)//3):
            check_page(after,inv,p);pages+=1
            if p>0:
                c=CPU(after,inv,3*p,p);c.run(0x83D756);assert c.rd(0x09a3)==6*(p-1) and c.rd(0x1885)==3*p-1 and c.rd(0x188d)==2
            if 3*p+3<n:
                c=CPU(after,inv,3*p+2,p);c.run(0x83D76E);assert c.rd(0x09a3)==6*(p+1) and c.rd(0x1885)==3*p+3 and c.rd(0x188d)==0
        for i in range(n):
            c=CPU(after,inv);c.wr(0x18a1,i);c.run(0x83D9A3)
            assert c.rd(0x09a3)==6*(i//3) and c.rd(0x1885)==i and c.rd(0x188d)==i%3;restores+=1
    # Every name ID and inventory slot; vary chapter, purchase stock, cash, owner.
    for ident in range(1,COUNT):
        for slot in range(32):
            owner=(255,0,5,6,8)[slot%5];inv=[0xff01]*32;inv[slot]=(owner<<8)|ident
            ch=slot%5;n=word(after,0x83D2D1+2*ch);new=(slot+ident)%n
            for coins in (0,500,65535):
                result=check_transaction(after,inv,slot,ch,new,coins,owner);results[result]+=1;transactions+=1
    assert read(after,ROOT,len(root()))==root() and read(after,SUCCESS,len(success()))==success()
    assert read(after,CURSOR,14)==bytes.fromhex('01 03 04 03 00 80 31 01 80 4d 01 80 69 01')
    # No changes to original transaction price and cleanup; instruction
    # D670-D686 bypass is display-only, all other paths remain intact.
    for a,n in [(0x83D5FE,0x72),(0x83D687,0x49),(0x83D6D0,0x86),(0x83D81A,0x189),(0x83D9D0,0x33),(0x83DA03,0x8C),(0x83DA8F,0x2BC),(0x83D531,0xCD),(0x83D215,0x170),(0x83C430,0x5d0),(0x85DE86,2*COUNT),(0x88DE5E,0xE5),(0x88E800,0x17FF)]:
        assert read(before,a,n)==read(after,a,n),hex(a)
    allowed={i for a,n,_ in rep['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    assert len(after)==len(before) and sum(after)&65535==word(after,0x80FFDE)
    print(f'PASS: {pages} pages (1..32 equipment slots), {restores} absolute-index restores; {transactions} actual native price/replace/unequip instruction executions, results success/insufficient/prohibited={results}.')
    print(rep)
if __name__=='__main__':main()
