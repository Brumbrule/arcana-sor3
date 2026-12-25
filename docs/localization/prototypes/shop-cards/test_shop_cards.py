#!/usr/bin/env python3
"""Instruction-level model for shop loader, page handlers, native purchase and
selection description. Not a full-system rendering or input timing test.
"""
from build_shop_cards import *
import itertools,struct
INV=0x13A9; GP=0x1559; PAGE=0x09A3; SELECTION=0x1885; ROW=0x188D
class CPU:
    def __init__(self,rom,values,coins=0,selection=0,page=0,row=0,offset=0):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.writes=set();self.reads=[];self.s=[];self.db=0x80
        self.a=self.x=self.y=0;self.z=self.n=self.c=False;self.desc=None;self.calls=[]
        for i,v in enumerate(values):self.wr(INV+2*i,v)
        for p,v in ((GP,coins),(SELECTION,selection),(PAGE+offset,page),(ROW,row),(0x103f,offset)):self.wr(p,v)
        self.writes.clear()
    def fetch(self,n):
        v=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return v
    def rw(self,p):
        assert 0<=p<=len(self.ram)-2,hex(p);return int.from_bytes(self.ram[p:p+2],'little')
    def rd(self,p):
        if p>=0x8000:return self.long((self.db<<16)|p)
        return self.rw(p)
    def long(self,p):
        if p<0x2000:return self.rw(p)
        self.reads.append(p);return word(self.rom,p)
    def wr(self,p,v):
        assert 0<=p<=len(self.ram)-2,hex(p);struct.pack_into('<H',self.ram,p,v&65535);self.writes.update((p,p+1))
    def nz(self,v):
        v&=65535;self.z=v==0;self.n=bool(v&0x8000);return v
    def adc(self,v):
        n=self.a+v+int(self.c);self.c=n>65535;self.a=self.nz(n)
    def sbc(self,v):
        n=self.a-v-(not self.c);self.c=n>=0;self.a=self.nz(n)
    def run(self,entry):
        self.pc=entry
        for _ in range(600):
            at=self.pc;op=self.fetch(1)
            if op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xa0:self.y=self.nz(self.fetch(2))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0xae:self.x=self.nz(self.rd(self.fetch(2)))
            elif op==0xad:self.a=self.nz(self.rd(self.fetch(2)))
            elif op==0xa5:self.a=self.nz(self.rw(self.fetch(1)))
            elif op==0xbd:self.a=self.nz(self.rd(self.fetch(2)+self.x))
            elif op==0xb1:self.a=self.nz(self.rd((self.rw(self.fetch(1))+self.y)&65535))
            elif op==0xbf:self.a=self.nz(self.long(self.fetch(3)+self.x))
            elif op==0xff:self.sbc(self.long(self.fetch(3)+self.x))
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x8d:self.wr(self.fetch(2),self.a)
            elif op==0x9c:self.wr(self.fetch(2),0)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif op==0x99:self.wr(self.fetch(2)+self.y,self.a)
            elif op==0x9f:self.wr(self.fetch(3)+self.x,self.a)
            elif op==0xee:p=self.fetch(2);self.wr(p,self.nz(self.rw(p)+1))
            elif op==0xce:p=self.fetch(2);self.wr(p,self.nz(self.rw(p)-1))
            elif op==0xe8:self.x=self.nz(self.x+1)
            elif op==0x88:self.y=self.nz(self.y-1)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0x98:self.a=self.nz(self.y)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a<<1)
            elif op==0x4a:self.c=bool(self.a&1);self.a=self.nz(self.a>>1)
            elif op==0x18:self.c=False
            elif op==0x38:self.c=True
            elif op==0x69:self.adc(self.fetch(2))
            elif op==0xe9:self.sbc(self.fetch(2))
            elif op in (0xc9,0xc5,0xe0):
                v=self.rw(self.fetch(1)) if op==0xc5 else self.fetch(2);reg=self.x if op==0xe0 else self.a;self.c=reg>=v;self.nz(reg-v)
            elif op in (0xd0,0x90,0xf0,0x80,0xb0,0x10):
                d=self.fetch(1)
                if {0xd0:not self.z,0x90:not self.c,0xf0:self.z,0x80:True,0xb0:self.c,0x10:not self.n}[op]:self.pc+=d if d<128 else d-256
            elif op==0x48:self.s.append(('a',self.a))
            elif op==0x68:t,v=self.s.pop();assert t=='a';self.a=self.nz(v)
            elif op==0xf4:
                v=self.fetch(2);self.s.extend([('b',v>>8),('b',v&255)])
            elif op==0xab:
                t,self.db=self.s.pop();assert t=='b';self.z=self.db==0;self.n=bool(self.db&128)
            elif op==0x20:
                dst=(at&0xff0000)|self.fetch(2);self.s.append(('near',self.pc));self.pc=dst
            elif op==0x22:
                dst=self.fetch(3);assert dst==f.FAR_LOOKUP;self.calls.append(dst);self.s.append(('long',self.pc));self.pc=dst
            elif op==0x5c:
                assert self.fetch(3)==0x80A688 and not self.s
                self.desc=self.rw(0)|(self.rw(2)<<16);return self.a
            elif op==0x60:t,self.pc=self.s.pop();assert t=='near'
            elif op==0x6b:
                if not self.s:return self.a
                t,self.pc=self.s.pop();assert t=='long'
            else:raise AssertionError((hex(at),hex(op)))
        raise AssertionError('No exit')

