#!/usr/bin/env python3
"""Independent narrow instruction simulator for the debug helper only.
This is not a SNES emulator; it checks stack balance, guards, exact WRAM writes,
and the displaced instructions using a deliberately limited opcode set.
"""
from build_combat_fixture import *

class CPU:
    def __init__(self,rom,area,party):
        self.rom=rom; self.ram=bytearray(b'\x5a'*0x10000)
        self.a=0x4567; self.x=0x1234; self.y=0x2345; self.p=0x45 # 16-bit A, X
        self.pc=WRAPPER; self.stack=[]; self.writes=set()
        for addr,v in [(0x1573,area),*[(0x155B+2*i,v) for i,v in enumerate(party)]]:self.ram[addr:addr+2]=u16(v)
        self.original=bytes(self.ram)
    def fetch(self,n=1):
        i=off(self.pc); self.pc+=n;return int.from_bytes(self.rom[i:i+n],'little')
    def word(self,addr):return int.from_bytes(self.ram[addr:addr+2],'little')
    def store(self,addr,v):
        assert addr>>16==0x7E
        addr &= 0xffff; self.ram[addr:addr+2]=u16(v); self.writes.add(addr)
    def nz(self,v):self.p=(self.p&0x7d)|(0x80 if v&0x8000 else 0)|(2 if v==0 else 0)
    def run(self):
        for _ in range(5000):
            c=self.fetch()
            if c==0x08:self.stack.append(self.p)
            elif c==0xc2:self.p &= ~self.fetch()
            elif c==0x48:self.stack.append(self.a)
            elif c==0xda:self.stack.append(self.x)
            elif c==0x5a:self.stack.append(self.y)
            elif c==0x68:self.a=self.stack.pop();self.nz(self.a)
            elif c==0xfa:self.x=self.stack.pop();self.nz(self.x)
            elif c==0x7a:self.y=self.stack.pop();self.nz(self.y)
            elif c==0x28:self.p=self.stack.pop()
            elif c==0xaf:
                addr=self.fetch(3);assert addr>>16==0x7e;self.a=self.word(addr&0xffff);self.nz(self.a)
            elif c==0xad:self.a=self.word(self.fetch(2));self.nz(self.a)
            elif c==0xa9:self.a=self.fetch(2);self.nz(self.a)
            elif c==0xa2:self.x=self.fetch(2);self.nz(self.x)
            elif c==0xc9:
                v=self.fetch(2);self.p=(self.p&~1)|int(self.a>=v);self.nz((self.a-v)&0xffff)
            elif c in (0x10,0xd0):
                delta=self.fetch();delta=delta-256 if delta>127 else delta
                if not self.p&(0x80 if c==0x10 else 2):self.pc+=delta
            elif c==0x20:
                target=self.fetch(2);self.stack.append(self.pc);self.pc=(self.pc&0xff0000)|target
            elif c==0x60:self.pc=self.stack.pop()
            elif c==0x8f:self.store(self.fetch(3),self.a)
            elif c==0x9f:self.store(self.fetch(3)+self.x,self.a)
            elif c==0xca:self.x=(self.x-1)&0xffff;self.nz(self.x)
            elif c==0x0a:
                self.p=(self.p&~1)|int(bool(self.a&0x8000));self.a=(self.a*2)&0xffff;self.nz(self.a)
            elif c==0x6b:break
            else:raise AssertionError(f'Unsupported instruction {c:02x} at {self.pc-1:06x}')
        else:raise AssertionError('No exit')
        assert not self.stack
        assert (self.x,self.y)==(0x1234,0x2345)

if __name__=='__main__':
    a,b,_=build(Path(sys.argv[1]).read_bytes())
    expected={}
    for first,words,v in CLEAR:
        for i in range(words):expected[first+2*i]=v
    expected.update(assignments())
    for area,party,should_run in [(0,[0,1,5,9],True),(1,[0,1,5,9],False),(0,[0,1,9,9],False),(0,[0,2,5,9],False),(0,[0,1,5,8],False),(0,[3,1,5,9],False)]:
        c=CPU(a,area,party);c.run()
        assert c.a==area*2
        assert c.writes==(set(expected) if should_run else set())
        assert all(c.word(addr)==v for addr,v in expected.items()) if should_run else c.ram==c.original
        print('PASS',area,party,'setup' if should_run else 'skipped',len(c.writes),'words')
    assert sum(a)&0xffff==int.from_bytes(a[0x7fde:0x7fe0],'little')
    assert len(a)==len(b)==0x200000
    assert [i for i,(x,y) in enumerate(zip(a,b)) if x!=y]==[off(COPY),off(COPY)+1]
    print('PASS exact A/B difference, checksum and guard/stack/write model')
