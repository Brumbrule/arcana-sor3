#!/usr/bin/env python3
"""Execute the native learning loop and new 65C816 helpers in a bounded model.
Only the original multiplication service is modeled by its documented result.
This is not a full SNES or text-renderer emulation.
"""
from build_spell_learning import *

class CPU:
    def __init__(self,r,ids):
        self.r=r;self.ram=bytearray([0xa5])*65536
        self.a=len(ids);self.x=0;self.y=0;self.pc=0x87813e
        self.m=16;self.c=self.z=self.n=False;self.stack=[];self.writes=set()
        self.stopped=False
        for i,v in enumerate(reversed(ids)):self.init(0x11b5+2*i,v,2)
    def init(self,p,v,n):self.ram[p:p+n]=v.to_bytes(n,'little')
    def rd(self,p,n=1):
        p&=0xffffff
        if p<=0x1fff or 0x7e0000<=p<=0x7effff:
            return int.from_bytes(self.ram[(p&65535):(p&65535)+n],'little')
        return int.from_bytes(read(self.r,p,n),'little')
    def wr(self,p,v,n=1):
        assert 0<=p<=0xffff-n+1
        self.init(p,v&((1<<(8*n))-1),n);self.writes.update(range(p,p+n))
    def fetch(self,n=1):
        v=self.rd(self.pc,n);self.pc+=n;return v
    def nz(self,v,bits=16):
        self.z=not (v&((1<<bits)-1));self.n=bool(v&(1<<(bits-1)))
    def la(self,v):
        mask=(1<<self.m)-1;self.a=(self.a&~mask)|(v&mask);self.nz(v,self.m)
    def branch(self,cond):
        d=self.fetch();d=d if d<128 else d-256
        if cond:self.pc+=d
    def run(self):
        for _ in range(5000):
            if self.stopped:return
            op=self.fetch();n=self.m//8;mask=(1<<self.m)-1;aa=self.a&mask
            if op==0x3a:self.la(aa-1)
            elif op==0x0a:self.c=bool(aa&(1<<(self.m-1)));self.la(aa<<1)
            elif op==0xa8:self.y=self.a;self.nz(self.y)
            elif op==0xaa:self.x=self.a;self.nz(self.x)
            elif op==0x8a:self.la(self.x)
            elif op==0xa2:self.x=self.fetch(2);self.nz(self.x)
            elif op==0xa0:self.y=self.fetch(2);self.nz(self.y)
            elif op==0xa6:self.x=self.rd(self.fetch(),2);self.nz(self.x)
            elif op==0x5a:self.stack.append(('y',self.y))
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0x7a:
                k,self.y=self.stack.pop();assert k=='y';self.nz(self.y)
            elif op==0xfa:
                k,self.x=self.stack.pop();assert k=='x';self.nz(self.x)
            elif op==0xb9:self.la(self.rd(self.fetch(2)+self.y,n))
            elif op==0xbf:self.la(self.rd(self.fetch(3)+self.x,n))
            elif op==0xa9:self.la(self.fetch(n))
            elif op==0xa5:self.la(self.rd(self.fetch(),n))
            elif op==0xb7:self.la(self.rd(self.rd(self.fetch(),3)+self.y,n))
            elif op==0x85:self.wr(self.fetch(),aa,n)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,aa,n)
            elif op==0x92:self.wr(self.rd(self.fetch(),2),aa,n)
            elif op in (0xc9,0xcf):
                v=self.fetch(n) if op==0xc9 else self.rd(self.fetch(3),n)
                self.c=aa>=v;self.nz(aa-v,self.m)
            elif op==0x89:self.nz(aa&self.fetch(n),self.m)
            elif op==0x18:self.c=False
            elif op in (0x65,0x69):
                v=self.rd(self.fetch(),n) if op==0x65 else self.fetch(n)
                val=aa+v+int(self.c);self.c=val>mask;self.la(val)
            elif op==0xe6:
                p=self.fetch();v=(self.rd(p,n)+1)&mask;self.wr(p,v,n);self.nz(v,self.m)
            elif op==0xe8:self.x=(self.x+1)&65535;self.nz(self.x)
            elif op==0xc8:self.y=(self.y+1)&65535;self.nz(self.y)
            elif op==0x88:self.y=(self.y-1)&65535;self.nz(self.y)
            elif op in (0x90,0xb0,0xf0,0xd0,0x10,0x80):
                self.branch({0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x10:not self.n,0x80:True}[op])
            elif op in (0xe2,0xc2):
                v=self.fetch();assert v==0x20;self.m=8 if op==0xe2 else 16
            elif op==0x20:
                dst=(self.pc&0xff0000)|self.fetch(2);self.stack.append(('near',self.pc));self.pc=dst
            elif op==0x22:
                dst=self.fetch(3)
                if dst==0x808a39:self.wr(0,(self.a*self.x)&65535,2)
                else:self.stack.append(('far',self.pc));self.pc=dst
            elif op==0x4c:self.pc=(self.pc&0xff0000)|self.fetch(2)
            elif op==0x5c:self.pc=self.fetch(3)
            elif op in (0x60,0x6b):
                if not self.stack:
                    assert op==0x60;self.stopped=True
                else:
                    k,self.pc=self.stack.pop();assert k==('near' if op==0x60 else 'far')
            else:raise AssertionError((hex(self.pc-1),hex(op)))
        raise AssertionError('instruction limit exceeded')

