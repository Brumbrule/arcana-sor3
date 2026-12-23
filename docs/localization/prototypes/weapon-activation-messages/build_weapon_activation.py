#!/usr/bin/env python3
"""Test23: share the existing equipment name catalogue in activation messages.
Only the exact private Test22 is accepted; no original ROM content is bundled.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'variable-names'))
from build_variable_names import Asm,off,u16,u24,sha,width,COUNT,NAME_TABLE,POOL_LIMIT

INPUT='0d20196f141345755d40ba91aae1c5daa3bb5b6e5e165c9f037d5c6579e9d056'
ENTRY=0x87C292
HOOK=0x87C2B2
FALLBACK=0x87C2B5
CONT=0x87C2D2
HELPER=0x87F4C0
HELPER_LIMIT=0x87F500
OLD_MESSAGE=0x888907
MESSAGE=0x88E700
MESSAGE_LIMIT=0x88E800
MESSAGE_LEN=32
BUFFER=0x1598
CHECKSUM=0x80FFDC
LINE_PIXELS=138

def read(rom,a,n):return rom[off(a):off(a)+n]
def word(rom,a):return int.from_bytes(read(rom,a,2),'little')

def name(rom,ident):
    assert 0<=ident<COUNT
    ptr=0x880000|word(rom,NAME_TABLE+2*ident)
    assert NAME_TABLE+4*COUNT<=ptr<POOL_LIMIT
    start=off(ptr)
    return rom[start:rom.index(0,start,off(POOL_LIMIT))]

def helper():
    # A = already selected weapon/shield ID, masked by the native AND #$00FF.
    # No spell lookup or equipment change; keep original behavior for invalid IDs.
    a=Asm();a.emit(0x08)                  # PHP
    a.cmp(1);a.branch(0x90,'fallback')    # No equipped weapon
    a.cmp(COUNT);a.branch(0xb0,'fallback')
    a.emit(0x28,0x0a,0xaa)               # PLP, ASL, TAX
    a.put(0xbf,NAME_TABLE,3)
    a.put(0x8d,BUFFER,2)
    a.lda(0x88);a.put(0x8d,BUFFER+2,2)
    a.lda(MESSAGE&65535)
    a.put(0x4c,CONT&65535,2)             # Native parser setup in bank $08
    a.label('fallback')
    a.emit(0x28)
    a.put(0xa2,17,2)                     # Displaced LDX #17
    a.put(0x4c,FALLBACK&65535,2)         # Native fixed-stride copy and old script
    return a.done()

def message(rom):
    old=read(rom,OLD_MESSAGE,MESSAGE_LEN)
    assert old[:8]==b'\x10'+u24(0x888F9F)+b'\x10'+u24(0x1581)
    assert old[19:25]==b' '*5+b'\r'
    assert old[25:29]==b'\x10'+u24(BUFFER)
    assert old[-3:]==b'!\x7f\0'
    # Existing setup/actor/wording, explicit origin reset as in Test19b,
    # remove trailing invisible padding, use indirect pointer, retain punctuation/wait.
    return old[:4]+b'\x02\x00'+old[4:19]+old[24:25]+b'\x14'+old[26:]

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test22'
    assert read(prior,ENTRY,HOOK-ENTRY)==bytes.fromhex(
        'ae 21 11 bd 5b 15 22 dc b4 87 ae 21 11 ad c1 18 c9 01 00 d0 05 bd 83 12 80 03 bd b3 12 29 ff 00')
    assert read(prior,HOOK,3)==b'\xa2\x11\x00'
    assert read(prior,FALLBACK,CONT-FALLBACK)==bytes.fromhex(
        '22 39 8a 80 a9 7d d6 18 65 00 85 00 a9 05 00 85 02 a9 98 15 85 04 22 1a be 87 a9 07 89')
    assert read(prior,CONT,15)==bytes.fromhex('85 00 a9 08 00 85 02 a9 00 00 22 88 a6 80 6b')
    assert read(prior,0x85F4A5,4)==b'\x07'+u24(ENTRY)
    assert read(prior,0x87C82C,14)==bytes.fromhex('da e0 08 00 b0 09 bd 5b 15 22 fe b4 87 80')
    code=helper();script=message(prior)
    maxw=0
    for i in range(1,COUNT):
        text=name(prior,i)+b'!'
        lines=text.split(b'\r')
        assert 1<=len(lines)<=2 and all(lines)
        assert all(width(prior,l)<=LINE_PIXELS for l in lines),(i,lines)
        maxw=max(maxw,*(width(prior,l) for l in lines))
    # Bound native playable names and the preserved actor phrase separately.
    for i in (0,5,6,7,8):
        actor=read(prior,0x859F7B+11*i,11).split(b'\0')[0]
        assert width(prior,actor+read(prior,OLD_MESSAGE+8,11))<=LINE_PIXELS
    assert HELPER+len(code)<=HELPER_LIMIT and MESSAGE+len(script)<=MESSAGE_LIMIT
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        p=off(a);out[p:p+len(new)]=new;edits.append((hex(a),len(new),why))
    change(HELPER,b'\xff'*len(code),code,'Canonical equipment-pointer lookup with native fallback')
    change(MESSAGE,b'\xff'*len(script),script,'Native announcement, zero X origin and indirect name')
    change(HOOK,b'\xa2\x11\x00',b'\x4c'+u16(HELPER&65535),'Hook selected equipment name only')
    p=off(CHECKSUM);old=read(out,CHECKSUM,4)
    out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(CHECKSUM,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,helper_bytes=len(code),script_bytes=len(script),
                           max_name_line_pixels=maxw,rom_bytes=len(out))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
