#!/usr/bin/env python3
"""Actual opcode tests, plus static text-script geometry and origin checks."""
from pathlib import Path
import sys
import build_battle_magic as b
from build_battle_magic_polish import *
from test_battle_magic import CPU,ptr,z

def native_dispatch(rom):
    # The original event case table has four handlers, each invoking two
    # native sprite operations: C0/D0 and C1/D1 are visible arrows.
    mapping=[]
    for at in (0x859B4C,0x859B71):
        cases=[]
        for i in range(4):
            target=0x850000|word(rom,at+2*i)
            assert read(rom,target,1)==b'\x04'
            handler=0x850000|word(rom,target+1)
            assert read(rom,handler,4)==bytes.fromhex('07 07 9d 80')
            assert read(rom,handler+7,4)==bytes.fromhex('07 07 9d 80')
            ops=[read(rom,0x850000|word(rom,handler+4+j*7),9) for j in range(2)]
            assert all(x[:5]==bytes.fromhex('d8 02 00 01 02') or x[:5]==bytes.fromhex('c7 02 00 01 02') for x in ops)
            tiles={x[5] for x in ops}
            cases.append((0xc0 in tiles,0xc1 in tiles))
        mapping.append(cases)
    assert mapping[0]==mapping[1]==[(True,True),(False,True),(True,False),(False,False)]
    return mapping[0]

def check(prior,patched,report):
    states=native_dispatch(patched)
    assert native_dispatch(prior)==states
    count_arrows=count_loader=count_invalid=0
    for actor in range(4):
        for count in range(1,33):
            vals=[1+i%77 if i<count else 0 for i in range(32)]
            for slot in range(count):
                c=CPU(patched,vals,actor,slot);result=c.run(ARROWS)
                assert states[result]==(slot>=2,(slot&~1)+2<count),(actor,count,slot,result)
                count_arrows+=1
                for key in (0x0200,0x0100):
                    c=CPU(patched,vals,actor,slot);c.init(b.KEY,key)
                    assert bool(c.run(0x87FDB6))==states[result][key==0x0100]
        for slot in range(32):
            for ident in range(256):
                vals=[(ident+i)%256 for i in range(32)]
                c=CPU(patched,vals,actor,slot);c.writes.clear();c.run(LOADER)
                valid=[]
                for row in range(2):
                    v=vals[(slot&~1)+row]&255
                    if v>=COUNT:v=0
                    valid.append(v)
                    p=BUF+row*STRIDE
                    assert ptr(c.ram,p+4)==0x890000|word(prior,TABLE+2*v)
                    flag=read(prior,0x85EA4C+v,1)[0]&3
                    assert bytes(c.ram[p:p+4])==bytes([6,13 if flag&2 else 14,0,0])
                assert ptr(c.ram,BUF+8)==(ROOT+len(root()) if all(valid) else EMPTY)
                assert c.writes<={0,1}|set(range(BUF,BUF+12))|set(range(BUF+STRIDE,BUF+STRIDE+8))
                count_loader+=1
        for slot in (32,33,255,65535):
            c=CPU(patched,[1]*32,actor,slot);c.run(LOADER)
            assert ptr(c.ram,BUF+8)==EMPTY and states[c.run(ARROWS)]==(False,False)
            count_invalid+=1
        for vals in ([1,0,0,3]+[0]*28,[0,3]+[0]*30,[0x0101,0x0102]+[0]*30):
            c=CPU(patched,vals,actor,0);c.run(LOADER)
            assert ptr(c.ram,BUF+8)==(ROOT+len(root()) if (vals[0]&255) and (vals[1]&255) else EMPTY)
            assert states[c.run(ARROWS)]==(False,False);count_invalid+=1
    c=CPU(patched,[1]*32,0,0);c.init(b.MEMBER+c.obj,4);c.run(LOADER)
    assert ptr(c.ram,BUF+8)==EMPTY and states[c.run(ARROWS)]==(False,False);count_invalid+=1
    # Actual new scripts: two names, correct local CR origin, then restore.
    assert read(patched,ROOT,len(root()))==root()
    assert root()[-3:]==b'\x02\x00\x00'
    assert root()[9:16]==b'\x01'+bytes([SEP_X,SEP_Y])+b'\x14'+u24(BUF+8)
    assert root()[16:18]==b'\x02'+bytes([X])
    assert read(patched,ROOT+len(root()),len(dash()))==dash()
    assert SEP_X+width(patched,b'-'*DASHES)<=134
    assert Y[0]+25<SEP_Y+4<Y[1]
    for i in range(1,COUNT):
        addr=0x890000|word(patched,TABLE+2*i)
        lines=z(patched,addr).split(b'\r')
        assert len(lines)<=2 and all(X+width(patched,l)<=134 for l in lines)
        lines=z(patched,addr).split(b'\r');lines[-1]+=b'.'
        assert all(width(patched,l)<=138 for l in lines)
    # Announcement retains prior script verbatim except explicit origin reset.
    orig=read(prior,MESSAGE,38)
    assert read(patched,MESSAGE,40)==orig[:4]+b'\x02\x00'+orig[4:]
    for ref in REFS['root']:assert read(patched,ref,3)==u24(ROOT)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert word(patched,0x80FFDC)^word(patched,0x80FFDE)==0xffff
    assert sum(patched)&65535==word(patched,0x80FFDE)
    print(f'PASS {count_arrows} native-dispatch arrow cases; {count_arrows*2} corresponding page navigation checks; {count_loader} actual loader cases; {count_invalid} edge checks; 77 announcement names and script coordinates; checksum and edit audit.')
    print(report)

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);check(prior,patched,report)
