#!/usr/bin/env python3
"""Experimental chest-only variable-length equipment names for exact SoR 3.1b9.

Reads the user's own patched ROM. Does not ship game data or alter the main build.
Run: python build_variable_names.py BASE_3.1b9.sfc OUTPUT_DIR
"""
from pathlib import Path
import json
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'combat-padding'))
from build_combat_fixture import (BASE_SHA, HOOK, WRAPPER, SETUP, TRIM, COPY,
                                  Asm, off, u16, u24, sha, make_wrapper, make_setup)

COUNT = 121                       # IDs 0..120, including the empty entry
LEGACY = 0x85D67D
SUCCESS_JUMP = 0x87A887           # JMP Sub_Item_Acquired
HELPER = 0x87F500                 # verified FF space in exact b9
NAME_TABLE = 0x88E800             # 121 little-endian 16-bit offsets
SCRIPT_TABLE = NAME_TABLE + COUNT * 2
POOL = SCRIPT_TABLE + COUNT * 2
POOL_LIMIT = 0x88FFFF             # exclusive: leave a byte for parser's 16-bit reads
SETUP_SCRIPT = 0x888F9F
VWF = 0x80AC34
# Conservative explicit line budget: below 144-pixel window interior, and
# no wider than the widest pre-existing single-line equipment acquisition.
LINE_PIXELS = 138
MAX_LINES = 4                     # physical message window, not a storage limit

# Diagnostic strings, NOT proposed final translations. Old fixed names remain
# usable in all other contexts including a full equipment inventory.
OVERRIDES = {
    81: ('Petit bouclier rond', 'Petit bouclier'),
    86: ('Bouclier du dragon ancestral', 'Bouclier dragon'),
    85: ('Bouclier de mithril argenté', 'Bouclier argenté'),
}

def width(rom, b):
    # One-byte printable ASCII and Latin-1 glyphs E0..FF supported by b9.
    # Do not silently interpret control codes or DTE/double-byte tokens.
    assert all(0x20 <= c <= 0x7e or 0xe0 <= c <= 0xff for c in b), b
    return sum(rom[off(VWF) + c - 0x20] for c in b)

def name_bytes(s):
    b = s.encode('latin1')
    assert all(0x20 <= c <= 0x7e or 0xe0 <= c <= 0xff for c in b)
    assert b == b.strip(b' ') and b'  ' not in b
    return b

def legacy_names(rom):
    names = []
    for i in range(COUNT):
        p = off(LEGACY) + i * 17
        record = rom[p:p+17]
        assert len(record) == 17 and record[-1] == 0 and b'\0' not in record[:-1]
        names.append(record[:-1].split(b'  ', 1)[0].rstrip(b' '))
    return names

def make_helper():
    a = Asm()
    # Entered by JMP after Add_Equipment_to_inventory succeeds.
    # That function leaves the original ID at DP $20. Native A/X=16 bit.
    a.emit(0xa5,0x20)             # LDA $20
    a.cmp(COUNT)                  # CMP #121
    a.branch(0xb0,'fallback')     # BCS fallback (old path)
    a.emit(0x0a,0xaa)             # ASL A; TAX
    a.put(0xbf,SCRIPT_TABLE,3)    # LDA.l script_table,X
    a.emit(0x48)                  # PHA: retain pointer through calls
    a.lda(10)
    a.put(0x22,0x809C47,3)        # JSL Play_SFX
    a.put(0x22,0x9885D2,3)        # JSL Update_treasure_tracker
    a.emit(0x68,0x85,0x00)        # PLA; STA $00
    a.lda(0x88)
    a.emit(0x85,0x02)             # STA $02 (bank of script)
    a.put(0x4c,0xA8F5,2)         # JMP Setup_Text_Parser (original)
    a.label('fallback')
    a.put(0x4c,0xA900,2)         # JMP Sub_Item_Acquired (original)
    return a.done()

def layout(rom, name):
    """Return prefix and display-specific NUL string (0D explicit line breaks).
    The plain canonical name remains independently available via NAME_TABLE.
    Do not silently truncate: reject an oversized or unbreakable name instead.
    """
    prefix = b'Found "'
    suffix = b'".'
    if width(rom, prefix + name + suffix) <= LINE_PIXELS:
        return prefix, name
    # Long names start on their own line. Wrap at spaces with closing
    # punctuation included in the line budget. No word mid-line splitting.
    words = (b'"' + name + suffix).split(b' ')
    lines = []
    line = b''
    for word in words:
        assert width(rom,word) <= LINE_PIXELS, ('unbreakable word', word)
        candidate = line + b' ' + word if line else word
        if width(rom,candidate) > LINE_PIXELS:
            lines.append(line)
            line = word
        else:
            line = candidate
    lines.append(line)
    assert len(lines) + 1 <= MAX_LINES, ('needs pagination', name)
    display = b'\r'.join(lines)
    assert display.startswith(b'"') and display.endswith(suffix)
    return b'Found\r"', display[1:-2]

