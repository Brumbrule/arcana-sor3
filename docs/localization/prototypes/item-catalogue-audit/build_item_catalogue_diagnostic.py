#!/usr/bin/env python3
"""Test31: zero the obsolete fixed item catalogue for diagnostics, not allocation."""
from pathlib import Path
import hashlib,sys,json

INPUTS={
    '3cdd8f51d682565b70072685ed4dd8311ece862f954385a5f951f217428e66a3':'normal',
    '7217f870b9e889dbd55f862d8b65398d12043ee9ba7a1e2c569b469f1bf52a19':'item-chests',
}
START=0x85EE9A
GUARD=0x85F001
SIZE=GUARD-START
CHECKSUM=0x80FFDC
TABLE=0x88C600
# These are the live redirects, not the old instruction operands.
HOOKS={
    0x83D3E1:'4c 80 f6', 0x83D734:'4c a0 f8',
    0x83D878:'4c 20 f8', 0x83DB39:'4c b0 f6',
    0x83DD10:'4c 50 f7', 0x87A15F:'4c a8 fb',
    0x87A873:'20 5f f6',
    0x859975:'7a fc 87', 0x85999A:'7a fc 87',
    0x85F1D2:'a4 f4 87', 0x85F257:'a4 f4 87',
    0x85F2AC:'a4 f4 87', 0x85F2D5:'a4 f4 87',
}
OLD_TARGETS=(0x878944,0x87A958,0x87A95C,0x87BE5A)

def off(a):return ((a>>16)&127)*32768+(a&32767)
def addr(p):return 0x808000+((p//32768)<<16)+p%32768
def read(r,a,n):return r[off(a):off(a)+n]
def word(r,a):return int.from_bytes(read(r,a,2),'little')
def sha(r):return hashlib.sha256(r).hexdigest()

def scan(r):
    """Raw 24-bit values through LoROM mirrors. Not a reachability proof."""
    start,end=off(START),off(GUARD)
    targets={off(a):a for a in OLD_TARGETS}
    hits=[];calls={a:[] for a in OLD_TARGETS}
    for p in range(len(r)-2):
        a=r[p]|(r[p+1]<<8)|(r[p+2]<<16);b=a>>16
        if b in (0x7e,0x7f) or (a&65535)<0x8000 and not b&0x40:continue
        pos=off(a)%len(r)
        if start<=pos<=end:hits.append((addr(p),a))
        if pos in targets:calls[targets[pos]].append((addr(p),a))
    return hits,calls

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test30'
    assert SIZE==359 and read(prior,GUARD,3)==b'\0\0\0'
    assert all(read(prior,START+20*i+19,1)==b'\0' for i in range(18))
    assert read(prior,0x87A958,4)==bytes.fromhex('20 5c a9 6b')
    for a,h in HOOKS.items():assert read(prior,a,len(bytes.fromhex(h)))==bytes.fromhex(h),hex(a)
    for a in (0x87BE64,0x83DD20):assert read(prior,a+1,2)==b'\x9a\xee'
    hits,calls=scan(prior)
    assert len(hits)==134
    assert {p for p,a in hits if a==START}=={0x83DD21,0x8789A3,0x8789AC,0x87A17A,0x87A183,0x87A96D}
    assert calls=={0x878944:[(0x99991E,0xC70944)],0x87A958:[],0x87A95C:[],0x87BE5A:[]}
    out=bytearray(prior)
    # Retain the final NUL within the 360-byte table and the following data.
    # All possible fixed-stride string starts now produce an empty string.
    out[off(START):off(GUARD)]=bytes(SIZE)
    q=off(CHECKSUM)
    out[q:q+4]=b'\xff\xff\0\0'
    chk=sum(out)&65535
    out[q:q+4]=(chk^65535).to_bytes(2,'little')+chk.to_bytes(2,'little')
    edits=[(hex(START),SIZE,'Diagnostic zero fill; still reserved'),(hex(CHECKSUM),4,'Header checksum')]
    allowed=set(range(off(START),off(GUARD)))|set(range(q,q+4))
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed and read(out,GUARD,64)==read(prior,GUARD,64)
    assert read(out,TABLE,476)==read(prior,TABLE,476)
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),variant=variant,edits=edits,changed=len(changed),allocated=0,candidate=SIZE,reclaimed=0,raw_candidates=len(hits))

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
