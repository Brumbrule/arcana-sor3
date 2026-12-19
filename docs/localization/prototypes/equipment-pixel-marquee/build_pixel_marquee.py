#!/usr/bin/env python3
"""Test06: pixel-step equipment name viewport, from the exact Test05 fixture.

Private diagnostic patch. The builder derives raster data from the supplied
base ROM, never distributes font data in source. No direct PPU register writes.
"""
from pathlib import Path
import json, sys, struct
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-marquee'))
import build_marquee as m
from build_marquee import (Asm,off,u16,u24,sha,width,read,word,COUNT,BASE_SHA,
    BUFFER,STRIDE,DIRTY,SLOTS,HOOK,RETURN,HELPER,POLL,UPDATE,PANEL,TABLE)

PRIOR_SHA='a4cefdc5cfbd9d60438fad0f8f35c1ddc2f7c22a76e5a12d1f3798be3ddfaaed'
PIX_TABLE=0x84E800
REGIONS=((0x98DC00,0x990000),(0x8DE500,0x8E0000),(0x8FE400,0x900000))
DRAW=(0x87F900,0x87FA20,0x87FB40)
WAIT=60                 # measured ~30 eligible polls/s in Test05
STEP=1                  # one native pixel each eligible poll
LIMIT=96
LEFT=4
TILES=13
HEIGHT=12
ROW_Y=(6,20,34)
WINDOW_WIDTH=18
WINDOW_HEIGHT=8
WINDOW_BASE_TILE=1      # lower window first, native tile 0 reserved
DIRTY_START=0x10
DIRTY_END=0x680
BYTES_COLUMN=HEIGHT*2

def bitmap(rom,name):
    """Native VWF 12x12 1bpp glyphs packed in 18 bytes; clip to advance."""
    desc=read(rom,0x80AC2B,9)
    assert desc[6:]==b'\x01\x24\x12'
    font=int.from_bytes(desc[:3],'little')
    rows=[[] for _ in range(HEIGHT)]
    for ch in name:
        w=width(rom,bytes([ch]))
        assert 3<=w<=12
        g=read(rom,font+(ch-0x20)*18,18)
        ps=[]
        for a,b,c in zip(g[::3],g[1::3],g[2::3]):ps.extend(((a<<4)|(b>>4),((b&15)<<8)|c))
        for row,v in zip(rows,ps):row.extend((v>>(11-j))&1 for j in range(w))
    assert all(len(r)==width(rom,name) for r in rows)
    return rows

def native_word(bits):
    # For 06 0D: color index $1A, AND=$FF00, EOR=$FFFF. The native
    # clear word is $FFFF; foreground bits clear plane 1 only.
    return ((bits*0x101)&0xFF00)^0xFFFF

def make_strip(rom,name):
    rows=bitmap(rom,name)
    travel=len(rows[0])-LIMIT
    assert travel>0
    cols=travel//8+TILES
    # For offset s=8*q+p, the viewport starts at column q in phase p.
    # Column-major 12 native 2bpp words, contiguous across all 13 columns.
    blob=bytearray()
    for p in range(8):
        for col in range(cols):
            for row in rows:
                bits=0
                for k in range(8):
                    x=col*8+k+p-LEFT
                    bits=(bits<<1)|(row[x] if 0<=x<len(row) else 0)
                blob+=u16(native_word(bits))
    assert len(blob)==8*cols*BYTES_COLUMN
    return bytes(blob),cols,travel

def make_data(rom):
    ptrs=bytearray(COUNT*4)
    pools=[bytearray() for _ in REGIONS]
    entries=[]
    for id in range(COUNT):
        canon=0x880000|word(rom,m.vn.NAME_TABLE+2*id)
        name=m.z(rom,canon) if id else b'-'*16
        w=width(rom,name)
        if w<=LIMIT:
            struct.pack_into('<2H',ptrs,id*4,1,0)
            entries.append(dict(id=id,width=w,frames=1))
            continue
        data,cols,travel=make_strip(rom,name)
        for k,((start,end),pool) in enumerate(zip(REGIONS,pools)):
            if start+len(pool)+len(data)<end:
                pos=start+len(pool);pool.extend(data);break
        else:raise ValueError('Pixel strip ROM budget exhausted')
        lst=PIX_TABLE+len(ptrs)
        assert lst+4*(travel+1)<0x84FFFF
        for s in range(travel+1):
            q,p=divmod(s,8)
            addr=pos+(p*cols+q)*BYTES_COLUMN
            assert addr+TILES*BYTES_COLUMN <= pos+len(data)
            ptrs.extend(u16(addr&0xffff)+u16(addr>>16))
        struct.pack_into('<2H',ptrs,id*4,travel+1,lst&0xffff)
        entries.append(dict(id=id,width=w,frames=travel+1,strip=f'{pos:06X}',strip_bytes=len(data),cols=cols))
    return bytes(ptrs),[bytes(p) for p in pools],entries

