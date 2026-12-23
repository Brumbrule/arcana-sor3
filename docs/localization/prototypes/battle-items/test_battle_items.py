#!/usr/bin/env python3
"""Actual opcode tests, not full event/PPU emulation; private input required."""
from build_battle_items import *
from test_battle_magic import CPU as MagicCPU,ptr,z
from test_field_items import CPU as NativeCPU
from test_battle_magic_polish import native_dispatch

class CPU(MagicCPU):
    def __init__(self,rom,inv,slot=0,obj=2):
        super().__init__(rom,[0]*32,0,slot,obj)
        for i,v in enumerate(inv):self.init(INV+2*i,v)

def item_dispatch(rom):
    mapping=[]
    for at in (0x85996c,0x859991):
        cases=[]
        for i in range(4):
            t=0x850000|word(rom,at+2*i)
            assert read(rom,t,1)==b'\x04'
            handler=0x850000|word(rom,t+1)
            assert read(rom,handler,4)==bytes.fromhex('07 07 9d 80')
            assert read(rom,handler+7,4)==bytes.fromhex('07 07 9d 80')
            ops=[read(rom,0x850000|word(rom,handler+4+j*7),9) for j in range(2)]
            assert all(x[:5] in (bytes.fromhex('d8 02 00 01 02'),bytes.fromhex('c7 02 00 01 02')) for x in ops)
            tiles={x[5] for x in ops};cases.append((0xc0 in tiles,0xc1 in tiles))
        mapping.append(cases)
    assert mapping[0]==mapping[1]==native_dispatch(rom)
    return mapping[0]

