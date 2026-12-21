#!/usr/bin/env python3
"""Test16g: shop-only one-line footer height, preserve separator strip and trade."""
from pathlib import Path
import sys
from build_uniform_frame import off, read, sha, u16, event_ptr, PURCHASE_FRAME, TRADE_FRAME
from build_trade_top import footprint

INPUT='4128bbbec69d89820b66dcbc734628389410e15813be326e52a05c8d051a1ba2'
NATIVE_FOOTER=0x83E767
NATIVE_RESTORE=0x83E794
TRADE_RESTORE=0x83E783
NEW_FOOTER=0x83F900
NEW_RESTORE=0x83F910
FOOTER_EVENTS=(0x83C149,0x83C79C,0x83C90D)
# Merchant purchase and return paths only. The two trade entry paths
# still use their original restore + native two-line footer redraw.
RESTORE_EVENTS=(0x83C1F3,0x83C283,0x83C36A,0x83C3F9,0x83C492,0x83C526,0x83C604,0x83C696)
TRADE_ENTRY=(0x83C2F7,0x83C5A3)
NONSHOP_EVENTS=(0x83BBAE,0x83BE28,0x83BEEA)

def parse_dma(data):
    assert data[-1]==0xff and (len(data)-1)%8==0
    return [(data[i],int.from_bytes(data[i+1:i+3],'little'),int.from_bytes(data[i+3:i+6],'little'),int.from_bytes(data[i+6:i+8],'little')) for i in range(0,len(data)-1,8)]

def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT
    out=bytearray(source);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    old_footer=bytes.fromhex('20 06 01 20 02 00 00')
    new_footer=bytes.fromhex('00 06 01 20 03 00 00')
    assert read(source,NATIVE_FOOTER,7)==old_footer
    assert footprint(new_footer)-footprint(old_footer)=={(x,16) for x in range(32)}
    assert footprint(old_footer)<=footprint(new_footer)
    # Private 7-byte graphics descriptor; preserve unrelated references.
    change(NEW_FOOTER,b'\xff'*7,new_footer,'Expand shop Money panel from 2 to 3 tile rows')
    for a in FOOTER_EVENTS:
        call=read(source,a,7)
        assert call[:3]==b'\x07\x07\x9d' and int.from_bytes(call[4:7],'little') in (NATIVE_FOOTER,NATIVE_FOOTER&0x7fffff)
        ptr=NEW_FOOTER if call[6]==0x83 else NEW_FOOTER&0x7fffff
        change(a+4,call[4:7],ptr.to_bytes(3,'little'),'Use private shop-only footer')
    # In both purchase categories retain one brown row between item list and
    # footer. The last purchase price still ends within the reduced backdrop.
    buy=bytes.fromhex('47 04 01 12 0e 00 00')
    new_buy=bytes.fromhex('47 04 01 12 0d 00 00')
    assert read(source,PURCHASE_FRAME,7)==buy
    assert footprint(buy)-footprint(new_buy)=={(x,15) for x in range(7,25)}
    assert 16+88+12<=15*8 # bottom of second price, including 12px character height
    change(PURCHASE_FRAME,buy,new_buy,'Keep the one-row decorative divider above enlarged footer')
    # Restore native decor through row 15, then replace row 16 with black.
    # This avoids a return from trade or a completed purchase undoing the
    # wider Money backdrop. Same total VRAM payload (960 bytes).
    original=bytes.fromhex('00 c0 03 00 00 7f 40 04 ff')
    assert read(source,NATIVE_RESTORE,len(original))==original
    trade=read(source,TRADE_RESTORE,17)
    assert trade==bytes.fromhex('00 40 00 80 03 7f c0 05 01 00 01 5f 87 03 e0 05 ff')
    assert parse_dma(trade)[1]==(1,256,0x03875f,0x05e0)
    assert read(source,0x83875f,2)==b'\0\0'
    replacement=bytes.fromhex('00 80 03 00 00 7f 40 04 01 40 00 5f 87 03 00 06 ff')
    assert parse_dma(replacement)==[(0,896,0x7f0000,0x0440),(1,64,0x03875f,0x0600)]
    assert sum(x[1] for x in parse_dma(replacement))==parse_dma(original)[0][1]
    change(NEW_RESTORE,b'\xff'*len(replacement),replacement,'Private shop restore: same transfer size, row 16 black')
    for a in RESTORE_EVENTS:
        assert read(source,a,7)==b'\x07\xf9\x9c\0'+event_ptr(NATIVE_RESTORE)
        change(a+4,event_ptr(NATIVE_RESTORE),event_ptr(NEW_RESTORE),'Preserve enlarged Money panel after redraw')
    for a in TRADE_ENTRY:
        assert read(out,a,7)==read(source,a,7)==b'\x07\xf9\x9c\0'+event_ptr(NATIVE_RESTORE)
    for a in NONSHOP_EVENTS:
        assert read(out,a,7)==read(source,a,7)
    assert read(out,NATIVE_FOOTER,7)==old_footer
    assert read(out,TRADE_FRAME,7)==read(source,TRADE_FRAME,7)
    assert read(out,TRADE_RESTORE,17)==trade
    assert read(out,NATIVE_RESTORE,len(original))==original
    # Text, prices, cursors, and every transaction routine unchanged.
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff;out[p:p+4]=old
    change(0x80FFDC,old,u16(check^0xffff)+u16(check),'Header checksum')
    allowed={i for a,n,_ in edits for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(source,out)))
    assert len(out)==len(source) and sum(out)&0xffff==check
    return bytes(out),dict(sha256=sha(out),edits=edits,footer_height=24,restore_bytes=960,trade_unchanged=True)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
