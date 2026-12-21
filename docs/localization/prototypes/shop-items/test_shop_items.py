#!/usr/bin/env python3
"""Focused 65C816 model of emitted and native shop paths; not full-system emulation."""
from build_shop_items import *
import struct
class CPU:
    def __init__(self,rom,inv,idx=0,page=0):
        self.rom=rom;self.dbr=0x80;self.ram=bytearray(b'\xa7'*0x2000);self.s=[];self.calls=[];self.a=self.x=self.y=0;self.c=self.z=self.n=False;self.writes=set();self.product=self.dividend=self.quot=self.rem=0;self.x8=False
        for i,v in enumerate(inv):self.wr(0x13b9+2*i,v)
        self.wr(0x103f,0);self.wr(0x09a3,4*page);self.wr(0x1885,idx);self.wr(0x188d,idx%3);self.writes.clear()
    def rd(self,p):
        if p>=0x8000:return word(self.rom,(self.dbr<<16)|p)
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
        for _ in range(5000):
            op=f(1)
            if op==0x4c:pc=0x830000|f(2)
            elif op==0x22:target=f(3);self.calls.append(pc);pc=target
            elif op==0x5c:assert f(3)==0x80A688 and not self.s and not self.calls;return self.a
            elif op==0x9c:self.wr(f(2),0)
            elif op==0x64:self.wr(f(1),0)
            elif op==0xac:self.y=nz(self.rd(f(2)))
            elif op==0xa4:self.y=nz(self.rd(f(1)))
            elif op==0xae:self.x=nz(self.rd(f(2)))
            elif op==0xbe:self.x=nz(self.rd(f(2)+self.y))
            elif op==0xa0:self.y=nz(f(1 if self.x8 else 2))
            elif op==0xa2:self.x=nz(f(1 if self.x8 else 2))
            elif op==0xa9:self.a=nz(f(2))
            elif op==0xa5:self.a=nz(self.rd(f(1)))
            elif op==0xa6:self.x=nz(self.rd(f(1)))
            elif op==0xad:self.a=nz(self.rd(f(2)))
            elif op==0xb9:self.a=nz(self.rd(f(2)+self.y))
            elif op==0xb1:self.a=nz(self.rd((self.rd(f(1))+self.y)&65535))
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
            elif op==0x79:adc(self.rd(f(2)+self.y))
            elif op==0x6d:adc(self.rd(f(2)))
            elif op==0xe9:sbc(f(2))
            elif op==0xfd:sbc(self.rd(f(2)+self.x))
            elif op==0xed:sbc(self.rd(f(2)))
            elif op==0xf1:sbc(self.rd((self.rd(f(1))+self.y)&65535))
            elif op==0xff:sbc(self.long(f(3)+self.x))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=nz((2*self.a)&65535)
            elif op==0x4a:self.c=bool(self.a&1);self.a=nz(self.a>>1)
            elif op==0xaa:self.x=nz(self.a)
            elif op==0x98:self.a=nz(self.y)
            elif op==0x8a:self.a=nz(self.x)
            elif op==0xa8:self.y=nz(self.a)
            elif op==0xf4:v=f(2);self.s.extend([v>>8,v&255])
            elif op==0xab:self.dbr=self.s.pop()
            elif op==0x5a:self.s.append(self.y)
            elif op==0x7a:self.y=nz(self.s.pop())
            elif op==0xda:self.s.append(self.x)
            elif op==0xfa:self.x=nz(self.s.pop())
            elif op==0x48:self.s.append(self.a)
            elif op==0x68:self.a=nz(self.s.pop())
            elif op==0x9f:self.wr(f(3)+self.x,self.a)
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
            elif op==0x6b:
                if self.calls:pc=self.calls.pop()
                else:assert not self.s;return self.a
            else:raise AssertionError((hex(pc-1),hex(op)))
        raise AssertionError('no return')

