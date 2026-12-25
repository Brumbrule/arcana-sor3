#!/usr/bin/env python3
"""Bounded instruction-level checks for the new loader and native navigation.
This is not a full SNES emulator or test of actual VRAM rendering/timing.
The optional relocated direct page is used by Test27c regression checks;
Test27b originally tested D=0 only, which masked the observed final-page bug.
"""
from build_shop_cards_wrap import *
from test_shop_cards import CPU as Base, purchase, GP, INV, PAGE, SELECTION, ROW
import itertools

class CPU(Base):
    def __init__(self,*args,dp=0,**kwargs):
        super().__init__(*args,**kwargs)
        self.dp=dp
        self.m8=False;self.product=self.dividend=self.quot=self.rem=0;self.div=False;self.high={}
    def nz16(self,v):
        v&=65535;self.z=v==0;self.n=bool(v&0x8000);return v
    def seta(self,v):
        if self.m8:
            v&=255;self.z=v==0;self.n=bool(v&128);self.a=(self.a&0xff00)|v
        else:self.a=self.nz16(v)
    def rd(self,p,n=2):
        if p==0x4214:return self.quot
        if p==0x4216:return self.rem if self.div else self.product
        if p>=0x8000:return self.long((self.db<<16)|p,n)
        return int.from_bytes(self.ram[p:p+n],'little')
    def long(self,p,n=2):
        if p<0x2000:return self.rd(p,n)
        if p>=0x7fffa0 and p<0x800000:return self.high.get(p,0)
        self.reads.append((p,n));return int.from_bytes(read(self.rom,p,n),'little')
    def wr(self,p,v,n=2):
        if p==0x4202:self.product=(v&255)*(v>>8);self.div=False;return
        if p==0x4204:self.dividend=v;return
        if p==0x4206:self.quot,self.rem=divmod(self.dividend,v&255);self.div=True;return
        assert p+n<=0x2000
        self.ram[p:p+n]=(v&((1<<(8*n))-1)).to_bytes(n,'little');self.writes.update(range(p,p+n))
    def run(self,entry):
        self.pc=entry
        for _ in range(1000):
            at=self.pc;op=self.fetch(1);m=1 if self.m8 else 2;mask=(1<<(m*8))-1
            f=self.fetch;rd=self.rd;wr=self.wr;A=self.a&mask
            if op==0xa9:self.seta(f(m))
            elif op==0xa2:self.x=self.nz16(f(2))
            elif op==0xa0:self.y=self.nz16(f(2))
            elif op==0xae:self.x=self.nz16(rd(f(2)))
            elif op==0xac:self.y=self.nz16(rd(f(2)))
            elif op==0xa5:self.seta(rd(self.dp+f(1),m))
            elif op==0xad:self.seta(rd(f(2),m))
            elif op==0xbd:self.seta(rd(f(2)+self.x,m))
            elif op==0xb1:self.seta(rd((rd(self.dp+f(1))+self.y)&65535,m))
            elif op==0xbf:self.seta(self.long(f(3)+self.x,m))
            elif op in (0x69,0x65,0x6d,0xe9,0xe5):
                v=rd(self.dp+f(1),m) if op in (0x65,0xe5) else rd(f(2),m) if op==0x6d else f(m)
                s=A-v-int(not self.c) if op in (0xe9,0xe5) else A+v+int(self.c)
                self.c=s>=0 if op in (0xe9,0xe5) else s>mask;self.seta(s)
            elif op==0x18:self.c=False
            elif op==0x38:self.c=True
            elif op==0x29:self.seta(A&f(m))
            elif op==0x05:self.seta(A|rd(self.dp+f(1),m))
            elif op==0x0d:self.seta(A|rd(f(2),m))
            elif op==0x2c:self.z=not(A&rd(f(2),m))
            elif op==0x89:self.z=not(A&f(m))
            elif op in (0xc9,0xc5,0xcd,0xe4):
                v=f(m) if op==0xc9 else rd(f(2) if op==0xcd else self.dp+f(1),2 if op==0xe4 else m)
                a=self.x if op==0xe4 else A;self.c=a>=v;self.z=a==v
                self.n=bool((a-v)&(0x8000 if op==0xe4 or m==2 else 0x80))
            elif op==0x85:wr(self.dp+f(1),A,m)
            elif op==0x8d:wr(f(2),A,m)
            elif op==0x9d:wr(f(2)+self.x,A,m)
            elif op==0x99:wr(f(2)+self.y,A,m)
            elif op==0x9c:wr(f(2),0,m)
            elif op in (0xce,0xee):
                p=f(2);wr(p,self.nz16(rd(p)+(1 if op==0xee else -1)))
            elif op==0xea:pass
            elif op==0xe8:self.x=self.nz16(self.x+1)
            elif op==0xc8:self.y=self.nz16(self.y+1)
            elif op==0x88:self.y=self.nz16(self.y-1)
            elif op==0x8a:self.seta(self.x)
            elif op==0x98:self.seta(self.y)
            elif op==0xaa:self.x=self.nz16(self.a)
            elif op==0xa8:self.y=self.nz16(self.a)
            elif op==0x1a:self.seta(A+1)
            elif op==0x3a:self.seta(A-1)
            elif op==0xeb:self.a=(self.a>>8)|((self.a&255)<<8);self.z=not(self.a&255);self.n=bool(self.a&128)
            elif op==0x0a:self.c=bool(A&(1<<(m*8-1)));self.seta(A<<1)
            elif op==0x4a:self.c=bool(A&1);self.seta(A>>1)
            elif op in (0xf0,0xd0,0x90,0xb0,0x10,0x80):
                d=f(1)
                if {0xf0:self.z,0xd0:not self.z,0x90:not self.c,0xb0:self.c,0x10:not self.n,0x80:True}[op]:self.pc+=d if d<128 else d-256
            elif op==0xe2:assert f(1)==0x20;self.m8=True
            elif op==0xc2:assert f(1)==0x20;self.m8=False
            elif op==0x48:assert not self.m8;self.s.append(('a',A))
            elif op==0x68:
                t,v=self.s.pop();assert t=='a' and not self.m8;self.seta(v)
            elif op==0xf4:
                v=f(2);self.s.extend([('b',v>>8),('b',v&255)])
            elif op==0xab:
                t,self.db=self.s.pop();assert t=='b';self.z=self.db==0;self.n=bool(self.db&128)
            elif op==0x22:
                p=f(3)
                if p in (0x809B07,0x809AF8):
                    # Model the native argument readers byte for byte: their
                    # pointer convention is PC of the last consumed byte.
                    pos=self.rw(self.dp+0x10)+1;n=2 if p==0x809B07 else 1
                    self.seta(int.from_bytes(self.event[pos:pos+n],'little'))
                    self.wr(self.dp+0x10,pos+n-1);continue
                if p in (0x809C47,0x009C47):continue # native SFX side effect outside model
                assert p==f_lookup;self.calls.append(p);self.s.append(('long',self.pc));self.pc=p
            elif op==0x20:
                p=(at&0xff0000)|f(2);self.s.append(('near',self.pc));self.pc=p
            elif op==0x4c:self.pc=(at&0xff0000)|f(2)
            elif op==0x5c:
                p=f(3)
                if p==0x80A688:assert not self.s;return self.a # native parser handoff
                self.pc=p
            elif op==0x60:
                t,self.pc=self.s.pop();assert t=='near'
            elif op==0x6b:
                if not self.s:return self.a
                t,self.pc=self.s.pop();assert t=='long'
            else:raise AssertionError((hex(at),hex(op)))
        raise AssertionError('No exit')

