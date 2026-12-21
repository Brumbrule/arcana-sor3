#!/usr/bin/env python3
"""Model the actual patched 65C816 pager and field name loader (not PPU/events)."""
from build_field_magic_paging import *
from test_field_magic import CPU,ptr,z

def check(prior,rom):
    cases=0
    for actor in range(4):
        for mask in range(256):
            values=[(i+1) if mask&(1<<(i//4)) else 0 for i in range(32)]
            for page in range(8):
                for d in (0,1):
                    c=CPU(rom,values,actor,page);c.init(0x09eb,d)
                    found=c.run(PAGER)
                    order=[(page+(-1 if d==0 else 1)*k)%8 for k in range(1,9)]
                    expected=next((p for p in order if mask&(1<<p)),page)
                    assert found==bool(mask) and c.rw(0x11b9)==expected,(actor,mask,page,d)
                    assert c.writes<={0,1,2,3,0x20,0x21,0x11b9,0x11ba}
                    cases+=1
    rooks=[0x21,0x38,0x4b,0x34,0x4d,0x4c,0x22,0x31,0x3d,0x18,0x1b,0x1a,0x19]+[0]*19
    c=CPU(rom,rooks,0,0);c.init(0x09eb,1)
    for page in (1,2,3,0,1):
        assert c.run(PAGER)==1 and c.rw(0x11b9)==page
        c.run(0x87a199)
        for i in range(4):
            ident=rooks[4*page+i]
            assert ptr(c.ram,BUF+i*STRIDE+4)==((TABLE&0xff0000)|word(rom,TABLE+2*ident))
    c.init(0x09eb,0);assert c.run(PAGER)==1 and c.rw(0x11b9)==0
    assert read(rom,EVENT,len(NEW))==NEW
    print(f'PASS: {cases} actual pager cases (all occupancy patterns, both directions, all actors); Rooks fixture page and pointer sequence.')

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();rom,report=build(prior);check(prior,rom);print(report)
