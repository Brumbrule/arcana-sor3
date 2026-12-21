#!/usr/bin/env python3
"""Execute bounded real 65C816 field-list and select paths, not a graphics emulator."""
from build_field_magic import *
from test_field_items import CPU as BaseCPU,ptr,z

class CPU(BaseCPU):
    def __init__(self,rom,values,actor,page):
        super().__init__(rom,[],page)
        self.actor=actor;self.a=self.x=self.y=0;self.parser=None
        for i,v in enumerate((0,1,5,9)):self.init(0x11f3+2*i,v)
        self.init(0x09c7,(0,1,5,9)[actor])
        self.init(0x11c1,1)
        for t in range(4):
            for i,v in enumerate(values if t==actor else [0]*32):self.init(SPELLS+64*t+2*i,v)

    def run(self,pc,a=0):
        self.a=a;self.pc=pc; self.stack=[]
        for _ in range(1600):
            p=self.pc;op=self.fetch(1)
            if op==0x20: target=0x870000|self.fetch(2);self.stack.append(('ret',self.pc));self.pc=target
            elif op==0x22:
                target=self.fetch(3)
                if target==0x808a39:self.wr(0,self.a*self.x&65535)
                elif target==0x80e150:self.a=0 # graphics/attribute lookup outside tested slice
                elif target==0x80a688:self.parser=(self.rw(2)&255)<<16|self.rw(0)
                else:raise AssertionError(hex(target))
            elif op==0x4c:self.pc=0x870000|self.fetch(2)
            elif op==0x60:
                if not self.stack:return self.a
                tag,ret=self.stack.pop();assert tag=='ret';self.pc=ret
            elif op==0x6b:assert not self.stack;return self.a
            elif op==0xad:self.a=self.nz(self.rw(self.fetch(2)))
            elif op==0xbd:self.a=self.nz(self.rw(self.fetch(2)+self.x))
            elif op==0xbf:self.a=self.nz(word(self.rom,self.fetch(3)+self.x))
            elif op==0xa5:self.a=self.nz(self.rw(self.fetch(1)))
            elif op==0xb2:self.a=self.nz(self.rw(self.rw(self.fetch(1))))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0xa0:self.y=self.nz(self.fetch(2))
            elif op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xae:self.x=self.nz(self.rw(self.fetch(2)))
            elif op==0xa6:self.x=self.nz(self.rw(self.fetch(1)))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a*2&65535)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0xa8:self.y=self.nz(self.a)
            elif op==0x98:self.a=self.nz(self.y)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0xeb:self.a=(self.a>>8)|(self.a&255)<<8;self.nz(self.a&255)
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0xfa:tag,v=self.stack.pop();assert tag in ('x','a');self.x=self.nz(v)
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x68:tag,v=self.stack.pop();assert tag in ('x','a');self.a=self.nz(v)
            elif op==0xe8:self.x=self.nz(self.x+1&65535)
            elif op==0xc8:self.y=self.nz(self.y+1&65535)
            elif op==0x3a:self.a=self.nz(self.a-1&65535)
            elif op==0x1a:self.a=self.nz(self.a+1&65535)
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op==0x89:self.z=(self.a&self.fetch(2))==0
            elif op in (0xc9,0xc0,0xc5,0xd9):
                v=self.rw(self.fetch(1)) if op==0xc5 else self.rw(self.fetch(2)+self.y) if op==0xd9 else self.fetch(2)
                r=self.y if op==0xc0 else self.a;self.c=r>=v;self.z=r==v
            elif op==0x18:self.c=False
            elif op in (0x69,0x65,0x6d,0x7d,0x7f):
                v=self.fetch(2) if op==0x69 else word(self.rom,self.fetch(3)+self.x) if op==0x7f else self.rw(self.fetch(1) if op==0x65 else self.fetch(2)+(self.x if op==0x7d else 0))
                s=self.a+v+int(self.c);self.c=s>65535;self.a=self.nz(s&65535)
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x99:self.wr(self.fetch(2)+self.y,self.a)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif op==0x8d:self.wr(self.fetch(2),self.a)
            elif op==0x9c:self.wr(self.fetch(2),0)
            elif op in (0xee,0xce,0xfe,0xde):
                pos=self.fetch(2)+(self.x if op in (0xfe,0xde) else 0);self.wr(pos,self.nz((self.rw(pos)+(1 if op in (0xee,0xfe) else -1))&65535))
            elif op==0xea:pass
            elif op in (0x90,0xb0,0xf0,0xd0,0x80,0x10):
                d=self.fetch(1);take={0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x80:True,0x10:not self.a&0x8000}[op]
                if take:self.pc+=d if d<128 else d-256
            else:raise AssertionError((hex(p),hex(op)))
        raise AssertionError('no return')

