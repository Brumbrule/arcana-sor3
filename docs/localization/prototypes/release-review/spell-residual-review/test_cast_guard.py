#!/usr/bin/env python3
"""Model actual 65816 helper instructions in native 16-bit A/X mode.
Checks destination/state/writes, not rendering or the complete SNES CPU."""
from pathlib import Path
import sys,hashlib
from build_cast_guard import audit, build, START, NEW

def run(rom,ident,flags=0x04,x=0x1234,y=0x4567):
    a=0xABCD;p=flags;pc=START;stack=[];writes={};reads=[];steps=0
    assert not p&0x30
    def rb(q):return rom[audit.offset(q)]
    def rw(q):return rb(q)|rb(q+1)<<8
    def nz(v):return p&~0x82 | (2 if not v else 0) | (0x80 if v&0x8000 else 0)
    while pc not in (0x87C2FE,0x87C31E):
        steps+=1;assert steps<=24
        op=rb(pc);pc+=1
        if op==0x08:stack.append(p)
        elif op==0x28:p=stack.pop()
        elif op==0xAD:
            assert rw(pc)==0x1127;pc+=2;a=ident;p=nz(a)
        elif op==0xC9:
            b=rw(pc);pc+=2;p=nz((a-b)&65535)&~1 | int(a>=b)
        elif op in (0xF0,0x90,0xB0):
            rel=rb(pc);pc+=1
            if (op==0xF0 and p&2) or (op==0x90 and not p&1) or (op==0xB0 and p&1):pc+=rel if rel<128 else rel-256
        elif op==0xA9:a=rw(pc);pc+=2;p=nz(a)
        elif op==0x0A:
            p=p&~1 | (a>>15);a=a<<1&65535;p=nz(a)
        elif op==0xAA:x=a;p=nz(x)
        elif op==0xBF:
            base=rw(pc)|rb(pc+2)<<16;pc+=3
            addr=base+x;reads.append(addr);a=rw(addr);p=nz(a)
        elif op==0x8D:
            writes[rw(pc)]=a;pc+=2
        elif op==0x4C:pc=0x870000|rw(pc)
        else:raise AssertionError((hex(pc-1),hex(op)))
    assert not stack
    return pc,a,x,y,p,writes,reads

def test(data):
    out=build(data);cases=0;overlaps=0
    for i in range(65536):
        result=run(out,i)
        if i==0 or 78<=i<=81:
            assert result[0]==0x87C2FE and not result[5] and not result[6]
        else:
            expected=i if i<78 else 0
            addr=0x89F2D4+expected*2
            assert result[0]==0x87C31E and result[6]==[addr]
            assert result[5]=={0x1598:int.from_bytes(audit.read(data,addr,2),"little"),0x159A:0x89}
            assert result[1]==0xFFB0 and result[2]==expected*2
        if i>=82:
            assert result==run(out,65535)
            assert run(data,i)[0]==0x87C2FE
            ptr=(0xE340+22*i)&65535
            overlaps+=0xE356<=ptr<=0xE9F3
        cases+=1
    assert overlaps==1617
    # Compare every valid ID and all supported P combinations (M=X=0).
    for i in range(82):
        for p in range(256):
            if p&0x30:continue
            assert run(out,i,p)==run(data,i,p),(i,p)
            cases+=1
    for s,e in audit.SPANS.values():
        assert audit.read(out,s-1,e-s+3)==audit.read(data,s-1,e-s+3)
    assert audit.read(out,0x85E340,22)==audit.read(data,0x85E340,22)
    assert audit.read(out,0x85E9F4,0xAA)==audit.read(data,0x85E9F4,0xAA)
    assert audit.read(out,0x87FD80,0x80)==audit.read(data,0x87FD80,0x80)
    assert audit.scan(out)==audit.scan(data)
    return out,cases,overlaps

if __name__=="__main__":
    for f in map(Path,sys.argv[1:]):
        d=f.read_bytes();out,cases,hits=test(d)
        print(f.name,"PASS",cases,"modeled cases",hits,"prior invalid start overlaps","diff",sum(a!=b for a,b in zip(d,out)),
              "SHA256",hashlib.sha256(out).hexdigest(),"SHA1",hashlib.sha1(out).hexdigest())
    for bad in (b"",b"\0"*audit.SIZE):
        try:build(bad)
        except ValueError:pass
        else:raise AssertionError("incorrect input accepted")
