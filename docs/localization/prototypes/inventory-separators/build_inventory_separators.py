#!/usr/bin/env python3
"""Isolated Test03: native-font gray dashed boundaries between occupied rows."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'inventory-variable-names'))
import build_inventory_fixture as iv
from build_inventory_fixture import (Asm, off, u16, u24, sha, width, read, word,
                                     ROW_BUFFER, ROW_STRIDE, ROWS, COUNT, PAGE_TABLE,
                                     LOADER, OLD_HEADER, OLD_SCRIPT, POOL_LIMIT, BASE_SHA)

HELPER=0x87F600
REFS=(0x819C9F,0x819D00,0x819D9E,0x819E04,0x819E27,0x819E58,0x819E97,0x819F01)
DASH=b'\x06\x0e'+b'-'*22+b'\0'
SEP_Y=40
SEP_OFFSET=16

def make_helper(dash,empty):
    a=Asm()
    a.put(0xad,0x11B9,2)      # Page_Num
    a.emit(0x0a,0xaa)
    a.put(0xbf,PAGE_TABLE,3)
    a.emit(0x0a,0xaa)
    a.put(0xa0,0,2)
    a.label('boundary')
    for addr in (0x1419,0x141B):
        a.put(0xbd,addr,2)
        a.put(0x29,0xff,2)
        a.branch(0xf0,'empty')
        a.cmp(COUNT)
        a.branch(0xb0,'empty')
    a.lda(dash&0xffff)
    a.branch(0x80,'save')
    a.label('empty')
    a.lda(empty&0xffff)
    a.label('save')
    a.put(0x99,ROW_BUFFER+SEP_OFFSET,2)
    a.lda(0x88)
    a.put(0x99,ROW_BUFFER+SEP_OFFSET+2,2)
    a.emit(0xe8,0xe8,0x98,0x18)
    a.put(0x69,ROW_STRIDE,2)
    a.emit(0xa8)
    a.put(0xc0,(ROWS-1)*ROW_STRIDE,2)
    a.branch(0xd0,'boundary')
    a.emit(0x6b)
    return a.done()

def make_script():
    # Draw dashes FIRST: the native VWF compositor can clear background in
    # each glyph's bounding box. Their only ink row lands at y=44+28*i,
    # between the previous glyph box's last pixel (43) and next start (46).
    # Subsequent owner/name drawing restores any pixels in overlapping boxes.
    script=bytearray(OLD_HEADER+b'\x02\x04')
    for i in range(ROWS-1):
        script.extend(b'\x01\x04'+bytes([SEP_Y+28*i]))
        script.extend(b'\x14'+u24(ROW_BUFFER+i*ROW_STRIDE+SEP_OFFSET))
    names=iv.make_script()
    # Sequential parser calls; never nest the single return slot.
    script.extend(names[len(OLD_HEADER)+2:])
    return bytes(script)

def build(base,debug=True):
    assert sha(base)==BASE_SHA
    prior,info=iv.build(base,debug)
    if debug: assert sha(prior)=='dc0bf2c74c299c363db7ed963b6072ed7b3f9e1b2b95cfddfa16eaa7c49d31e2'
    a=bytearray(prior)
    edits=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new); p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new
        edits.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    dash=int(info['inventory_pointer_table'],16)+info['table_bytes']
    empty=dash+len(DASH)
    root=empty+1
    script=make_script()
    blob=DASH+b'\0'+script
    assert dash>>16==0x88 and root+len(script)<=POOL_LIMIT
    assert width(base,DASH[2:-1])==132
    # Verify actual b9 bitmap: one ink row, at glyph row 4.
    desc=read(base,0x80AC2B,9)
    assert desc[6:]==b'\x01\x24\x12'
    font=int.from_bytes(desc[:3],'little')
    glyph=read(base,font+(ord('-')-32)*18,18)
    rows=[]
    for x,y,z in zip(glyph[::3],glyph[1::3],glyph[2::3]):
        rows.extend([(x<<4)|(y>>4),((y&15)<<8)|z])
    assert [i for i,v in enumerate(rows) if v]==[4]
    assert all(18+28*i+14+11 < SEP_Y+28*i+4 < 18+28*(i+1) for i in range(ROWS-1))
    edit(dash,b'\xff'*len(blob),blob,'Native gray dashed string, empty string and relocated root')
    helper=make_helper(dash,empty)
    edit(HELPER,b'\xff'*len(helper),helper,'Write three boundary pointers in unused row-buffer bytes')
    tail=LOADER+info['loader_bytes']-1
    edit(tail,b'\x6b\xff\xff',b'\x4c'+u16(HELPER&0xffff),'Chain separator pass before original RTL')
    for addr in REFS:
        assert read(prior,addr-4,8)==b'\x07\xac\xa0\x80'+u24(OLD_SCRIPT)+b'\x01'
        edit(addr,u24(OLD_SCRIPT),u24(root),'Equipment root reference')
    p=off(0x80FFDC)
    old=bytes(a[p:p+4])
    a[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(a)&0xffff
    a[p:p+4]=old
    edit(0x80FFDC,old,u16(checksum^0xffff)+u16(checksum),'SNES header checksum')
    assert sum(a)&0xffff==checksum and len(a)==len(base)
    return bytes(a),dict(base_sha256=BASE_SHA,prior_sha256=sha(prior),sha256=sha(a),debug=debug,
                         dash=f'{dash:06X}',empty=f'{empty:06X}',root=f'{root:06X}',
                         script_bytes=len(script),helper_bytes=len(helper),edits=edits)

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: build_inventory_separators.py BASE_3.1b9.sfc OUT_DIR')
    base=Path(sys.argv[1]).read_bytes()
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    rom,m=build(base)
    file=out/'Arcana_SOR_3.1b9_Inventaire_Separateurs_Test03.sfc'
    file.write_bytes(rom)
    (out/'inventory_separators_manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print(file,m)
