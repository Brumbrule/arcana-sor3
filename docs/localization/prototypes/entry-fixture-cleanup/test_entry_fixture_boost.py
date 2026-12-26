#!/usr/bin/env python3
"""Check exact debug writes, full inventory preservation and chest retry."""
from build_entry_fixture_boost import *
from test_debug_fixture import CPU
from test_item_acquisition import check as check_chest
from build_item_acquisition import INV,SLOTS
import random,itertools

def verify(src):
    out,report=build(src)
    d=expected()
    assert len(d)==134
    assert all(not 0x1283<=a<0x12E3 and not 0x13A9<=a<0x1459 and a!=0x1559 for a in d)
    checks=0
    rng=random.Random(29)
    for area,party,active in [(0,[0,1,5,9],True),(1,[0,1,5,9],False),(0,[0,1,9,9],False),(0,[0,2,5,9],False),(0,[0,1,5,8],False),(0,[3,1,5,9],False)]:
        for filled in range(25):
            c=CPU(out,area,party)
            c.ram[:]=rng.randbytes(len(c.ram))
            for addr,v in [(0x1573,area),*[(0x155B+2*i,v) for i,v in enumerate(party)]]:
                c.ram[addr:addr+2]=u16(v)
            items=[1+i%17 if i<filled else 0 for i in range(SLOTS)]
            for i,v in enumerate(items):c.ram[INV+2*i:INV+2*i+2]=u16(v)
            c.ram[0x1559:0x155b]=u16((50000-filled*511)&65535)
            before=bytes(c.ram); target=bytearray(before)
            if active:
                for a,v in d.items():target[a:a+2]=u16(v)
            c.run()
            assert c.ram==target and c.writes==(set(d) if active else set())
            assert c.a==area*2 and c.p==(0x45|(2 if area==0 else 0))&~1
            checks+=1
    stock=[1+i%17 for i in range(SLOTS)]
    for ident,alias,dp in itertools.product((7,11,17),(0,0x800000),(0,0x1e00)):
        assert not check_chest(out,stock+[0xbb00]*24,ident,alias,dp)
        for row in range(SLOTS):
            reduced=list(stock);reduced[row]=0
            assert check_chest(out,reduced+[0xbb00]*24,ident,alias,dp)
    assert word(out,0x80ffdc)^word(out,0x80ffde)==65535
    assert sum(out)&65535==word(out,0x80ffde)
    bad=bytearray(src);bad[42]^=1
    for invalid in (bad,src[:100]):
        try:build(invalid)
        except AssertionError:pass
        else:raise AssertionError('Bad input accepted')
    print(f"PASS {report['variant']}: {checks} complete WRAM/guard cases, 134 allowed words only, 300 full/refill item-dispatch cases, checksum and input rejection.")
if __name__=='__main__':
    for p in sys.argv[1:]:verify(Path(p).read_bytes())
