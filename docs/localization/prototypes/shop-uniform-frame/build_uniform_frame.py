#!/usr/bin/env python3
"""Test16c: common shop-list width; keep native vertical layout and transactions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-buy-polish'))
import build_shop_polish as polish
from build_shop_polish import off, read, sha, u16, width
from build_shop_buy import u24, event_ptr, CURSOR, SCRIPT
INPUT='f02ca95179ba1a0204c1a2cc6f3fd55094ade5acf9d6b8607a2a9e276b356c34'
PURCHASE_FRAME=0x83E759; TRADE_FRAME=0x83E76E; DASH=0x88C490
PURCHASE_EVENTS=(0x83C1AB,0x83C371,0x83C44A,0x83C60B)
def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT
    out=bytearray(source);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    old=read(source,PURCHASE_FRAME,7)
    trade=read(source,TRADE_FRAME,7)
    assert old==bytes.fromhex('49 04 01 0e 0e 00 00')
    assert trade==bytes.fromhex('67 04 01 12 0b 00 00')
    for a in PURCHASE_EVENTS:
        assert read(source,a,7)==b'\x07\x07\x9d\0'+event_ptr(PURCHASE_FRAME)
    # Destination row 2 (buy) / row 3 (trade). Both x=7 tiles,
    # width=18 tiles. The buy list remains 14 tiles tall because it includes
    # a price row per item; trade uses 11 tiles + its two-row footer.
    new=bytes.fromhex('47 04 01 12 0e 00 00')
    change(PURCHASE_FRAME,old,new,'Common 144-pixel width, preserve original height')
    # Both purchase pages share the original private two-row cursor table.
    # Long underline attribute from the already-tested trade cursor.
    assert read(source,CURSOR,11)==bytes.fromhex('01 02 04 02 00 80 2e 05 80 64 05')
    assert read(source,0x83F630,14)==bytes.fromhex('01 03 04 03 00 80 31 01 80 4d 01 80 69 01')
    for a in (CURSOR+7,CURSOR+10):change(a,b'\x05',b'\x01','Same wide underline as trade/sale')
    # Use the exact shared gray 20-dash subscript already used by both
    # sale and trade. Restore white immediately, leaving all name and price
    # coordinates untouched. Direct call 10 90 C4 88 uses existing parser.
    assert read(source,DASH,23)==b'\x06\x0e'+b'-'*20+b'\0'
    before=polish.root()
    assert read(source,SCRIPT,len(before))==before
    before_sep=polish.SEPARATOR
    after_sep=b'\x01\x03'+bytes([polish.SEPARATOR_Y])+b'\x10'+u24(DASH)+b'\x06\x0d'
    assert len(after_sep)<len(before_sep)
    after=before.replace(before_sep,after_sep,1)
    assert after[:7]==before[:7] and after[7+len(after_sep):]==before[7+len(before_sep):]
    assert 3+width(source,b'-'*20)<=126
    change(SCRIPT,before,after+b'\xff'*(len(before)-len(after)),'Reuse shared separator, no new ROM allocation')
    # Trade, sale list and all transaction/event routines untouched.
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(out)&0xffff;out[p:p+4]=old
    change(0x80FFDC,old,u16(checksum^0xffff)+u16(checksum),'Header checksum')
    allowed={i for a,n,_ in edits for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(source,out)))
    assert len(out)==len(source) and sum(out)&0xffff==checksum
    return bytes(out),dict(sha256=sha(out),edits=edits,reclaimed=len(before)-len(after))
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
