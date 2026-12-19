#!/usr/bin/env python3
"""Test05: independently timed character-step horizontal equipment marquees.

Private debug fixture; exact Test03 predecessor. Native VWF and parser,
no new persistent RAM or direct VRAM/DMA changes. Experimental only.
"""
from pathlib import Path
import struct
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'inventory-separators'))
import build_inventory_separators as sep
import build_variable_names as vn
import build_inventory_fixture as iv
from build_inventory_separators import (Asm,off,u16,u24,sha,width,read,word,COUNT,BASE_SHA,POOL_LIMIT)

HOOK=0x87A34A
RETURN=0x87A38F
HELPER=0x87F680
POLL=0x87F780
UPDATE=0x87F840
TABLE=0x84E000
PANEL=0x88E5D0
BUFFER=0x1697
STRIDE=17
DIRTY=BUFFER+12
SLOTS=(0x1283,0x129B,0x12B3)
POLL_REFS=(0x819CDB,0x819DBE,0x819B2D)
WAIT=120
STEP=8
LIMIT=96
NAMES={15:b'Lame du soleil c\xe9leste',58:b'Armure du gardien c\xe9leste',90:b'Bouclier du roi des cieux'}
OLD_PANEL=bytes.fromhex('060d0c010006030e1c201097160008688408721102db16000d2010a8160008688508721102dd16000d2010b9160008688608711102e316000d2020202020202020202020202020202008688708721101e116002500')
OLD_HOOK=bytes.fromhex('da bd 83 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 00 00 20 c9 a3 fa da bd 9b 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 11 00 20 c9 a3 fa da bd b3 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 22 00 20 c9 a3 fa')

def z(rom,ptr):
    p=off(ptr)
    return bytes(rom[p:rom.index(0,p)])

def variants(base,name):
    """Character-boundary viewport frames, from whole-name start to end.
    No truncation of the stored string; each character appears over the cycle."""
    if width(base,name)<=LIMIT:return [name]
    out=[]
    for start in range(len(name)):
        end=start
        while end<len(name) and width(base,name[start:end+1])<=LIMIT:end+=1
        assert end>start
        out.append(name[start:end])
        if end==len(name):break
    return out

def make_frames(base,rom):
    data=bytearray(COUNT*4)
    def alloc(blob):
        p=TABLE+len(data);data.extend(blob);return p
    entries=[]
    for id in range(COUNT):
        canon=0x880000|word(rom,vn.NAME_TABLE+2*id)
        name=z(rom,canon) if id else b'-'*16
        frames=variants(base,name)
        ptrs=[canon] if id and len(frames)==1 else [alloc(f+b'\0') for f in frames]
        lst=alloc(b''.join(u16(ptr&0xffff)+u16(ptr>>16) for ptr in ptrs))
        struct.pack_into('<2H',data,4*id,len(ptrs),lst&0xffff)
        entries.append(dict(id=id,name=name.decode('latin1'),frames=[f.decode('latin1') for f in frames]))
    assert TABLE+len(data)<0x84FFFF
    return bytes(data),entries

def make_helper():
    a=Asm();calls=[]
    for i,slot in enumerate(SLOTS):
        a.put(0xa0,i*STRIDE,2)
        a.put(0xbd,slot,2)
        calls.append(len(a.b));a.put(0x20,0,2)
    a.put(0x4c,RETURN&0xffff,2)
    init=len(a.b);a.emit(0xda)
    a.put(0x29,0xff,2);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0)
    a.label('valid');a.emit(0x0a,0x0a,0xaa)
    a.put(0xbf,TABLE,3);a.put(0x99,BUFFER+4,2) # frame count
    a.put(0xbf,TABLE+2,3);a.put(0x99,BUFFER+6,2) # frame-list pointer
    a.lda(0);a.put(0x99,BUFFER+8,2) # current frame
    a.lda(WAIT);a.put(0x99,BUFFER+10,2) # countdown
    a.put(0x20,(UPDATE+0x80)&0xffff,2) # common pointer loader
    a.emit(0xfa,0x60)
    code=bytearray(a.done())
    for i in calls:code[i+1:i+3]=u16((HELPER+init)&0xffff)
    return bytes(code)

