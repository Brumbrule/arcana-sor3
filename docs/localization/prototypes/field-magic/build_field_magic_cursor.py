#!/usr/bin/env python3
"""Test18c: guard field spell description dispatch; revert rejected Test18b experiment."""
from build_field_magic import *
import build_field_magic_paging as b18

PRIOR=b18.PRIOR
REJECTED='533316446dbe756d4dc555337fdda83c001d545b8ace6264a2e271da7b063002'
HOOK=0x879856; GUARD=0x87FD00

def guard():
    a=Asm();a.put(0xae,0x103f,2);a.put(0xbd,0x09eb,2)
    a.cmp(2);a.branch(0x90,'arrow')
    a.cmp(2+ROWS);a.branch(0xb0,'invalid')
    a.put(0xad,0x11b9,2);a.cmp(PAGES);a.branch(0xb0,'invalid')
    # Native slot lookup, only after the row and page have been validated.
    a.put(0x20,0x982b,2);a.branch(0xf0,'invalid')
    a.cmp(COUNT);a.branch(0xb0,'invalid')
    a.put(0x4c,0x9882,2) # Original cost/description tail on valid IDs.
    a.label('arrow');a.emit(0x0a,0xaa) # Native description table entries 0 and 1.
    for p in (0x16db,0x16dd,0x16df):a.put(0x9c,p,2)
    a.put(0x4c,0x988f,2)
    a.label('invalid')
    for p in (0x16db,0x16dd,0x16df):a.put(0x9c,p,2)
    a.lda(0x90d6);a.emit(0x85,0x00);a.lda(0x88);a.emit(0x85,0x02)
    a.lda(0);a.put(0x22,0x80a688,3);a.emit(0x6b)
    return a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior) in (PRIOR,REJECTED)
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((hex(a),len(new),why))
    if sha(prior)==REJECTED:
        change(b18.EVENT,b18.NEW,b18.OLD,'Revert rejected speculative event change')
        old=b18.pager();change(b18.PAGER,old,b'\xff'*len(old),'Remove rejected pager')
    assert read(out,b18.EVENT,len(b18.OLD))==b18.OLD
    assert read(out,0x87982b,6)==bytes.fromhex('ad b9 11 a2 04 00')
    assert read(out,0x879882,13)==bytes.fromhex('20 60 f4 29 ff 00 8d db 16 8a 1a 0a aa')
    assert read(out,0x87988f,20)==bytes.fromhex('bf a3 98 87 85 00 bf 49 99 87 85 02 a9 00 00 22 88 a6 80 6b')
    assert word(out,0x8798a3)==0x9291 and word(out,0x8798a5)==0x92a4
    assert word(out,0x879949)==8 and word(out,0x87994b)==8
    code=guard();change(GUARD,b'\xff'*len(code),code,'Dispatch arrows before spell slot lookup; guard row, page and ID')
    change(HOOK,bytes.fromhex('ad b9 11'),b'\x4c'+u16(GUARD&65535),'Hook field description only')
    p=off(0x80ffdc);old=read(out,0x80ffdc,4);out[p:p+4]=b'\xff\xff\x00\x00';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80ffdc,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
