#!/usr/bin/env python3
"""Regression: exercise exact native description dispatch, including arrows and invalid IDs."""
from build_field_magic_cursor import *
from test_field_magic import CPU as OriginalCPU
import gzip,re

class CPU(OriginalCPU):
    def rw(self,p):
        # Absolute indexed bank crossing into $01:0000..1fff mirrors WRAM.
        if 0x10000<=p<=0x11ffe:p-=0x10000
        return super().rw(p)

def check(prior,patched):
    total=0
    for actor in range(4):
        for page in range(PAGES):
            for arrow in (0,1):
                c=CPU(patched,[1]*32,actor,page);c.init(0x09eb,arrow)
                c.run(HOOK)
                assert c.parser==0x080000|word(patched,0x8798a3+arrow*2)
                assert all(c.rw(i)==0 for i in (0x16db,0x16dd,0x16df))
                assert not any(0x1455<=i<0x1559 for i in c.reads)
                total+=1
            for row in range(ROWS):
                for ident in range(256):
                    values=[1]*32;values[page*ROWS+row]=ident
                    c=CPU(patched,values,actor,page);c.init(0x09eb,row+2);c.run(HOOK)
                    if 0<ident<COUNT:
                        old=CPU(prior,values,actor,page);old.init(0x09eb,row+2);old.run(HOOK)
                        assert c.parser==old.parser==(0x080000|word(prior,0x8798a3+2*(ident+1)))
                        assert all(c.rw(i)==old.rw(i) for i in (0x16db,0x16dd,0x16df))
                    else:
                        assert c.parser==0x8890d6
                        assert all(c.rw(i)==0 for i in (0x16db,0x16dd,0x16df))
                    total+=1
            for pos in (6,7,0xffff):
                c=CPU(patched,[1]*32,actor,page);c.init(0x09eb,pos);c.run(HOOK)
                assert c.parser==0x8890d6
                assert not any(0x1455<=i<0x1559 for i in c.reads)
                total+=1
    for page in (8,255,0xffff):
        c=CPU(patched,[1]*32,0,page);c.init(0x09eb,2);c.run(HOOK)
        assert c.parser==0x8890d6 and not any(0x1455<=i<0x1559 for i in c.reads)
        total+=1
    print(f'PASS: {total} description cases across actors, pages, arrows, valid/invalid IDs, invalid positions/pages.')

def captured(prior,patched,path):
    # Optional locally supplied Snes9x state; never commit user state data.
    b=gzip.decompress(Path(path).read_bytes());p=b.index(b'RAM:131072:')+11;r=b[p:p+131072]
    rw=lambda a:int.from_bytes(r[a:a+2],'little')
    assert rw(0x11b9)==0 and rw(0x09ed)==1 and rw(0x09c9)==0
    assert rw(0x10b1)==1 and rw(0x10b5)==0xafff and rw(0x1457)&255==118
    # The scheduler's current object changes; select the menu object whose
    # recorded cursor is on the right arrow. Preserve the rest of captured RAM.
    for rom in (prior,patched):
        c=CPU(rom,[0]*32,0,0);c.ram[:]=r[:65536];c.init(0x103f,2)
        c.run(HOOK)
        if rom==prior:
            assert c.parser==0xff0008 and c.rw(0x16db)==5
            assert rw(0x10b5)==word(prior,0x879949+2*(118+1))
        else:
            assert c.parser==0x0892a4 and c.rw(0x16db)==0
            assert not any(0x1455<=i<0x1559 for i in c.reads)
        print('Captured right-arrow state: parser target',hex(c.parser),'MP field',c.rw(0x16db))

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();rom,report=build(prior);check(prior,rom)
    if len(sys.argv)>2:captured(prior,rom,sys.argv[2])
    print(report)
