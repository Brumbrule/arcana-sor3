#!/usr/bin/env python3
"""Exercise the data-only generator against native-byte models, not a full emulator."""
from generate_equipment import *
import test_pixel_marquee as t
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'inventory-separators'))
from test_inventory_separators import run_boundary_pass, trace
from test_inventory_fixture import run_loader, render
from test_variable_names import run_helper,text_script
from test_debug_fixture import CPU as DebugCPU, CLEAR, assignments

def verify(base,source,overrides,debug):
    rom,report=build(base,source,overrides,debug)
    expected=checked_names(base,overrides); allowed=set()
    for i,n,_ in report['edits']:allowed.update(range(i,i+n))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(rom,source)))
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    # Chest dispatch: every ID, exactly native success calls and complete string.
    for id,name in enumerate(expected):
        pc,dp,calls=run_helper(rom,id);script=0x880000|word(rom,vn.SCRIPT_TABLE+2*id)
        assert pc==0x87A8F5 and dp[0]|(dp[2]<<16)==script and calls==[0x809C47,0x9885D2]
        res=text_script(rom,script);assert res.replace(b'\r',b' ')==b'Found "'+name+b'".'
        assert all(width(base,l)<=vn.LINE_PIXELS for l in res.split(b'\r'))
    # Execute loader and separator independently; restore original loader RTL in
    # the model input only, since the narrow loader model ends at that RTL.
    temp=bytearray(rom);tail=iv.LOADER+len(iv.make_loader(report['display_table']))-1
    temp[off(tail)]=0x6b;temp=bytes(temp)
    checks=0
    for page in range(iv.PAGES):
        for start in range(0,COUNT,4):
            inventory=[0xff00]*32
            for slot in range(4):inventory[page*4+slot]=(0,5,0xff,8)[slot]<<8 | ((start+slot)%COUNT)
            ram=run_loader(temp,inventory,page);ram=run_boundary_pass(rom,ram)
            assert trace(rom,report,ram)==[bool(inventory[page*4+j]&255 and inventory[page*4+j+1]&255) for j in range(3)]
            # render() traces the original four-row root, which also exists
            # byte-identically as the suffix of our relocated separator root.
            for slot,(_,_,name) in enumerate(render(rom,ram)):
                assert name==expected[inventory[page*4+slot]&255];checks+=1
        for mask in range(16):
            inventory=[0xff00]*32
            for slot in range(4):
                if mask&(1<<slot):inventory[page*4+slot]=0xff00|(81,86,85,118)[slot]
            ram=run_boundary_pass(rom,run_loader(temp,inventory,page))
            assert trace(rom,report,ram)==[bool(mask&(1<<j) and mask&(2<<j)) for j in range(3)]
    pixel_checks=0
    permitted_state={m.BUFFER+i*m.STRIDE+j for i in range(3) for j in range(12)}|{m.DIRTY,m.DIRTY+1,0,1,2,3,4,5,0x111D,0x111E,0x111F,0x1120}
    for id in range(COUNT):
        name=expected[id] if id else b'-'*16;n=max(1,width(base,name)-p.LIMIT+1)
        for slot in range(3):
            ids=[0,0,0];ids[slot]=id;cpu=t.CPU(rom,ids,char=slot*2);cpu.init()
            assert cpu.x==slot*2 and cpu.line(slot)==m.variants(base,name)[0]
            assert cpu.rw(m.BUFFER+slot*m.STRIDE+4)==n
            cpu.tick()
            if n==1:assert not(cpu.writes & set.union(*map(t.allowed_rows,range(3))))
            else:
                for s in range(n):
                    if s:cpu.tick()
                    assert cpu.rw(m.BUFFER+slot*m.STRIDE+8)==s
                    assert cpu.pixels(slot)==t.expected_pixels(rom,id,s)
                    assert cpu.writes<=permitted_state|t.allowed_rows(slot)
                    assert cpu.rw(m.BUFFER+slot*m.STRIDE+10)==(120 if s in (0,n-1) else 2)
                    cpu.wr(m.BUFFER+slot*m.STRIDE+10,1);pixel_checks+=1
                cpu.tick();assert cpu.pixels(slot)==t.expected_pixels(rom,id,0)
    # Timers/guards tested with the same three long initial names as Test07.
    if debug:
        cpu=t.CPU(rom,[15,58,90]);cpu.init()
        for i in range(3):cpu.tick(busy=i==0,pressed=i==1,dirty=i==2)
        for k in range(750):cpu.tick(busy=k%41==0,pressed=k%67==0,dirty=k%53==0,invalid=k%109==0)
        e={}
        for first,n,v in CLEAR:
            for i in range(n):e[first+2*i]=v
        e.update(assignments());e.update({0x1419+slot*2:0xff00|id for slot,id in enumerate(EXTRA,6)})
        c=DebugCPU(rom,0,[0,1,5,9]);c.run();assert c.writes==set(e) and all(c.word(a)==v for a,v in e.items())
        assert all(c.word(0x1419+2*i)&255 for i in range(32))
        c=DebugCPU(rom,1,[0,1,5,9]);c.run();assert not c.writes
    else:
        for addr,n in [(0x83E254,4),(0x83F000,0x600),(0x988044,8),(0x988AA3,5*12),(vn.LEGACY,COUNT*17)]:
            assert read(rom,addr,n)==read(base,addr,n),hex(addr)
    print(f'PASS debug={debug}: {COUNT} chest dispatches, {checks} inventory entries, 128 occupancy cases, {COUNT*3} pixel-slot initialization cases, {pixel_checks} pixel frames; exact stats and timing code; checksum')
    return report