def check(prior,patched,report):
    states=item_dispatch(patched);assert item_dispatch(prior)==states
    loaders=navs=arrs=guards=cursors=uses=edges=mentions=0
    def load(c,inv,slot):
        c.writes.clear();c.reads.clear();c.run(LOADER)
        expected_reads={INV+(slot&~1)*2+j for j in range(4)} if slot<SLOTS else set()
        assert {k for k in c.reads if INV<=k<INV+96}==expected_reads
        vals=[]
        for row in range(2):
            v=inv[(slot&~1)+row]&255 if slot<SLOTS else 0
            if v>=COUNT:v=0
            vals.append(v);p=BUF+row*STRIDE
            assert ptr(c.ram,p+4)==0x880000|word(prior,TABLE+2*v)
            assert bytes(c.ram[p:p+4])==bytes([6,13 if word(prior,FLAGS+v)&2 else 14,0,0])
        assert ptr(c.ram,BUF+8)==(SEP if all(vals) else EMPTY)
        assert c.writes==set(range(BUF,BUF+12))|set(range(BUF+STRIDE,BUF+STRIDE+8))
    # Every possible low byte at every physical slot, including invalid IDs.
    for slot in range(SLOTS):
        for ident in range(256):
            inv=[(ident+i)%256 for i in range(SLOTS)]
            c=CPU(patched,inv,slot);load(c,inv,slot);loaders+=1
            id=inv[slot];expected=bool(0<id<COUNT and word(prior,FLAGS+id)&2)
            c.writes.clear();assert c.run(GUARD)==expected and not c.writes
            assert c.run(INIT,a=slot)==int(not 0<id<COUNT);guards+=1
            if 0<id<COUNT:
                orig=CPU(prior,inv,slot)
                assert orig.run(0x8789FC)==expected
    # Real native item index and clearing path, unchanged across all slots.
    for obj in (0,2,4,6):
        for slot in range(SLOTS):
            inv=[1+i%17 for i in range(SLOTS)]
            c=NativeCPU(patched,inv+[0]*24,0)
            c.init(ACTOR,obj);c.init(CUR+obj,slot);c.init(0x11c1,2)
            offset=c.run(0x87BB04);assert offset==2*slot
            assert read(patched,0x87BAF8,4)==b'\x22\x04\xbb\x87'
            effect=CPU(patched,inv,slot,obj);effect.run(0x87BAFC,a=offset);assert effect.rw(0x18c3)==inv[slot]
            c.writes.clear();c.run(0x878A24)
            assert c.writes=={INV+2*slot,INV+2*slot+1}
            assert [c.rw(INV+2*i) for i in range(SLOTS)]==[v if i!=slot else 0 for i,v in enumerate(inv)]
            uses+=1
            c=CPU(patched,inv,slot,obj);c.writes.clear();c.run(CURSOR)
            assert c.rw(0x07ab+obj)==(0xa3 if slot%2==0 else 0xbf)
            assert c.rw(0x0787+obj)==0x3e
            assert c.writes=={0x0787+obj,0x0788+obj,0x07ab+obj,0x07ac+obj}
            cursors+=1
        for count in range(1,SLOTS+1):
            inv=[1+i%17 if i<count else 0 for i in range(SLOTS)]
            for slot in range(count):
                c=CPU(patched,inv,slot,obj)
                state=c.run(ARROWS);assert states[state]==(slot>=2,(slot&~1)+2<count);arrs+=1
                for key in (0,0x0800,0x0400,0x0200,0x0100,0x0f00):
                    c=CPU(patched,inv,slot,obj);c.init(KEY,key);res=c.run(NAV)
                    expect=slot
                    if key&0x0c00 and (slot^1)<count:expect=slot^1
                    elif not key&0x0c00 and key&0x0200 and slot>=2:expect=slot-2
                    elif not key&0x0c00 and key&0x0100 and (slot&~1)+2<count:expect=min(slot+2,count-1)
                    assert c.rw(CUR+obj)==expect and res==int(expect//2!=slot//2),(obj,count,slot,key,res,expect)
                    assert c.writes<={CUR+obj,CUR+obj+1};navs+=1
    for slot in (24,25,48,255,65535):
        c=CPU(patched,[1]*SLOTS,slot);load(c,[1]*SLOTS,slot)
        c.init(KEY,0x0100);assert c.run(NAV)==0 and c.rw(CUR+c.obj)==slot
        assert states[c.run(ARROWS)]==(False,False) and c.run(GUARD)==0;edges+=1
    for inv in ([0]*SLOTS,[1,0]+[0]*22,[1,2,0,3]+[0]*20,[0x0101,0x0102]+[0]*22):
        for slot in (0,1):
            c=CPU(patched,inv,slot);load(c,inv,slot)
            assert states[c.run(ARROWS)]==(False,False);edges+=1
    for ident in list(range(256))+[0x0101,0xffff]:
        c=CPU(patched,[0]*24);c.init(0x18c3,ident);c.writes.clear();c.run(ANNOUNCE)
        v=ident if ident<COUNT else 0
        assert ptr(c.ram,0x1581)==0x880000|word(prior,TABLE+2*v)
        assert c.writes==set(range(0x1581,0x1585));mentions+=1
    assert read(patched,MESSAGE,MESSAGE_LEN+2)==message(prior)
    for a in ANNOUNCE_REFS:
        assert read(patched,a,3)==u24(ANNOUNCE) and read(patched,a+7,3)==u24(MESSAGE)
    for a in (0x87BD9D,0x87BE5A):assert read(prior,a,20)==read(patched,a,20)
    # No new copy of the canonical catalogue, existing render script or cursor.
    assert read(patched,ROOT,len(polish.root())+len(polish.dash()))==read(prior,ROOT,len(polish.root())+len(polish.dash()))
    assert read(patched,CURSOR,15)==read(prior,CURSOR,15)
    for i in range(COUNT):
        lines=z(patched,0x880000|word(patched,TABLE+2*i)).split(b'\r')
        assert len(lines)<=2 and all(X+width(patched,l)<=134 for l in lines)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert word(patched,0x80FFDC)^word(patched,0x80FFDE)==0xffff
    assert sum(patched)&65535==word(patched,0x80FFDE)
    print(f'PASS {loaders} loader cases; {guards} validity/use/native-color cases; {uses} native selection/consumption cases; {cursors} cursor positions; {navs} navigation; {arrs} arrows; {edges} edge cases; {mentions} announcement cases; exact edit and checksum audit.')
if __name__=='__main__':
    source=Path(sys.argv[1]).read_bytes();out,report=build(source);check(source,out,report);print(report)
