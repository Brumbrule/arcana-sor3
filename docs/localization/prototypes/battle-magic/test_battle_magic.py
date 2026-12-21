#!/usr/bin/env python3
"""Bounded execution of actual emitted 65c816 instructions plus native cast/guard tails.
Not a PPU or event-engine integration test. User ROM stays local.
"""
from build_battle_magic import *
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-items'))
from test_field_items import CPU as Base,ptr,z

class CPU(Base):
    def __init__(self,rom,values,actor=0,index=0,obj=2):
        super().__init__(rom,[],0)
        self.obj=obj;self.init(ACTOR,obj);self.init(CUR+obj,index);self.init(MEMBER+obj,actor)
        self.init(0x11c1,2)
        for i,v in enumerate((0,1,5,9)):self.init(0x11f3+2*i,v)
        for t in range(4):
            for i,v in enumerate(values if t==actor else [0]*SLOTS):self.init(SPELLS+64*t+2*i,v)
    def run(self,pc,a=0):
        self.a=a;self.pc=pc;self.stack=[]
        for _ in range(500):
            p=self.pc;op=self.fetch(1)
            if op==0x20: target=0x870000|self.fetch(2);self.stack.append(('ret',self.pc));self.pc=target
            elif op==0x4c:self.pc=0x870000|self.fetch(2)
            elif op==0x60:
                if not self.stack:return self.a
                tag,ret=self.stack.pop();assert tag=='ret';self.pc=ret
            elif op==0x6b:assert not self.stack;return self.a
            elif op in (0xad,0xbd,0xb9,0xa5):self.a=self.nz(self.rw(self.fetch(1 if op==0xa5 else 2)+(self.x if op==0xbd else self.y if op==0xb9 else 0)))
            elif op==0xbf:self.a=self.nz(word(self.rom,self.fetch(3)+self.x))
            elif op==0xb2:self.a=self.nz(self.rw(self.rw(self.fetch(1))))
            elif op==0xa9:self.a=self.nz(self.fetch(2))
            elif op==0xa0:self.y=self.nz(self.fetch(2))
            elif op==0xa2:self.x=self.nz(self.fetch(2))
            elif op==0xae:self.x=self.nz(self.rw(self.fetch(2)))
            elif op==0xac:self.y=self.nz(self.rw(self.fetch(2)))
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=self.nz(self.a*2&65535)
            elif op==0xaa:self.x=self.nz(self.a)
            elif op==0xa8:self.y=self.nz(self.a)
            elif op==0x98:self.a=self.nz(self.y)
            elif op==0x8a:self.a=self.nz(self.x)
            elif op==0xda:self.stack.append(('x',self.x))
            elif op==0xfa:tag,v=self.stack.pop();assert tag=='x';self.x=self.nz(v)
            elif op==0x48:self.stack.append(('a',self.a))
            elif op==0x68:tag,v=self.stack.pop();assert tag=='a';self.a=self.nz(v)
            elif op==0xc8:self.y=self.nz(self.y+1&65535)
            elif op==0x3a:self.a=self.nz(self.a-1&65535)
            elif op==0x1a:self.a=self.nz(self.a+1&65535)
            elif op==0x29:self.a=self.nz(self.a&self.fetch(2))
            elif op==0x49:self.a=self.nz(self.a^self.fetch(2))
            elif op==0x89:self.z=(self.a&self.fetch(2))==0
            elif op in (0xc9,0xc0,0xc5,0xd9):
                v=self.rw(self.fetch(1)) if op==0xc5 else self.rw(self.fetch(2)+self.y) if op==0xd9 else self.fetch(2)
                r=self.y if op==0xc0 else self.a;self.c=r>=v;self.z=r==v
            elif op==0x18:self.c=False
            elif op in (0x69,0x65,0x7d):
                v=self.fetch(2) if op==0x69 else self.rw(self.fetch(1) if op==0x65 else self.fetch(2)+self.x)
                s=self.a+v+int(self.c);self.c=s>65535;self.a=self.nz(s&65535)
            elif op==0x85:self.wr(self.fetch(1),self.a)
            elif op==0x99:self.wr(self.fetch(2)+self.y,self.a)
            elif op==0x9d:self.wr(self.fetch(2)+self.x,self.a)
            elif op==0x8d:self.wr(self.fetch(2),self.a)
            elif op==0xea:pass
            elif op in (0x90,0xb0,0xf0,0xd0,0x80):
                d=self.fetch(1);take={0x90:not self.c,0xb0:self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]
                if take:self.pc+=d if d<128 else d-256
            else:raise AssertionError((hex(p),hex(op)))
        raise AssertionError('no return')

