#!/usr/bin/env python3
"""Test30: use the native wide blink animation in the widened buy/trade lists."""
from pathlib import Path
import hashlib,sys

INPUTS={
    'f3f054bd0863f074ebd3a7b43880a8251bd6081d7df56552c7fabf77f857a817':'normal',
    'e7b21a9f49911cb6f0a20d2a7ede2d870c8e84829f24fac1d07ddb2ad471078f':'item-chests',
}
# The event command calls $83:E523 with object ID $0002 and a 16-bit
# animation selector in its var0. The regular cursor uses frame 1 in
# both rows of the common buy table, and all three trade rows.
OLD=bytes.fromhex('07 23 e5 03 02 00 06 00 23 02')
NEW=bytes.fromhex('07 23 e5 03 02 00 01 00 23 02')
SITES={
    0x83C214:'Equipment buy payment selection',
    0x83C4B7:'Consumable buy payment selection',
    0x83C629:'Consumable trade refusal: insufficient funds',
    0x83C666:'Consumable trade refusal: prohibited',
}
EQUIP_TRADE=(0x83C38F,0x83C3C8)
BUY_CURSOR=0x83F440
TRADE_CURSOR=0x83F630
CARD_CURSOR=0x83E729
def off(a):
    assert a&0x8000
    return ((a>>16)&127)*32768+(a&32767)
def read(b,a,n):return b[off(a):off(a)+n]
def word(b,a):return int.from_bytes(read(b,a,2),'little')
def u16(v):return v.to_bytes(2,'little')
def sha(b):return hashlib.sha256(b).hexdigest()

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test29b'
    out=bytearray(prior)
    assert read(prior,BUY_CURSOR,11)==bytes.fromhex('01 02 04 02 00 80 2e 01 80 64 01')
    assert read(prior,TRADE_CURSOR,14)==bytes.fromhex('01 03 04 03 00 80 2e 01 80 4a 01 80 66 01')
    for a in EQUIP_TRADE:assert read(prior,a,len(NEW))==NEW
    for a in SITES:
        assert read(prior,a,len(OLD))==OLD
        out[off(a+6)]=1
    # Guard the dungeon-entry correction, card-shop cursor and chest variants.
    assert read(out,0x83E254,4)==bytes.fromhex('ad 73 15 0a')
    assert read(out,CARD_CURSOR,17)==read(prior,CARD_CURSOR,17)
    p=off(0x80FFDC);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&65535;out[p:p+4]=u16(check^65535)+u16(check)
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed-set(range(p,p+4))=={off(a+6) for a in SITES}
    assert len(out)==len(prior) and sum(out)&65535==check
    return bytes(out),dict(sha256=sha(out),variant=variant,changed=len(changed),allocated=0,reclaimed=0)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