f_lookup=f.FAR_LOOKUP

def check_page(c,page):
    count=min(2,7-page*2);expected=IDS[page*2:page*2+count];layout=names(c.rom)
    assert c.db==0x80 and not c.m8 and not c.s
    assert c.rw(c.dp)==(CHOICES&65535)+4*page and c.rw(0x1883)==7
    ptr=int.from_bytes(c.ram[SCRIPT_PTR:SCRIPT_PTR+3],'little')
    assert ptr==(ROOT4 if count==2 else ROOT3)
    expected_reads=[]
    for i,ident in reversed(list(enumerate(expected))):
        n,split,lines=layout[ident]
        value=b'\r'.join(lines)+b'\0'
        pos=BUF+STRIDE*i
        assert c.ram[pos:pos+len(value)]==value
        assert c.rw(QTY+2*i)==word(c.rom,PRICES+2*ident)
        nameptr=0x850000|word(c.rom,b.TABLE+2*ident)
        expected_reads += [(CHOICES+4*page+2*i,2),(PRICES+2*ident,2),(SPLITS+2*ident,2),(b.TABLE+2*ident,2)]+[(nameptr+j,1) for j in range(len(n)+1)]
    assert c.reads==expected_reads,(c.reads,expected_reads)
    allowed=set(range(c.dp,c.dp+4))|{0x29,0x2a,0x39,0x3a,0x1883,0x1884}|set(range(SCRIPT_PTR,SCRIPT_PTR+4))
    for i,ident in enumerate(expected):
        n=layout[ident][0];allowed|=set(range(BUF+STRIDE*i,BUF+STRIDE*i+len(n)+1))|{QTY+2*i,QTY+2*i+1}
    return allowed

def page_run(rom,idx,entry,alias,offset,dp=0):
    p=idx//2
    target=idx
    if entry==PREV:target=idx-1
    elif entry==NEXT:target=idx+1
    c=CPU(rom,[0x901]*8,65535,idx,4*p,idx%2,offset,dp=dp)
    before=bytes(c.ram);c.run(entry-alias)
    allowed=check_page(c,target//2)
    if entry!=ENTRY:allowed|={PAGE+offset,PAGE+offset+1,SELECTION,SELECTION+1,ROW,ROW+1}
    assert c.rw(PAGE+offset)==4*(target//2) and c.rw(SELECTION)==target and c.rw(ROW)==target%2
    assert c.writes==allowed,(c.writes-allowed,allowed-c.writes)
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,c.ram)))