if __name__=='__main__':
    base,source=[Path(x).read_bytes() for x in sys.argv[1:3]]
    demo={str(i):s for i,s in DEMO.items()}
    verify(base,source,demo,True);verify(base,source,demo,False)
    for invalid in ({'0':'Item'},{'121':'Item'},{'1':'a  b'},{'1':'Œuvre'},{'1':'W'*100}):
        try:plan(base,invalid)
        except (ValueError,AssertionError):pass
        else:raise AssertionError(f'accepted {invalid}')
    stress={str(i):f'Objet céleste numéro {i:03d}' for i in range(1,COUNT)}
    _,_,_,_,report=plan(base,stress);assert len(report['long_ids'])==120 and report['errors']
    try:build(base,source,stress)
    except BudgetError:pass
    else:raise AssertionError('unsafe oversized build accepted')
    print('PASS: bad input and over-budget 120-long-name stress fixture rejected without ROM output')
    # Exercise long strings at every nonzero ID in 30 small independent builds.
    # These are capacity-limited test batches, NOT one simultaneous 120-name ROM.
    cases=0
    for start in range(1,COUNT,4):
        ids=range(start,min(COUNT,start+4))
        names={str(i):stress[str(i)] for i in ids}
        rom,_=build(base,source,names)
        for id in ids:
            name=checked_names(base,names)[id];n=width(base,name)-p.LIMIT+1
            for slot in range(3):
                chosen=[0,0,0];chosen[slot]=id;cpu=t.CPU(rom,chosen);cpu.init()
                ptr=m.BUFFER+slot*m.STRIDE
                for s in (0,n//2,n-1):
                    # Start at the predecessor state and force the next eligible
                    # update; compare the viewport with independent glyph crop.
                    cpu.wr(ptr+8,(s-1)&0xffff);cpu.wr(ptr+10,1);cpu.tick()
                    assert cpu.rw(ptr+8)==s and cpu.pixels(slot)==t.expected_pixels(rom,id,s)
                    cases+=1
                cpu.wr(ptr+10,1);cpu.tick();assert cpu.rw(ptr+8)==0 and cpu.pixels(slot)==t.expected_pixels(rom,id,0)
    print(f'PASS every one of 120 nonzero IDs scrolls in every slot: {cases} start/middle/end comparisons in 30 budget-limited batches, plus wrap')