def check_buy_page(rom,ch,page):
    n=word(rom,NATIVE_STOCK_COUNT+2*ch);stock=0x830000|word(rom,NATIVE_STOCK+2*ch);price=0x830000|word(rom,NATIVE_PRICE+2*ch)
    cpu=CPU(rom,[0]*48,idx=page*2,page=page);cpu.wr(0x1573,ch);cpu.writes.clear()
    count=min(2,n-2*page);assert count>0
    assert cpu.run(0x83D3B0)==1 and cpu.rd(0x1883)==n
    assert cpu.ptr(0)==((BUY_ONE if count==1 else buy.SCRIPT)&0x7fffff)
    for i in range(count):
        ident=word(rom,stock+4*page+2*i)
        assert cpu.ptr(0x15AF+4*i)==0x880000|word(rom,TABLE+2*ident)
        assert cpu.rd(0x16DB+2*i)==word(rom,price+2*ident)
    allowed=set(range(0,4))|{0x29,0x2a,0x39,0x3a,0x1883,0x1884}|set(range(0x15AF,0x15AF+4*count))|set(range(0x16DB,0x16DB+2*count))
    assert cpu.writes<=allowed,(cpu.writes-allowed)
    assert all(cpu.rd(0x13b9+2*i)==0 for i in range(48))
    if count==1:assert cpu.rd(0x15B3)==0xa7a7 and cpu.rd(0x16DD)==0xa7a7
    return count

def check_purchase(rom,ch,index,coins,n):
    inv=[11]*n+[0]*(48-n);cpu=CPU(rom,inv);cpu.wr(0x1573,ch);cpu.wr(0x189f,index);cpu.wr(0x1559,coins)
    stock=0x830000|word(rom,NATIVE_STOCK+2*ch);price=0x830000|word(rom,NATIVE_PRICE+2*ch)
    ident=word(rom,stock+2*index);cost=word(rom,price+2*ident)
    result=cpu.run(0x83D585);expect=1 if coins<cost else 2 if n>=24 else 0;assert result==expect,(ch,index,coins,n,cost,result)
    if expect:assert cpu.rd(0x1559)==coins and all(cpu.rd(0x13b9+2*i)==v for i,v in enumerate(inv))
    else:
        assert cpu.rd(0x1559)==coins-cost and cpu.rd(0x13b9+2*n)==ident
        assert all(cpu.rd(0x13b9+2*i)==v for i,v in enumerate(inv) if i!=n)
    return result

def check_sale_page(rom,inv,p):
    c=CPU(rom,inv);c.wr(0x09a3,8*p);c.writes.clear();visible=inv[4*p:4*p+4];count=sum(bool(v) for v in visible)
    assert c.run(0x83DB19)==(count+2 if count else 0)
    assert c.rd(0x1883)==(count+2 if count else 0) and c.rd(0x1885)==2
    for i in range(4):
        ident=visible[i];assert c.ptr(NAME_BUF+4*i)==0x880000|word(rom,TABLE+2*ident)
        assert c.ptr(COLOR_BUF+4*i)==0x08CCD9
    for i in range(3):assert c.ptr(SEP_BUF+4*i)==(DASH if count>=i+2 else EMPTY)
    allowed={0,1,0x1883,0x1884,0x1885,0x1886}|set(range(NAME_BUF,NAME_BUF+28))|set(range(COLOR_BUF,COLOR_BUF+16))
    assert c.writes<=allowed and all(c.rd(0x13b9+2*i)==v for i,v in enumerate(inv))
    return c

