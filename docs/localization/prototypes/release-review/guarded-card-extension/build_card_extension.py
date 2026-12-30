#!/usr/bin/env python3
"""Test37: extend the original Test36 diagnostic marker by 56 bytes.
Requires exact private Test36 input; never packages game assets or a ROM."""
from pathlib import Path
import hashlib
import sys

SIZE=0x200000
FIRST=0x85F058
LAST=0x85F08F
HEADER=0x7FDC
PREFIX=b'TEST36-CARDS-TRIAL-DO-NOT-REUSE!'
MARKER=b'TEST37-CARDS-EXTENSION-DIAGNOSTIC-ONLY!'.ljust(56,b'!')
INPUTS={
    '10fcc377e23a16adfc5c25c1ab493473ea4c0e8051a22e7621f9453e9e0599fc':'normal',
    '157c0676dd13f0385a89afb8fc2538350c63fec166ad6cf844d8b7ecc484f700':'item-chests',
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

START=offset(FIRST); END=offset(LAST)+1; PSTART=offset(0x85F038)

def build(source):
    need(len(source)==SIZE and sha(source) in INPUTS, 'Exact unheadered Test36 required')
    need(len(MARKER)==END-START==56 and all(MARKER),'invalid marker')
    need(source[PSTART:START]==PREFIX,'previous 32-byte marker mismatch')
    need(source[START:END]==bytes(56),'extension is not expected zero fill')
    out=bytearray(source)
    out[START:END]=MARKER
    checksum(out)
    need(len(out)==SIZE,'size changed')
    actual={i for i,(a,b) in enumerate(zip(source,out)) if a!=b}
    need(set(range(START,END))<=actual<=set(range(START,END))|set(range(HEADER,HEADER+4)),'unexpected byte difference')
    return bytes(out)

def rollback(trial):
    need(len(trial)==SIZE and trial[PSTART:START]==PREFIX and trial[START:END]==MARKER,'Not a Test37 diagnostic marker')
    out=bytearray(trial)
    out[START:END]=bytes(56)
    checksum(out)
    need(sha(out) in INPUTS and build(out)==trial,'Trial is not the exact generated Test37')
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
