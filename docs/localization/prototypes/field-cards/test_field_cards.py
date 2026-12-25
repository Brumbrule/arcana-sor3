#!/usr/bin/env python3
"""Execute actual native quantity pass, new pointer pass and shared lookup.
The text layout is checked statically; not a full SNES emulator.
"""
from build_field_cards import *
import struct

class CPU:
    def __init__(self,rom,values):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.writes=set();self.reads=[];self.lookups=[];self.stack=[]
        self.a=self.x=self.y=0;self.z=self.c=False
        for i,v in enumerate(values):struct.pack_into('<H',self.ram,INV+2*i,v)
    def fetch(self,n):
        v=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return v
    def rw(self,p):
        assert 0<=p<=len(self.ram)-2;self.reads.append(p);return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):
        assert 0<=p<=len(self.ram)-2;struct.pack_into('<H',self.ram,p,v);self.writes.update((p,p+1))
    def nz(self,v):v&=65535;self.z=(v==0);return v
    def run(self,entry):
        self.pc=entry
        for _ in range(600):
            at=self.pc;opcode=self.fetch(1)
            if opcode==0xa2:self.x=self.nz(self.fetch(2))
            elif opcode==0xa0:self.y=self.nz(self.fetch(2))
            elif opcode==0xa9:self.a=self.nz(self.fetch(2))
            elif opcode==0xbd:self.a=self.nz(self.rw(self.fetch(2)+self.x))
            elif opcode==0xbf:
                p=self.fetch(3)+self.x;assert b.TABLE<=p<b.TABLE+2*b.COUNT;self.lookups.append(p);self.a=self.nz(word(self.rom,p))
            elif opcode==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif opcode==0xeb:self.a=((self.a&255)<<8)|(self.a>>8);self.z=(self.a&255)==0
            elif opcode==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif opcode==0x99:self.wr(self.fetch(2)+self.y,self.a)
            elif opcode==0xe8:self.x=self.nz(self.x+1)
            elif opcode in (0xe0,0xc9):
                v=self.fetch(2);reg=self.x if opcode==0xe0 else self.a;self.c=reg>=v;self.nz(reg-v)
            elif opcode in (0xd0,0x90):
                d=self.fetch(1)
                if (not self.z if opcode==0xd0 else not self.c):self.pc+=d if d<128 else d-256
            elif opcode==0xda:self.stack.append(('x',self.x))
            elif opcode==0xfa:
                t,v=self.stack.pop();assert t=='x';self.x=self.nz(v)
            elif opcode==0x22:
                dest=self.fetch(3);assert dest==FAR_LOOKUP;self.stack.append(('long',self.pc));self.pc=dest
            elif opcode==0x20:
                dest=(at&0xff0000)|self.fetch(2);assert dest==b.LOOKUP;self.stack.append(('near',self.pc));self.pc=dest
            elif opcode==0x60:
                t,p=self.stack.pop();assert t=='near';self.pc=p
            elif opcode==0x6b:
                if not self.stack:return self.a
                t,p=self.stack.pop();assert t=='long';self.pc=p
            elif opcode==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a*2)
            elif opcode==0xaa:self.x=self.nz(self.a)
            elif opcode==0x98:self.a=self.nz(self.y)
            elif opcode==0x18:self.c=False
            elif opcode==0x69:
                v=self.a+self.fetch(2)+int(self.c);self.c=v>65535;self.a=self.nz(v)
            elif opcode==0xa8:self.y=self.nz(self.a)
            else:raise AssertionError((hex(at),hex(opcode)))
        raise AssertionError('No exit')

def check(rom,values,entry):
    c=CPU(rom,values);before=bytes(c.ram);assert c.run(entry)==0 and c.x==16 and c.y==ROWS*STRIDE
    allowed={QTY+j for j in range(ROWS*2)}|{BUF+i*STRIDE+j for i in range(ROWS) for j in range(4)}
    assert c.writes==allowed
    assert c.reads==[INV+i*2 for i in range(ROWS)]*2
    for i,v in enumerate(values):
        ident=v&255;valid=ident if ident<b.COUNT else 0
        p=BUF+i*STRIDE;ptr=int.from_bytes(c.ram[p:p+4],'little');q=off(ptr)
        assert ptr==(0x850000|word(rom,b.TABLE+2*valid))
        assert rom[q:rom.index(0,q)]==b.NAMES[valid].encode('latin1')
        assert int.from_bytes(c.ram[QTY+2*i:QTY+2*i+2],'little')==v>>8
        assert c.lookups[i]==b.TABLE+2*valid
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,c.ram)))

def verify(prior,patched,report):
    assert len(patched)==len(prior)==0x200000 and sha(patched)==report['sha256']
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535
    assert sum(patched)&65535==word(patched,0x80ffde)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(prior,patched)))
    assert all(read(patched,a,3)==read(prior,a,3) for a in CALLERS+ROOT_REFS)
    assert read(patched,ROOT,HEADER_LEN)==read(prior,ROOT,HEADER_LEN)
    for i in range(ROWS):
        row=ROOT+HEADER_LEN+i*ROW_LEN
        assert read(patched,row,ROW_LEN)==b'\x02\x14\x14'+u24(BUF+i*STRIDE)+bytes([8,COUNT_X])+b'*\x11\0'+u24(QTY+2*i)+b'\r'
    assert read(patched,ROOT+ROOT_LEN-1,1)==b'\0'
    cases=0
    # Every legal/invalid low ID, every physical row, every normal quantity.
    for row in range(ROWS):
        for ident in range(256):
            for qty in range(10):
                vals=[((i%7)+1)|0x0900 for i in range(ROWS)];vals[row]=ident|(qty<<8)
                # Both aliases really execute on alternating inputs.
                check(patched,vals,ENTRY if (ident+qty)&1 else ENTRY-0x800000);cases+=1
    # Clear all stale names on every empty/partial extent; preserve duplicate
    # slots (same card held in distinct full stacks) and all raw high counts.
    for slots in range(9):
        vals=[0x0901 if i<slots else 0 for i in range(ROWS)];check(patched,vals,ENTRY);cases+=1
    for row in range(ROWS):
        for qty in range(10,256):
            vals=[0]*ROWS;vals[row]=1|(qty<<8);check(patched,vals,ENTRY);cases+=1
    print(f'PASS: {cases} actual loader runs; both ROM aliases, all eight name/count slots, bounded shared lookup, native quantity and inventory preserved, exact caller/root coverage and checksum.')
    print(report)

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);verify(prior,patched,report)
