#!/usr/bin/env python3
"""Test26: shared card names in chest-acquisition success and refusal messages.
Requires exact private Test25; optional early-chest diagnostic scenario.
No source ROM or original message data bundled.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-cards'))
import build_field_cards as f
from build_field_cards import b,Asm,off,read,u16,u24,sha,width,word
INPUT='5f365df67f966fe954ecc6a9c7227a0d32256cd3aba3a89edc642d8e644e0395'
ENTRY=0x87A866; LOADER=0x87A932; LOADER_END=0x87A958
SUCCESS_JUMP=0x87A86F; OLD_SUCCESS=0x87A900; SUCCESS=0x87F647
OLD_ROOT=0x888FEE; FULL_ROOT=0x889016; ROOT=0x88E75F; BUF=0x15AF
# Diagnostic only: first-floor existing chest content fields, unchanged locations.
# Open (13,22) south and (13,26) north before (23,30) south.
FIXTURE=((0x988ACF,81,7),(0x988ADB,86,1),(0x988AC3,85,4))

def loader():
    a=Asm();a.emit(0x48);a.put(0x22,f.FAR_LOOKUP,3)
    a.put(0x8d,BUF,2);a.lda(0x85);a.put(0x8d,BUF+2,2)
    a.emit(0x68,0x60)
    return a.done()

def success(prior):
    # Reuse actual SFX/tracker calls and parser setup; item acquisition stays intact.
    old=read(prior,OLD_SUCCESS,23)
    assert old[:11]==bytes.fromhex('a90a0022479c8022d28598')
    assert old[11:]==bytes.fromhex('a9ee8f8500a90800850280de')
    return old[:11]+b'\xa9'+u16(ROOT&65535)+b'\x85\0\xa9'+u16(ROOT>>16)+b'\x85\x02\x4c\xf5\xa8'

def scripts(prior):
    old=read(prior,OLD_ROOT,19);full=read(prior,FULL_ROOT,54)
    # Derive original texts only from local user input; same prefix and closing punctuation.
    assert old[:4]==b'\x10'+u24(0x888F9F) and old[11:15]==b'\x10'+u24(BUF)
    assert full[:17]==old[:17] and old[-2:]==b'\x7f\0' and full[-2:]==old[-2:]
    assert old[9]==0x20 and old[10]==0x22
    def converted(s):
        x=bytearray(s);x[9]=13;x[11]=0x14;return bytes(x)
    return converted(old),converted(full)

def build(prior,fixture=False):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test25'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    assert read(prior,f.FAR_LOOKUP,len(f.far_lookup()))==f.far_lookup()
    assert read(prior,b.TABLE,len(b.catalogue(prior)))==b.catalogue(prior)
    assert read(prior,ENTRY,12)==bytes.fromhex('8a2032a920d4a9f0584c00a9') and read(prior,SUCCESS_JUMP,3)==b'\x4c\x00\xa9'
    assert read(prior,LOADER,LOADER_END-LOADER)==bytes.fromhex('48a20b0022398a80a500aaa00000e220bf38f08599af15c900f004c8e880f1c22020b0a96860')
    code=loader();assert LOADER+len(code)<=LOADER_END
    change(LOADER,read(prior,LOADER,len(code)),code,'Shared lookup instead of fixed-name copy; preserve ID')
    helper=success(prior);assert SUCCESS+len(helper)<=0x87F680
    change(SUCCESS,b'\xff'*len(helper),helper,'Card-only success path, native sound and tracker')
    change(SUCCESS_JUMP+1,u16(OLD_SUCCESS&65535),u16(SUCCESS&65535),'Route only successful card acquisition')
    msg,full=scripts(prior);assert ROOT+len(msg)<=0x88E800
    change(ROOT,b'\xff'*len(msg),msg,'Card-only discovery message')
    change(FULL_ROOT+9,b' ',b'\r','Full-card message starts name on its own line')
    change(FULL_ROOT+11,b'\x10',b'\x14','Full-card message reads shared far pointer')
    assert read(out,FULL_ROOT,len(full))==full
    # Name now occupies its own line in both contexts. Validate complete rendered
    # prefix/name/suffix against conservative native message geometry (4 lines).
    maxwidth=0
    for name in b.NAMES:
        for script in (msg,full):
            expanded=script[4:11]+name.encode('latin1')+script[15:-2]
            lines=expanded.split(b'\r')
            assert len(lines)<=4 and all(width(prior,l)<=138 for l in lines)
            maxwidth=max(maxwidth,*(width(prior,l) for l in lines))
    # Other chest types, insertion routines, card menus, shop and old catalogue unchanged.
    for a,n in ((0x87A872,0x5b),(OLD_SUCCESS,23),(0x87A917,23),
                (0x87A958,0x7c),(0x87A9D4,0x44),(OLD_ROOT,19),
                (0x889001,21),(0x88904C,54),(0x85F038,0x59),
                (0x85FC00,0x1a0),(0x8796D2,0x57),(0x88CA97,153),
                (0x83DFEB,0x3b),(0x81D9D0,0x30)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    if fixture:
        for a,old_id,new_id in FIXTURE:
            change(a,u16(2)+u16(old_id),u16(0)+u16(new_id),'Temporary early-dungeon chest contents')
    else:
        assert read(out,0x988AA3,122)==read(prior,0x988AA3,122)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert sum(out)&65535==chk and len(out)==len(prior)
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=len(helper)+len(msg),loader_bytes=len(code),max_line_width=maxwidth,fixture=fixture)

if __name__=='__main__':
    args=sys.argv[1:];fixture='--fixture' in args
    src,dest=map(Path,[a for a in args if a!='--fixture']);assert src.resolve()!=dest.resolve()
    out,report=build(src.read_bytes(),fixture);dest.write_bytes(out);print(report)
