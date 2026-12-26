#!/usr/bin/env python3
"""Compare the old reset against restored native entry and full chest behavior."""
from build_entry_fixture_cleanup import *
from test_item_acquisition import CPU as ChestCPU, check as check_chest
from build_item_acquisition import INV,SLOTS,ENTRY
import itertools
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat-padding'))
from test_debug_fixture import CPU as FixtureCPU

def native_prefix(rom,ram,p,alias):
    # Execute just the restored four-byte prefix; continuation and all
    # other native dungeon code are unchanged by this patch.
    pc=HOOK-alias
    assert read(rom,pc,1)==b'\xad'
    a=word(rom,pc+1);assert a==0x1573
    val=int.from_bytes(ram[a:a+2],'little')
    assert read(rom,pc+3,1)==b'\x0a'
    val2=(val<<1)&65535
    return val2,(p&~0x83)|(val2==0)*2|(val2&0x8000!=0)*128|int(bool(val&0x8000)),pc+4

def verify(src):
    out,report=build(src)
    # Reproduce real reset from purchased items and 42,500 GP.
    c=FixtureCPU(src,0,[0,1,5,9])
    items=[2+i%15 for i in range(SLOTS)]
    for i,v in enumerate(items):c.ram[INV+2*i:INV+2*i+2]=u16(v)
    c.ram[0x1559:0x155b]=u16(42500)
    purchased=bytes(c.ram);c.run()
    stock=[c.word(INV+2*i) for i in range(SLOTS)]
    assert c.word(0x1559)==50000 and stock==[11]*8+[13]*4+[14]*4+[1,3,3]+[0]*5
    assert len(c.writes)==235
    # New code contains no call to the fixture; it preserves all RAM
    # across the actual restored two instructions. Test flags and bank aliases.
    assert read(out,HOOK,4)==ORIGINAL
    assert read(out,HOOK+4,32)==read(src,HOOK+4,32)
    assert read(out,WRAPPER,0x600)==read(src,WRAPPER,0x600)
    cases=0
    for area,alias,p in itertools.product((0,1,2,7,0x4000,0x8000,0xffff),(0,0x800000),(0,0xff,0x45)):
        ram=bytearray(purchased);ram[0x1573:0x1575]=u16(area)
        before=bytes(ram)
        a,flags,pc=native_prefix(out,ram,p,alias)
        assert a==(area*2)&65535 and pc==HOOK+4-alias and bytes(ram)==before
        assert bool(flags&2)==(a==0) and bool(flags&128)==bool(a&0x8000) and bool(flags&1)==bool(area&0x8000)
        cases+=1
    # Feed the exact full purchased stock to the real Test29 chest dispatch:
    # full refusal; freeing any one slot permits the expected item acquisition.
    for ident,alias,dp in itertools.product((7,11,17),(0,0x800000),(0,0x1e00)):
        assert not check_chest(out,items+[0xbb00]*24,ident,alias,dp)
        for row in range(SLOTS):
            reduced=list(items);reduced[row]=0
            assert check_chest(out,reduced+[0xbb00]*24,ident,alias,dp)
    assert word(out,0x80ffdc)^word(out,0x80ffde)==65535
    assert sum(out)&65535==word(out,0x80ffde)
    bad=bytearray(src);bad[42]^=1
    for invalid in (bad,src[:100]):
        try:build(invalid)
        except AssertionError:pass
        else:raise AssertionError('Bad input accepted')
    print(f"PASS {report['variant']}: reproduced old 19-item/50,000 GP reset (235 writes); {cases} native restored-prefix cases; 300 full/refill item-dispatch cases; checksum and input rejection. No new allocation.")
if __name__=='__main__':
    for p in sys.argv[1:]:verify(Path(p).read_bytes())
