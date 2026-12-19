#!/usr/bin/env python3
"""Binary/CPU/text-call tests; not a full SNES emulator."""
from build_panel_names import *
from itertools import product

def run_helper(rom,ids,char_offset):
    ram=bytearray(b'\x5a'*65536)
    for slot,id in zip(SLOTS,ids):struct.pack_into('<H',ram,slot+char_offset,id)
    before=bytes(ram);writes=set();stack=[]
    a=0;x=char_offset;y=0x4567;c=z=False;pc=HOOK
    def fetch(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little');pc+=n;return v
    def rw(p):return int.from_bytes(ram[p:p+2],'little')
    def wr(p,v):
        ram[p:p+2]=v.to_bytes(2,'little')
        writes.update((p,p+1))
    def nz(v):
        nonlocal z
        z=(v==0)
    for _ in range(250):
        if pc==RETURN:break
        op=fetch(1)
        if op==0x4c:pc=0x870000|fetch(2)
        elif op==0x9c:wr(fetch(2),0)
        elif op==0xa9:a=fetch(2);nz(a)
        elif op==0x8d:wr(fetch(2),a)
        elif op==0xa0:y=fetch(2);nz(y)
        elif op==0xbd:a=rw(fetch(2)+x);nz(a)
        elif op==0x20:
            dst=fetch(2);stack.append(('pc',pc));pc=0x870000|dst
        elif op==0xda:stack.append(('x',x))
        elif op==0x29:a&=fetch(2);nz(a)
        elif op==0xc9:v=fetch(2);c=(a>=v);z=(a==v)
        elif op in (0x90,0xf0,0xd0,0x80):
            d=fetch(1)
            if {0x90:not c,0xf0:z,0xd0:not z,0x80:True}[op]:pc+=d if d<128 else d-256
        elif op==0x0a:c=bool(a&0x8000);a=(a*2)&0xffff;nz(a)
        elif op==0xaa:x=a;nz(x)
        elif op==0xbf:a=word(rom,fetch(3)+x);nz(a)
        elif op==0xad:a=rw(fetch(2));nz(a)
        elif op==0xee:p=fetch(2);v=(rw(p)+1)&0xffff;wr(p,v);nz(v)
        elif op==0xfa:k,x=stack.pop();assert k=='x';nz(x)
        elif op==0x60:k,pc=stack.pop();assert k=='pc'
        elif op==0x99:wr(fetch(2)+y,a)
        elif op==0xc8:y=(y+1)&0xffff;nz(y)
        else:raise AssertionError(f'Unsupported opcode {op:02x} at {pc-1:06x}')
    else:raise AssertionError('No return to native fourth pass')
    assert x==char_offset and not stack and y in (12,16)
    assert writes==set(range(BUFFER,BUFFER+18))
    assert all(ram[i]==before[i] for i in range(len(ram)) if i not in writes)
    return ram

def render(rom,ram):
    script=make_script()
    assert read(rom,PANEL,len(script))==script and script[:9]==OLD[:9]
    pc=PANEL+9;lines=[]
    # Original stat byte sequences (positions, glyphs, formatting and addresses).
    stats=[bytes.fromhex('08688408721102db16000d'),
           bytes.fromhex('08688508721102dd16000d'),
           bytes.fromhex('08688608711102e316000d'),
           bytes.fromhex('08688708721101e116002500')]
    for i,stat in enumerate(stats):
        assert read(rom,pc,2)==b'\x20\x14'
        p=int.from_bytes(read(rom,pc+2,3),'little')
        assert p==BUFFER+4*i
        ptr=int.from_bytes(ram[p:p+3],'little')
        assert ram[p+3]==0 and ptr>>16==0x88
        line=z(rom,ptr)
        assert width(rom,line)<=LIMIT
        lines.append(line)
        pc+=5
        assert read(rom,pc,len(stat))==stat and stat in OLD
        pc+=len(stat)
    assert pc==PANEL+len(script)
    return lines

def verify(base,debug):
    prior,first=sep.build(base,debug)
    rom,m=build(base,debug)
    assert sha(rom)==m['sha256']
    assert len(rom)==len(prior)==0x200000
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    addresses=set()
    for e in m['edits']:
        start=off(int(e['address'],16));addresses.update(range(start,start+e['length']))
    assert all(i in addresses for i,(a,b) in enumerate(zip(rom,prior)) if a!=b)
    assert read(rom,RETURN,0x87A405-RETURN)==read(prior,RETURN,0x87A405-RETURN)
    assert read(rom,0x87A33C,HOOK-0x87A33C)==read(prior,0x87A33C,HOOK-0x87A33C)
    assert read(rom,int(first['dash'],16),127)==read(prior,int(first['dash'],16),127)
    # All six original event references remain unchanged, including the
    # alternate character index entry from bank 85.
    for ref,entry in [(0x819BA9,0x87A340),(0x819CC5,0x87A340),(0x819D0E,0x87A340),
                      (0x819E12,0x87A340),(0x819EA5,0x87A340),(0x859C71,0x87A33C)]:
        assert read(rom,ref-8,11)==b'\x07'+u24(entry)+b'\x07\xac\xa0\x80'+u24(PANEL)
    names=[z(rom,0x880000|word(rom,vn.NAME_TABLE+2*i)) for i in range(COUNT)]
    legacy=vn.legacy_names(prior)
    def expected(ids):
        out=[];wrapped=False
        for id in ids:
            id=id&255
            if id>=COUNT:id=0
            name=names[id]
            if id==0:out.append(b'-'*16)
            elif width(rom,name)<=LIMIT:out.append(name)
            elif wrapped:out.append(legacy[id])
            else:
                words=name.split(b' ')
                candidates=[(b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words))]
                candidates=[(a,b) for a,b in candidates if width(rom,a)<=LIMIT and width(rom,b)<=LIMIT]
                out.extend(candidates[-1]);wrapped=True
        return out+[b'']*(4-len(out))
    # Every name in each slot; owner high bytes and original alternate
    # character index vary. Also exercise multiple long names and invalid IDs.
    cases=set()
    for id in range(COUNT):
        for slot in range(3):
            ids=[15,58,90];ids[slot]=id
            cases.add(tuple(ids))
    cases.update(product((0,81,85,86,255),repeat=3))
    for i,ids in enumerate(sorted(cases)):
        ids=tuple(id|((i+j)%10)<<8 for j,id in enumerate(ids))
        ram=run_helper(rom,ids,2*(i%9))
        assert render(rom,ram)==expected(ids)
    print(f'PASS debug={debug}: {len(cases)} slot combinations, all {COUNT} IDs, empty/invalid slots, multiple-wrap fallback, bounded WRAM writes, native stats, checksum')
    for id in (81,86,85):
        lines=render(rom,run_helper(rom,(15,58,id),0))
        print(id,[v.decode('latin1') for v in lines])

if __name__=='__main__':
    base=Path(sys.argv[1]).read_bytes()
    for debug in (False,True):verify(base,debug)
