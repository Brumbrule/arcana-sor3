#!/usr/bin/env python3
"""Test31b: clear the upper text buffer only on successful merchant trades."""
from pathlib import Path
import hashlib,sys,json

INPUTS={
    'a264784a492adc604cc95dd51a356fd97aec5b9f4275c791de636ea157d9ed30':'normal',
    '91701467799b8143fc40ae16df6e2be0e6c16b300bfbda998a8df9d1a75c6789':'item-chests',
}
SITES=(0x83C40A,0x83C6A7)
OLD_ROOT=0x88CCE3
NEW_ROOT=0x88C53D
ROOT_LEN=29
# Native white text, clear current window, then original one-line footer.
# Copy the native script locally at build time instead of nesting calls:
# the numeric opcode uses the same one-level return slot as a text call.
PREFIX=bytes.fromhex('06 0d 0c')
OLD_CALL=bytes.fromhex('07 ac a0 00 e3 cc 08 01')
NEW_CALL=bytes.fromhex('07 ac a0 00 3d c5 08 01')
CHECKSUM=0x80FFDC
def off(a):return ((a>>16)&127)*32768+(a&32767)
def read(r,a,n):return r[off(a):off(a)+n]
def word(r,a):return int.from_bytes(read(r,a,2),'little')
def sha(r):return hashlib.sha256(r).hexdigest()

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test31'
    original=read(prior,OLD_ROOT,ROOT_LEN)
    assert original[:4]==bytes.fromhex('1c 01 06 78')
    assert original[18:23]==bytes.fromhex('01 4b 78 11 04')
    assert original[23:]==bytes.fromhex('59 15 00 47 50 00')
    new=PREFIX+original
    assert NEW_ROOT+len(new)<=0x88C560
    assert read(prior,NEW_ROOT,len(new))==b'\xff'*len(new)
    assert read(prior,0x818A45,10)==bytes.fromhex('07 13 12 08 09 07 02 12 11 09')
    assert read(prior,0x83F910,17)==bytes.fromhex('00 80 03 00 00 7f 40 04 01 40 00 5f 87 03 00 06 ff')
    out=bytearray(prior);p=off(NEW_ROOT);out[p:p+len(new)]=new
    for a in SITES:
        assert read(prior,a,8)==OLD_CALL
        assert read(prior,a+8,2)==b'\x06\x01'
        # Same command, low-bank alias and upper-window parser index 1.
        p=off(a);out[p:p+8]=NEW_CALL
    p=off(CHECKSUM);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&65535;out[p:p+4]=(check^65535).to_bytes(2,'little')+check.to_bytes(2,'little')
    edits=[(hex(NEW_ROOT),len(new),'Clear text then native one-line footer')]+[(hex(a+4),2,'Successful trade footer pointer') for a in SITES]+[(hex(CHECKSUM),4,'Checksum')]
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed and len(out)==len(prior) and sum(out)&65535==check
    assert read(out,0x85EE9A,360)==bytes(360)
    assert read(out,OLD_ROOT,ROOT_LEN)==original
    return bytes(out),dict(sha256=sha(out),variant=variant,edits=edits,allocated=len(new),reclaimed=0,changed=len(changed))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
