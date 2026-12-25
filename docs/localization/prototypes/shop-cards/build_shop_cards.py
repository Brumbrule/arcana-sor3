#!/usr/bin/env python3
"""Test27: common long card names in the healer's native shop.
Only the name/price display loader changes; no original ROM is bundled.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-cards'))
import build_field_cards as f
from build_field_cards import b,Asm,off,read,u16,u24,sha,width,word
INPUT='e25007ab4c092884b5428c35d18f46d0d686cd6803031916681beb272ab5a10c'
FIXTURE_INPUT='edaff4ff53b85f74391221350970de234cd44bf9c62fac5b33f2bce88b008e38'
# Restore the three diagnostic contents only when the exact Test26 fixture is selected.
FIXTURE=((0x988ACF,81,7),(0x988ADB,86,1),(0x988AC3,85,4))
ENTRY=0x83DFD9; HOOK=0x83DFE8; END=0x83E026
PREV=0x83DFAE; NEXT=0x83DFC6; DESC=0x83E026; BUY=0x83E060
CHOICES=0x83E044; PRICES=0x83E050; BUF=0x15AF; QTY=0x16DB
ROOT4=0x88E033; ROOT3=0x88E081
# The seventh native shop ID overlaps the first price word (5); preserve it,
# including the original seven-entry stock order and existing prices.
IDS=(1,2,3,4,6,7,5)


def loader():
    a=Asm()
    # Match the native DB convention: push 80,83, pull 83, finally pull 80.
    a.put(0xf4,0x8083,2);a.emit(0xab)
    a.put(0xae,0x103f,2);a.put(0xa0,6,2);a.put(0xbd,0x09a3,2)
    a.branch(0xf0,'setup');a.put(0xa0,4,2)
    a.label('setup');a.emit(0x18);a.put(0x69,CHOICES&65535,2);a.put(0x85,0,1)
    # Native page offsets 0 or 8. Y steps backward over the actual 4 or 3
    # entries. Fetch price first, then recover ID from the doubled index.
    a.label('row');a.put(0xb1,0,1);a.emit(0x0a,0xaa)
    a.put(0xbd,PRICES&65535,2);a.put(0x99,QTY,2);a.emit(0x8a,0x4a)
    a.put(0x22,f.FAR_LOOKUP,3);a.emit(0x48,0x98,0x0a,0xaa,0x68)
    a.put(0x9d,BUF,2);a.lda(0x85);a.put(0x9d,BUF+2,2)
    a.emit(0x88,0x88);a.branch(0x10,'row');a.emit(0xab,0x6b)
    return a.done()


def validate_root(rom,start,n):
    # The native roots already dereference a far pointer ($14); the price is
    # on a separate line and uses the existing formatter ($11).
    root=read(rom,start,9+17*n+1) # 5 prefix bytes, n rows, 5 suffix bytes
    assert root[:5]==b'\x10'+u24(0x88CCBA)+b'\x1c'
    for i in range(n):
        y=6+27*i; p=5+17*i
        assert root[p:p+17]==(bytes([1,6,y,0x14])+u24(BUF+4*i)+
                              bytes([1,10,y+13,0x11,4])+u24(QTY+2*i)+b'GP')
    assert root[-5:]==b'\x10'+u24(0x88CCE3)+b'\0'
    return root


def build(prior):
    assert len(prior)==0x200000 and sha(prior) in (INPUT,FIXTURE_INPUT),'Select exact private Test26 (either variant)'
    fixture=sha(prior)==FIXTURE_INPUT
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    if fixture:
        for a,old_id,new_id in FIXTURE:
            change(a,u16(0)+u16(new_id),u16(2)+u16(old_id),'Restore normal Test26 chest contents')
        normalized=bytearray(out);p=off(0x80FFDC);normalized[p:p+4]=b'\xff\xff\0\0';chk=sum(normalized)&65535
        normalized[p:p+4]=u16(chk^65535)+u16(chk)
        assert sha(normalized)==INPUT
    assert read(prior,f.FAR_LOOKUP,len(f.far_lookup()))==f.far_lookup()
    assert read(prior,b.LOOKUP,len(b.lookup()))==b.lookup()
    assert read(prior,b.TABLE,len(b.catalogue(prior)))==b.catalogue(prior)
    assert read(prior,ENTRY,HOOK-ENTRY)==bytes.fromhex('9c2900a90f008d3900a907008d8318')
    assert read(prior,HOOK,END-HOOK)==bytes.fromhex('f48380abac3f10b9a309186944e08500a00600980aaab1004809000b8d0242a905009db115a938f0186d16429daf15680aaabd50e099db16888810d7ab6b')
    assert tuple(word(prior,CHOICES+2*i) for i in range(7))==IDS
    prices=[word(prior,PRICES+2*i) for i in IDS]
    assert prices==[10,10,10,10,30,350,100]
    code=loader();assert len(code)<=END-HOOK,(len(code),END-HOOK)
    change(HOOK,read(prior,HOOK,len(code)),code,'Shared bounded name lookup; no multiplication; skip fourth row on final page')
    root4=validate_root(prior,ROOT4,4);root3=validate_root(prior,ROOT3,3)
    assert ROOT4+len(root4)==ROOT3 and ROOT3+len(root3)==0x88E0BE
    # Native card shop roots, previous/next dispatch and aliases stay unchanged.
    for a,d in ((0x83C041,ENTRY),(0x83C070,PREV-0x800000),(0x83C085,NEXT-0x800000),(0x83C048,ROOT4),(0x83C077,ROOT4-0x800000),(0x83C08C,ROOT3-0x800000),(0x83C056,DESC),(0x83C0B8,BUY)):
        assert read(prior,a,3)==u24(d) and read(out,a,3)==u24(d),(hex(a),hex(d))
    # Conservative native speaking window line budget; names start at X=6;
    # 4-digit price formatter and GP on their own line at X=10.
    maxwidth=max(width(prior,b.NAMES[i].encode('latin1')) for i in IDS)
    assert maxwidth+6<=104
    assert max(width(prior,(f'{p:4d}GP').encode()) for p in prices)+10<=104
    # Leave all original shop screens, cursor, selection, descriptions,
    # purchase/GP logic, field/battle/acquisition and legacy catalogue intact.
    for a,n in ((ROOT4,len(root4)+len(root3)),(PREV,HOOK-PREV),(DESC,0xaa),
                (0x83C02B,0x105),(0x83E729,0x11),(0x83E317,0x100),
                (0x88CFBF,0x61),(0x85F038,0x59),(0x85FC00,0x1a0),
                (0x8796D2,0x57),(0x88CA97,153),(0x87A866,12),
                (0x87A932,0x26),(0x87F647,24),(0x88E75F,19),
                (0x81D9D0,0x30)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert sum(out)&65535==chk and len(out)==len(prior)
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=0,loader_bytes=len(code),old_loader_bytes=END-HOOK,max_name_width=maxwidth,prices=prices,restored_fixture=fixture)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    out,report=build(src.read_bytes());dest.write_bytes(out);print(report)
