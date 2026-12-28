#!/usr/bin/env python3
"""Bounded instruction-level model of the actual trade list row path.
No game rendering or full emulator. No ROM payload published.
"""
from pathlib import Path
import sys
from build_trade_guard import audit, build, PATCH, HEADER

def row(rom,x,ident,y=0):
    a=0xABCD;c=False;pc=0x83D86A;stack=[];writes={}
    prior=x;steps=0
    def rb(p):return rom[audit.offset(p)]
    def rw(p):return rb(p)|rb(p+1)<<8
    while pc!=0x83D88E:
        if pc==0x83D87B:return "legacy_path",writes,prior
        steps+=1;assert steps<=32,(hex(pc),hex(x))
        op=rb(pc);pc+=1
        if op==0xE0:c=x>=rw(pc);pc+=2 # CPX #word
        elif op==0xC9:c=a>=rw(pc);pc+=2 # CMP #word
        elif op in (0x90,0x80): # BCC/BRA
            rel=rb(pc);pc+=1
            if op==0x80 or not c:pc+=rel if rel<128 else rel-256
        elif op==0xA9:a=rw(pc);pc+=2
        elif op==0x4C:pc=0x830000|rw(pc)
        elif op==0xBF:
            addr=rw(pc)|rb(pc+2)<<16;pc+=3
            if addr==0x0013B9:
                assert prior<96 and x==prior
                a=ident
            elif addr==0x88C600:a=rw(addr+x)
            else:raise AssertionError(hex(addr))
        elif op==0xDA:stack.append(x)
        elif op==0xFA:x=stack.pop()
        elif op==0x29:a&=rw(pc);pc+=2
        elif op==0x0A:a=(a<<1)&65535
        elif op==0xAA:x=a
        elif op==0x99:
            addr=rw(pc)+y;pc+=2;writes[addr]=a
        else:raise AssertionError((hex(pc-1),hex(op)))
    assert not stack and x==prior
    return "canonical",writes,x

def test(data):
    out=build(data);cases=0
    for x in range(65536):
        y=(x%3)*4;ident=(x*37)&65535
        status,writes,got=row(out,x,ident,y)
        assert status=="canonical" and got==x
        expected=(ident&255) if x<96 and (ident&255)<18 else 0
        assert writes=={0x15AF+y:int.from_bytes(audit.read(data,0x88C600+expected*2,2),"little"),0x15B1+y:0x88}
        cases+=1
    # Exhaust every inventory byte offset and all IDs, including corrupt high
    # byte; this covers valid rows and the canonical invalid-ID clamp.
    for x in range(96):
        for ident in range(256):
            for high in (0,0xA5):
                v=ident|high<<8;status,writes,got=row(out,x,v)
                expected=ident if ident<18 else 0
                assert status=="canonical" and got==x
                assert writes=={0x15AF:int.from_bytes(audit.read(data,0x88C600+expected*2,2),"little"),0x15B1:0x88}
                cases+=1
    for x in (96,97,102,65535):
        assert row(data,x,17)[0]=="legacy_path"
        assert row(out,x,17)[0]=="canonical"
    for x in range(96):
        for ident in range(18):
            assert row(out,x,ident)==row(data,x,ident)
            cases+=1
    # Check all three reserved regions and protected neighbours.
    for s,e in audit.SPANS.values():
        assert audit.read(out,s-1,e-s+3)==audit.read(data,s-1,e-s+3)
    assert audit.read(out,0x85E9F4,0xAA)==audit.read(data,0x85E9F4,0xAA)
    assert audit.read(out,0x85E340,22)==audit.read(data,0x85E340,22)
    assert audit.scan(out)==audit.scan(data)
    return cases,out

if __name__=="__main__":
    import hashlib
    for f in map(Path,sys.argv[1:]):
        d=f.read_bytes();cases,out=test(d)
        print(f.name,"PASS",cases,"row cases", "diff",sum(a!=b for a,b in zip(d,out)),
              "SHA256",hashlib.sha256(out).hexdigest(),"SHA1",hashlib.sha1(out).hexdigest())
    for bad in (b"", b"\0"*audit.SIZE):
        try:build(bad)
        except ValueError:pass
        else:raise AssertionError("incorrect input accepted")