def make_helper():
    a=Asm();calls=[]
    for i,slot in enumerate(SLOTS):
        a.put(0xa0,i*STRIDE,2);a.put(0xbd,slot,2)
        calls.append(len(a.b));a.put(0x20,0,2)
    a.put(0x4c,RETURN&0xffff,2)
    init=len(a.b);a.emit(0xda)
    a.put(0x29,0xff,2);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0)
    a.label('valid');a.emit(0x0a,0x0a,0xaa,0xda)
    # First native parser paint uses the same initial character-boundary
    # frame as Test05. Pixel frame zero is painted on the first idle poll.
    a.put(0xbf,TABLE+2,3);a.emit(0xaa)
    a.put(0xbf,0x840000,3);a.put(0x99,BUFFER,2)
    a.put(0xbf,0x840002,3);a.put(0x99,BUFFER+2,2)
    a.emit(0xfa)
    a.put(0xbf,PIX_TABLE,3);a.put(0x99,BUFFER+4,2)
    a.put(0xbf,PIX_TABLE+2,3);a.put(0x99,BUFFER+6,2)
    a.lda(0xffff);a.put(0x99,BUFFER+8,2)
    a.lda(1);a.put(0x99,BUFFER+10,2)
    a.emit(0xfa,0x60)
    b=bytearray(a.done())
    for i in calls:b[i+1:i+3]=u16((HELPER+init)&0xffff)
    return bytes(b)

def make_update():
    """Y slot offset; return A=1 and DP00/02 source only on frame change."""
    a=Asm()
    a.put(0xb9,BUFFER+4,2);a.cmp(2);a.branch(0x90,'idle')
    a.put(0xb9,BUFFER+10,2);a.cmp(2);a.branch(0x90,'advance')
    a.emit(0x3a);a.put(0x99,BUFFER+10,2)
    a.label('idle');a.lda(0);a.emit(0x60)
    a.label('advance')
    a.put(0xb9,BUFFER+8,2);a.emit(0x1a);a.put(0xd9,BUFFER+4,2)
    a.branch(0x90,'store_index');a.lda(0)
    a.label('store_index');a.put(0x99,BUFFER+8,2);a.cmp(0);a.branch(0xf0,'hold')
    a.emit(0x1a);a.put(0xd9,BUFFER+4,2);a.branch(0xf0,'hold')
    a.lda(STEP);a.branch(0x80,'save_delay')
    a.label('hold');a.lda(WAIT)
    a.label('save_delay');a.put(0x99,BUFFER+10,2)
    a.put(0xb9,BUFFER+8,2);a.emit(0x0a,0x0a,0x18)
    a.put(0x79,BUFFER+6,2);a.emit(0xaa)
    a.put(0xbf,0x840000,3);a.emit(0x85,0x00)
    a.put(0xbf,0x840002,3);a.emit(0x85,0x02)
    a.lda(1);a.emit(0x60)
    return a.done()

