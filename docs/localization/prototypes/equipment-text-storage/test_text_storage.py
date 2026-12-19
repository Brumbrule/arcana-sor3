#!/usr/bin/env python3
"""Binary/CPU tests of the complete Test10 image; not full-system emulation."""
from build_text_storage import *
from test_compact_marquee import CPU,expected
from test_inventory_fixture import run_loader
from test_inventory_separators import run_boundary_pass
from test_variable_names import run_helper,text_script,zstring

def menu(rom,meta,ram,names,inventory,page):
    pc=int(meta['root'],16)
    assert read(rom,pc,len(iv.OLD_HEADER)+2)==iv.OLD_HEADER+b'\x02\x04'
    pc+=len(iv.OLD_HEADER)+2
    for j in range(3):
        assert read(rom,pc,4)==b'\x01\x04'+bytes([sep.SEP_Y+28*j])+b'\x14'
        r=int.from_bytes(read(rom,pc+4,3),'little')
        assert r==iv.ROW_BUFFER+j*iv.ROW_STRIDE+sep.SEP_OFFSET
        live=all(0<inventory[page*4+k]&255<COUNT for k in (j,j+1))
        assert int.from_bytes(ram[r:r+3],'little')==int(meta['dash' if live else 'empty'],16)
        pc+=7
    origin=4
    for j in range(4):
        row=iv.ROW_BUFFER+j*iv.ROW_STRIDE
        assert read(rom,pc,1)==b'\x01'
        x,y=read(rom,pc+1,2);assert (x,y)==(4,18+28*j)
        assert read(rom,pc+3,4)==b'\x10'+u24(row)
        assert ram[row+9:row+12]==b'\x08\x2e\0'
        pos=pc+7
        # The actual b9 opcode 02 stores both origin and current X.
        assert read(rom,pos,1)==b'\x02'
        origin=x=read(rom,pos+1,1)[0]
        assert x==iv.NAME_X
        assert read(rom,pos+2,4)==b'\x14'+u24(row+12)
        ptr=int.from_bytes(ram[row+12:row+15],'little')
        ident=inventory[page*4+j]&255;ident=ident if ident<COUNT else 0
        assert ptr==0x880000|word(rom,g.TEXT_START+2*ident)
        data=zstring(rom,ptr)
        assert data.replace(b'\r',b' ')==names[ident]
        lines=data.split(b'\r');assert len(lines)<=2
        for line in lines:
            assert x==iv.NAME_X and p.width(rom,line)<=iv.NAME_PIXELS
            x+=p.width(rom,line)
            assert x<=iv.NAME_X+iv.NAME_PIXELS
            x=origin;y+=14
        assert y<=18+28*j+28
        pc+=13
    assert read(rom,pc,1)==b'\0'