def move(rom,idx,button,alias,dp=0):
    # Execute the real generic checker including multiply/divide and cursor
    # table reads. Prime exactly the fields emitted by the native setup.
    c=CPU(rom,[0]*8,selection=idx,page=4*(idx//2),row=idx%2,dp=dp)
    cfg=read(rom,CURSOR,11)
    assert cfg[:5]==bytes([1,2,4,7,0])
    for p,v in [(0x1883,7),(0x1887,cfg[0]),(0x1889,cfg[1]),(0x1891,cfg[2]),(0x188b,0),(0x188f,0),(0x31,0),(0x29,button)]:c.wr(p,v)
    for i in range(2):
        for j,q in enumerate((0x7fffa0,0x7fffc0,0x7fffe0)):c.high[q+2*i]=cfg[5+3*i+j]
    expected=idx+(1 if button==0x400 else -1)
    valid=0<=expected<7
    result=c.run(0x83E317-alias)
    if not valid:assert result==0 and c.rw(SELECTION)==idx;return
    if expected//2==idx//2:
        assert result==3 and c.rw(SELECTION)==expected and c.rw(ROW)==expected%2
        assert c.rw(0xa7b)==cfg[7+3*(expected%2)]
    else:
        assert result==(5 if button==0x400 else 4) and c.rw(SELECTION)==idx
        c.reads=[];c.writes.clear();c.run((NEXT if button==0x400 else PREV)-alias)
        check_page(c,expected//2)
        assert c.rw(SELECTION)==expected and c.rw(ROW)==expected%2

def main():
    before=Path(sys.argv[1]).read_bytes();after,report=build(before)
    n=0
    for alias,offset in itertools.product((0,0x800000),range(0,0x20,2)):
        for idx,entry in [(0,ENTRY),(2,ENTRY),(4,ENTRY),(6,ENTRY),(1,NEXT),(3,NEXT),(5,NEXT),(2,PREV),(4,PREV),(6,PREV)]:
            page_run(after,idx,entry,alias,offset);n+=1
    for idx,button,alias in itertools.product(range(7),(0x400,0x800),(0,0x800000)):move(after,idx,button,alias)
    results=[0,0,0];desc=0
    for idx,alias in itertools.product(range(7),(0,0x800000)):
        ident=IDS[idx];price=word(after,PRICES+2*ident);other=(ident%7)+1
        c=Base(after,[0]*8,selection=idx);assert c.run(DESC-alias)==0
        assert c.desc==word(before,0x87975B+2*ident)|(word(before,0x87976D+2*ident)<<16);desc+=1
        stocks=[[0x900|other]*8,[0x900|ident]*8,[0]*8]
        for rownum in range(8):
            for qty in range(1,10):
                v=[0x900|other]*8;v[rownum]=qty*256|ident;stocks.append(v)
            v=[0x900|ident]*8;v[rownum]=0;stocks.append(v)
            v=[0x900|other]*8;v[0]=0;v[rownum]=0x800|ident;stocks.append(v)
        for v,coins in itertools.product(stocks,(0,price-1,price,price+1,65535)):results[purchase(after,idx,v,coins,alias)]+=1
    # Script grammar and steady geometry: first row and conditional subscript,
    # second-row separator exists only on pages with two products.
    assert read(after,ROOT4,len(root(2)))==root(2) and read(after,ROOT3,len(root(1)))==root(1)
    assert root(2)[5:7]==root(1)[5:7]==bytes([2,NAME_X])
    assert root(2).count(b'\x10'+u24(0x88CCBA))==1 and root(1).count(b'\x10'+u24(0x88CCBA))==1
    # Every event consumes the native root operand and context then selects
    # the correct top-level (not nested) script. Retain all original args.
    for event,idx,alias in itertools.product((0x83C045,0x83C074,0x83C089),(0,2,4,6),(0,0x800000)):
        c=CPU(after,[0]*8,selection=idx,page=4*(idx//2),row=idx%2)
        c.run(ENTRY-alias);c.event=b'\0'+read(after,event+3,4);c.wr(0x10,0)
        renderer_addr=int.from_bytes(read(after,event,3),'little')
        assert renderer_addr in (RENDER,RENDER&0x7fffff)
        assert c.run(renderer_addr)==1 and c.rw(0x10)==4
        assert c.rw(0)==((ROOT3 if idx==6 else ROOT4)&65535) and c.rw(2)==0x88
    for i in range(2):
        assert NAME_Y[i]+14+11<PRICE_Y[i] and PRICE_Y[i]+11<=112
    assert PRICE_Y[0]+11<SEPARATOR_Y<NAME_Y[1]
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,after)))
    assert word(after,0x80ffdc)^word(after,0x80ffde)==65535 and sum(after)&65535==word(after,0x80ffde)
    print(f'PASS {n} loader/page transitions; 28 native directional input checks; 24 event root selections; {desc} descriptions; {sum(results)} native purchase executions, success/broke/full {results}.')
    print(report)
if __name__=='__main__':main()
