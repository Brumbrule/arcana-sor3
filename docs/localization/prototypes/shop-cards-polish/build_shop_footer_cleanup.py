#!/usr/bin/env python3
"""Test27f: restore all three Money footer rows when a shop hides the footer."""
from pathlib import Path
import sys
from build_shop_cards_footer import off,read,u16,sha,ptr,parse_dma,footprint,NEW_FOOTER,NEW_RESTORE,NEW_LIST
INPUT='0dbe5f6f50182897b154bd7008041f23100f3110eb8b0247c32e2ce46493d753'
OLD_CLEANUP=0x83E79D
NEW_CLEANUP=0x83FA48
# The healer close, regular merchant close, and both merchant sales entries
# explicitly hide the Money footer. Other native callers use a two-row
# footer and must keep the original transfer.
CLEANUP_EVENTS=(0x83BF11,0x83C17B,0x83C734,0x83C8B7)
UNCHANGED_EVENTS=(0x83BC16,0x83BC4E,0x83BC86,0x83BCBE,0x83BCEE,0x83BD48,0x83BDEA,0x83BE57)

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test27e'
    out=bytearray(prior);edits=[]
    def change(a,before,after,why):
        assert len(before)==len(after) and read(out,a,len(before))==before,(hex(a),why)
        q=off(a);out[q:q+len(after)]=after;edits.append((hex(a),len(after),why))
    old=bytes.fromhex('00 80 00 c0 03 7f 20 06 ff')
    new=bytes.fromhex('00 c0 00 80 03 7f 00 06 ff')
    assert read(prior,OLD_CLEANUP,9)==old
    assert parse_dma(old)==[(0,128,0x7f03c0,0x0620)]
    assert parse_dma(new)==[(0,192,0x7f0380,0x0600)]
    # Confirm actual source mapping using existing full-background restore:
    # $7F0000 begins at tilemap $0440; each tile is 2 bytes in this DMA.
    assert parse_dma(read(prior,NEW_RESTORE,17))==[(0,896,0x7f0000,0x0440),(1,64,0x03875f,0x0600)]
    for mode,n,src,dst in parse_dma(new):
        assert mode==0 and src==0x7f0000+(dst-0x0440)*2
        tiles={(p%32,p//32) for p in range(dst-0x400,dst-0x400+n//2)}
        assert tiles==footprint(read(prior,NEW_FOOTER,7))=={(x,y) for x in range(32) for y in range(16,19)}
    change(NEW_CLEANUP,b'\xff'*9,new,'Private 3-row footer-only restore, matching actual enlarged rectangle')
    for a in CLEANUP_EVENTS:
        command=read(prior,a,7)
        assert command[:4] in (b'\x07\xf9\x9c\x80',b'\x07\xf9\x9c\0') and int.from_bytes(command[4:],'little') in (OLD_CLEANUP,OLD_CLEANUP&0x7fffff)
        dest=NEW_CLEANUP if command[6]==0x83 else NEW_CLEANUP&0x7fffff
        change(a+4,command[4:],ptr(dest),'Clear all three rows when Money disappears')
    for a in UNCHANGED_EVENTS:
        assert read(out,a,7)==read(prior,a,7)==b'\x07\xf9\x9c\x80'+ptr(OLD_CLEANUP),hex(a)
    for a,n in ((OLD_CLEANUP,9),(NEW_FOOTER,7),(NEW_LIST,7),(NEW_RESTORE,17),(0x83F921,117),(0x88E033,0x4e),(0x88E081,0x3d),(0x83E729,17),(0x83E026,0xaa)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    h=off(0x80FFDC);oldh=read(prior,0x80FFDC,4)
    out[h:h+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[h:h+4]=oldh
    change(0x80FFDC,oldh,u16(chk^65535)+u16(chk),'Header checksum')
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=9,cleanup_bytes=192)
if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
