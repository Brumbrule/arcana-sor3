#!/usr/bin/env python3
"""Focused execution of emitted 65C816 code and independent clipped-pixel checks.
Not an SNES emulator; the native parser, scheduler and DMA are modeled.
"""
from build_pixel_marquee import *
import struct

class CPU:
    def __init__(self,rom,ids,char=0):
        self.rom=rom;self.ram=bytearray(b'\x5a'*65536);self.a=0;self.x=char;self.y=0
        self.c=self.z=False;self.stack=[];self.input=0;self.writes=set()
        for addr,id in zip(SLOTS,ids):self.wr(addr+char,id)
        for addr,val in ((0x10B1,0),(0x111F,0),(0x111D,0xffff),(0x109B,7),(0x109D,19),
                         (0x109F,18),(0x10A1,8),(0x10A3,1),(0x10C1,1),
                         (0,0x1234),(2,0x5678),(4,0xabcd)):
            self.wr(addr,val)
        self.writes.clear()
    def rw(self,p):return int.from_bytes(self.ram[p:p+2],'little')
    def wr(self,p,v):self.ram[p:p+2]=v.to_bytes(2,'little');self.writes.update((p,p+1))
    def run(self,pc,stop=None):
        def fetch(n):
            nonlocal pc
            v=int.from_bytes(read(self.rom,pc,n),'little');pc+=n;return v
        def nz(v):self.z=v==0
        def pop(tag):
            k,v=self.stack.pop();assert k==tag;return v
        def adc(v):
            res=self.a+v+int(self.c);self.c=res>0xffff;self.a=res&0xffff;nz(self.a)
        for _ in range(6000):
            if pc==stop:assert not self.stack;return
            op=fetch(1)
            if op==0x4c:pc=0x870000|fetch(2)
            elif op==0xa0:self.y=fetch(2);nz(self.y)
            elif op==0xa2:self.x=fetch(2);nz(self.x)
            elif op==0xbd:self.a=self.rw(fetch(2)+self.x);nz(self.a)
            elif op==0x20:t=fetch(2);self.stack.append(('pc',pc));pc=0x870000|t
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0x5a:self.stack.append(('y',self.y))
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x08:self.stack.append(('p',(self.c,self.z)))
            elif op==0x29:self.a&=fetch(2);nz(self.a)
            elif op in (0xc9,0xd9,0xe0):
                v=fetch(2)
                if op==0xd9:v=self.rw(v+self.y)
                reg=self.x if op==0xe0 else self.a
                self.c=reg>=v;self.z=reg==v
            elif op in (0x90,0xf0,0xd0,0x80):
                d=fetch(1)
                if {0x90:not self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]:pc+=d if d<128 else d-256
            elif op==0xa9:self.a=fetch(2);nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=(self.a*2)&0xffff;nz(self.a)
            elif op==0xaa:self.x=self.a;nz(self.x)
            elif op==0x8a:self.a=self.x;nz(self.a)
            elif op==0xbf:self.a=word(self.rom,fetch(3)+self.x);nz(self.a)
            elif op==0xb7:
                p=fetch(1);src=int.from_bytes(self.ram[p:p+3],'little')+self.y
                self.a=word(self.rom,src);nz(self.a)
            elif op==0x05:self.a|=self.rw(fetch(1));nz(self.a)
            elif op==0x99:self.wr(fetch(2)+self.y,self.a)
            elif op==0x9f:
                dst=fetch(3)+self.x;assert dst>>16==0x7e;self.wr(dst&0xffff,self.a)
            elif op==0xfa:self.x=pop('x');nz(self.x)
            elif op==0x7a:self.y=pop('y');nz(self.y)
            elif op==0x68:self.a=pop('a');nz(self.a)
            elif op==0x28:self.c,self.z=pop('p')
            elif op==0x60:pc=pop('pc')
            elif op==0x6b:assert not self.stack;return
            elif op==0xb9:self.a=self.rw(fetch(2)+self.y);nz(self.a)
            elif op==0xad:self.a=self.rw(fetch(2));nz(self.a)
            elif op==0x3a:self.a=(self.a-1)&0xffff;nz(self.a)
            elif op==0x1a:self.a=(self.a+1)&0xffff;nz(self.a)
            elif op==0xc8:self.y=(self.y+1)&0xffff;nz(self.y)
            elif op==0x18:self.c=False
            elif op==0x69:adc(fetch(2))
            elif op==0x79:adc(self.rw(fetch(2)+self.y))
            elif op==0xee:p=fetch(2);v=(self.rw(p)+1)&0xffff;self.wr(p,v);nz(v)
            elif op==0x9c:self.wr(fetch(2),0)
            elif op==0xa5:self.a=self.rw(fetch(1));nz(self.a)
            elif op==0x85:self.wr(fetch(1),self.a)
            elif op==0x8d:self.wr(fetch(2),self.a)
            elif op==0x22:
                assert fetch(3)==0x80A00F
                self.a=self.input;self.x=0x32;self.y=0x4567;self.c=True;nz(self.a)
            else:raise AssertionError(f'Unsupported opcode {op:02x} at {pc-1:06x}')
        raise AssertionError('No native return')
    def init(self):self.run(HOOK,RETURN)
    def tick(self,busy=False,pressed=False,dirty=False,invalid=False):
        self.wr(0x10B1,int(busy));self.wr(0x111F,0x1234 if dirty else 0)
        self.wr(0x111D,0xffff);self.wr(0x109F,16 if invalid else 18)
        self.writes.clear();self.input=0x8000 if pressed else 0
        self.run(POLL)
        assert self.a==self.input and self.x==0x32 and self.y==0x4567 and self.c and self.z==(self.input==0)
        assert (self.rw(0),self.rw(2),self.rw(4))==(0x1234,0x5678,0xabcd)
        if busy or pressed or dirty or invalid:assert not self.writes
    def line(self,i):
        ptr=int.from_bytes(self.ram[BUFFER+i*STRIDE:BUFFER+i*STRIDE+3],'little')
        return m.z(self.rom,ptr)
    def pixels(self,i):
        out=[]
        for y in range(ROW_Y[i],ROW_Y[i]+HEIGHT):
            row=[]
            for col in range(TILES):
                p=(row_address(y)&0xffff)+16*col
                v=self.rw(p)
                assert v&0xff==0xff
                row.extend(1-((v>>(15-b))&1) for b in range(8))
            out.append(row)
        return out