def check(prior,patched,report):
    adr=report['addresses'];cases=casts=nav=arrows=cursor_cases=guards=0
    def loaded(c,vals,slot):
        c.writes.clear();c.reads.clear();c.run(adr['loader'])
        assert c.writes<={0,1}|{BUF+r*STRIDE+j for r in range(ROWS) for j in range(8)}
        actual_reads={p for p in c.reads if SPELLS<=p<SPELLS+4*SLOTS*2}
        member=c.rw(MEMBER+c.obj)
        if slot<SLOTS and member<4:
            assert actual_reads=={SPELLS+64*member+2*(slot&~1)+j for j in range(4)}
        else:assert not actual_reads
        for row in range(ROWS):
            ident=(vals[(slot&~1)+row]&255) if slot<SLOTS and member<4 else 0
            if ident>=COUNT:ident=0
            p=BUF+row*STRIDE;flag=read(patched,0x85EA4C+ident,1)[0]&3
            assert bytes(c.ram[p:p+4])==bytes([6,13 if flag&2 else 14,0,0])
            assert ptr(c.ram,p+4)==0x890000|word(patched,TABLE+2*ident)
            for line in z(patched,ptr(c.ram,p+4)).split(b'\r'):assert X+width(patched,line)<=134
    for actor in range(4):
        for slot in range(SLOTS):
            # All catalogue entries and invalid low-byte values, rotated across rows.
            for ident in range(256):
                vals=[(ident+i)%256 for i in range(SLOTS)]
                c=CPU(patched,vals,actor,slot);loaded(c,vals,slot);cases+=1
            vals=[(i+slot)%77+1 for i in range(SLOTS)]
            c=CPU(patched,vals,actor,slot)
            assert c.run(0x8789C2)==bool(read(patched,0x85EA4C+vals[slot],1)[0]&2)
            c.run(0x87BE9E);assert c.rw(0x1127)==vals[slot] and c.rw(0x1121)==actor*2;casts+=1
            c.writes.clear();c.run(adr['cursor']);assert c.writes=={0x0787+c.obj,0x0788+c.obj,0x07ab+c.obj,0x07ac+c.obj}
            assert c.rw(0x0787+c.obj)==0x3e and c.rw(0x07ab+c.obj)==(0xa3 if slot%2==0 else 0xbf);cursor_cases+=1
        for count in range(1,SLOTS+1):
            vals=[1+i%77 if i<count else 0 for i in range(SLOTS)]
            for slot in range(count):
                for key in (0,0x0800,0x0400,0x0200,0x0100,0x0f00):
                    c=CPU(patched,vals,actor,slot);c.init(KEY,key);res=c.run(adr['nav']);state=c.rw(CUR+c.obj)
                    expect=slot
                    if key&0x0c00 and (slot^1)<count:expect=slot^1
                    elif not key&0x0c00 and key&0x0200 and slot>=2:expect=slot-2
                    elif not key&0x0c00 and key&0x0100 and (slot&~1)+2<count:expect=min(slot+2,count-1)
                    assert state==expect and res==int(expect//2!=slot//2),(actor,count,slot,key,state,expect,res)
                    assert c.writes<={0,1,CUR+c.obj,CUR+c.obj+1};nav+=1
                c=CPU(patched,vals,actor,slot);result=c.run(adr['arrows']);left=slot>=2;right=(slot&~1)+2<count
                assert result==(2 if left and right else 1 if left else 3 if right else 0);arrows+=1
        # Empty/invalid slot and nonzero stale high byte; no invalid catalogue access.
        for slot in (32,33,255,65535):
            c=CPU(patched,[1]*SLOTS,actor,slot);loaded(c,[1]*SLOTS,slot)
            c.init(KEY,0x0100);assert c.run(adr['nav'])==0 and c.rw(CUR+c.obj)==slot
            assert c.run(adr['arrows'])==0;guards+=1
        for slot in (0,1,30,31):
            vals=[0x0101]*SLOTS;c=CPU(patched,vals,actor,slot);loaded(c,vals,slot);guards+=1
        # Hole in next even slot: nav and arrow agree on unavailable page.
        vals=[1,2,0,3]+[0]*28
        for slot in (0,1):
            c=CPU(patched,vals,actor,slot);c.init(KEY,0x0100);assert c.run(adr['nav'])==0 and c.run(adr['arrows'])==0;guards+=1
    c=CPU(patched,[1]*SLOTS,0,0);c.init(MEMBER+c.obj,4);loaded(c,[1]*SLOTS,0);guards+=1
    assert read(patched,ROOT,len(root()))==root()
    for key,refs in REFS.items():
        for ref in refs:assert read(patched,ref,3)==u24(adr[key])
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert word(patched,0x80FFDC)^word(patched,0x80FFDE)==0xffff
    assert sum(patched)&65535==word(patched,0x80FFDE)
    print(f'PASS {cases} actual loader cases; {casts} native cast-ID and use-guard pairs; {cursor_cases} cursor positions; {nav} navigations; {arrows} arrow states; {guards} invalid/sparse/high-byte cases.')
    print(report)

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);check(prior,patched,report)
