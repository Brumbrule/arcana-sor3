#!/usr/bin/env python3
"""Test04: variable equipment names in the four-line lower statistics panel."""
from pathlib import Path
import json
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'inventory-separators'))
import build_inventory_separators as sep
import build_variable_names as vn
from build_inventory_separators import (Asm,off,u16,u24,sha,width,read,word,COUNT,POOL_LIMIT,BASE_SHA)

HOOK=0x87A34A
RETURN=0x87A38F
HELPER=0x87F680
PANEL=0x88E5D0
BUFFER=0x1697
WRAP_FLAG=BUFFER+16
LIMIT=96
SLOTS=(0x1283,0x129B,0x12B3)
OLD=bytes.fromhex('060d0c010006030e1c201097160008688408721102db16000d2010a8160008688508721102dd16000d2010b9160008688608711102e316000d2020202020202020202020202020202008688708721101e116002500')
# The original exact three name-copy passes, three slots at X character offset.
OLD_HOOK=bytes.fromhex('da bd 83 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 00 00 20 c9 a3 fa da bd 9b 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 11 00 20 c9 a3 fa da bd b3 12 29 ff 00 a2 11 00 22 39 8a 80 a6 00 a0 22 00 20 c9 a3 fa')

def z(rom,ptr):
    p=off(ptr)
    return rom[p:rom.index(0,p,off(POOL_LIMIT))]

def make_table(base,prior,info):
    start=int(info['root'],16)+info['script_bytes']
    empty=int(info['empty'],16)
    data=bytearray(COUNT*8)
    def alloc(blob):
        ptr=start+len(data)
        data.extend(blob+b'\0')
        return ptr
    dash=alloc(b'-'*16)
    assert width(base,b'-'*16)==LIMIT
    legacy=vn.legacy_names(prior)
    rows=[]
    for i in range(COUNT):
        canon=0x880000|word(prior,vn.NAME_TABLE+2*i)
        name=z(prior,canon)
        second=empty
        if not i:
            first=fallback=dash
        elif width(base,name)<=LIMIT:
            first=fallback=canon
        else:
            words=name.split(b' ')
            choices=[(b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words))]
            choices=[(a,b) for a,b in choices if width(base,a)<=LIMIT and width(base,b)<=LIMIT]
            if not choices:raise ValueError(f'ID {i} requires a new panel layout: {name!r}')
            a,b=choices[-1]
            first=alloc(a);second=alloc(b)
            if not legacy[i] or width(base,legacy[i])>LIMIT:
                raise ValueError(f'No safe compact label for ID {i}')
            fallback=alloc(legacy[i])
        struct.pack_into('<4H',data,i*8,first&0xffff,second&0xffff,fallback&0xffff,0)
        rows.append(dict(id=i,first=f'{first:06X}',second=f'{second:06X}',fallback=f'{fallback:06X}'))
    assert start+len(data)<=POOL_LIMIT
    return start,bytes(data),rows