def row_address(y):
    # byte address of pixel row y in column zero of the lower text tiles.
    return 0x7E4000+(WINDOW_BASE_TILE+(y//8)*WINDOW_WIDTH)*16+(y%8)*2

def make_draw(slot):
    """Exactly 13 columns × 12 rows, masked 4px at each horizontal edge."""
    a=Asm()
    a.put(0xa2,0,2);a.put(0xa0,0,2)
    a.lda(0xF000);a.emit(0x85,0x04)
    loop=len(a.b)
    for y in range(ROW_Y[slot],ROW_Y[slot]+HEIGHT):
        a.emit(0xb7,0x00,0x05,0x04)  # LDA [00],Y; ORA 04
        a.put(0x9f,row_address(y),3) # STA.l tile row,X
        a.emit(0xc8,0xc8)
    a.emit(0x8a,0x18);a.put(0x69,16,2);a.emit(0xaa)
    a.put(0xe0,TILES*16,2);a.branch(0xf0,'done')
    a.lda(0)
    a.put(0xe0,(TILES-1)*16,2);a.branch(0xd0,'mask')
    a.lda(0x0F00)
    a.label('mask');a.emit(0x85,0x04)
    a.put(0x4c,(DRAW[slot]+loop)&0xffff,2)
    a.label('done');a.emit(0x60)
    return a.done()

def make_poll():
    a=Asm()
    a.put(0x22,0x80A00F,3)
    a.emit(0x08,0x48,0xda,0x5a)
    # Early exit via locally reachable branch trampolines, preserving
    # native input result and no graphics write on exit or parser activity.
    a.cmp(0);a.branch(0xd0,'early')
    for addr,val in ((0x10B1,0),(0x111F,0),(0x109B,7),(0x109D,19),
                     (0x109F,WINDOW_WIDTH),(0x10A1,WINDOW_HEIGHT),
                     (0x10A3,WINDOW_BASE_TILE),(0x10C1,1)):
        a.put(0xad,addr,2);a.cmp(val);a.branch(0xd0,'early')
    a.branch(0x80,'work')
    a.label('early');a.emit(0x7a,0xfa,0x68,0x28,0x6b)
    a.label('work')
    for i in (0,2,4):a.emit(0xa5,i,0x48)
    a.put(0x9c,DIRTY,2)
    for i in range(3):
        a.put(0xa0,i*STRIDE,2);a.put(0x20,UPDATE&0xffff,2)
        a.branch(0xf0,f'skip{i}')
        a.put(0x20,DRAW[i]&0xffff,2);a.put(0xee,DIRTY,2)
        a.label(f'skip{i}')
    a.put(0xad,DIRTY,2);a.branch(0xf0,'restore')
    # Native TextOffsetStuff runs in the normal text-frame update and
    # uploads this even-byte dirty span using the original transfer path.
    a.lda(DIRTY_START);a.put(0x8d,0x111D,2)
    a.lda(DIRTY_END);a.put(0x8d,0x111F,2)
    a.label('restore')
    for i in (4,2,0):a.emit(0x68,0x85,i)
    a.emit(0x7a,0xfa,0x68,0x28,0x6b)
    return a.done()

def build(base):
    assert sha(base)==BASE_SHA
    prior,_=m.build(base);assert sha(prior)==PRIOR_SHA
    r=bytearray(prior);edits=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new);p=off(addr)
        assert bytes(r[p:p+len(old)])==old,hex(addr)
        r[p:p+len(old)]=new;edits.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    # Assert data layout and native palette/clear conventions against b9.
    assert read(prior,0x818A45,5)==bytes.fromhex('07 13 12 08 09')
    assert word(prior,0x80B80A+0x1A)==0xFF00
    assert word(prior,0x80B82A+0x1A)==0xFFFF
    assert word(prior,0x80BE49)==0xFFFF
    assert read(prior,0x80A553,6)==bytes.fromhex('a9 01 00 85 0a 64') # first nonempty tile index
    table,pools,entries=make_data(prior)
    edit(PIX_TABLE,b'\xff'*len(table),table,'Per-ID pixel-frame count and compact strip pointer table')
    for (start,end),data in zip(REGIONS,pools):
        if data:edit(start,b'\xff'*len(data),data,'Build-time native-font 8-phase tile strips (private ROM data)')
    for addr,code,end,why in [
        (HELPER,make_helper(),POLL,'Native initial pointers and pixel-frame state'),
        (POLL,make_poll(),UPDATE,'Idle-only pixel update; preserve B input and event DP'),
        (UPDATE,make_update(),DRAW[0],'Independent one-pixel step/dwell; load source pointer'),
    ]:
        assert addr+len(code)<=end
        # The predecessor region is known via the full SHA, and contains only
        # the previous helper and padding before the next reserved region.
        edit(addr,read(prior,addr,end-addr),code+b'\xff'*(end-addr-len(code)),why)
    for i,addr in enumerate(DRAW):
        code=make_draw(i);assert len(code)<0x120 and addr+len(code)<0x87FF00
        edit(addr,b'\xff'*len(code),code,f'Clipped native-tile word copy for slot {i}')
    p=off(0x80FFDC);old=bytes(r[p:p+4]);r[p:p+4]=b'\xff\xff\0\0'
    check=sum(r)&0xffff;r[p:p+4]=old
    edit(0x80FFDC,old,u16(check^0xffff)+u16(check),'SNES checksum')
    assert sum(r)&0xffff==check and len(r)==len(prior)
    return bytes(r),dict(base_sha256=BASE_SHA,prior_sha256=PRIOR_SHA,sha256=sha(r),debug=True,
        table_bytes=len(table),strip_bytes=sum(map(len,pools)),helper_bytes=len(make_helper()),
        poll_bytes=len(make_poll()),update_bytes=len(make_update()),draw_bytes=[len(make_draw(i)) for i in range(3)],
        entries=entries,edits=edits)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build_pixel_marquee.py BASE_3.1b9.sfc OUT_DIR')
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    rom,meta=build(Path(sys.argv[1]).read_bytes())
    path=dest/'Arcana_SOR_3.1b9_Defilement_Pixel_Test06.sfc'
    path.write_bytes(rom)
    (dest/'pixel_marquee_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(path,{k:v for k,v in meta.items() if k not in ('edits','entries')})
