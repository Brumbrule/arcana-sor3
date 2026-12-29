#!/usr/bin/env python3
"""Test36: insert an original diagnostic marker in 32 explicitly trial-eligible bytes.
Requires exact private Test35 input; never packages game assets or a ROM."""
from pathlib import Path
import hashlib
import sys

SIZE=0x200000
FIRST=0x85F038
LAST=0x85F057
HEADER=0x7FDC
MARKER=b'TEST36-CARDS-TRIAL-DO-NOT-REUSE!'
INPUTS={
    'dc4ecf02d6f5f06f6e6d8d4b1c4470153f8f03c1d99e0bb770402e378f09548a':'normal',
    '56dfec49682bf67c31683e37f2eb41b0240e0ee08f8268bc28384b2603cf8729':'item-chests',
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

START=offset(FIRST); END=offset(LAST)+1

def build(source):
    need(len(source)==SIZE and sha(source) in INPUTS, 'Exact unheadered Test35 required')
    need(len(MARKER)==END-START==32 and all(MARKER),'invalid marker')
    need(source[START:END]==bytes(32),'pilot is not the expected zero fill')
    need(source[END:offset(0x85F090)]==bytes(56),'remaining card candidate mismatch')
    out=bytearray(source)
    out[START:END]=MARKER
    checksum(out)
    need(len(out)==SIZE,'size changed')
    actual={i for i,(a,b) in enumerate(zip(source,out)) if a!=b}
    need(set(range(START,END))<=actual<=set(range(START,END))|set(range(HEADER,HEADER+4)),'unexpected byte difference')
    return bytes(out)

def rollback(trial):
    need(len(trial)==SIZE and trial[START:END]==MARKER,'Not a Test36 trial marker')
    out=bytearray(trial)
    out[START:END]=bytes(32)
    checksum(out)
    need(sha(out) in INPUTS and build(out)==trial,'Trial is not the exact generated Test36')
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