def make_helper(table,empty):
    a=Asm()
    # X is the original character offset. Keep X for original fourth-item
    # name pass and stat calculation. Y is the next four-byte row pointer.
    a.put(0x9c,WRAP_FLAG,2) # STZ (scratch within the old name buffer)
    a.lda(empty&0xffff)
    for i in range(4):a.put(0x8d,BUFFER+4*i,2)
    a.lda(0x88)
    for i in range(4):a.put(0x8d,BUFFER+4*i+2,2)
    a.put(0xa0,0,2)
    calls=[]
    for slot in SLOTS:
        a.put(0xbd,slot,2)
        calls.append(len(a.b));a.put(0x20,0,2)
    a.put(0x4c,RETURN&0xffff,2)
    lookup=len(a.b)
    a.emit(0xda)
    a.put(0x29,0xff,2)
    a.cmp(COUNT);a.branch(0x90,'valid')
    a.lda(0)
    a.label('valid')
    a.emit(0x0a,0x0a,0x0a,0xaa) # 8 byte records
    a.put(0xbf,table+2,3) # second line
    a.cmp(empty&0xffff);a.branch(0xf0,'single')
    a.put(0xad,WRAP_FLAG,2);a.branch(0xd0,'fallback')
    a.put(0xee,WRAP_FLAG,2) # INC
    a.put(0xbf,table,3)
    calls2=[len(a.b)];a.put(0x20,0,2)
    a.put(0xbf,table+2,3)
    a.branch(0x80,'append')
    a.label('single')
    a.put(0xbf,table,3)
    a.branch(0x80,'append')
    a.label('fallback')
    a.put(0xbf,table+4,3)
    a.label('append')
    calls2.append(len(a.b));a.put(0x20,0,2)
    a.emit(0xfa,0x60) # PLX; RTS
    append=len(a.b)
    a.put(0x99,BUFFER,2)
    a.emit(0xc8,0xc8,0xc8,0xc8,0x60) # INY*4; RTS; bank preinitialized
    code=bytearray(a.done())
    for i in calls:code[i+1:i+3]=u16((HELPER+lookup)&0xffff)
    for i in calls2:code[i+1:i+3]=u16((HELPER+append)&0xffff)
    return bytes(code)

def make_script():
    # Keep header and numeric/icon drawing byte-for-byte, with the original
    # 14-pixel row spacing and the same x coordinates. Only name calls change.
    header=OLD[:9]
    suffixes=[
        bytes.fromhex('08688408721102db16000d'),
        bytes.fromhex('08688508721102dd16000d'),
        bytes.fromhex('08688608711102e316000d'),
        bytes.fromhex('08688708721101e116002500')
    ]
    script=header+b''.join(b'\x20\x14'+u24(BUFFER+4*i)+suffix for i,suffix in enumerate(suffixes))
    assert len(script)<=len(OLD)
    return script

def build(base,debug=True):
    assert sha(base)==BASE_SHA
    prior,info=sep.build(base,debug)
    if debug:assert sha(prior)=='1d4d40af1831c386fbf6d31f65df460bbe5304d795d29f6df5de96a05b37d2ef'
    a=bytearray(prior);edits=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new);p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new
        edits.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    assert read(prior,HOOK,len(OLD_HOOK))==OLD_HOOK and HOOK+len(OLD_HOOK)==RETURN
    table,data,rows=make_table(base,prior,info)
    empty=int(info['empty'],16)
    code=make_helper(table,empty)
    assert HELPER+len(code)<0x87FEFF
    edit(table,b'\xff'*len(data),data,'4-line panel layout table and wrapped/compact variants')
    edit(HELPER,b'\xff'*len(code),code,'Fill four name-line pointers; retain character index and original stat calculation')
    edit(HOOK,OLD_HOOK[:3],b'\x4c'+u16(HELPER&0xffff),'Replace original three legacy name-copy passes')
    script=make_script()
    assert read(prior,PANEL,len(OLD))==OLD
    edit(PANEL,OLD[:len(script)],script,'Draw four independent left name lines alongside unchanged right stat rows')
    p=off(0x80FFDC);old=bytes(a[p:p+4]);a[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(a)&0xffff;a[p:p+4]=old
    edit(0x80FFDC,old,u16(checksum^0xffff)+u16(checksum),'SNES header checksum')
    assert sum(a)&0xffff==checksum and len(a)==len(base)
    return bytes(a),dict(base_sha256=BASE_SHA,prior_sha256=sha(prior),sha256=sha(a),debug=debug,
                        table=f'{table:06X}',table_bytes=len(data),helper_bytes=len(code),script_bytes=len(script),
                        empty=f'{empty:06X}',edits=edits,entries=rows)

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('Usage: build_panel_names.py BASE_3.1b9.sfc OUT_DIR')
    base=Path(sys.argv[1]).read_bytes()
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    rom,m=build(base)
    file=out/'Arcana_SOR_3.1b9_Panneau_NomsVariables_Test04.sfc'
    file.write_bytes(rom)
    (out/'panel_names_manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print(file,{k:v for k,v in m.items() if k!='entries'})
