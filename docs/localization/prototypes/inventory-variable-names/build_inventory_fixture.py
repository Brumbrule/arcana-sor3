#!/usr/bin/env python3
"""Four two-line equipment rows per page using ROM-backed variable names.

Research fixture only, derived from the exact prior Test01 builder.
Requires a private, headerless SoR 3.1b9 ROM. No active build files altered.
"""
from pathlib import Path
import json
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'variable-names'))
import build_variable_names as vn
from build_variable_names import (BASE_SHA, COUNT, NAME_TABLE, POOL_LIMIT, LEGACY,
                                  Asm, off, u16, u24, sha, width)

PAGE_TABLE = 0x87F540                  # 8 words: 0,4,...,28
LOADER = 0x87F560
ROW_STRIDE = 29
ROW_BUFFER = 0x15AF
ROWS = 4
PAGES = 8
NAME_X = 0x2E
NAME_PIXELS = 90                      # original maximum was 89
OLD_SCRIPT = 0x88CBCD
OLD_HEADER = bytes.fromhex('06 0d 0c 01 08 04 03 0e 1c')+b'<  >  Discard  Unequip '+b'\x0d'
OLD_ROWS = b''.join(b'\x02\x04\x10'+u24(ROW_BUFFER+i*ROW_STRIDE)+b'\x0d' for i in range(8))+b'\0'
# Exact b9 references to 4x8 equipment page offsets. Third pass A2F2
# becomes unreachable once A2ED jumps to our pointer loader.
PAGE_REF = [0x8795E4,0x879C9A,0x879EDB,0x879EF7,0x87A25A,0x87A299]
EMPTY_REF = 0x87A4E1
HOOK = 0x87A2ED
OLD_LOADER = bytes.fromhex('ad b9 11 0a aa bf ac 9c 87 0a aa a0 0b 00 da 5a bd 19 14 29 ff 00 a2 11 00 22 39 8a 80 a6 00 7a e2 20 bf 7d d6 85 99 af 15 e8 c8 bf 7d d6 85 d0 f1 99 af 15 c2 20 fa e8 e8 98 18 69 0d 00 a8 c0 f8 00 90 ca 6b')

def read(rom,a,n): return rom[off(a):off(a)+n]
def word(rom,a): return int.from_bytes(read(rom,a,2),'little')

def name_variants(base,prior,info):
    """Reuse the canonical name pointer if it fits one row.
    Only allocate another NUL-terminated display string when wrapping is needed.
    Reject more than two lines; never truncate or overwrite a neighboring row.
    """
    table=NAME_TABLE+info['pool_bytes']
    data=bytearray(COUNT*2)
    manifest=[]
    for i in range(COUNT):
        canon=0x880000|word(prior,NAME_TABLE+2*i)
        start=off(canon); end=prior.index(0,start,off(POOL_LIMIT))
        name=prior[start:end]
        if width(base,name)<=NAME_PIXELS:
            ptr=canon; lines=[name]
        else:
            words=name.split(b' ')
            # Find the rightmost word break which fits BOTH lines.
            choices=[(b' '.join(words[:j]),b' '.join(words[j:]))
                     for j in range(1,len(words))]
            choices=[(a,b) for a,b in choices if width(base,a)<=NAME_PIXELS and width(base,b)<=NAME_PIXELS]
            if not choices: raise ValueError(f'ID {i} requires layout beyond two lines: {name!r}')
            first,second=choices[-1]; lines=[first,second]
            ptr=table+len(data)
            data.extend(first+b'\x0d\x08'+bytes([NAME_X])+second+b'\0')
        assert ptr>>16==0x88
        struct.pack_into('<H',data,i*2,ptr&0xffff)
        manifest.append(dict(id=i,canonical_pointer=f'{canon:06X}',display_pointer=f'{ptr:06X}',
                             widths=[width(base,x) for x in lines],lines=[x.decode('latin1') for x in lines]))
    assert table+len(data)<=POOL_LIMIT
    return table,bytes(data),manifest

def make_loader(table):
    a=Asm()
    # Third pass of Load_Equipment_menu after original color and owner passes.
    # A/X/Y 16-bit, DBR unchanged, RTL to original far caller.
    a.put(0xad,0x11B9,2)          # LDA Page_Num
    a.emit(0x0a,0xaa)             # ASL; TAX
    a.put(0xbf,PAGE_TABLE,3)       # LDA.l PageOffsets,X
    a.emit(0x0a,0xaa)             # ASL; TAX (inventory word offset)
    a.put(0xa0,0,2)               # LDY #0, per-row WRAM offset
    a.label('row')
    a.emit(0xda)                  # PHX
    a.put(0xbd,0x1419,2)          # LDA Inventory_Eqp,X
    a.put(0x29,0xff,2)            # AND #$00FF
    a.cmp(COUNT)
    a.branch(0x90,'valid')
    a.lda(0)                      # invalid name lookup -> empty name
    a.label('valid')
    a.emit(0x0a,0xaa)             # ASL; TAX
    a.put(0xbf,table,3)           # LDA.l inventory display pointer table,X
    a.put(0x99,ROW_BUFFER+12,2)   # STA row+12 (16-bit offset)
    a.lda(0x88)
    a.put(0x99,ROW_BUFFER+14,2)   # STA row+14 (bank and zero)
    a.emit(0xe2,0x20,0xa9,0x00) # SEP #$20; LDA #0
    a.put(0x99,ROW_BUFFER+11,2)   # STA row+11 (owner subroutine terminator)
    a.emit(0xc2,0x20,0xfa,0xe8,0xe8,0x98,0x18)
    # REP #$20; PLX; INX; INX; TYA; CLC
    a.put(0x69,ROW_STRIDE,2)      # ADC #29
    a.emit(0xa8)                  # TAY
    a.put(0xc0,ROWS*ROW_STRIDE,2) # CPY #116
    a.branch(0xd0,'row')
    a.emit(0x6b)                  # RTL
    return a.done()