def make_update():
    a=Asm()
    a.put(0xb9,BUFFER+4,2);a.cmp(2);a.branch(0x90,'done') # short names stationary
    a.put(0xb9,BUFFER+10,2);a.cmp(2);a.branch(0x90,'advance')
    a.emit(0x3a);a.put(0x99,BUFFER+10,2);a.emit(0x60)
    a.label('advance')
    a.put(0xb9,BUFFER+8,2);a.emit(0x1a);a.put(0xd9,BUFFER+4,2)
    a.branch(0x90,'store_index');a.lda(0)
    a.label('store_index');a.put(0x99,BUFFER+8,2);a.branch(0xf0,'hold')
    a.emit(0x1a);a.put(0xd9,BUFFER+4,2);a.branch(0xf0,'hold')
    a.lda(STEP);a.branch(0x80,'save_delay')
    a.label('hold');a.lda(WAIT)
    a.label('save_delay');a.put(0x99,BUFFER+10,2)
    a.put(0x20,(UPDATE+0x80)&0xffff,2)
    a.put(0xee,DIRTY,2)
    a.label('done');a.emit(0x60)
    code=a.done();assert len(code)<=0x80
    # Shared 16-bit frame pointer lookup. Bank word explicitly stored.
    p=Asm()
    p.put(0xb9,BUFFER+8,2);p.emit(0x0a,0x0a,0x18)
    p.put(0x79,BUFFER+6,2);p.emit(0xaa)
    p.put(0xbf,0x840000,3);p.put(0x99,BUFFER,2)
    p.put(0xbf,0x840002,3);p.put(0x99,BUFFER+2,2);p.emit(0x60)
    return code+b'\xff'*(0x80-len(code))+p.done()

def make_poll():
    a=Asm()
    # Native B check consumes the original two-byte script operand.
    a.put(0x22,0x80A00F,3)
    a.emit(0x08,0x48,0xda,0x5a) # PHP/PHA/PHX/PHY
    a.cmp(0);a.branch(0xd0,'restore') # do not redraw during a B press
    a.put(0xad,0x10B1,2);a.branch(0xd0,'restore') # lower parser busy
    a.put(0x9c,DIRTY,2)
    for i in range(3):
        a.put(0xa0,i*STRIDE,2);a.put(0x20,UPDATE&0xffff,2)
    a.put(0xad,DIRTY,2);a.branch(0xf0,'restore')
    # Preserve event DP scratch, run native text parser setup for window 0.
    a.emit(0xa5,0x00,0x48,0xa5,0x02,0x48)
    a.lda(PANEL&0xffff);a.emit(0x85,0x00)
    a.lda(PANEL>>16);a.emit(0x85,0x02)
    a.lda(0);a.put(0x22,0x80A688,3)
    a.emit(0x68,0x85,0x02,0x68,0x85,0x00)
    a.label('restore');a.emit(0x7a,0xfa,0x68,0x28,0x6b)
    return a.done()

