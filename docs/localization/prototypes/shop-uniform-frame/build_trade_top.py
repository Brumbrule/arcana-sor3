#!/usr/bin/env python3
"""Test16e: align the native trade backdrop top edge with buy, without shifting any content."""
from pathlib import Path
import sys
from build_uniform_frame import off, read, sha, u16, event_ptr, PURCHASE_FRAME, TRADE_FRAME
INPUT='d076a5d5e56406b434e35f629d004ea910b2f732b61193aad45169ca7d82fee6'
TRADE_EVENTS=(0x83C2FE,0x83C5AA)

def footprint(cfg):
    # Tilemap destination encoded as $0400 + y*32 + x.
    loc=int.from_bytes(cfg[:2],'little')-0x400
    x,y=loc%32,loc//32
    assert cfg[2]==1 and cfg[5:]==b'\0\0'
    w,h=cfg[3:5]
    assert x+w<=32 and y+h<=32
    return {(col,row) for row in range(y,y+h) for col in range(x,x+w)}

def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT
    buy=read(source,PURCHASE_FRAME,7)
    old=read(source,TRADE_FRAME,7)
    assert buy==bytes.fromhex('47 04 01 12 0e 00 00')
    assert old==bytes.fromhex('67 04 01 12 0b 00 00')
    for a in TRADE_EVENTS:
        assert read(source,a,7)==b'\x07\x07\x9d\0'+event_ptr(TRADE_FRAME)
    # From x7/y3, 18x11 to x7/y2, 18x12.
    new=bytes.fromhex('47 04 01 12 0c 00 00')
    old_tiles=footprint(old);new_tiles=footprint(new);buy_tiles=footprint(buy)
    assert new_tiles-old_tiles=={(x,2) for x in range(7,25)}
    assert old_tiles<=new_tiles<=buy_tiles
    assert max(y for _,y in new_tiles)==max(y for _,y in old_tiles)==13
    out=bytearray(source)
    addr=off(TRADE_FRAME);out[addr:addr+7]=new
    p=off(0x80FFDC);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff;out[p:p+4]=u16(check^0xffff)+u16(check)
    changed={i for i,(a,b) in enumerate(zip(source,out)) if a!=b}
    assert changed-{*range(p,p+4)}=={addr,addr+4}
    assert len(out)==len(source) and sum(out)&0xffff==check
    return bytes(out),dict(sha256=sha(out),extra_tiles=len(new_tiles-old_tiles),changed_bytes=len(changed))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
