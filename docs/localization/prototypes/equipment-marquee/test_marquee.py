#!/usr/bin/env python3
"""Focused native-byte CPU and text viewport model (not a SNES emulator)."""
from build_marquee import *

class CPU:
    def __init__(self,rom,ids,char=0):
        self.rom=rom;self.ram=bytearray(b'\x5a'*65536);self.a=0;self.x=char;self.y=0
        self.c=self.z=False;self.stack=[];self.refresh=0;self.input=0
        self.writes=set()
        for addr,id in zip(SLOTS,ids):self.wr(addr+char,id)
        self.wr(0x10B1,0);self.wr(0,0x1234);self.wr(2,0x5678)
        self.writes.clear()
    def rw(self,p):return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):self.ram[p:p+2]=v.to_bytes(2,'little');self.writes.update((p,p+1))
    def run(self,pc,stop=None):
        def fetch(n):
            nonlocal pc
            v=int.from_bytes(read(self.rom,pc,n),'little');pc+=n;return v
        def nz(v):self.z=v==0
        for _ in range(500):
            if pc==stop:assert not self.stack;return
            op=fetch(1)
            if op==0x4c:pc=0x870000|fetch(2)
            elif op==0xa0:self.y=fetch(2);nz(self.y)
            elif op==0xbd:self.a=self.rw(fetch(2)+self.x);nz(self.a)
            elif op==0x20:t=fetch(2);self.stack.append(('pc',pc));pc=0x870000|t
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0x5a:self.stack.append(('y',self.y))
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x08:self.stack.append(('p',(self.c,self.z)))
            elif op==0x29:self.a&=fetch(2);nz(self.a)
            elif op in (0xc9,0xd9):
                v=fetch(2)
                if op==0xd9:v=self.rw(v+self.y)
                self.c=self.a>=v;self.z=self.a==v
            elif op in (0x90,0xf0,0xd0,0x80):
                d=fetch(1)
                if {0x90:not self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]:pc+=d if d<128 else d-256
            elif op==0xa9:self.a=fetch(2);nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=(self.a*2)&0xffff;nz(self.a)
            elif op==0xaa:self.x=self.a;nz(self.x)
            elif op==0xbf:self.a=word(self.rom,fetch(3)+self.x);nz(self.a)
            elif op==0x99:self.wr(fetch(2)+self.y,self.a)
            elif op==0xfa:k,self.x=self.stack.pop();assert k=='x';nz(self.x)
            elif op==0x7a:k,self.y=self.stack.pop();assert k=='y';nz(self.y)
            elif op==0x68:k,self.a=self.stack.pop();assert k=='a';nz(self.a)
            elif op==0x28:k,flags=self.stack.pop();assert k=='p';self.c,self.z=flags
            elif op==0x60:k,pc=self.stack.pop();assert k=='pc'
            elif op==0x6b:assert not self.stack;return
            elif op==0xb9:self.a=self.rw(fetch(2)+self.y);nz(self.a)
            elif op==0xad:self.a=self.rw(fetch(2));nz(self.a)
            elif op==0x3a:self.a=(self.a-1)&0xffff;nz(self.a)
            elif op==0x1a:self.a=(self.a+1)&0xffff;nz(self.a)
            elif op==0x18:self.c=False
            elif op==0x79:self.a=(self.a+self.rw(fetch(2)+self.y)+int(self.c))&0xffff;nz(self.a)
            elif op==0xee:p=fetch(2);v=(self.rw(p)+1)&0xffff;self.wr(p,v);nz(v)
            elif op==0x9c:self.wr(fetch(2),0)
            elif op==0xa5:self.a=self.rw(fetch(1));nz(self.a)
            elif op==0x85:self.wr(fetch(1),self.a)
            elif op==0x22:
                dst=fetch(3)
                if dst==0x80A00F:
                    self.a=self.input;self.x=0x32;self.y=0x4567;self.c=True;nz(self.a)
                elif dst==0x80A688:
                    assert self.a==0 and self.rw(0)==PANEL&0xffff and self.rw(2)==PANEL>>16
                    self.refresh+=1
                    # Model just parser scheduling, not its execution. Clobber
                    # registers/scratch to test preservation.
                    self.a=0xfedc;self.x=0x3210;self.y=0x1111;self.c=False;nz(self.a)
                    self.wr(0,0xaaaa);self.wr(2,0xbbbb);self.wr(0x10B1,1)
                else:raise AssertionError(f'Native call {dst:06x}')
            else:raise AssertionError(f'Unsupported opcode {op:02x} at {pc-1:06x}')
        raise AssertionError('No native return')
    def lines(self):
        return [z(self.rom,int.from_bytes(self.ram[BUFFER+i*STRIDE:BUFFER+i*STRIDE+3],'little')) for i in range(3)]
    def tick(self,busy=False,pressed=False):
        self.wr(0x10B1,int(busy));self.writes.clear();self.input=0x8000 if pressed else 0
        self.run(POLL)
        assert self.a==self.input and self.x==0x32 and self.y==0x4567 and self.c and self.z==(self.input==0)
        assert self.rw(0)==0x1234 and self.rw(2)==0x5678
        permitted={BUFFER+i*STRIDE+j for i in range(3) for j in range(12)}|{DIRTY,DIRTY+1,0,1,2,3,0x10B1,0x10B2}
        assert self.writes<=permitted