def validate(base,test07,overrides,debug,all_pixels=False):
    names=g.checked_names(base,overrides)
    rom,meta=build(base,test07,overrides,debug)
    assert read(base,0x80A898,11)==bytes.fromhex('a7 06 29 ff 00 9d 24 00 9d 0a 00')
    assert read(base,0x80A6C6,9)==bytes.fromhex('aa bd 24 00 9d 0a 00 bd 0c')
    assert len(rom)==0x200000 and sum(rom)&0xffff==word(rom,0x80FFDE)
    for addr in sep.REFS:assert read(rom,addr,3)==u24(int(meta['root'],16))
    for ident,name in enumerate(names):
        pc,dp,calls=run_helper(rom,ident)
        script=0x880000|word(rom,vn.SCRIPT_TABLE+2*ident)
        assert pc==0x87A8F5 and dp[0]|(dp[2]<<16)==script and calls==[0x809C47,0x9885D2]
        data=text_script(rom,script)
        assert data.replace(b'\r',b' ')==b'Found "'+name+b'".'
        assert len(data.split(b'\r'))<=3 and all(p.width(base,L)<=vn.LINE_PIXELS for L in data.split(b'\r'))
        target=0x880000|word(rom,g.TEXT_START+2*ident)
        # Exact same address is used by both the chest and inventory.
        assert b'\x10'+u24(target) in read(rom,script,24)
    temp=bytearray(rom);tail=iv.LOADER+len(iv.make_loader(g.TEXT_START))-1
    temp[off(tail)]=0x6b;temp=bytes(temp)
    menu_cases=0
    for page in range(iv.PAGES):
        for start in range(0,COUNT,4):
            inventory=[0xff00]*32
            for j in range(4):inventory[page*4+j]=((0,5,0xff,8)[j]<<8)|((start+j)%COUNT)
            ram=run_boundary_pass(rom,run_loader(temp,inventory,page))
            menu(rom,meta,ram,names,inventory,page);menu_cases+=1
        for mask in range(16):
            inventory=[0xff00]*32
            for j in range(4):
                if mask&(1<<j):inventory[page*4+j]=0xff00|(81,86,85,120)[j]
            ram=run_boundary_pass(rom,run_loader(temp,inventory,page))
            menu(rom,meta,ram,names,inventory,page);menu_cases+=1
    checks=wraps=initial=0
    # Verify initial native text and all 8 sub-tile phases on every
    # real allocated long name in every panel slot (not model-only data).
    for ident,name in enumerate(names):
        name=name if ident else b'-'*16;n=max(1,p.width(base,name)-p.LIMIT+1)
        for slot in range(3):
            ids=[0,0,0];ids[slot]=ident
            cpu=CPU(rom,ids,char=2*slot);cpu.init()
            assert cpu.x==2*slot and cpu.line(slot)==m.variants(base,name)[0]
            initial+=1
            state=m.BUFFER+slot*m.STRIDE
            assert cpu.rw(state+4)==n
            if all_pixels and n>1:
                for s in (*range(min(8,n)),n//2,n-1,0):
                    cpu.wr(state+8,(s-1)&0xffff);cpu.wr(state+10,1)
                    cpu.tick()
                    assert cpu.rw(state+8)==s and cpu.pixels(slot)==expected(base,name,s),(ident,slot,s)
                    assert cpu.rw(state+10)==(120 if s in (0,n-1) else 2)
                    checks+=1
                cpu.wr(state+8,n-1);cpu.wr(state+10,1);cpu.tick()
                assert cpu.rw(state+8)==0 and cpu.pixels(slot)==expected(base,name,0);wraps+=1
    print(f'PASS debug={debug}, {meta["long_names"]} long names, {COUNT} chest scripts, {menu_cases} inventory pages, {initial} native-first-frame checks, {checks} pixel comparisons, {wraps} wrap checks',flush=True)
    return rom,meta

def main():
    b=Path(sys.argv[1]).read_bytes();t=Path(sys.argv[2]).read_bytes()
    names=stress_names()
    assert len(set(names.values()))==120
    rom,meta=validate(b,t,names,True,True)
    assert meta['long_names']==120 and meta['two_line_names']==120
    assert meta['text_bytes']<meta['text_capacity'] and meta['raster_bytes']<meta['capacity']
    assert meta['old_text_bytes']>meta['text_capacity']
    # Width between two menu lines and a single panel line: test plain
    # native first-frame pointer separately, also covers real short names.
    demo={str(i):s for i,s in g.DEMO.items()}
    for i in range(1,100):
        candidate=f'Objet céleste {i:02d}'
        if 90<p.width(b,candidate.encode('latin1'))<=96:
            demo['1']=candidate;break
    else:
        for i in range(1,12):
            candidate='Objet ancien '+'M'*i
            if 90<p.width(b,candidate.encode('latin1'))<=96:
                demo['1']=candidate;break
        else:raise AssertionError('no edge case')
    validate(b,t,demo,False)
    print('PASS clean baseline, short-name and 91..96px edge case',flush=True)
    # A too-long word is rejected, not silently truncated.
    try:plan(b,{'1':'M'*100})
    except ValueError:pass
    else:raise AssertionError('expected unbreakable name rejection')
    print('PASS oversized input rejection',flush=True)

if __name__=='__main__':main()