def make_script():
    # Keep header, color reset, font and controls untouched. Root-level
    # subroutine calls are SEQUENTIAL (single-slot parser stack).
    # Set origin at x=4, then explicit y per entry to reserve two lines.
    script=bytearray(OLD_HEADER+b'\x02\x04')
    for i in range(ROWS):
        row=ROW_BUFFER+i*ROW_STRIDE
        script.extend(b'\x01\x04'+bytes([18+28*i]))
        script.extend(b'\x10'+u24(row))     # color + owner + x=46; then NUL
        script.extend(b'\x14'+u24(row+12))  # indirect pointer to ROM name
    script.append(0)
    assert len(script)<=len(OLD_HEADER+OLD_ROWS)
    # Remaining old bytes are unreachable; preserve them verbatim.
    return bytes(script)

def build(base,debug=True):
    assert sha(base)==BASE_SHA
    prior,info=vn.build(base,debug=debug)
    a=bytearray(prior)
    edits=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new); p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new
        edits.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    assert read(prior,HOOK,len(OLD_LOADER))==OLD_LOADER
    table,data,rows=name_variants(base,prior,info)
    edit(table,b'\xff'*len(data),data,'4-row display pointer table (reuse canonical names) and wrapped variants')
    offsets=b''.join(u16(i*ROWS) for i in range(PAGES))
    edit(PAGE_TABLE,b'\xff'*len(offsets),offsets,'Equipment-only 8-page offsets')
    helper=make_loader(table)
    edit(LOADER,b'\xff'*len(helper),helper,'Pointer-only third pass for four rows')
    # Preserve all equipment selection IDs (4..7 correspond to rows 0..3).
    # Redirect both current and stored-page index operations, including sort.
    for addr in PAGE_REF:
        edit(addr,b'\xbf'+u24(0x879CAC),b'\xbf'+u24(PAGE_TABLE),'Equipment paging offset lookup')
    edit(EMPTY_REF,b'\xbf'+u24(0x87A4FA),b'\xbf'+u24(PAGE_TABLE),'Empty equipment page/slot check')
    edit(0x879588,b'\xc9\x0b\0',b'\xc9\x07\0','Stop down navigation at fourth equipment row')
    edit(0x8796BE,bytes([0x2c,0x3a,0x48,0x56]),bytes([0x3a,0x56,0x72,0x8e]),'Underline bottom of each two-line row')
    edit(0x87A001,b'\xc9\x03\0',b'\xc9\x07\0','Cycle right after eighth page')
    edit(0x87A017,b'\xa9\x03\0',b'\xa9\x07\0','Cycle left to eighth page')
    edit(0x87A28E,b'\xc0\xe8\0',b'\xc0\x74\0','Color pass: four rows')
    edit(0x87A2E6,b'\xc0\xea\0',b'\xc0\x76\0','Owner pass: four rows')
    edit(HOOK,b'\xad\xb9\x11',b'\x4c'+u16(LOADER&0xffff),'Replace third name-copy pass with pointer writer')
    old_script=OLD_HEADER+OLD_ROWS
    assert read(prior,OLD_SCRIPT,len(old_script))==old_script
    script=make_script()
    edit(OLD_SCRIPT,old_script[:len(script)],script,'Inventory root script: separate owner and ROM name calls, 4x2 lines')
    if debug:
        # Put the three diagnostic shields directly in the initial inventory:
        # two on page 2, one on page 3. No need to traverse the dungeon again.
        # Append to the existing test-only setup immediately before its RTS.
        old_setup=vn.make_setup()
        tail=vn.SETUP+len(old_setup)-1
        assert old_setup[-1]==0x60 and read(prior,tail,1)==b'\x60'
        extra=Asm()
        for slot,id in enumerate((81,86,85),6):
            extra.lda(0xff00|id)
            extra.store(0x1419+slot*2)
        extra.emit(0x60)
        code=extra.done()
        edit(tail,b'\x60'+b'\xff'*(len(code)-1),code,
             'Debug only: pre-stock three long-name shields, preserving original six equipped items')
    # The lower weapon/stat panel and all legacy names intentionally stay as
    # in Test01; no enlargement of its 17-byte RAM fields.
    p=off(0x80FFDC)
    a[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(a)&0xffff
    a[p:p+4]=u16(checksum^0xffff)+u16(checksum)
    edits.append(dict(address='80FFDC',length=4,reason='SNES header checksum'))
    assert sum(a)&0xffff==checksum and len(a)==len(base)
    return bytes(a),dict(base_sha256=BASE_SHA,prior_sha256=info['rom_sha256'],sha256=sha(a),debug=debug,
                         inventory_pointer_table=f'{table:06X}',table_bytes=len(data),loader_bytes=len(helper),
                         root_script_bytes=len(script),edits=edits,entries=rows)

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: build_inventory_fixture.py BASE_3.1b9.sfc OUT_DIR')
    base=Path(sys.argv[1]).read_bytes()
    out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    rom,m=build(base)
    file=out/'Arcana_SOR_3.1b9_Inventaire_NomsVariables_Test02.sfc'
    file.write_bytes(rom)
    (out/'inventory_fixture_manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
    print(file,m['sha256'],len(rom),m['table_bytes'],m['loader_bytes'],m['root_script_bytes'])
    for i in vn.OVERRIDES: print(m['entries'][i])
