#!/usr/bin/env python3
"""Test32b: neutralize only old spell IDs 1–77; do not allocate the span."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'spell-learning'))
from build_spell_learning import (
    off,read,sha,word,u16,u24,progression,canonical,legacy,code,
    LEGACY,LEGACY_COUNT,STRIDE,COUNT,TABLE,TABLE_LIMIT,
    RESOLVE_HOOK,WRITE_HOOK,HELPER,SCRIPTS,SLOTS,SETUP_CALL,NEW_SETUP,CHECKSUM,
)

INPUTS={
    '19710075e8723c0da64f07ce2b28e27205d6b9cc14093613d4d632774fb3622d':'normal',
    'ce1df6fc5158c53c04d93c70b20424689a957298a63b3310710a59058939e99d':'item-chests',
}
START=LEGACY+STRIDE
END=LEGACY+COUNT*STRIDE  # exclusive
FLAGS=LEGACY+LEGACY_COUNT*STRIDE
SIZE=END-START
OLD_OPERANDS=(0x8788CE,0x8788D7,0x87A1FE,0x87A207)
REDIRECTS={
    0x87A1E3:bytes.fromhex('4c 11 fc'),
    0x859B55:u24(0x87FE74),
    0x859B7A:u24(0x87FE74),
    0x87C2FB:bytes.fromhex('4c 50 fd'),
}

def addr(p):return 0x808000+((p//32768)<<16)+p%32768

def scan(r):
    """Raw mapped 24-bit values, which may be coincidental, not call evidence."""
    start,end=off(START),off(END)
    hits=[];base=[]
    for p in range(len(r)-2):
        a=r[p]|(r[p+1]<<8)|(r[p+2]<<16);b=a>>16
        if b in (0x7e,0x7f) or (a&65535)<0x8000 and not b&0x40:continue
        pos=(((a>>16)&127)*32768+(a&32767))%len(r)
        if start<=pos<end:hits.append((addr(p),a))
        if pos==off(LEGACY):base.append((addr(p),a))
    return hits,base

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test32'
    assert START==0x85e356 and END==0x85e9f4 and SIZE==1694 and FLAGS==0x85ea4c
    assert all(read(prior,LEGACY+STRIDE*i+STRIDE-1,1)==b'\0' for i in range(LEGACY_COUNT))
    assert all(len(legacy(prior,i))>0 for i in range(1,COUNT))
    assert canonical(prior,0)==b''
    assert len(progression(prior))==81
    for a,data in REDIRECTS.items():assert read(prior,a,len(data))==data
    helper,writer=code()
    assert read(prior,HELPER,len(helper))==helper
    assert read(prior,RESOLVE_HOOK,3)==b'\x20'+u16(HELPER&65535)
    assert read(prior,WRITE_HOOK,4)==b'\x22'+u24(writer)
    assert read(prior,SETUP_CALL,3)==u24(NEW_SETUP)
    for a,p in zip(SCRIPTS,SLOTS):assert read(prior,a,4)==b'\x14'+u24(p)
    for a in OLD_OPERANDS:assert read(prior,a,3)==u24(LEGACY)
    # Native cast fallback remains unchanged and is reachable for 0 or >=78.
    assert read(prior,0x87C305,3)==b'\xa9'+u16(LEGACY&65535)
    assert read(prior,0x87FD50,12)==bytes.fromhex('08 ad 27 11 c9 01 00 90 1b c9 4e 00')
    hits,base=scan(prior)
    assert len(hits)==173
    assert base==[(a,LEGACY) for a in OLD_OPERANDS]+[(0x97af45,0x45e340)]
    out=bytearray(prior)
    out[off(START):off(END)]=bytes(SIZE)
    p=off(CHECKSUM)
    out[p:p+4]=b'\xff\xff\0\0'
    chk=sum(out)&65535
    out[p:p+4]=u16(chk^65535)+u16(chk)
    allowed=set(range(off(START),off(END)))|set(range(p,p+4))
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed and len(out)==len(prior) and sum(out)&65535==chk
    assert read(out,LEGACY,STRIDE)==read(prior,LEGACY,STRIDE)
    assert read(out,END,FLAGS+LEGACY_COUNT-END)==read(prior,END,FLAGS+LEGACY_COUNT-END)
    assert read(out,TABLE,TABLE_LIMIT-TABLE)==read(prior,TABLE,TABLE_LIMIT-TABLE)
    assert progression(out)==progression(prior)
    assert all(canonical(out,i)==canonical(prior,i) for i in range(COUNT))
    return bytes(out),dict(sha256=sha(out),variant=variant,edits=[(hex(START),SIZE,'Diagnostic zero fill; still reserved'),(hex(CHECKSUM),4,'Checksum')],changed=len(changed),candidate=SIZE,allocated=0,reclaimed=0,raw_candidates=len(hits))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
