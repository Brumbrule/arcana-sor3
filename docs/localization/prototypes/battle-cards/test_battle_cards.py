#!/usr/bin/env python3
"""Bounded instruction-level execution of native loader and new name hooks.
Only full text parser/rendering is stubbed; not an emulator or combat simulation.
"""
from build_battle_cards import *
import struct
class CPU:
    def __init__(self,rom):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.a=0;self.x=0xffff;self.y=0;self.stack=[];self.c=False;self.z=False;self.n=False;self.writes=set();self.calls=[];self.lookups=[]
    def rw(self,p):assert 0<=p<=len(self.ram)-2;return int.from_bytes(self.ram[p:p+2],'little')
    def init(self,p,v):struct.pack_into('<H',self.ram,p,v)
    def wr(self,p,v):assert 0<=p<=len(self.ram)-2;self.init(p,v);self.writes.update((p,p+1))
    def nz(self,v):v&=65535;self.z=v==0;self.n=bool(v&0x8000);return v
    def fetch(self,n):v=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return v
    def run(self,entry):
        self.pc=entry
        for _ in range(600):
            at=self.pc;op=self.fetch(1)
            if op==0xad:self.a=self.nz(self.rw(self.fetch(2)))
            elif op==0xb9:self.a=self.nz(self.rw(self.fetch(2)+self.y))
            elif op==0xa5:self.a=self.nz(self.rw(self.fetch(1)))
            elif op==0xaf:self.a=self.nz(word(self.rom,self.fetch(3)))
            elif op==0xbf:
                p=self.fetch(3)+self.x
                if TABLE<=p<TABLE+2*COUNT:self.lookups.append(p)
                self.a=self.nz(word(self.rom,p))
            elif op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x8d:self.wr(self.fetch(2),self.a)
            elif op==0x92:self.wr(self.rw(self.fetch(1)),self.a)
            elif op==0xe6:
                p=self.fetch(1);self.wr(p,self.nz(self.rw(p)+1))
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a*2)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0xa8:self.y=self.nz(self.a)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0xeb:self.a=((self.a&255)<<8)|(self.a>>8);self.z=(self.a&255)==0;self.n=bool(self.a&128)
            elif op in (0x88,0xc8):self.y=self.nz(self.y+(-1 if op==0x88 else 1))
            elif op==0xe8:self.x=self.nz(self.x+1)
            elif op in (0xc9,0xc0,0xe0):
                v=self.fetch(2);r={0xc9:self.a,0xc0:self.y,0xe0:self.x}[op];self.c=r>=v;self.nz(r-v)
            elif op in (0xf0,0xd0,0x90,0xb0,0x80):
                d=self.fetch(1)
                if {0xf0:self.z,0xd0:not self.z,0x90:not self.c,0xb0:self.c,0x80:True}[op]:self.pc+=d if d<128 else d-256
            elif op in (0x48,0xda,0x5a):self.stack.append(({0x48:'a',0xda:'x',0x5a:'y'}[op],{0x48:self.a,0xda:self.x,0x5a:self.y}[op]))
            elif op in (0x68,0xfa,0x7a):
                tag,v=self.stack.pop();assert tag=={0x68:'a',0xfa:'x',0x7a:'y'}[op];setattr(self,tag,self.nz(v))
            elif op==0x20:
                dest=(at&0xff0000)|self.fetch(2);self.stack.append(('ret',self.pc));self.pc=dest
            elif op==0x4c:self.pc=(at&0xff0000)|self.fetch(2)
            elif op==0x60:
                tag,p=self.stack.pop();assert tag=='ret';self.pc=p
            elif op==0x22:
                addr=self.fetch(3);assert addr==0x80A688 and self.a==0;self.calls.append((self.rw(0),self.rw(2)))
            elif op==0x6b:assert not self.stack;return self.a
            else:raise AssertionError((hex(at),hex(op)))
        raise AssertionError('No exit')

def get_name(rom,p):
    q=off(p);return rom[q:rom.index(0,q)]
def ptr(cpu,p):return cpu.rw(p)|(cpu.rw(p+2)<<16)
def check_menu(rom,page,vals):
    c=CPU(rom);c.init(0x11B9,page)
    for i,v in enumerate(vals):c.init(0x13A9+2*i,v)
    before=bytes(c.ram);status=c.run(LOAD_ENTRY)
    if page>=2 or vals[4*page]==0:
        assert status==0 and not c.writes and not c.calls;return
    assert status==1 and c.calls==[(ROOT&65535,5)]
    assert len(c.lookups)==4
    for i,(p,q) in enumerate(zip(NAME_SLOTS,QTY_SLOTS)):
        v=vals[4*page+i];ident=v&255;qty=v>>8;valid=ident if ident<COUNT else 0
        assert c.lookups[i]==TABLE+2*valid
        assert ptr(c,p)==(0x850000|word(rom,TABLE+2*valid))
        assert get_name(rom,ptr(c,p))==NAMES[valid].encode('latin1')
        expected=(b'*'+str(qty).encode()+b'\0\0') if ident else b'\0\0'
        assert c.ram[q:q+len(expected)]==expected
    allowed={0,1,2,3,4,5,0x20,0x21}|{p+j for p in NAME_SLOTS+QTY_SLOTS for j in range(4)}
    assert c.writes<=allowed and all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,c.ram)))
    assert c.ram[0x13a9:0x13b9]==before[0x13a9:0x13b9]

def check_msg(rom,ident,qty):
    c=CPU(rom);c.init(0x18a5,ident);c.init(0x18a7,qty);before=bytes(c.ram)
    c.run(MSG_ENTRY);valid=ident if ident<COUNT else 0
    assert c.calls==[(MESSAGE&65535,8)] and c.lookups==[TABLE+2*valid]
    assert c.rw(0x16db)==qty and get_name(rom,ptr(c,0x1598))==NAMES[valid].encode('latin1')
    assert c.writes=={0,1,2,3,0x1598,0x1599,0x159a,0x159b,0x16db,0x16dc}
    assert c.ram[0x18a5:0x18a9]==before[0x18a5:0x18a9]

def verify(prior,patched,report):
    assert len(patched)==len(prior)==0x200000 and sha(patched)==report['sha256']
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535
    assert sum(patched)&65535==word(patched,0x80ffde)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert read(patched,ROOT,len(root(prior)))==root(prior)
    assert read(patched,MESSAGE,len(message(prior)))==message(prior)
    assert read(patched,TABLE,len(catalogue(prior)))==catalogue(prior)
    menus=msgs=0
    # Each valid/invalid low ID, both pages, all four row positions, every normal quantity.
    for page in (0,1):
        for row in range(4):
            for ident in range(1,256):
                for qty in range(1,10):
                    vals=[((i%7)+1)|0x0900 for i in range(8)]
                    vals[page*4+row]=ident|(qty<<8);check_menu(patched,page,vals);menus+=1
    # Compact inventory of every legal occupied length; empty and final partial pages.
    for slots in range(9):
        for page in (0,1,2):
            vals=[((i%7)+1)|0x0100 if i<slots else 0 for i in range(8)];check_menu(patched,page,vals);menus+=1
    for ident in (*range(256),256,0xffff):
        for qty in (1,2,3):check_msg(patched,ident,qty);msgs+=1
    print(f'PASS: {menus} real loader executions and {msgs} announcement executions, range checks, pointer dispatch, quantity, unchanged inventory, widths and bounded ROM diff.')
    print(report)
if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);verify(prior,patched,report)
