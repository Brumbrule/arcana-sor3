#!/usr/bin/env python3
"""Execute patched dispatch, loader, lookup, native Add_Card and parser setup.
External SFX/tracker/parser entry points are stubbed; not full SNES emulation.
"""
from build_card_acquisition import *
import struct,itertools

INV=0x13A9
class CPU:
    def __init__(self,rom,values,ident):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.writes=set()
        self.a=0xaaaa;self.x=ident;self.y=0x5555;self.z=False;self.c=False;self.stack=[];self.calls=[];self.lookups=[]
        for i,v in enumerate(values):struct.pack_into('<H',self.ram,INV+2*i,v)
    def fetch(self,n):
        v=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return v
    def rw(self,p):
        assert 0<=p<=len(self.ram)-2;return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):
        assert 0<=p<=len(self.ram)-2;struct.pack_into('<H',self.ram,p,v&65535);self.writes.update((p,p+1))
    def nz(self,v):
        v&=65535;self.z=v==0;return v
    def add(self,v):
        n=self.a+v+int(self.c);self.c=n>65535;self.a=self.nz(n)
    def run(self,entry):
        self.pc=entry
        for _ in range(600):
            at=self.pc;op=self.fetch(1)
            if op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0xa5:self.a=self.nz(self.rw(self.fetch(1)))
            elif op==0xbd:self.a=self.nz(self.rw(self.fetch(2)+self.x))
            elif op==0xbf:
                p=self.fetch(3)+self.x;assert b.TABLE<=p<b.TABLE+2*b.COUNT;self.lookups.append(p);self.a=self.nz(word(self.rom,p))
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x8d:self.wr(self.fetch(2),self.a)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif op==0xe8:self.x=self.nz(self.x+1)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a<<1)
            elif op==0x18:self.c=False
            elif op==0x65:self.add(self.rw(self.fetch(1)))
            elif op==0x7d:self.add(self.rw(self.fetch(2)+self.x))
            elif op in (0xc9,0xc5,0xe0):
                v=self.rw(self.fetch(1)) if op==0xc5 else self.fetch(2);reg=self.x if op==0xe0 else self.a;self.c=reg>=v;self.nz(reg-v)
            elif op in (0xd0,0x90,0xf0,0x80):
                d=self.fetch(1)
                if {0xd0:not self.z,0x90:not self.c,0xf0:self.z,0x80:True}[op]:self.pc+=d if d<128 else d-256
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x68:
                t,v=self.stack.pop();assert t=='a';self.a=self.nz(v)
            elif op==0x20:
                dst=(at&0xff0000)|self.fetch(2);self.stack.append(('near',self.pc));self.pc=dst
            elif op==0x22:
                dst=self.fetch(3)
                if dst in (0x809C47,0x9885D2,0x80A688):
                    self.calls.append((dst,self.a,self.rw(0),self.rw(2)))
                    # Stubs may clobber A/X/Y, but native calls preserve scratch used
                    # by the original messages and processor width/DB convention.
                    self.a=0xdddd;self.x=0xeeee;self.y=0xffff
                else:
                    assert dst==f.FAR_LOOKUP;self.stack.append(('long',self.pc));self.pc=dst
            elif op==0x4c:self.pc=(at&0xff0000)|self.fetch(2)
            elif op==0x60:
                t,p=self.stack.pop();assert t=='near';self.pc=p
            elif op==0x6b:
                if not self.stack:return self.a
                t,p=self.stack.pop();assert t=='long';self.pc=p
            else:raise AssertionError((hex(at),hex(op)))
        raise AssertionError('No exit')

def expected(values,ident):
    out=list(values)
    for i,v in enumerate(values):
        if v==0:out[i]=0x100+ident;return out,True
        if v&255==ident and v&0xff00!=0x900:out[i]=v+0x100;return out,True
    return out,False

def check(rom,values,ident,entry):
    c=CPU(rom,values,ident);before=bytes(c.ram);result=c.run(entry)
    expected_vals,ok=expected(values,ident)
    assert result==0 and not c.stack # native Setup_Text_Parser return
    assert [c.rw(INV+2*i) for i in range(8)]==expected_vals
    assert c.rw(0x20)==ident
    assert c.rw(BUF+2)==0x85
    valid=ident if ident<b.COUNT else 0
    assert c.rw(BUF)==word(rom,b.TABLE+2*valid)
    assert c.lookups==[b.TABLE+2*valid]
    assert c.calls[-1]==(0x80A688,0,(ROOT if ok else FULL_ROOT)&65535,0x88 if ok else 8)
    assert [x[0] for x in c.calls]==([0x809C47,0x9885D2,0x80A688] if ok else [0x80A688])
    if ok:assert c.calls[0][1]==10
    allowed=set(range(BUF,BUF+4))|set(range(INV,INV+16))|{0,1,2,3,0x20,0x21}
    assert c.writes<=allowed and all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(before,c.ram)))

def verify(prior,patched,report):
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535
    assert sum(patched)&65535==word(patched,0x80ffde)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==bb or i in allowed for i,(a,bb) in enumerate(zip(prior,patched)))
    assert sha(patched)==report['sha256']
    cases=0
    # Legal card IDs; every slot and quantity, other full stacks, empty and
    # partially occupied inventories; duplicate full stacks and both aliases.
    for ident,row,qty,alias in itertools.product(range(1,8),range(8),range(1,10),(0,0x800000)):
        vals=[0x900|((ident%7)+1)]*8;vals[row]=qty*256|ident
        check(patched,vals,ident,ENTRY-alias);cases+=1
    for ident,n,alias in itertools.product(range(1,8),range(9),(0,0x800000)):
        vals=[0x900|ident]*n+[0]*(8-n)
        check(patched,vals,ident,ENTRY-alias);cases+=1
    # Bounded name lookup for out-of-catalogue IDs only; don't claim
    # invalid inventory/gameplay ID support. Exercise loader separately.
    for ident in (0,*range(8,256),0x100,0x7fff,0xffff):
        c=CPU(patched,[0]*8,0);c.pc=LOADER
        # Run from loader with a synthetic far return trampoline represented
        # by a real native wrapper at $87:A92E instead.
        c.a=ident;assert c.run(0x87A92E)==ident and not c.stack
        assert c.rw(BUF)==word(patched,b.TABLE) and c.rw(BUF+2)==0x85
        assert c.lookups==[b.TABLE] and c.writes==set(range(BUF,BUF+4));cases+=1
    print(f'PASS: {cases} actual dispatch/loader runs; both aliases, native inventory insertion/refusal, sound/tracker/parser calls, pointer selection, exact diff and checksum. Fixture={report["fixture"]}')

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes()
    for fixture in (False,True):
        out,report=build(prior,fixture)
        verify(prior,out,report)
