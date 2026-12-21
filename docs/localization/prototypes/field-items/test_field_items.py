#!/usr/bin/env python3
"""Execute actual 65c816 routines in a bounded opcode model (not full SNES)."""
from build_field_items import *
import struct

class CPU:
    def __init__(self,rom,inv,page):
        self.rom=rom;self.ram=bytearray(b'\x5a'*65536);self.writes=set();self.reads=set()
        self.a=self.x=self.y=0;self.c=self.z=False;self.stack=[]
        for i,v in enumerate(inv):self.init(INV+2*i,v)
        self.init(0x11b9,page);self.init(0x103f,0);self.init(0x09eb,3)
    def init(self,p,v):self.ram[p:p+2]=u16(v)
    def fetch(self,n):
        v=int.from_bytes(read(self.rom,self.pc,n),'little'); self.pc+=n;return v
    def rw(self,p):
        self.reads.update(range(p,p+2));return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):
        self.init(p,v);self.writes.update(range(p,p+2))
    def nz(self,v):self.z=v==0;return v
    def run(self,pc,a=0):
        self.a=a;self.pc=pc; self.stack=[]
        for _ in range(1500):
            p=self.pc;op=self.fetch(1)
            if op==0x20: target=0x870000|self.fetch(2);self.stack.append(('ret',self.pc));self.pc=target
            elif op==0x22:
                assert self.fetch(3)==0x808a39
                self.wr(0,self.a*self.x&65535)
            elif op==0x4c:self.pc=0x870000|self.fetch(2)
            elif op==0x60:
                if not self.stack:return self.a
                tag,ret=self.stack.pop();assert tag=='ret';self.pc=ret
            elif op==0x6b:assert not self.stack;return self.a
            elif op==0xad:self.a=self.nz(self.rw(self.fetch(2)))
            elif op==0xbd:self.a=self.nz(self.rw(self.fetch(2)+self.x))
            elif op==0xbf:self.a=self.nz(word(self.rom,self.fetch(3)+self.x))
            elif op==0xa5:self.a=self.nz(self.rw(self.fetch(1)))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0xa0:self.y=self.nz(self.fetch(2))
            elif op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xae:self.x=self.nz(self.rw(self.fetch(2)))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a*2&65535)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0xa8:self.y=self.nz(self.a)
            elif op==0x98:self.a=self.nz(self.y)
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0xfa:tag,v=self.stack.pop();assert tag=='x';self.x=self.nz(v)
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x68:tag,v=self.stack.pop();assert tag=='a';self.a=self.nz(v)
            elif op==0xe8:self.x=self.nz(self.x+1&65535)
            elif op==0x3a:self.a=self.nz(self.a-1&65535)
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op in (0xc9,0xc0):
                v=self.fetch(2);r=self.a if op==0xc9 else self.y;self.c=r>=v;self.z=r==v
            elif op==0x18:self.c=False
            elif op in (0x69,0x65,0x6d,0x7d):
                v=self.fetch(2) if op==0x69 else self.rw(self.fetch(1) if op==0x65 else self.fetch(2)+(self.x if op==0x7d else 0))
                s=self.a+v+int(self.c);self.c=s>65535;self.a=self.nz(s&65535)
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x99:self.wr(self.fetch(2)+self.y,self.a)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif op==0x9e:self.wr(self.fetch(2)+self.x,0)
            elif op==0xa6:self.x=self.nz(self.rw(self.fetch(1)))
            elif op==0xea:pass
            elif op in (0x90,0xb0,0xf0,0xd0,0x80):
                d=self.fetch(1);take={0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]
                if take:self.pc+=d if d<128 else d-256
            else:raise AssertionError((hex(p),hex(op)))
        raise AssertionError('no return')

def z(rom,addr):
    p=off(addr);return rom[p:rom.index(0,p)]
def ptr(ram,p):return int.from_bytes(ram[p:p+3],'little')
def verify(rom):
    checks=0
    for page in range(PAGES):
        for rotation in range(COUNT):
            inv=[(rotation+i)%COUNT for i in range(24)]
            cpu=CPU(rom,inv,page);cpu.run(0x87A11B)
            expected={BUF+i*STRIDE+j for i in range(ROWS) for j in range(12)}
            assert cpu.writes==expected
            assert not ({p for p in cpu.reads if INV<=p<INV+96}-{INV+2*(page*ROWS+i)+j for i in range(ROWS) for j in range(2)})
            for row in range(ROWS):
                v=inv[page*ROWS+row];p=BUF+row*STRIDE
                flag=word(rom,0x85f026+v)&3
                assert cpu.ram[p:p+4]==bytes([6,13 if flag in (1,3) else 14,0,0]),(v,flag,cpu.ram[p:p+4])
                assert ptr(cpu.ram,p+4)==0x880000|word(rom,TABLE+2*v)
                sep=(row<ROWS-1 and v and inv[page*ROWS+row+1])
                assert ptr(cpu.ram,p+8)==(DASH if sep else EMPTY)
                checks+=1
                # Actual item ID and actual use index, not just page math.
                cpu.init(0x09eb,row+3)
                assert cpu.run(0x87A0AA)==v
                cpu.init(0x11c1,0);assert cpu.run(0x87BB04)==2*(page*ROWS+row)
                cpu.init(0x11b7,row+3)
                assert cpu.run(0x87A0F0)==(1 if v==17 else 0)
                assert cpu.run(0x87A45B,row)==(1 if v==0 else 0)
    # Test all 576 source/destination pairings, including page changes and
    # actual discard. Existing event compaction is left entirely untouched.
    slots=24
    for i in range(slots):
        for j in range(slots):
            inv=[1+(k%17) for k in range(slots)];cpu=CPU(rom,inv,i//ROWS)
            cpu.init(0x09eb,i%ROWS+3);cpu.init(0x11bb,j//ROWS);cpu.init(0x11b7,j%ROWS+3)
            cpu.run(0x879E36)
            expect=inv[:];expect[i],expect[j]=expect[j],expect[i]
            assert [cpu.rw(INV+2*k) for k in range(slots)]==expect,(i,j)
        cpu=CPU(rom,inv,i//ROWS);cpu.init(0x11b7,i%ROWS+3);cpu.run(0x879BF8)
        expect=inv[:];expect[i]=0;assert [cpu.rw(INV+2*k) for k in range(slots)]==expect
    assert read(rom,ROOT,len(root()))==root()
    assert read(rom,0x87941D,3)==b'\xc9\x06\0'
    assert read(rom,0x879FB1,3)==b'\xc9\x05\0' and read(rom,0x879FC7,3)==b'\xa9\x05\0'
    for ref in ROOT_REFS:assert read(rom,ref,3)==u24(ROOT)
    print(f'PASS: {checks} actual name/color/separator/selection/use/guard checks; {slots**2} actual slot swaps; {slots} discards; bounded WRAM and page reads.')
if __name__=='__main__':verify(Path(sys.argv[1]).read_bytes())
