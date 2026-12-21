#!/usr/bin/env python3
"""Isolated Test11 delta; requires the exact private Test10 stress image."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'variable-names'))
from build_variable_names import Asm,off,u16,u24,sha,width,COUNT,NAME_TABLE,POOL_LIMIT,LINE_PIXELS
TEST10='a70403af687f6df5b1e7e361b7e3c9a0272bb13e5ff674276ca6278983036d84'
HOOK=0x87A8DF
HELPER=0x87F5B0
SCRIPT=0x88FF74
OLD_SCRIPT=0x889082
BUFFER=0x15AF
SCRIPT_N=58
CALL_OFFSET=11
RETURN=0x87A8F5
FALLBACK=0x87A8E2

def read(rom,a,n):return rom[off(a):off(a)+n]
def word(rom,a):return int.from_bytes(read(rom,a,2),'little')
def name(rom,i):
    a=0x880000|word(rom,NAME_TABLE+2*i)
    assert NAME_TABLE+4*COUNT<=a<POOL_LIMIT
    start=off(a);end=rom.index(0,start,off(POOL_LIMIT))
    return rom[start:end]

def helper():
    a=Asm()
    a.emit(0xa5,0x20)             # LDA DP equipment ID preserved by insertion routine
    a.cmp(COUNT)
    a.branch(0xb0,'fallback')
    a.emit(0x0a,0xaa)             # ASL; TAX
    a.put(0xbf,NAME_TABLE,3)
    a.put(0x8d,BUFFER,2)          # Existing short-name scratch, now 24-bit pointer
    a.lda(0x88)
    a.put(0x8d,BUFFER+2,2)        # bank plus zero; within existing 17 bytes
    a.lda(SCRIPT&0xffff)
    a.emit(0x85,0x00)
    a.lda(SCRIPT>>16)
    a.emit(0x85,0x02)
    a.put(0x4c,RETURN&0xffff,2)   # original failure parser entry/return
    a.label('fallback')
    a.lda(OLD_SCRIPT&0xffff)      # displaced instruction
    a.put(0x4c,FALLBACK&0xffff,2) # rest of old failure path; buffer intact
    return a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==TEST10
    assert read(prior,0x87A87E,9)==bytes.fromhex('8a 20 86 a9 20 3d aa f0 58')
    assert read(prior,HOOK,3)==bytes.fromhex('a9 82 90')
    assert read(prior,FALLBACK,12)==bytes.fromhex('85 00 a9 08 00 85 02 80 0a a9 72 8f')
    script=bytearray(read(prior,OLD_SCRIPT,SCRIPT_N))
    assert script[CALL_OFFSET:CALL_OFFSET+4]==b'\x10'+u24(BUFFER)
    assert script[-2:]==b'\x7f\0'
    script[CALL_OFFSET]=0x14      # existing indirect-call opcode; leave native wording unchanged
    assert script[:4]==b'\x10'+u24(0x888F9F)
    assert SCRIPT+len(script)<=POOL_LIMIT
    maximum=0
    for i in range(COUNT):
        # Model native root prefix, shared CR/name, and inherited suffix.
        msg=script[4:CALL_OFFSET]+name(prior,i)+script[CALL_OFFSET+4:-2]
        lines=msg.split(b'\r')
        assert len(lines)<=4 and all(width(prior,l)<=LINE_PIXELS for l in lines),(i,lines)
        maximum=max(maximum,*(width(prior,l) for l in lines))
    out=bytearray(prior)
    code=helper()
    assert HELPER+len(code)<=0x87F600
    for addr,data in [(HELPER,code),(SCRIPT,script)]:
        assert read(prior,addr,len(data))==b'\xff'*len(data)
        out[off(addr):off(addr)+len(data)]=data
    out[off(HOOK):off(HOOK)+3]=b'\x4c'+u16(HELPER&0xffff)
    at=off(0x80FFDC)
    out[at:at+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff
    out[at:at+4]=u16(check^0xffff)+u16(check)
    assert sum(out)&0xffff==check
    return bytes(out),dict(helper_bytes=len(code),script_bytes=len(script),max_line_pixels=maximum,
                           sha256=sha(out),text_used=6004+len(script),text_capacity=6143)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:])
    assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes())
    dest.write_bytes(data)
    print(report)
