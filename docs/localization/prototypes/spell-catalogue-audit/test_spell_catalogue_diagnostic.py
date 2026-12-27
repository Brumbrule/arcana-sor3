#!/usr/bin/env python3
"""Exercise all active spell-name readers after zeroing the old catalogue.
Bounded opcode and script checks, not whole-game/PPU emulation.
"""
from build_spell_catalogue_diagnostic import *
from pathlib import Path
import struct,io
from contextlib import redirect_stdout
base=Path(__file__).resolve().parent.parent
for p in ('field-magic','battle-magic','spell-learning'):
    sys.path.insert(0,str(base/p))
import test_spell_learning as learn
import test_field_magic as field
import test_field_magic_cursor as cursor
import test_battle_magic as battle
import build_battle_magic_polish as polish

def field_lists(prior,r):
    n=0
    for actor in range(4):
        for page in range(field.PAGES):
            for rotation in range(COUNT):
                vals=[(i+rotation)%COUNT for i in range(32)]
                c=field.CPU(r,vals,actor,page);c.run(0x87a199)
                for row in range(field.ROWS):
                    ident=vals[page*field.ROWS+row];p=field.BUF+row*field.STRIDE
                    flag=read(r,FLAGS+ident,1)[0]&3
                    assert c.ram[p:p+4]==(bytes([6,13 if flag in (1,3) else 14,0,0]) if flag else b'\0'*4)
                    assert field.ptr(c.ram,p+4)==0x890000|word(r,TABLE+2*ident)
                    assert field.z(r,field.ptr(c.ram,p+4))==canonical(prior,ident)
                    sep=row<field.ROWS-1 and ident!=0 and vals[page*field.ROWS+row+1]!=0
                    assert field.ptr(c.ram,p+8)==(field.DASH if sep else field.EMPTY)
                    if ident:
                        c.init(0x09eb,row+2);assert c.run(0x87982b)==ident
                        c.run(0x87be9e);assert c.rw(0x1127)==ident and c.rw(0x1121)==actor*2
                    n+=1
    print(f'PASS {n} field rows (name, flags, separator, cast ID for valid rows) across all pages/actors/IDs.')

def battle_lists(prior,r):
    n=casts=0
    for actor in range(4):
        for slot in range(32):
            for ident in range(256):
                vals=[(ident+i)%256 for i in range(32)]
                c=battle.CPU(r,vals,actor,slot);c.run(polish.LOADER)
                valid=[]
                for row in range(2):
                    v=vals[(slot&~1)+row]&255
                    if v>=COUNT:v=0
                    valid.append(v);p=polish.BUF+row*polish.STRIDE
                    flag=read(r,FLAGS+v,1)[0]&3
                    assert bytes(c.ram[p:p+4])==bytes([6,13 if flag&2 else 14,0,0])
                    assert battle.ptr(c.ram,p+4)==0x890000|word(r,TABLE+2*v)
                    assert battle.z(r,battle.ptr(c.ram,p+4))==canonical(prior,v)
                assert battle.ptr(c.ram,polish.BUF+8)==(polish.ROOT+len(polish.root()) if all(valid) else polish.EMPTY)
                n+=1
            vals=[(i+slot)%77+1 for i in range(32)]
            c=battle.CPU(r,vals,actor,slot)
            assert c.run(0x8789c2)==bool(read(r,FLAGS+vals[slot],1)[0]&2)
            c.run(0x87be9e);assert c.rw(0x1127)==vals[slot] and c.rw(0x1121)==actor*2
            casts+=1
    print(f'PASS {n} battle page-load cases and {casts} selected cast-ID/use-guard pairs.')

def announce(prior,r,ident,carry):
    # Execute exact Test19/20b hook and original continuation. Stop at the
    # native fallback entry for unsupported IDs, rather than pretending
    # that the native routine bounds arbitrary invalid IDs.
    ram=bytearray(b'\xa7'*0x2000)
    struct.pack_into('<H',ram,0x1127,ident)
    original=bytes(ram);original_carry=carry
    pc=0x87c2fb;a=0x1234;x=0x4321;y=0x54;stack=[];z=n=False;writes=[];calls=[];reads=[]
    def f(size):
        nonlocal pc
        result=int.from_bytes(read(r,pc,size),'little');pc+=size;return result
    def nz(v):
        nonlocal z,n
        z=v==0;n=bool(v&0x8000);return v
    def put(p,v):
        struct.pack_into('<H',ram,p,v);writes.extend((p,p+1))
    for _ in range(60):
        if pc==0x87c2fe:
            assert ident==0 or ident>=COUNT
            assert carry==original_carry and a==ident and x==0x4321 and y==0x54
            assert not stack and not writes and not calls and not reads
            assert ram==original and z==(ident==0) and n==bool(ident&0x8000)
            if ident<LEGACY_COUNT:
                assert legacy(r,ident)==legacy(prior,ident)
            return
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
            at=f(3)+x;reads.append(at);a=nz(word(r,at))
        elif op==0xa9:a=nz(f(2))
        elif op==0x8d:put(f(2),a)
        elif op==0x85:put(f(1),a)
        elif op==0x22:
            target=f(3);assert target==0x80a688 and a==0;calls.append(target)
        elif op==0x6b:break
        else:raise AssertionError((hex(pc),hex(op)))
    else:raise AssertionError('No exit')
    assert 0<ident<COUNT and not stack and calls==[0x80a688]
    assert reads==[TABLE+2*ident] and sorted(writes)==[0,1,2,3,0x1598,0x1599,0x159a,0x159b]
    assert all(p in writes or b==c for p,(b,c) in enumerate(zip(ram,original)))
    root=int.from_bytes(ram[:3],'little')|0x800000
    ptr=int.from_bytes(ram[0x1598:0x159b],'little')
    assert root==0x88ffb0 and ptr==0x890000|word(r,TABLE+2*ident)
    s=read(r,root,40)
    old=read(prior,0x888893,38)
    assert s==old[:4]+b'\x02\x00'+old[4:31]+b'\x14'+u24(0x1598)+old[35:]
    assert battle.z(r,ptr)==canonical(prior,ident)
    assert all(field.width(r,l)<=138 for l in (battle.z(r,ptr)+b'.').split(b'\r'))

def verify(prior,r,report):
    assert read(r,START,SIZE)==bytes(SIZE)
    # The learning test harness uses the actual emitted Test32 opcodes,
    # including native reserved-ID fallback copy and all learning slots.
    # The earlier harness prints a Test32-specific status line about the
    # entire legacy table. Its actual checks still apply to this diagnostic.
    with redirect_stdout(io.StringIO()) as log:learn.main(prior,r)
    print(log.getvalue().strip().replace("original table retained", "reserved fallback records retained"))
    field_lists(prior,r)
    cursor.check(prior,r)
    battle_lists(prior,r)
    for ident in (*range(256),256,0x7fff,0x8000,0xffff):
        for carry in (False,True):announce(prior,r,ident,carry)
    print('PASS 520 cast-announcement dispatch cases, including all canonical IDs and fallback boundary checks.')
    assert word(r,CHECKSUM)^word(r,CHECKSUM+2)==65535
    assert sum(r)&65535==word(r,CHECKSUM+2)
    assert sha(r)==report['sha256']

if __name__=='__main__':
    for p in sys.argv[1:]:
        before=Path(p).read_bytes();mutated=bytearray(before);mutated[42]^=1
        for invalid in (before[:100],mutated):
            try:build(invalid)
            except AssertionError:pass
            else:raise AssertionError('Invalid source accepted')
        after,report=build(before);verify(before,after,report)
        print(report,flush=True)