def make_data(base):
    names = legacy_names(base)
    for i,(long_name,_) in OVERRIDES.items():
        names[i] = name_bytes(long_name)
    payload = bytearray(b'\0' * (2 * COUNT * 2))
    def alloc(blob):
        p = NAME_TABLE + len(payload)
        assert p + len(blob) <= POOL_LIMIT, 'ROM pool exhausted'
        payload.extend(blob)
        return p
    def ptr(table,i,p):
        assert p >> 16 == 0x88
        struct.pack_into('<H', payload, table-NAME_TABLE+2*i, p&0xffff)
    rows = []
    canonical = []
    for i,name in enumerate(names):
        p = alloc(name+b'\0')
        ptr(NAME_TABLE,i,p)
        canonical.append(p)
    for i,name in enumerate(names):
        prefix,display = layout(base,name)
        # Reuse canonical name directly unless line-break controls are needed.
        dp = canonical[i] if display==name else alloc(display+b'\0')
        script = b'\x10'+u24(SETUP_SCRIPT)+prefix+b'\x10'+u24(dp)+b'".\x7f\0'
        sp = alloc(script)
        ptr(SCRIPT_TABLE,i,sp)
        lines = (prefix+display+b'".').split(b'\r')
        assert len(lines)<=MAX_LINES and all(width(base,line)<=LINE_PIXELS for line in lines)
        rows.append(dict(id=i, name_bytes=len(name), name_pointer=f'{canonical[i]:06X}',
                         script_pointer=f'{sp:06X}', display_pointer=f'{dp:06X}',
                         line_pixels=[width(base,line) for line in lines]))
    return bytes(payload),rows

def build(base, debug=True):
    assert len(base)==0x200000 and sha(base)==BASE_SHA, 'Wrong b9 input hash/size'
    a=bytearray(base)
    manifest=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new); p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new
        manifest.append(dict(address=f'{addr:06X}',length=len(new),reason=why))
    edit(TRIM,b'\xc9\x20',b'\x89\xdf','Previously validated trim fix')
    edit(COPY,b'\xc9\x20',b'\x89\xdf','Previously validated copy fix')
    edit(SUCCESS_JUMP,bytes.fromhex('4c 00 a9'),b'\x4c'+u16(HELPER&0xffff),
         'Equipment acquisition success only: redirect to new helper')
    helper=make_helper()
    edit(HELPER,b'\xff'*len(helper),helper,'Pointer lookup and original success side effects')
    data,rows=make_data(base)
    edit(NAME_TABLE,b'\xff'*len(data),data,'ROM pointer tables, strings and scripts')
    if debug:
        for i,(_,short) in OVERRIDES.items():
            pos=LEGACY+17*i
            edit(pos,base[off(pos):off(pos)+17],name_bytes(short).ljust(16,b' ')+b'\0',
                 'Diagnostic short legacy display only')
        # Same 3 Balnea 1F chests previously used for the A/B fixtures.
        for index,expected,i in [(3,(1,11),81),(4,(1,13),86),(2,(1,3),85)]:
            p=0x988AA3+index*12
            edit(p+8,struct.pack('<2H',*expected),struct.pack('<2H',2,i),
                 f'Diagnostic chest: equipment ID {i}')
        # Reuse previous isolated maximum-stat/gear Galia entry hook.
        wrapper,setup=make_wrapper(),make_setup()
        assert WRAPPER+len(wrapper)<=SETUP and SETUP+len(setup)<0x83F600
        edit(HOOK,bytes.fromhex('ad 73 15 0a'),b'\x22'+u24(WRAPPER),'Debug-only dungeon entry hook')
        edit(WRAPPER,b'\xff'*len(wrapper),wrapper,'Debug wrapper')
        edit(SETUP,b'\xff'*len(setup),setup,'Debug WRAM setup')
        edit(0x988044,bytes.fromhex('a2 14 00 80 03 a2 04 00'),
             bytes.fromhex('a2 64 00 80 03 a2 64 00'),'Debug: reduce random encounters')
    # Update header checksum after all edits.
    p=0x7FDC
    a[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(a)&0xffff
    a[p:p+4]=u16(checksum^0xffff)+u16(checksum)
    assert sum(a)&0xffff==checksum
    manifest.append(dict(address='80FFDC',length=4,reason='SNES header checksum'))
    assert len(a)==len(base)
    return bytes(a),dict(base_sha256=BASE_SHA,rom_sha256=sha(a),debug=debug,
                         helper_bytes=len(helper),pool_bytes=len(data),edits=manifest,entries=rows)

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit(__doc__)
    base=Path(sys.argv[1]).read_bytes()
    out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    data,manifest=build(base)
    file=out/'Arcana_SOR_3.1b9_NomsVariables_Test01.sfc'
    file.write_bytes(data)
    (out/'variable_names_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(file,manifest['rom_sha256'],len(data),manifest['pool_bytes'],'pool bytes')
    for i in OVERRIDES: print(manifest['entries'][i])
