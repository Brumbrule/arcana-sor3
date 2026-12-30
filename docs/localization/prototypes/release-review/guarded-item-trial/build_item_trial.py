#!/usr/bin/env python3
"""Test38: occupy the retired 359-byte item catalogue with original diagnostic data.
Requires exact private Test37 input; never packages game assets or a ROM."""
from pathlib import Path
import hashlib
import sys

SIZE=0x200000
FIRST=0x85EE9A
LAST=0x85F000
HEADER=0x7FDC
CARD_PREFIX=b'TEST36-CARDS-TRIAL-DO-NOT-REUSE!'
CARD_EXT=b'TEST37-CARDS-EXTENSION-DIAGNOSTIC-ONLY!'.ljust(56,b'!')
CARD_MARKER=CARD_PREFIX+CARD_EXT
STEM=b'TEST38-ITEMS-DIAGNOSTIC-ONLY-DO-NOT-REUSE!'
MARKER=(STEM*10)[:359]
INPUTS={
    'bff706245ad7bffb899e60e32cbf55e7e8f273e663f06c42e68987c8939c75cc':'normal',
    'cc40db7903b28f2b562671241d708030530818479e8d6aa4a1a0a40c0ad5b51b':'item-chests',
}

def sha(data): return hashlib.sha256(data).hexdigest()
def offset(a): return (a>>16 & 0x3f)*0x8000+(a&0x7fff)
def need(ok,msg):
    if not ok: raise ValueError(msg)

def checksum(data):
    data[HEADER:HEADER+4]=b'\xff\xff\0\0'
    c=sum(data)&0xffff
    data[HEADER:HEADER+4]=(c^0xffff).to_bytes(2,'little')+c.to_bytes(2,'little')
    need(sum(data)&0xffff==c,'checksum mismatch')

START=offset(FIRST); END=offset(LAST)+1; CSTART=offset(0x85F038); CEND=offset(0x85F090)

def build(source):
    need(len(source)==SIZE and sha(source) in INPUTS, 'Exact unheadered Test37 required')
    need(len(MARKER)==END-START==359 and all(MARKER),'invalid marker')
    need(source[CSTART:CEND]==CARD_MARKER,'previous 88-byte marker mismatch')
    need(source[START:END]==bytes(359),'item trial is not expected zero fill')
    out=bytearray(source)
    out[START:END]=MARKER
    checksum(out)
    need(len(out)==SIZE,'size changed')
    actual={i for i,(a,b) in enumerate(zip(source,out)) if a!=b}
    need(set(range(START,END))<=actual<=set(range(START,END))|set(range(HEADER,HEADER+4)),'unexpected byte difference')
    return bytes(out)

def rollback(trial):
    need(len(trial)==SIZE and trial[CSTART:CEND]==CARD_MARKER and trial[START:END]==MARKER,'Not a Test38 diagnostic marker')
    out=bytearray(trial)
    out[START:END]=bytes(359)
    checksum(out)
    need(sha(out) in INPUTS and build(out)==trial,'Trial is not the exact generated Test38')
    return bytes(out)

if __name__=='__main__':
    args=sys.argv[1:]
    reverse=args[:1]==['--rollback']
    if reverse: args=args[1:]
    src,dst=map(Path,args)
    need(src.resolve()!=dst.resolve(),'Source and destination must differ')
    data=(rollback if reverse else build)(src.read_bytes())
    with dst.open('xb') as f: f.write(data)
    print(sha(data),hashlib.sha1(data).hexdigest())