def check_sale(rom,inv,slot,ch,coins):
    c=check_sale_page(rom,inv,slot//4);c.wr(0x1885,slot%4+2);c.wr(0x1573,ch);c.wr(0x1559,coins);c.writes.clear()
    ident=inv[slot];price=0x830000|word(rom,NATIVE_PRICE+2*ch)
    result=c.run(0x83DCF9);assert result==(1 if ident==17 else 0) and c.rd(0x189f)==2*slot
    assert c.ptr(OFFER_BUF)==0x880000|word(rom,TABLE+2*ident)
    assert c.rd(0x1559)==coins and all(c.rd(0x13b9+2*i)==v for i,v in enumerate(inv))
    if not result:
        amount=word(rom,price+2*ident)//2;assert c.rd(0x16DB)==c.rd(0x18a1)==amount
        assert c.writes<=set(range(OFFER_BUF,OFFER_BUF+4))|{0x189f,0x18a0,0x16db,0x16dc,0x18a1,0x18a2,0,1}
        c.run(0x83DDC3);expected=inv[:slot]+inv[slot+1:24]+[0]+inv[24:]
        assert c.rd(0x1559)==min(65535,coins+amount) and all(c.rd(0x13b9+2*i)==v for i,v in enumerate(expected))
    return result

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before);pages=one=buys=sales=spages=restores=nav=0;buyres=[0,0,0];saleres=[0,0]
    for ch in range(5):
        n=word(after,NATIVE_STOCK_COUNT+2*ch)
        for p in range((n+1)//2):
            one+=check_buy_page(after,ch,p)==1;pages+=1
            for dest,handler,index,row in ((p-1,0x83D385,2*p,0),(p+1,0x83D39D,2*p+1,1)):
                if 0<=dest<(n+1)//2:
                    c=CPU(after,[0]*48,idx=index,page=p);c.wr(0x1573,ch);c.wr(0x188d,row);c.run(handler)
                    assert c.rd(0x09a3)==4*dest and c.rd(0x1885)==(2*dest+1 if dest<p else 2*dest) and c.rd(0x188d)==(1 if dest<p else 0);nav+=1
        for i in range(n):
            for coins in (0,500,65535):
                for nitems in (0,1,23,24):buyres[check_purchase(after,ch,i,coins,nitems)]+=1;buys+=1
            # Item trade cancel uses native return cursor placement and new index masks.
            c=CPU(after,[0]*48);c.wr(0x189f,i);c.run(0x83DA3A);assert c.rd(0x09a3)==4*(i//2);assert c.rd(0x07ab)==(0x2e if i%2==0 else 0x64);restores+=1
    for n in range(25):
        inv=[i%17+1 for i in range(n)]+[0]*(48-n)
        for p in range(12):check_sale_page(after,inv,p);spages+=1
        valid=(n+3)//4
        for p in range(valid):
            for d,entry in ((-1,0x83DC5F),(1,0x83DC7C)):
                c=CPU(after,inv);c.wr(0x09a3,8*p);c.run(entry)
                q=(p+d)%valid;assert c.rd(0x09a3)==8*q and c.ptr(0)==(SELL_ROOT&0x7fffff) and c.rd(0x1883)==min(4,n-4*q)+2;nav+=1
    for ch in range(5):
        for ident in range(1,COUNT):
            for slot in range(24):
                inv=[11]*24+[0]*24;inv[slot]=ident
                for coins in (0,65535):saleres[check_sale(after,inv,slot,ch,coins)]+=1;sales+=1
    assert read(after,BUY_ONE,len(one_root()))==one_root() and read(after,SELL_ROOT,len(sale_root()))==sale_root()
    assert read(after,SELL_CURSOR,17)==bytes.fromhex('01 04 04 06 00 80 3c 01 80 58 01 80 74 01 80 90 01')
    # Native item purchase/price/description, item trade, sale transaction,
    # and all equipment code remain byte-identical except declared UI edits.
    for a,n in [(0x83D42E,0x103),(0x83D531,0x225),(0x83D81A,0x189),(0x83D9D0,0x33),(0x83DDC3,0x27),(0x83C170,0x2c0),(0x83DA8F,0x8a),(0x83D215,0x170),(0x85EE9A,20*18),(0x88E800,0x17FF)]:assert read(before,a,n)==read(after,a,n),hex(a)
    allowed={i for a,n,_ in rep['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    assert len(after)==len(before) and sum(after)&65535==word(after,0x80FFDE)
    print(f'PASS: {pages} stock pages incl. {one} odd final pages; {nav} native page transitions; {restores} barter-cancel returns; {buys} cash purchases (success/broke/full {buyres}); {spages} item sale page/count cases; {sales} sale offers/transactions (success/prohibited {saleres}).')
    print(rep)
if __name__=='__main__':main()
