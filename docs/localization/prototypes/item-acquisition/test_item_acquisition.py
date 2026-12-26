#!/usr/bin/env python3
"""Bounded instruction runner for actual item/chest dispatch and native insertion."""
from build_item_acquisition import *
import itertools

class CPU:
    def __init__(self,rom,values,ident,dp):
        self.rom=rom;self.ram=bytearray(b'\xa7'*0x2000);self.writes=set()
        self.a=0xaaaa;self.x=ident;self.z=self.c=False
        self.dp=dp;self.stack=[];self.calls=[];self.lookups=[]
        for i,v in enumerate(values):self.wr(INV+2*i,v)
        self.writes.clear()
    def read(self,p):return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):
        self.ram[p:p+2]=u16(v&65535);self.writes.update((p,p+1))
    def f(self,n):
        v=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return v
    def nz(self,v):
        v&=65535;self.z=v==0;return v
    def run(self,entry,near=False):
        self.pc=entry
        # A near-call loader is tested in isolation using a sentinel return.
        if near:self.stack.append(('near',None))
        for _ in range(600):
            at=self.pc;op=self.f(1)
            if op==0xa2:self.x=self.nz(self.f(2))
            elif op==0xa9:self.a=self.nz(self.f(2))
            elif op==0xa5:self.a=self.nz(self.read(self.dp+self.f(1)))
            elif op==0xbd:self.a=self.nz(self.read(self.f(2)+self.x))
            elif op==0xbf:
                p=self.f(3)+self.x
                assert TABLE<=p<TABLE+2*COUNT and p%2==0
                self.lookups.append(p);self.a=self.nz(word(self.rom,p))
            elif op==0x29:self.a=self.nz(self.a&self.f(2))
            elif op==0x85:self.wr(self.dp+self.f(1),self.a)
            elif op==0x8d:self.wr(self.f(2),self.a)
            elif op==0x9d:self.wr(self.f(2)+self.x,self.a)
            elif op==0xe8:self.x=self.nz(self.x+1)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a<<1)
            elif op in (0xc9,0xe0):
                v=self.f(2);reg=self.x if op==0xe0 else self.a;self.c=reg>=v;self.nz(reg-v)
            elif op in (0xd0,0x90,0xf0,0x80):
                d=self.f(1)
                if {0xd0:not self.z,0x90:not self.c,0xf0:self.z,0x80:True}[op]:self.pc+=d if d<128 else d-256
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x68:
                t,v=self.stack.pop();assert t=='a';self.a=self.nz(v)
            elif op==0x20:
                dst=(at&0xff0000)|self.f(2);self.stack.append(('near',self.pc));self.pc=dst
            elif op==0x22:
                dst=self.f(3);assert dst in (0x809C47,0x9885D2,0x80A688)
                self.calls.append((dst,self.a,self.read(self.dp),self.read(self.dp+2)))
                self.a=0xdddd;self.x=0xeeee
            elif op==0x4c:self.pc=(at&0xff0000)|self.f(2)
            elif op==0x60:
                t,p=self.stack.pop();assert t=='near'
                if p is None:return self.a
                self.pc=p
            elif op==0x6b:
                assert not self.stack;return self.a
            else:raise AssertionError((hex(at),hex(op)))
        raise AssertionError('No exit')

def check(rom,values,ident,alias,dp):
    c=CPU(rom,values,ident,dp);before=bytes(c.ram)
    expected=list(values);slot=next((i for i,v in enumerate(values[:SLOTS]) if v&255==0),None)
    ok=slot is not None
    if ok:expected[slot]=ident
    assert c.run(ENTRY-alias)==0 and not c.stack
    assert [c.read(INV+2*i) for i in range(len(values))]==expected
    assert c.read(dp+0x20)==ident
    assert c.read(BUF)==word(rom,TABLE+2*ident) and c.read(BUF+2)==0x88
    assert c.lookups==[TABLE+2*ident]
    assert c.calls[-1]==(0x80A688,0,(ROOT if ok else FULL_ROOT)&65535,0x88 if ok else 8)
    assert [x[0] for x in c.calls]==([0x809C47,0x9885D2,0x80A688] if ok else [0x80A688])
    if ok:assert c.calls[0][1]==10
    allowed=set(range(BUF,BUF+4))|{dp,dp+1,dp+2,dp+3,dp+0x20,dp+0x21}
    if ok:allowed|={INV+2*slot,INV+2*slot+1}
    assert c.writes<=allowed and all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,c.ram)))
    return ok

def verify(prior,patched,report):
    levels=[0,0]
    for ident,alias,dp in itertools.product(range(1,COUNT),(0,0x800000),(0,0x1e00)):
        # Empty, partially filled, full and every possible hole: preserve
        # later occupied slots, guard past the native 24-slot cap, and retry.
        for n in range(SLOTS+1):
            values=[1+i%17 if i<n else 0 for i in range(SLOTS)]+[0xbb00]*24
            levels[check(patched,values,ident,alias,dp)]+=1
        for slot in range(SLOTS):
            for empty in (0,0xff00):
                values=[1+i%17 for i in range(SLOTS)]+[0xbb00]*24;values[slot]=empty
                levels[check(patched,values,ident,alias,dp)]+=1
    # Invalid IDs exercise lookup only; native gameplay with invalid IDs is
    # not supported. Verify lookup bounds, original A and all scratch writes.
    invalid=0
    for ident,alias,dp in itertools.product((0,*range(COUNT,256),0x100,0x7fff,0xffff),(0,0x800000),(0,0x1e00)):
        c=CPU(patched,[0]*48,0,dp);c.a=ident
        assert c.run(LOADER-alias,near=True)==ident and not c.stack
        assert c.read(BUF)==word(patched,TABLE) and c.read(BUF+2)==0x88
        assert c.lookups==[TABLE] and c.writes==set(range(BUF,BUF+4));invalid+=1
    # Native card success handler, original names / item flags / cap, old
    # table and card diagnostic guard remain exactly unchanged.
    assert read(patched,SUCCESS,24)==read(prior,SUCCESS,24)
    assert read(patched,ROOT,19)==read(prior,ROOT,19)
    assert read(patched,0x87AA18,34)==read(prior,0x87AA18,34)
    assert read(patched,0x85EE9A,360)==read(prior,0x85EE9A,360)
    assert read(patched,0x85F038,89)==bytes(89)
    assert read(patched,0x83FA01,62)==read(prior,0x83FA01,62)
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535
    assert sum(patched)&65535==word(patched,0x80ffde)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    print(f"PASS {sum(levels)} native item chest dispatches ({levels[1]} successes, {levels[0]} full), {invalid} bounded lookup edges; both bank mirrors and D=$0000/$1E00; balanced stack; exact diff and checksum. fixture={report['fixture']}")

if __name__=='__main__':
    bases=[Path(p).read_bytes() for p in sys.argv[1:]]
    outputs=[]
    for src in bases:
        bad=bytearray(src);bad[42]^=1
        for invalid in (bad,src[:100]):
            try:build(invalid)
            except AssertionError:pass
            else:raise AssertionError('Bad input accepted')
        variants=[]
        for fixture in (False,True):
            rom,report=build(src,fixture);verify(src,rom,report);variants.append(rom)
        outputs.append(variants)
    assert all(v==outputs[0] for v in outputs)
    print('PASS both exact input variants produce identical normal and diagnostic outputs; wrong size/hash rejected.')