def check_page(rom,entry,start,offset=0):
    if entry&0xffff==PREV&0xffff:initial,page,selection,row=8,0,4,0
    elif entry&0xffff==NEXT&0xffff:initial,page,selection,row=0,8,3,3
    else:initial=page=start*8;selection=start*4;row=0
    c=CPU(rom,[0x901]*8,65535,selection,initial,row,offset);before=bytes(c.ram);c.run(entry)
    expected=IDS[page//2:page//2+4];count=len(expected)
    assert c.db==0x80 and not c.s and len(c.calls)==count
    assert c.rw(PAGE+offset)==page and c.rw(SELECTION)==(3 if entry&0xffff==PREV&0xffff else 4 if entry&0xffff==NEXT&0xffff else selection)
    assert c.rw(ROW)==(3 if entry&0xffff==PREV&0xffff else 0)
    assert c.rw(0x1883)==7 and c.rw(0x29)==0 and c.rw(0x39)==15 and c.rw(0)==(CHOICES&65535)+page
    for i,ident in enumerate(expected):
        ptr=c.rw(BUF+4*i)|(c.rw(BUF+4*i+2)<<16)
        assert ptr==0x850000|word(rom,b.TABLE+2*ident)
        p=off(ptr);assert rom[p:rom.index(0,p)]==b.NAMES[ident].encode('latin1')
        assert c.rw(QTY+2*i)==word(rom,PRICES+2*ident)
    reads=[p for i in reversed(range(count)) for p in (CHOICES+page+2*i,PRICES+2*expected[i],b.TABLE+2*expected[i])]
    assert c.reads==reads,(c.reads,reads)
    # No invisible fourth row written on page 2; no inventory or money writes.
    allowed={0,1,0x29,0x2a,0x39,0x3a,0x1883,0x1884}|set(range(BUF,BUF+4*count))|set(range(QTY,QTY+2*count))
    if entry&0xffff!=ENTRY&0xffff:allowed|={PAGE+offset,PAGE+offset+1,SELECTION,SELECTION+1,ROW,ROW+1}
    assert c.writes==allowed,(c.writes-allowed,allowed-c.writes)
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,c.ram)))

def expected_stock(vs,ident,coins,price):
    if coins<price:return vs,coins,1
    vals=list(vs)
    match=next((i for i,v in enumerate(vals) if v&255==ident and v>>8<9),None)
    if match is None:match=next((i for i,v in enumerate(vals) if v&255==0),None)
    if match is None:return vs,coins,2
    vals[match]=((vals[match]>>8)+1)*256|ident
    return vals,coins-price,0

def purchase(rom,idx,values,coins,alias):
    ident=IDS[idx];price=word(rom,PRICES+2*ident);vs,remaining,result=expected_stock(values,ident,coins,price)
    c=CPU(rom,values,coins,idx);before=bytes(c.ram);assert c.run(BUY-alias)==result and not c.s
    assert [c.rw(INV+2*i) for i in range(8)]==vs and c.rw(GP)==remaining
    allowed={0,1,2,3}|set(range(INV,INV+16))|{GP,GP+1}
    assert c.writes<=allowed and all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,c.ram)))
    if result:assert not(c.writes & (set(range(INV,INV+16))|{GP,GP+1}))
    return result

def verify(prior,patched,report):
    assert len(patched)==len(prior)==0x200000 and sha(patched)==report['sha256']
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535 and sum(patched)&65535==word(patched,0x80ffde)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(prior,patched)))
    pages=desc=0;results=[0,0,0]
    for alias,offset in itertools.product((0,0x800000),range(0,0x20,2)):
        for entry,start in ((ENTRY,0),(ENTRY,1),(PREV,0),(NEXT,0)):
            check_page(patched,entry-alias,start,offset);pages+=1
    for idx,alias in itertools.product(range(len(IDS)),(0,0x800000)):
        ident=IDS[idx];price=word(patched,PRICES+2*ident);other=(ident%7)+1
        # All descriptions continue to use their native ID/bank pointer.
        c=CPU(patched,[0]*8,selection=idx);assert c.run(DESC-alias)==0
        assert c.desc==word(prior,0x87975B+2*ident)|(word(prior,0x87976D+2*ident)<<16);desc+=1
        stocks=[ [0x900|other]*8, [0x900|ident]*8, [0]*8 ]
        for row in range(8):
            for qty in range(1,10):
                v=[0x900|other]*8;v[row]=qty*256|ident;stocks.append(v)
            v=[0x900|ident]*8;v[row]=0;stocks.append(v)
            # Earlier empty slot vs. later matching non-full stack: native shop
            # fills matching stack first, unlike some other acquisition code.
            v=[0x900|other]*8;v[0]=0;v[row]=0x800|ident;stocks.append(v)
        for v,coins in itertools.product(stocks,(0,price-1,price,price+1,65535)):
            results[purchase(patched,idx,v,coins,alias)]+=1
    print(f'PASS: {pages} page/transition runs; {desc} description runs; {sum(results)} native purchase executions (success/broke/full {results}); exact diff/checksum, no invisible row read or write.')
    print(report)

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);verify(prior,patched,report)