def build(base):
    assert sha(base)==BASE_SHA
    prior,meta=sep.build(base,True)
    assert sha(prior)=='1d4d40af1831c386fbf6d31f65df460bbe5304d795d29f6df5de96a05b37d2ef'
    a=bytearray(prior);edits=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new);p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new;edits.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    # Three diagnostic labels on the existing initial best gear; update
    # canonical and inventory/chest display pointers, not the equipment IDs.
    start=int(meta['root'],16)+meta['script_bytes'];data=bytearray()
    def alloc(blob):
        ptr=start+len(data);data.extend(blob+b'\0');return ptr
    # Test03 points at the Test02 display table, as calculated from Test01.
    _,info=iv.build(base,True)
    display_table=int(info['inventory_pointer_table'],16)
    for id,name in NAMES.items():
        canon=alloc(name)
        words=name.split(b' ')
        choices=[(b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words))]
        choices=[(x,y) for x,y in choices if width(base,x)<=iv.NAME_PIXELS and width(base,y)<=iv.NAME_PIXELS]
        assert choices
        x,y=choices[-1]
        inv=alloc(x+b'\x0d\x08\x2e'+y)
        prefix,display=vn.layout(base,name)
        chest_name=canon if display==name else alloc(display)
        chest=alloc(b'\x10'+u24(vn.SETUP_SCRIPT)+prefix+b'\x10'+u24(chest_name)+b'".\x7f')
        for table,p in [(vn.NAME_TABLE,canon),(display_table,inv),(vn.SCRIPT_TABLE,chest)]:
            pos=table+2*id;edit(pos,read(prior,pos,2),u16(p&0xffff),'Diagnostic long-name pointer')
    assert start+len(data)<POOL_LIMIT
    edit(start,b'\xff'*len(data),data,'Debug-only long weapon, armor, shield names and inventory/chest variants')
    frames,entries=make_frames(base,a)
    edit(TABLE,b'\xff'*len(frames),frames,'Character-step viewport frame table; reuse short canonical strings')
    init,poll,update=make_helper(),make_poll(),make_update()
    assert HELPER+len(init)<=POLL and POLL+len(poll)<=UPDATE and UPDATE+len(update)<0x87FEFF
    for addr,code,why in [(HELPER,init,'Initialize per-equipment state in existing name fields'),
                          (POLL,poll,'Menu-only B polling wrapper and native parser refresh'),
                          (UPDATE,update,'Independent dwell/advance and frame pointer writer')]:
        edit(addr,b'\xff'*len(code),code,why)
    assert read(prior,HOOK,len(OLD_HOOK))==OLD_HOOK and HOOK+len(OLD_HOOK)==RETURN
    edit(HOOK,OLD_HOOK[:3],b'\x4c'+u16(HELPER&0xffff),'Replace three native name-copy passes, retain stats path')
    panel=bytearray(OLD_PANEL)
    for i in range(3):
        old=b'\x10'+u24(BUFFER+i*STRIDE)
        at=panel.index(old);panel[at]=0x14
    edit(PANEL,OLD_PANEL,bytes(panel),'Native panel unchanged except name pointer opcode')
    for addr in POLL_REFS:
        assert read(prior,addr-1,4)==b'\x07'+u24(0x80A00F)
        assert read(prior,addr+3,2)==b'\0\x80'
        edit(addr,u24(0x80A00F),u24(POLL),'Menu B polling only (status, character select, equipment list)')
    p=off(0x80FFDC);old=bytes(a[p:p+4]);a[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(a)&0xffff;a[p:p+4]=old
    edit(0x80FFDC,old,u16(checksum^0xffff)+u16(checksum),'SNES header checksum')
    assert sum(a)&0xffff==checksum and len(a)==len(base)
    return bytes(a),dict(base_sha256=BASE_SHA,prior_sha256=sha(prior),sha256=sha(a),debug=True,
                        frame_table=f'{TABLE:06X}',frame_bytes=len(frames),helper_bytes=len(init),
                        poll_bytes=len(poll),update_bytes=len(update),edits=edits,entries=entries)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build_marquee.py BASE_3.1b9.sfc OUT_DIR')
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    rom,m=build(Path(sys.argv[1]).read_bytes())
    file=out/'Arcana_SOR_3.1b9_Defilement_Test05.sfc'
    file.write_bytes(rom)
    (out/'marquee_manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
    print(file,{k:v for k,v in m.items() if k not in ('edits','entries')})
    for id in NAMES:print(m['entries'][id])
