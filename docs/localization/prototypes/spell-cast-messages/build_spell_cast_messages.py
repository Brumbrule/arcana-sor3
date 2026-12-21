#!/usr/bin/env python3
"""Test19: use the existing field spell catalogue for the native cast announcement.
Requires the exact private Test18c ROM; does not bundle ROM content.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-magic'))
from build_field_magic import Asm,off,read,u16,u24,sha,width,word,TABLE,COUNT,TABLE_LIMIT

INPUT='a9ea2fb6358d94bad73fa642a0c568a4ea1da68e1589935aa9d11824277b1fde'
HOOK=0x87C2FB
HELPER=0x87FD50
FALLBACK=0x87C2FE
CONT=0x87C31E
OLD_SCRIPT=0x888893
SCRIPT=0x88FFB0
SCRIPT_N=38
CALL_OFFSET=31
BUFFER=0x1598
SPELL_ID=0x1127
LINE_PIXELS=138

def helper():
    a=Asm()
    # Preserve the entry status for the exact native fallback, including carry.
    a.emit(0x08)                        # PHP
    a.put(0xad,SPELL_ID,2)
    a.cmp(1);a.branch(0x90,'fallback')  # Empty slot.
    a.cmp(COUNT);a.branch(0xb0,'fallback')
    a.emit(0x28)                        # PLP, balance temporary stack.
    a.emit(0x0a,0xaa)                   # ID * 2, TAX.
    a.put(0xbf,TABLE,3)
    a.put(0x8d,BUFFER,2)
    a.lda(TABLE>>16);a.put(0x8d,BUFFER+2,2)
    a.lda(SCRIPT&65535)
    a.put(0x4c,CONT&65535,2)            # Native script setup, bank $08.
    a.label('fallback')
    a.emit(0x28)
    a.put(0xad,SPELL_ID,2)             # Displaced instruction.
    a.put(0x4c,FALLBACK&65535,2)         # Original fixed-record lookup.
    return a.done()

def name(rom,ident):
    assert 0<ident<COUNT
    addr=(TABLE&0xff0000)|word(rom,TABLE+2*ident)
    assert TABLE+2*COUNT<=addr<TABLE_LIMIT
    p=off(addr);end=rom.index(0,p,off(TABLE_LIMIT))
    return rom[p:end]

def script(rom):
    old=read(rom,OLD_SCRIPT,SCRIPT_N)
    assert len(old)==SCRIPT_N and old[-2:]==b'\x7f\0'
    assert old[CALL_OFFSET:CALL_OFFSET+4]==b'\x10'+u24(0x011598)
    # Copy the local user's existing message script (not a new text asset).
    # Retain prefix, punctuation and wait/end opcodes; indirect WRAM pointer.
    return old[:CALL_OFFSET]+b'\x14'+u24(BUFFER)+old[CALL_OFFSET+4:]

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Wrong Test18c input'
    assert read(prior,HOOK,3)==bytes.fromhex('ad 27 11')
    assert read(prior,FALLBACK,9)==bytes.fromhex('a2 16 00 22 39 8a 80 a9 40')
    assert read(prior,CONT,15)==bytes.fromhex('85 00 a9 08 00 85 02 a9 00 00 22 88 a6 80 6b')
    assert read(prior,0x87C82C,14)==bytes.fromhex('da e0 08 00 b0 09 bd 5b 15 22 fe b4 87 80') # result path reloads target name
    maximum=0
    for i in range(1,COUNT):
        text=name(prior,i)+b'.'
        lines=text.split(b'\r')
        assert 1<=len(lines)<=2 and all(lines)
        assert all(width(prior,l)<=LINE_PIXELS for l in lines),(i,lines)
        maximum=max(maximum,*(width(prior,l) for l in lines))
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(new)==len(old) and read(out,a,len(old))==old,(hex(a),why)
        p=off(a);out[p:p+len(new)]=new;edits.append((hex(a),len(new),why))
    code=helper();s=script(prior)
    assert HELPER+len(code)<0x87FE00 and SCRIPT+len(s)<0x88FFFF
    change(HELPER,b'\xff'*len(code),code,'Name pointer lookup and guarded fallback')
    change(SCRIPT,b'\xff'*len(s),s,'Cloned native announcement with indirect pointer')
    change(HOOK,bytes.fromhex('ad 27 11'),b'\x4c'+u16(HELPER&65535),'Hook cast announcement name only')
    p=off(0x80ffdc);old=read(out,0x80ffdc,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80ffdc,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),helper_bytes=len(code),script_bytes=len(s),max_name_line_pixels=maximum,edits=edits)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
