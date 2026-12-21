#!/usr/bin/env python3
"""Test16d: shared full-width native gray separators and stable shop choice row."""
from pathlib import Path
import sys
from build_uniform_frame import off, read, sha, u16, width

INPUT='266affb6eca4c959c554359f2bbb1f2c7f8819a5ea6b54c5e0382ba9586bed79'
DASH=0x88C490
OLD_EMPTY=DASH+23
NEW_EMPTY=DASH+26
EMPTY_OPERANDS=(0x83F4AD,0x83F4C5,0x83F4DD,0x83F5A2,0x83F5BC,0x83F6ED,0x83F705,0x83F71D,0x83F862,0x83F87C)
MAIN_CURSOR=0x83E667
MAIN_ROWS=(0x88DC4A,0x88DCB5,0x88DCEF)
TEXT_WIDTH=18*8
TEXT_LEFT=7*8
CHOICES=((11,b'Weapons'),(70,b'Items'),(116,b'Sell'))

def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT
    out=bytearray(source);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    # Both native text contexts use the common width=18 tiles.
    assert read(source,0x818A45,10)==bytes.fromhex('07 13 12 08 09 07 02 12 11 09')
    old=b'\x06\x0e'+b'-'*20+b'\0\0'
    new=b'\x06\x0e'+b'-'*23+b'\0\0'
    assert width(source,new[2:-2])==138 and 3+138<=TEXT_WIDTH
    assert DASH+len(new)<=0x88C4B0 and NEW_EMPTY==DASH+len(new)-1
    change(DASH,old+b'\xff'*3,new,'Extend native gray dashes from 120 to 138 pixels')
    # Four conditional loaders: 3 equipment sale, 2 equipment trade,
    # 3 item sale, 2 item trade. Keep empty rows empty after relocating NUL.
    for a in EMPTY_OPERANDS:
        assert read(source,a-3,3)==b'\x80\x03\xa9'
        assert read(source,a+2,1)==b'\x8d'
        change(a,u16(OLD_EMPTY&65535),u16(NEW_EMPTY&65535),'Relocate empty separator pointer')
    assert read(out,NEW_EMPTY,1)==b'\0'
    # Shared 3-option merchant row: the 1c command is before the newline
    # in the returning dialogues but after it in Welcome; explicit X via
    # native text opcode 08 makes the three option positions consistent.
    old_row=b'  Weapons  Items    Sell\x7f\0'
    row=b''.join(b'\x08'+bytes([x])+label for x,label in CHOICES)+b'\x7f\0'
    assert len(old_row)==26 and len(row)==24
    for a in MAIN_ROWS:
        change(a,old_row,row+b'\xff\xff','Fixed X for each merchant choice (preserve pause and terminator)')
    assert all(x+width(source,label)<=TEXT_WIDTH for x,label in CHOICES)
    # Triangle is native sprite (anchor six pixels before each label).
    cursor=read(source,MAIN_CURSOR,14)
    assert cursor==bytes.fromhex('03 01 01 03 00 3d bf 00 73 bf 00 a0 bf 00')
    xs=[TEXT_LEFT+x-6 for x,_ in CHOICES]
    assert xs==[61,120,166]
    for i,x in enumerate(xs):
        a=MAIN_CURSOR+5+i*3;old=read(source,a,1)
        if old!=bytes([x]):change(a,old,bytes([x]),'Equal triangle offset from merchant label')
    # Verify each between-option gap, assuming the native eight-pixel sprite
    # spans up to four pixels either side of the anchor.
    for i in range(1,len(CHOICES)):
        xp,label=CHOICES[i-1]
        assert TEXT_LEFT+xp+width(source,label)<=xs[i]-4
    # Same 2 MiB image, no new RAM, unchanged lists, prices and transactions.
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(out)&0xffff;out[p:p+4]=old
    change(0x80FFDC,old,u16(checksum^0xffff)+u16(checksum),'Header checksum')
    allowed={i for a,n,_ in edits for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(source,out)))
    assert len(out)==len(source) and sum(out)&0xffff==checksum
    return bytes(out),dict(sha256=sha(out),edits=edits,separator_px=138)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