def name_for(rom,id):
    return m.z(rom,0x880000|word(rom,m.vn.NAME_TABLE+2*id)) if id else b'-'*16

def expected_pixels(rom,id,s):
    # Independent unpack of contiguous 144-bit packed glyph stream,
    # then direct crop/pad (not the phase-strips algorithm).
    f=int.from_bytes(read(rom,0x80AC2B,3),'little')
    rows=[[] for _ in range(12)]
    for ch in name_for(rom,id):
        w=width(rom,bytes([ch]))
        glyph=int.from_bytes(read(rom,f+(ch-32)*18,18),'big')
        for y in range(12):
            rows[y].extend((glyph>>(143-y*12-x))&1 for x in range(w))
    return [[0]*4+row[s:s+96]+[0]*4 for row in rows]

def allowed_rows(slot):
    return {((row_address(y)&0xffff)+16*c+b) for y in range(ROW_Y[slot],ROW_Y[slot]+HEIGHT)
            for c in range(TILES) for b in range(2)}

def verify(base):
    prior,_=m.build(base);rom,info=build(base)
    assert sha(rom)==info['sha256']
    assert len(rom)==len(prior)==0x200000
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    addresses=set()
    for e in info['edits']:
        p=off(int(e['address'],16));addresses.update(range(p,p+e['length']))
    assert all(i in addresses for i,(a,b) in enumerate(zip(rom,prior)) if a!=b)
    assert read(rom,PANEL,len(m.OLD_PANEL))==read(prior,PANEL,len(m.OLD_PANEL))
    assert read(rom,RETURN,0x87A405-RETURN)==read(prior,RETURN,0x87A405-RETURN)
    for a in m.POLL_REFS:assert read(rom,a,3)==u24(POLL)
    permitted_state={BUFFER+i*STRIDE+j for i in range(3) for j in range(12)}|{DIRTY,DIRTY+1,0,1,2,3,4,5,0x111D,0x111E,0x111F,0x1120}
    # All IDs and each equipment slot; initial native text pointer exact.
    for id in range(COUNT):
        n=word(rom,PIX_TABLE+4*id)
        assert n==max(1,width(base,name_for(rom,id))-LIMIT+1)
        for slot in range(3):
            ids=[0,0,0];ids[slot]=id
            cpu=CPU(rom,ids,char=slot*2);cpu.init()
            assert cpu.x==slot*2
            assert cpu.line(slot)==m.variants(base,name_for(rom,id))[0]
            assert cpu.rw(BUFFER+slot*STRIDE+4)==n
            cpu.tick()
            if n==1:assert not (cpu.writes & set.union(*map(allowed_rows,range(3))))
            else:
                assert cpu.pixels(slot)==expected_pixels(rom,id,0)
                assert cpu.writes<=permitted_state|allowed_rows(slot)
                cpu.wr(BUFFER+slot*STRIDE+10,1)
                for s in range(1,n):
                    cpu.tick()
                    assert cpu.rw(BUFFER+slot*STRIDE+8)==s
                    assert cpu.pixels(slot)==expected_pixels(rom,id,s)
                    assert cpu.writes<=permitted_state|allowed_rows(slot)
                    assert cpu.rw(0x111D)==DIRTY_START and cpu.rw(0x111F)==DIRTY_END
                    cpu.wr(BUFFER+slot*STRIDE+10,1)
                cpu.tick();assert cpu.pixels(slot)==expected_pixels(rom,id,0)
    # 3 names, independent timers; every changed frame exactly one pixel
    # (except intentional restart) and all other words untouched.
    ids=[15,58,90];cpu=CPU(rom,ids);cpu.init()
    counts=[word(rom,PIX_TABLE+4*i) for i in ids]
    index=[-1]*3;delay=[1]*3;updates=0;per_slot=[0]*3
    for t in range(750):
        busy=t%41==0;pressed=t%67==0;dirty=t%53==0;invalid=t%109==0
        changing=[]
        if not (busy or pressed or dirty or invalid):
            for i,n in enumerate(counts):
                delay[i]-=1
                if delay[i]==0:
                    index[i]=(index[i]+1)%n;delay[i]=WAIT if index[i] in (0,n-1) else STEP
                    changing.append(i);per_slot[i]+=1
        cpu.tick(busy,pressed,dirty,invalid)
        union=set().union(*(allowed_rows(i) for i in changing))
        assert cpu.writes<=permitted_state|union
        assert union<=cpu.writes
        for i,k in enumerate(index):
            if k>=0:assert cpu.pixels(i)==expected_pixels(rom,ids[i],k)
        if changing:
            updates+=1
            assert cpu.rw(0x111D)==DIRTY_START and cpu.rw(0x111F)==DIRTY_END
        assert [cpu.rw(BUFFER+i*STRIDE+10) for i in range(3)]==delay, (t, index, delay, [cpu.rw(BUFFER+i*STRIDE+10) for i in range(3)], changing, busy,pressed,dirty,invalid)
    # Re-init on another character with stationary names then back.
    cpu.x=2
    for addr,id in zip(SLOTS,[1,2,3]):cpu.wr(addr+2,id)
    cpu.init();before=bytes(cpu.ram[0x4000:0x4680])
    for _ in range(4):cpu.tick()
    assert bytes(cpu.ram[0x4000:0x4680])==before
    cpu.x=0;cpu.init();cpu.tick()
    for i,id in enumerate(ids):assert cpu.pixels(i)==expected_pixels(rom,id,0)
    print(f'PASS: {COUNT} IDs × 3 slots, every pixel frame of all long names; 750 mixed polls, {updates} dirty uploads, per-slot updates {per_slot}; exact clipping, native colors, timers, transitions, guards, checksum and preserved stats script')

if __name__=='__main__':verify(Path(sys.argv[1]).read_bytes())