def check(r,ids):
    c=CPU(r,ids);before=bytes(c.ram);c.run()
    assert c.stopped and not c.stack and c.m==16
    for i,ident in enumerate(ids):
        p=SLOTS[i];ptr=int.from_bytes(c.ram[p:p+3],'little')
        if COUNT<=ident<LEGACY_COUNT:
            assert ptr==p+4
            expected=legacy(r,ident)
            assert c.ram[ptr:ptr+len(expected)+1]==expected+b'\0'
            assert c.ram[ptr+len(expected)+1:p+SLOT_BYTES]==before[ptr+len(expected)+1:p+SLOT_BYTES]
        else:
            valid=ident if ident<COUNT else 0
            assert ptr==0x890000|word(r,TABLE+2*valid)
            assert c.ram[p+4:p+SLOT_BYTES]==before[p+4:p+SLOT_BYTES]
        assert c.ram[p+3]==0
    assert c.writes<=set(range(6))|set(range(SLOTS[0],SLOTS[0]+SLOT_BYTES*len(ids)))
    for i in range(len(ids),len(SLOTS)):
        p=SLOTS[i];assert c.ram[p:p+SLOT_BYTES]==before[p:p+SLOT_BYTES]
    assert c.ram[0x11b5:0x11bb]==before[0x11b5:0x11bb]

def main(prior,r):
    n=0
    for count in (1,2,3):
        for pos in range(count):
            for ident in (*range(256),256,0x1001,0xffff):
                ids=[33,79,77][:count];ids[pos]=ident;check(r,ids);n+=1
    for actor,lv,ids in progression(r):check(r,ids);n+=1
    for a,p in zip(SCRIPTS,SLOTS):assert read(r,a,4)==b'\x14'+u24(p)
    assert read(r,SETUP_CALL,3)==u24(NEW_SETUP)
    assert read(r,NEW_SETUP,SETUP_LEN+2)==read(prior,OLD_SETUP,SETUP_LEN-1)+b'\x02\x00\x00'
    print(f'PASS {n} learning cases: native loop, ordering, pointer contents, all 82 IDs and invalid IDs, native fallback copy, unchanged other scratch records, balanced stack and bounded writes.')
    print('PASS 81 real level progression events; 1-3 learned names; original table retained; message callsites and origin reset verified.')

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();r,report=build(prior);main(prior,r)