def check(before,rom):
    _,names=catalogue(before);cases=0;casts=0;swaps=0;nav=0
    for actor in range(4):
        for page in range(PAGES):
            for rotation in range(COUNT):
                inv=[(i+rotation)%COUNT for i in range(32)]
                c=CPU(rom,inv,actor,page);c.run(0x87A199)
                expected={BUF+i*STRIDE+j for i in range(ROWS) for j in range(12)}
                dp={0,1,2,3,0x20,0x21}
                assert c.writes==expected|dp,(c.writes-expected-dp,expected-c.writes)
                assert {p for p in c.reads if SPELLS<=p<SPELLS+256}=={SPELLS+64*actor+2*(page*ROWS+i)+j for i in range(ROWS) for j in range(2)}
                for row in range(ROWS):
                    ident=inv[page*ROWS+row];p=BUF+row*STRIDE
                    flag=read(rom,0x85EA4C+ident,1)[0]&3
                    assert c.ram[p:p+4]==(bytes([6,13 if flag in (1,3) else 14,0,0]) if flag else b'\0'*4)
                    assert z(rom,ptr(c.ram,p+4))==names[ident]
                    sep=row<ROWS-1 and ident!=0 and inv[page*ROWS+row+1]!=0
                    assert ptr(c.ram,p+8)==(DASH if sep else EMPTY)
                    c.init(0x09eb,row+2);assert c.run(0x87982B)==ident
                    assert c.run(0x87A488,row)==(ident==0)
                    assert c.run(0x879DF5)==(flag!=2)
                    c.run(0x879856)
                    assert c.rw(0x16db)==read(rom,0x85ECA5+ident,1)[0]
                    assert c.parser==(word(rom,0x8798A3+2*(ident+1))|0x080000)
                    if ident:
                        c.run(0x87BE9E)
                        assert c.rw(0x1127)==ident and c.rw(0x1121)==actor*2
                        casts+=1
                    cases+=1
            for n in range(5):
                inv=[0]*32;inv[page*ROWS:page*ROWS+n]=[1]*n
                for pos in range(2+n):
                    for key in (0x0800,0x0400,0x0200,0x0100):
                        c=CPU(rom,inv,actor,page);c.init(0x09eb,pos);c.init(0x29,key)
                        c.run(0x8794AC)
                        expect=pos
                        if key==0x0800 and pos>=2:expect=pos-1
                        elif key==0x0400 and n:expect=2 if pos<2 else min(pos+1,n+1)
                        elif key in (0x0200,0x0100) and pos<2:expect=1-pos
                        assert c.rw(0x09eb)==expect
                        nav+=1
            for d in (0,1):
                c=CPU(rom,[1]*32,actor,page);c.init(0x09eb,d);c.run(0x879FCE)
                assert c.rw(0x11b9)==(page+(-1 if d==0 else 1))%PAGES
    for actor in range(4):
        inv=[i+1 for i in range(32)]
        for i in range(32):
            for j in range(32):
                c=CPU(rom,inv,actor,i//ROWS);c.init(0x09eb,i%ROWS+2);c.init(0x11bb,j//ROWS);c.init(0x11b7,j%ROWS+2)
                c.run(0x879E7A)
                expect=inv[:];expect[i],expect[j]=expect[j],expect[i]
                assert [c.rw(SPELLS+64*actor+2*k) for k in range(32)]==expect,(actor,i,j)
                swaps+=1
    assert read(rom,ROOT,len(root()))==root()
    for ref in ROOT_REFS:assert read(rom,ref,3)==u24(ROOT)
    assert read(rom,0x87967B,4)==bytes.fromhex('3a 56 72 8e')
    assert read(rom,0x85C8D3,0x5a)==read(before,0x85C8D3,0x5a)
    print(f'PASS: {cases} actual name/color/description/cost/guard checks; {casts} actual cast-ID selections; {swaps} actual swaps; {nav} cursor navigation cases; 64 page-wrap cases across four actors.')

if __name__=='__main__':
    before=Path(sys.argv[1]).read_bytes();rom,report=build(before)
    check(before,rom)
