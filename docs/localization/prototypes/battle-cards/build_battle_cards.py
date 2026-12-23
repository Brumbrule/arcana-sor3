#!/usr/bin/env python3
"""Test24: variable-length combat card names with native four-row selection.
Requires exact private Test23. Does not ship any original ROM content.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'variable-names'))
from build_variable_names import Asm,off,u16,u24,sha,width

INPUT='2d4e115aa7144dc366f3a3462a47366f7ffdbf0afe9b71de3ca4d048e964933b'
LOOKUP=0x85FC00; TABLE=0x85FC20; ROOT=0x85FD00; MESSAGE=0x88E740
OLD_ROOT=0x85FA27; OLD_MESSAGE=0x8888E4; MSG_ENTRY=0x85F662; LOAD_ENTRY=0x85F69A
LOAD_HOOK=0x85F6CD; LOAD_CONT=0x85F6ED; MSG_HOOK=0x85F665; MSG_CONT=0x85F682
NAME_SLOTS=(0x15AF,0x15CC,0x15E9,0x1606); QTY_SLOTS=(0x1623,0x1640,0x165D,0x167A)
COUNT_X=114; NAME_X=20; RIGHT_EDGE=134; COUNT=8
# Diagnostics only; the stable IDs and original effect rules are unchanged.
NAMES=('', 'Carte des vents', 'Carte de terre', 'Carte des eaux', 'Carte de feu vif', 'Carte du sang', 'Carte de brume', "Amulette d'appel")

def read(rom,a,n):return rom[off(a):off(a)+n]
def word(rom,a):return int.from_bytes(read(rom,a,2),'little')
def lookup():
    a=Asm();a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0)
    a.label('valid');a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3);a.emit(0x60)
    return a.done()

def catalogue(rom):
    data=bytearray(COUNT*2)
    for i,name in enumerate(NAMES):
        n=name.encode('latin1');assert i==0 or len(n)>10
        assert NAME_X+width(rom,n)+4<=COUNT_X,(i,name,width(rom,n))
        for q in range(1,4):assert width(rom,str(q).encode()+b'x '+n+b'.')<=138
        data[2*i:2*i+2]=u16((TABLE+len(data))&65535);data.extend(n+b'\0')
    assert all(COUNT_X+width(rom,('*'+str(q)).encode())<=RIGHT_EDGE for q in range(1,10))
    return bytes(data)

def root(rom):
    s=read(rom,OLD_ROOT,73);out=bytearray(s[:9]+b'\x02\x00')
    assert s[9:14]==b' '*5 and s[-1]==0
    for i,(name,qty) in enumerate(zip(NAME_SLOTS,QTY_SLOTS)):
        p=9+16*i
        assert s[p:p+16]==b' '*5+b'\x10'+u24(name)+b'\x08\x56\x10'+u24(qty)+bytes([13 if i<3 else 0])
        out.extend(s[p:p+5]+b'\x14'+u24(name)+bytes([8,COUNT_X])+s[p+11:p+15])
        if i<3:out.append(13)
    return bytes(out)+b'\x02\x00\0'

def message(rom):
    s=read(rom,OLD_MESSAGE,35)
    assert s[:4]==b'\x10'+u24(0x888F9F) and s[14:20]==b' '*6 and s[20]==13
    assert s[21:28]==b'\x11\x00\xdb\x16\x00x ' and s[28:32]==b'\x10\x98\x15\x01' and s[32:]==b'.\x7f\0'
    # Native wording and quantity formatting copied from user's ROM; no assets bundled.
    return s[:4]+b'\x02\0'+s[4:14]+s[20:28]+b'\x14'+u24(0x1598)+s[32:]

def loader_hook():
    a=Asm();a.put(0x20,LOOKUP&65535,2);a.emit(0xfa,0xda,0x48)
    a.put(0xbf,0x85F73E,3);a.put(0x85,4,1);a.emit(0x68)
    a.put(0x92,4,1);a.put(0xe6,4,1);a.put(0xe6,4,1)
    a.lda(0x85);a.put(0x92,4,1);a.put(0x4c,LOAD_CONT&65535,2)
    return a.done()

def msg_hook():
    a=Asm();a.put(0x20,LOOKUP&65535,2);a.put(0x8d,0x1598,2);a.lda(0x85);a.put(0x8d,0x159a,2)
    a.put(0x4c,MSG_CONT&65535,2);return a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test23'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    def allocate(a,data,limit,why):
        assert a+len(data)<=limit
        change(a,b'\xff'*len(data),data,why)
    assert read(prior,LOAD_HOOK,32)==bytes.fromhex('a20b0022398a80a938f01865008500a905008502fadabf3ef7858504221abe87')
    assert read(prior,MSG_HOOK,29)==bytes.fromhex('a20b0022398a80a938f01865008500a905008502a998158504221abe87')
    assert read(prior,0x85F729,3)==b'\xa9'+u16(OLD_ROOT&65535)
    assert read(prior,0x85F688,3)==b'\xa9'+u16(OLD_MESSAGE&65535)
    assert read(prior,0x85F73E,8)==b''.join(map(u16,NAME_SLOTS))
    assert read(prior,0x85F746,8)==b''.join(map(u16,QTY_SLOTS))
    pieces=[(LOOKUP,lookup(),TABLE,'Bounded shared card-name pointer lookup'),(TABLE,catalogue(prior),ROOT,'Diagnostic card pointer catalogue'),(ROOT,root(prior),0x85FE00,'Four native rows with indirect names and right-aligned stock column'),(MESSAGE,message(prior),0x88E780,'Native use message through same catalogue')]
    for a,data,lim,why in pieces:allocate(a,data,lim,why)
    for a,data,lim,why in [(LOAD_HOOK,loader_hook(),LOAD_CONT,'Replace fixed-record copy in combat list'),(MSG_HOOK,msg_hook(),MSG_CONT,'Replace fixed-record copy in elemental card announcement')]:
        assert a+len(data)<=lim
        change(a,read(prior,a,len(data)),data,why)
    change(0x85F72A,u16(OLD_ROOT&65535),u16(ROOT&65535),'Native combat card renderer entry')
    change(0x85F689,u16(OLD_MESSAGE&65535),u16(MESSAGE&65535),'Native elemental card announcement entry')
    # Untouched: legacy names, noncombat consumers, quantity/selection/effect data and handlers.
    for a,n in ((0x85F038,0x59),(0x85F5F2,0x70),(0x85F73E,0x400),(0x8796E0,0x60),(0x87A932,0x26),(0x83DFEB,0x3B),(0x81D9D0,0x30),(OLD_ROOT,73),(OLD_MESSAGE,35)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=sum(len(d) for _,d,_,_ in pieces),catalogue_bytes=len(pieces[1][1]),code_bytes=len(pieces[0][1]),script_bytes=len(pieces[2][1])+len(pieces[3][1]),max_menu_name_width=max(width(prior,n.encode('latin1')) for n in NAMES))

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    result,report=build(src.read_bytes());dest.write_bytes(result);print(report)
