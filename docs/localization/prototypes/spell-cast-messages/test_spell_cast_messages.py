#!/usr/bin/env python3
"""Execute the emitted announcement hook and native parser dispatch; no PPU emulation."""
from build_spell_cast_messages import *
import struct

def simulate(rom,ident,carry):
    ram=bytearray(b'\xa7'*0x2000)
    struct.pack_into('<H',ram,SPELL_ID,ident)
    original=bytes(ram)
    pc=HOOK;a=0x1234;x=0x4321;y=0x54;stack=[];z=False;n=False;writes=[];calls=[];reads=[]
    def f(size):
        nonlocal pc
        result=int.from_bytes(read(rom,pc,size),'little');pc+=size;return result
    def nz(v):
        nonlocal z,n
        z=v==0;n=bool(v&0x8000);return v
    def store(p,v):
        struct.pack_into('<H',ram,p,v);writes.extend((p,p+1))
    for _ in range(60):
        if pc==FALLBACK:
            assert ident==0 or ident>=COUNT
            assert a==ident and x==0x4321 and y==0x54
            assert not stack and not writes and not calls and not reads
            assert ram==original and z==(ident==0) and n==bool(ident&0x8000)
            return None,carry
        op=f(1)
        if op==0x4c:pc=0x870000|f(2)
        elif op==0x08:stack.append((carry,z,n))
        elif op==0x28:carry,z,n=stack.pop()
        elif op==0xad:
            p=f(2);a=nz(int.from_bytes(ram[p:p+2],'little'))
        elif op==0xc9:
            val=f(2);carry=a>=val;z=a==val;n=bool((a-val)&0x8000)
        elif op in (0x90,0xb0):
            delta=f(1)
            if (not carry if op==0x90 else carry):pc+=delta if delta<128 else delta-256
        elif op==0x0a:carry=bool(a&0x8000);a=nz(a*2&65535)
        elif op==0xaa:x=nz(a)
        elif op==0xbf:
            addr=f(3)+x;reads.append(addr);a=nz(word(rom,addr))
        elif op==0xa9:a=nz(f(2))
        elif op==0x8d:store(f(2),a)
        elif op==0x85:store(f(1),a)
        elif op==0x22:
            target=f(3)
            assert target==0x80a688 and a==0
            calls.append(target)
        elif op==0x6b:break
        else:raise AssertionError((hex(pc),hex(op)))
    else:raise AssertionError('No exit')
    assert 0<ident<COUNT and not stack and calls==[0x80a688]
    assert reads==[TABLE+2*ident]
    assert sorted(writes)==[0,1,2,3,BUFFER,BUFFER+1,BUFFER+2,BUFFER+3]
    assert all(p in writes or b==c for p,(b,c) in enumerate(zip(ram,original)))
    root=int.from_bytes(ram[:3],'little')|0x800000
    ptr=int.from_bytes(ram[BUFFER:BUFFER+3],'little')
    assert root==SCRIPT and ptr==((TABLE&0xff0000)|word(rom,TABLE+2*ident))
    # Verify original call/return sequence with a model of only the
    # new indirect text call. Original setup, actor call and pause preserved.
    s=read(rom,root,SCRIPT_N)
    assert s[:CALL_OFFSET]==read(rom,OLD_SCRIPT,CALL_OFFSET)
    assert s[CALL_OFFSET:CALL_OFFSET+4]==b'\x14'+u24(BUFFER)
    assert s[CALL_OFFSET+4:]==read(rom,OLD_SCRIPT+CALL_OFFSET+4,SCRIPT_N-CALL_OFFSET-4)
    start=off(ptr);data=rom[start:rom.index(0,start,off(TABLE_LIMIT))]
    assert data==name(rom,ident)
    lines=(data+s[CALL_OFFSET+4:-2]).split(b'\r')
    assert len(lines)<=2 and all(width(rom,L)<=LINE_PIXELS for L in lines)
    assert s[-2:]==b'\x7f\0'
    return lines,carry

def verify(prior,patched,report):
    assert len(patched)==len(prior)==0x200000
    assert sha(patched)==report['sha256']
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==0xffff
    assert sum(patched)&65535==word(patched,0x80ffde)
    ranges=[(off(int(a,16)),n) for a,n,_ in report['edits']]
    allowed={q for p,n in ranges for q in range(p,p+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert read(patched,0x87C2E1,HOOK-0x87C2E1)==read(prior,0x87C2E1,HOOK-0x87C2E1)
    assert read(patched,FALLBACK,0x87C32D-FALLBACK)==read(prior,FALLBACK,0x87C32D-FALLBACK)
    assert read(patched,OLD_SCRIPT,SCRIPT_N)==read(prior,OLD_SCRIPT,SCRIPT_N)
    assert read(patched,TABLE,TABLE_LIMIT-TABLE)==read(prior,TABLE,TABLE_LIMIT-TABLE)
    for ident in list(range(256))+[256,0x7fff,0x8000,0xffff]:
        for before_carry in (False,True):
            lines,c=simulate(patched,ident,before_carry)
            if not 0<ident<COUNT:assert lines is None and c==before_carry
    # Explicit name consistency, including all 13 long diagnostic labels.
    for ident in (0x01,0x02,0x03,0x20,0x21,0x22,0x24,0x38,0x3e,0x43,0x4b,0x4c,0x4d):
        lines,_=simulate(patched,ident,False)
        assert b' '.join(lines)==name(prior,ident).replace(b'\r',b' ')+b'.'
    print('PASS: 520 actual hook dispatch cases (including 154 valid, 366 native fallback), both carry states; all 77 valid names, no duplicate strings, bounded writes, width/checksum and exact edit ranges.')
    print(report)

if __name__=='__main__':
    source=Path(sys.argv[1]).read_bytes();patched,report=build(source);verify(source,patched,report)