def verify(base):
    prior,_=sep.build(base,True);rom,m=build(base)
    assert sha(rom)==m['sha256']
    assert len(rom)==len(prior)==0x200000
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    addresses=set()
    for e in m['edits']:
        p=off(int(e['address'],16));addresses.update(range(p,p+e['length']))
    assert all(i in addresses for i,(a,b) in enumerate(zip(rom,prior)) if a!=b)
    assert read(rom,RETURN,0x87A405-RETURN)==read(prior,RETURN,0x87A405-RETURN)
    panel=read(rom,PANEL,len(OLD_PANEL))
    expected=bytearray(OLD_PANEL)
    for i in range(3):expected[expected.index(b'\x10'+u24(BUFFER+i*STRIDE))]=0x14
    assert panel==bytes(expected)
    for addr in POLL_REFS:
        assert read(rom,addr-1,6)==b'\x07'+u24(POLL)+b'\0\x80'
    for id in range(COUNT):
        canon=z(rom,0x880000|word(rom,vn.NAME_TABLE+2*id)) if id else b'-'*16
        frames=variants(base,canon)
        n=word(rom,TABLE+4*id);p=0x840000|word(rom,TABLE+4*id+2)
        assert n==len(frames)
        actual=[]
        for i in range(n):
            ptr=int.from_bytes(read(rom,p+4*i,3),'little')
            assert read(rom,p+4*i+3,1)==b'\0'
            actual.append(z(rom,ptr))
        assert actual==frames and all(width(base,f)<=LIMIT for f in actual)
        assert actual[0]==canon[:len(actual[0])] and canon.endswith(actual[-1])
        for k in range(3):
            ids=[0,0,0];ids[k]=id|(k<<8)
            cpu=CPU(rom,ids,char=k*2);cpu.run(HOOK,RETURN)
            assert cpu.x==k*2
            assert cpu.lines()[k]==frames[0]
            assert cpu.writes=={BUFFER+i*STRIDE+j for i in range(3) for j in range(12)}
    # Independent state for three simultaneously scrolling labels.
    ids=[15,58,90];cpu=CPU(rom,ids);cpu.run(HOOK,RETURN)
    names=[z(rom,0x880000|word(rom,vn.NAME_TABLE+2*i)) for i in ids]
    frames=[variants(base,name) for name in names]
    index=[0]*3;delay=[WAIT]*3;refresh=0
    assert all(len(f)>1 for f in frames)
    for t in range(1000):
        busy=t%41==0;pressed=t%67==0;dirty=False
        if not (busy or pressed):
            for i,f in enumerate(frames):
                delay[i]-=1
                if delay[i]==0:
                    index[i]=(index[i]+1)%len(f)
                    delay[i]=WAIT if index[i] in (0,len(f)-1) else STEP
                    dirty=True
        refresh+=int(dirty)
        cpu.tick(busy,pressed)
        assert cpu.lines()==[f[k] for f,k in zip(frames,index)]
        assert cpu.refresh==refresh
        assert [cpu.rw(BUFFER+i*STRIDE+10) for i in range(3)]==delay
    # Short/empty/invalid: no redraw, no name overflow; re-init resets phases.
    cpu=CPU(rom,[1,0,255]);cpu.run(HOOK,RETURN)
    snapshot=cpu.lines()
    for _ in range(200):cpu.tick()
    assert cpu.refresh==0 and cpu.lines()==snapshot
    print(f'PASS: all {COUNT} IDs in three slots; {len(frames)} simultaneous independent marquees over 1000 polls, {refresh} redraws; B/busy guards, exact buffer bounds, parser registration, native stat bytes, checksum')

if __name__=='__main__':verify(Path(sys.argv[1]).read_bytes())
