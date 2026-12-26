#!/usr/bin/env python3
"""Test29b: restore native dungeon entry; preserve inventory and purchases."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'item-acquisition'))
from build_item_acquisition import off,read,sha,u16,word,CHESTS
INPUTS={
    'fc92edba8fed98d5be573e41757616cdc32d80574796dd7cb1717c52f8ec2598':'normal',
    '1352efde2f1d9cafb078a52e89340bb23f27daf7678be080aecb8af16825f7ae':'item-chests',
}
HOOK=0x83E254
WRAPPER=0x83F000
ORIGINAL=bytes.fromhex('ad 73 15 0a')
DEBUG=bytes.fromhex('22 00 f0 83')

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test29'
    assert read(prior,HOOK,4)==DEBUG
    assert read(prior,WRAPPER,63)==bytes.fromhex('08 c2 30 48 da 5a af 73 15 7e c9 00 00 d0 27 af 5b 15 7e c9 00 00 d0 1e af 5d 15 7e c9 01 00 d0 15 af 5f 15 7e c9 05 00 d0 0c af 61 15 7e c9 09 00 d0 03 20 40 f0 7a fa 68 28 ad 73 15 0a 6b')
    # Restore the four displaced native instruction bytes; leave the
    # now uncalled fixture wrapper and setup alone (not reclaimed).
    out=bytearray(prior)
    p=off(HOOK);out[p:p+4]=ORIGINAL
    # Independent new-game funds remain generous, but never refresh at
    # dungeon entry. All equipment, items, cards and actor data now follow
    # normal game logic, not the debug initializer.
    assert read(prior,0x81808A,6)==bytes.fromhex('a9 50 c3 8d 59 15')
    assert read(prior,0x818351,5)==bytes.fromhex('16 59 15 50 c3')
    assert read(prior,0x87AA27,3)==read(prior,0x83D5BE,3)==bytes.fromhex('e0 30 00')
    # Verify both exact chest variants are preserved.
    for num,a,original,_,item in CHESTS:
        assert read(prior,a,4)==u16(1 if variant=='item-chests' else 2)+u16(item if variant=='item-chests' else original)
    p=off(0x80FFDC);out[p:p+4]=b'\xff\xff\x00\x00'
    chk=sum(out)&0xffff;out[p:p+4]=u16(chk^65535)+u16(chk)
    allowed=set(range(off(HOOK),off(HOOK)+4))|set(range(p,p+4))
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    return bytes(out),dict(sha256=sha(out),variant=variant,changed=sum(a!=b for a,b in zip(prior,out)),allocated=0,reclaimed=0)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
