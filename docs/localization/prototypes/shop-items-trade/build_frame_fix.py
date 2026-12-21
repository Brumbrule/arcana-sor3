#!/usr/bin/env python3
"""Test16b: use the native equipment-trade backdrop for the widened item list."""
from build_shop_items_trade import off, read, sha, u16, event_ptr
from pathlib import Path
import sys
EXPECTED='3862f1857b5a68b39e3725e4b4707d080d3f38463f42630265d882cfa2dbec34'
def fix(source):
    assert len(source)==0x200000 and sha(source)==EXPECTED
    # Native graphics transfer: tilemap destination $0469/$0467,
    # constant tile value zero, width 14/18 tiles, height 11 tiles.
    assert read(source,0x83E775,7)==bytes.fromhex('69 04 01 0e 0b 00 00')
    assert read(source,0x83E76E,7)==bytes.fromhex('67 04 01 12 0b 00 00')
    assert read(source,0x83C2FE,7)==b'\x07\x07\x9d\0'+event_ptr(0x83E76E)
    assert read(source,0x83C5AA,7)==b'\x07\x07\x9d\0'+event_ptr(0x83E775)
    # Same native 11-row height, wider by 2 tiles on each side.
    # An already-validated wide equipment-trade layout uses the same cursor.
    out=bytearray(source)
    addr=off(0x83C5AE)
    out[addr]=0x6E
    p=off(0x80FFDC)
    out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff
    out[p:p+4]=u16(check^0xffff)+u16(check)
    assert sum(out)&0xffff==check
    assert {i for i,(a,b) in enumerate(zip(source,out)) if a!=b}<={addr,*range(p,p+4)}
    assert read(out,0x83C5AA,7)==read(source,0x83C2FE,7)
    return bytes(out)
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data=fix(source.read_bytes());dest.write_bytes(data);print(sha(data))
