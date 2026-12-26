#!/usr/bin/env python3
"""Disable the retired card table for diagnostics; never allocate its bytes."""
from pathlib import Path
import hashlib, sys, json

INPUT='32850090fe24aedf2f13ef5e2e46f530abcb8d7a2507f3f69cc6518d2b5dab63'
START=0x85F038
GUARD=0x85F090
SIZE=GUARD-START
CHECKSUM=0x80FFDC
def off(a): return ((a>>16)&0x7f)*0x8000+(a&0x7fff)
def read(r,a,n): return r[off(a):off(a)+n]
def sha(r): return hashlib.sha256(r).hexdigest()
def scan(r):
    """Raw 24-bit candidates, including LoROM bank mirrors. Not a disassembler."""
    start,end=off(START),off(GUARD)
    hits=[]
    for p in range(len(r)-2):
        a=r[p]|(r[p+1]<<8)|(r[p+2]<<16)
        bank=a>>16
        if bank in (0x7e,0x7f) or ((a&0xffff)<0x8000 and not bank&0x40): continue
        if start<=off(a)%len(r)<=end:
            hits.append((0x808000+((p//0x8000)<<16)+(p%0x8000),a))
    return hits

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact Test27f'
    assert SIZE==88 and read(prior,GUARD,3)==b'\0\x81\x40'
    assert read(prior,0x879711,6)==bytes.fromhex('6b e8 bf 38 f0 85')
    assert read(prior,0x87A941,5)==bytes.fromhex('60 bf 38 f0 85')
    hits=scan(prior)
    assert len(hits)==48, hits
    assert (0x879714,START) in hits and (0x87A943,START) in hits
    # Deliberately do not use FF: a stray string reader should see an empty
    # name, not continue into following Japanese data. Keep final NUL guard.
    out=bytearray(prior)
    out[off(START):off(GUARD)]=bytes(SIZE)
    q=off(CHECKSUM)
    out[q:q+4]=b'\xff\xff\0\0'
    chk=sum(out)&0xffff
    out[q:q+4]=(chk^65535).to_bytes(2,'little')+chk.to_bytes(2,'little')
    edits=[(hex(START),SIZE,'Diagnostic zero fill; still reserved'),(hex(CHECKSUM),4,'Header checksum')]
    allowed=set(range(off(START),off(GUARD)))|set(range(q,q+4))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    assert read(out,GUARD,64)==read(prior,GUARD,64)
    assert sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=0,candidate=SIZE,reclaimed=0,raw_candidates=len(hits))

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data); print(json.dumps(report,indent=2))
