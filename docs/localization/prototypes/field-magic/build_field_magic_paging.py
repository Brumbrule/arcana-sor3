#!/usr/bin/env python3
"""Test18b: bound field magic page search and prepare text after the last wait."""
from build_field_magic import *

PRIOR='2d11084454a0512d18e7a84b7227b424dc1c6a0b7478b91ca022cc033604de95'
PAGER=0x87FD00
EVENT=0x819A94
RENDER=0x819AA8

def pager():
    # The native event repeats indefinitely when the first row is empty.
    # One traversal of the eight pages is sufficient, including all-empty.
    a=Asm();a.lda(8);a.label('scan');a.emit(0x48)
    a.put(0xae,0x103f,2);a.put(0xbd,0x09eb,2);a.branch(0xf0,'prev')
    a.put(0xad,0x11b9,2);a.emit(0x1a);a.branch(0x80,'save')
    a.label('prev');a.put(0xad,0x11b9,2);a.emit(0x3a)
    a.label('save');a.put(0x29,7,2);a.put(0x8d,0x11b9,2)
    a.lda(0);a.put(0x20,0xa488,2);a.branch(0xf0,'found')
    a.emit(0x68,0x3a);a.branch(0xd0,'scan');a.lda(0);a.emit(0x6b)
    a.label('found');a.emit(0x68);a.lda(1);a.emit(0x6b)
    return a.done()

OLD=bytes.fromhex('07 ce 9f 87 1e 00 00 07 84 a4 87 0c 92 9a 07 99 a1 87 06 01')
NEW=(b'\x07'+u24(PAGER)+bytes.fromhex('06 01 07 99 a1 87 1a')+u16(RENDER&65535))
NEW+=OLD[len(NEW):] # unreachable trailing native bytes; no relocation

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==PRIOR
    out=bytearray(prior)
    edits=[]
    def change(a,old,new):
        assert len(old)==len(new) and read(out,a,len(old))==old
        out[off(a):off(a)+len(new)]=new;edits.append((hex(a),len(new)))
    code=pager()
    change(PAGER,b'\xff'*len(code),code)
    assert EVENT+len(OLD)==RENDER
    assert read(out,RENDER,11)==b'\x07\xac\xa0\x80'+u24(ROOT)+b'\x01\x1a\x5f\x99'
    change(EVENT,OLD,NEW)
    p=off(0x80ffdc);old=read(out,0x80ffdc,4);out[p:p+4]=b'\xff\xff\x00\x00';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80ffdc,old,u16(chk^65535)+u16(chk))
    assert sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
