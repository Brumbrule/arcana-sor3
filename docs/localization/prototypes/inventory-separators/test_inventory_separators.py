#!/usr/bin/env python3
"""Binary and limited CPU/script models, not a SNES emulator."""
from build_inventory_separators import *
import struct
from test_inventory_fixture import run_loader, render

def run_boundary_pass(rom,ram):
    before=bytes(ram)
    a=x=y=0
    pc=HELPER
    c=z=False
    writes=set()
    def fetch(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little');pc+=n;return v
    def rw(p):return int.from_bytes(ram[p:p+2],'little')
    def nz(v):
        nonlocal z
        z=(v==0)
    for _ in range(150):
        op=fetch(1)
        if op==0xad:a=rw(fetch(2));nz(a)
        elif op==0x0a:c=bool(a&0x8000);a=(a*2)&0xffff;nz(a)
        elif op==0xaa:x=a;nz(x)
        elif op==0xbf:a=word(rom,fetch(3)+x);nz(a)
        elif op==0xa0:y=fetch(2);nz(y)
        elif op==0xbd:a=rw(fetch(2)+x);nz(a)
        elif op==0x29:a&=fetch(2);nz(a)
        elif op==0xc9:v=fetch(2);c=(a>=v);z=(a==v)
        elif op in (0x80,0xb0,0xf0,0xd0):
            delta=fetch(1)
            if {0x80:True,0xb0:c,0xf0:z,0xd0:not z}[op]:pc+=delta if delta<128 else delta-256
        elif op==0xa9:a=fetch(2);nz(a)
        elif op==0x99:
            p=fetch(2)+y
            ram[p:p+2]=a.to_bytes(2,'little')
            writes.update((p,p+1))
        elif op==0xe8:x=(x+1)&0xffff;nz(x)
        elif op==0x98:a=y;nz(a)
        elif op==0x18:c=False
        elif op==0x69:a=(a+fetch(2)+int(c))&0xffff;nz(a)
        elif op==0xa8:y=a;nz(y)
        elif op==0xc0:v=fetch(2);c=(y>=v);z=(y==v)
        elif op==0x6b:break
        else:raise AssertionError(f'Unsupported opcode {op:02x}')
    else:raise AssertionError('No RTL')
    expected={ROW_BUFFER+i*ROW_STRIDE+j for i in range(ROWS-1) for j in range(SEP_OFFSET,SEP_OFFSET+4)}
    assert writes==expected
    assert all(ram[i]==before[i] for i in range(len(ram)) if i not in expected)
    return ram

def trace(rom,m,ram):
    root=int(m['root'],16)
    assert read(rom,root,len(OLD_HEADER)+2)==OLD_HEADER+b'\x02\x04'
    pc=root+len(OLD_HEADER)+2
    result=[]
    for i in range(ROWS-1):
        assert read(rom,pc,4)==b'\x01\x04'+bytes([SEP_Y+28*i])+b'\x14'
        p=int.from_bytes(read(rom,pc+4,3),'little')
        assert p==ROW_BUFFER+i*ROW_STRIDE+SEP_OFFSET
        assert ram[p+3]==0
        addr=int.from_bytes(ram[p:p+3],'little')
        assert addr in (int(m['dash'],16),int(m['empty'],16))
        active=addr==int(m['dash'],16)
        assert read(rom,addr,len(DASH) if active else 1)==(DASH if active else b'\0')
        result.append(active)
        pc+=7
    names=iv.make_script()[len(OLD_HEADER)+2:]
    assert read(rom,pc,len(names))==names
    return result

def verify(base,debug):
    prior,first=iv.build(base,debug)
    rom,m=build(base,debug)
    assert sha(rom)==m['sha256']
    assert len(rom)==len(prior)==0x200000
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    addresses=set()
    for e in m['edits']:
        start=off(int(e['address'],16));addresses.update(range(start,start+e['length']))
    assert all(i in addresses for i,(a,b) in enumerate(zip(rom,prior)) if a!=b)
    root=int(m['root'],16)
    for addr in REFS:
        assert read(rom,addr,3)==u24(root)
    assert read(rom,LOADER,first['loader_bytes']-1)==read(prior,LOADER,first['loader_bytes']-1)
    assert read(rom,LOADER+first['loader_bytes']-1,3)==b'\x4c'+u16(HELPER&0xffff)
    assert read(rom,OLD_SCRIPT,len(iv.make_script()))==iv.make_script()
    cases=0
    for page in range(iv.PAGES):
        for mask in range(16):
            inv=[0xff00]*32
            for i in range(ROWS):
                if mask&(1<<i):inv[page*ROWS+i]=((0,5,0xff,8)[i]<<8)|(81,86,85,120)[i]
            ram=run_loader(prior,inv,page)
            original_names=render(prior,ram)
            ram=run_boundary_pass(rom,ram)
            assert trace(rom,m,ram)==[bool(mask&(1<<i) and mask&(2<<i)) for i in range(ROWS-1)]
            assert render(rom,ram)==original_names # original names' fields untouched
            cases+=1
        # Invalid ID is treated as empty by the added pass. This does not
        # claim that the original inventory owner/color passes accept bad IDs.
        inv=[0xff00]*32
        inv[page*ROWS:page*ROWS+4]=[0xff51,0xffff,0xff56,0xff55]
        ram=run_loader(prior,inv,page)
        assert trace(rom,m,run_boundary_pass(rom,ram))==[False,False,True]
    print(f'PASS debug={debug}: {cases} page/occupancy cases, invalid-ID boundaries, exact WRAM writes, native dash bitmap/geometry, script refs, unchanged remaining ROM')

if __name__=='__main__':
    base=Path(sys.argv[1]).read_bytes()
    for debug in (False,True):verify(base,debug)
