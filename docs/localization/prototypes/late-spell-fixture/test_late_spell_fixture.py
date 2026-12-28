#!/usr/bin/env python3
"""Bounded instruction tests, not an SNES emulator; no ROM assets emitted."""
from build_late_spell_fixture import *
from test_debug_fixture import CPU
import random

def test(prior):
    out,report=build(prior)
    d=expected(prior)
    assert len(d)==178
    assert all(not 0x13A9<=a<0x1419 and a!=0x1559 for a in d)
    rng=random.Random(3202)
    guards=[(0,[0,1,5,9]),(1,[0,1,5,9]),(0,[0,1,9,9]),(0,[0,2,5,9]),(0,[0,1,5,8]),(0,[3,1,5,9])]
    checks=0
    for area,party in guards:
        for lv in (0,1,2,59,60,65535):
            for occupied in range(25):
                c=CPU(out,area,party)
                c.ram[:]=rng.randbytes(len(c.ram))
                for addr,v in [(0x1573,area),*[(0x155B+2*i,v) for i,v in enumerate(party)],(LEVEL,lv)]:
                    c.ram[addr:addr+2]=u16(v)
                for i in range(24):
                    p=0x13B9+2*i;c.ram[p:p+2]=u16(1+i%17 if i<occupied else 0)
                c.ram[0x1559:0x155b]=u16(50000-occupied*511)
                before=bytes(c.ram); target=bytearray(before)
                active=area==0 and party==[0,1,5,9] and lv==1
                if active:
                    for a,v in d.items():target[a:a+2]=u16(v)
                c.run()
                assert c.ram==target and c.writes==(set(d) if active else set())
                assert c.a==area*2 and c.p==(0x45|(2 if area==0 else 0))&~1
                checks+=1
                if active:
                    # Re-enter after setup: no refresh, even after arbitrary
                    # legitimate changes to inventory, MP, equipment and GP.
                    c2=CPU(out,area,party);c2.ram[:]=c.ram
                    for a,v in [(0x1323,321),(0x13B9,3),(0x13A9,0x0101),(0x1419,0x000A),(0x1559,27000)]:c2.ram[a:a+2]=u16(v)
                    snapshot=bytes(c2.ram);c2.run()
                    assert not c2.writes and c2.ram==snapshot
    for invalid in (prior[:-1],bytes([prior[0]^1])+prior[1:]):
        try:build(invalid)
        except ValueError:pass
        else:raise AssertionError('Invalid input accepted')
    print(f"PASS {report['variant']}: {checks} exact WRAM/guard cases, 25 re-entry preservation cases, 178-word allowlist, checksum & candidate preservation; {report['sha256']} / {report['sha1']}")

if __name__=='__main__':
    for p in sys.argv[1:]:test(Path(p).read_bytes())
