#!/usr/bin/env python3
"""Execute selection and emitted hook; stub only actor preparation/full parser."""
from build_weapon_activation import *
import struct

def simulate(rom,actor,flag,ident,high,carry):
    ram=bytearray(b'\xa7'*0x2000)
    def setword(p,v):struct.pack_into('<H',ram,p,v)
    def get(p):return int.from_bytes(ram[p:p+2],'little')
    setword(0x1121,actor*2);setword(0x155b+actor*2,actor+10)
    setword(0x18c1,flag)
    # Opposite slot deliberately has a different low byte.
    sel=0x1283 if flag==1 else 0x12b3
    other=0x12b3 if flag==1 else 0x1283
    setword(sel+actor*2,ident|(high<<8));setword(other+actor*2,(ident^0xff)|(high<<8))
    # Sentinel selected spell and gameplay state must not change.
    setword(0x1127,0x1e)
    original=bytes(ram);pc=ENTRY;a=0x1234;x=0x4321;y=0x7654;stack=[]
    z=False;n=False;writes=[];calls=[];reads=[]
    def f(size):
        nonlocal pc
        result=int.from_bytes(read(rom,pc,size),'little');pc+=size;return result
    def nz(v):
        nonlocal z,n
        z=v==0;n=bool(v&0x8000);return v
    def store(p,v):
        setword(p,v);writes.extend((p,p+1))
    for _ in range(80):
        if pc==FALLBACK:
            assert ident==0 or ident>=COUNT
            assert a==ident and x==17 and y==0x7654
            assert not stack and not writes and not reads and calls==[0x87B4DC]
            assert ram==original and not z and not n and carry==(flag>=1)
            return False
        op=f(1)
        if op==0x4c:pc=0x870000|f(2)
        elif op==0x08:stack.append((carry,z,n))
        elif op==0x28:carry,z,n=stack.pop()
        elif op==0xad:a=nz(get(f(2)))
        elif op==0xae:x=nz(get(f(2)))
        elif op==0xbd:a=nz(get(f(2)+x))
        elif op==0x29:a=nz(a&f(2))
        elif op==0xc9:
            val=f(2);carry=a>=val;z=a==val;n=bool((a-val)&0x8000)
        elif op in (0x90,0xb0,0xd0,0x80):
            d=f(1)
            if {0x90:not carry,0xb0:carry,0xd0:not z,0x80:True}[op]:pc+=d if d<128 else d-256
        elif op==0x0a:carry=bool(a&0x8000);a=nz((a<<1)&65535)
        elif op==0xaa:x=nz(a)
        elif op==0xbf:
            addr=f(3)+x;reads.append(addr);a=nz(word(rom,addr))
        elif op==0xa9:a=nz(f(2))
        elif op==0xa2:x=nz(f(2))
        elif op==0x8d:store(f(2),a)
        elif op==0x85:store(f(1),a)
        elif op==0x22:
            target=f(3);calls.append(target)
            if target==0x87B4DC:
                assert a==actor+10 and x==actor*2
                # Actor copy is not part of this hook; stub its side effects.
                a=0x1234;x=0x5555
            else:
                assert target==0x80A688 and a==0
        elif op==0x6b:break
        else:raise AssertionError((hex(pc),hex(op)))
    else:raise AssertionError('No exit')
    assert 0<ident<COUNT and not stack and calls==[0x87B4DC,0x80A688]
    assert reads==[NAME_TABLE+2*ident]
    assert sorted(writes)==[0,1,2,3,BUFFER,BUFFER+1,BUFFER+2,BUFFER+3]
    assert all(p in writes or b==c for p,(b,c) in enumerate(zip(ram,original)))
    assert get(0x1127)==0x1e
    root=get(0)|(get(2)|0x80)<<16
    ptr=get(BUFFER)|get(BUFFER+2)<<16
    assert root==MESSAGE and ptr==(0x880000|word(rom,NAME_TABLE+2*ident))
    # Verify the exact text call and punctuation, including explicit origin reset.
    script=read(rom,root,len(message(rom)))
    assert script==message(rom)
    assert script[:4]==read(rom,OLD_MESSAGE,4)
    assert script[4:6]==b'\x02\0'
    assert script[6:21]==read(rom,OLD_MESSAGE+4,15)
    assert script[21:26]==b'\r\x14'+u24(BUFFER)
    assert script[26:]==b'!\x7f\0'
    p=off(ptr);data=rom[p:rom.index(0,p,off(POOL_LIMIT))]
    assert data==name(rom,ident)
    lines=(data+b'!').split(b'\r')
    assert len(lines)<=2 and all(width(rom,L)<=LINE_PIXELS for L in lines)
    return True

def verify(prior,patched,report):
    assert len(patched)==len(prior)==0x200000 and sha(patched)==report['sha256']
    assert word(patched,CHECKSUM)^word(patched,CHECKSUM+2)==65535
    assert sum(patched)&65535==word(patched,CHECKSUM+2)
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    for a,n in ((0x85D67D,0x1d00),(0x859C59,0x80),(0x85F33A,0x300),(0x878493,0x40),
                (ENTRY,HOOK-ENTRY),(FALLBACK,0x87C32D-FALLBACK),(0x87C82C,0x20),
                (OLD_MESSAGE,MESSAGE_LEN),(NAME_TABLE,POOL_LIMIT-NAME_TABLE)):
        assert read(patched,a,n)==read(prior,a,n),hex(a)
    good=bad=0
    for actor in range(4):
        for flag in (1,2,0,3):
            for ident in range(256):
                for high in (0,0xab):
                    for carry in (False,True):
                        if simulate(patched,actor,flag,ident,high,carry):good+=1
                        else:bad+=1
    print(f'PASS: {good+bad} actual announcement selection + hook cases ({good} canonical, {bad} native fallback), both slot types, four actors, high-byte and flag edges, bounded writes, widths and exact ROM diff.')
    print(report)

if __name__=='__main__':
    source=Path(sys.argv[1]).read_bytes();patched,report=build(source);verify(source,patched,report)
