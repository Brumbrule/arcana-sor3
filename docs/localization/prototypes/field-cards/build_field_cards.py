#!/usr/bin/env python3
"""Test25: shared variable-length card names in field inventory and preview.
Requires exact private Test24b. No original ROM content is bundled.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'battle-cards'))
import build_battle_cards as b
from build_battle_cards import Asm,off,read,u16,u24,sha,width,word
INPUT='db1944a40fedf86e58408bce19a247db3b3310ddc5b6061b5ac5ec539cdf42f9'
ENTRY=0x8796D2; HOOK=0x8796E6; END=0x879729
ROOT=0x88CA97; ROOT_LEN=153; HEADER_LEN=32; ROW_LEN=15
FAR_LOOKUP=b.LOOKUP+len(b.lookup()); NAME_X=20; COUNT_X=114; RIGHT_EDGE=144
ROWS=8; STRIDE=22; BUF=0x15AF; INV=0x13A9; QTY=0x16DB
# All seven native caller pairs use two aliases of the same physical code/root.
CALLERS=(0x8192EB,0x81939A,0x8193DF,0x819457,0x81946F,0x81948B,0x8194B8)
ROOT_REFS=(0x8192FE,0x8193A1,0x8193E6,0x81945E,0x819476,0x819492,0x8194BF)

def far_lookup():
    # The validated battle lookup returns RTS; adapt its calling convention
    # once for other banks. Preserve the existing battle entry and data.
    return b'\x20'+u16(b.LOOKUP&65535)+b'\x6b'

def loader():
    # Native first pass still fills all eight count words. Only the name
    # pass changes; each old 22-byte row scratch record holds one far ptr.
    a=Asm();a.put(0xa2,0,2);a.put(0xa0,0,2)
    a.label('row');a.emit(0xda);a.put(0xbd,INV,2);a.put(0x29,0xff,2)
    a.put(0x22,FAR_LOOKUP,3);a.put(0x99,BUF,2);a.lda(0x85);a.put(0x99,BUF+2,2)
    a.emit(0xfa,0xe8,0xe8,0x98,0x18);a.put(0x69,STRIDE,2);a.emit(0xa8)
    a.put(0xe0,ROWS*2,2);a.branch(0xd0,'row');a.lda(0);a.emit(0x6b)
    return a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test24b'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    assert read(prior,b.LOOKUP,len(b.lookup()))==b.lookup()
    assert read(prior,b.TABLE,len(b.catalogue(prior)))==b.catalogue(prior)
    assert FAR_LOOKUP+len(far_lookup())<=b.TABLE
    change(FAR_LOOKUP,b'\xff'*len(far_lookup()),far_lookup(),'Shared card pointer lookup far-call adapter')
    code=loader();assert HOOK+len(code)<=END
    assert read(prior,ENTRY,HOOK-ENTRY)==bytes.fromhex('a20000bda9132900ffeb9ddb16e8e8e01000d0ef')
    assert read(prior,HOOK,END-HOOK)==bytes.fromhex('a20000dabda91329ff00a20b0022398a80a500fada488a4aa2160022398a80a400fae220bf38f08599af15c8e8bf38f085d0f199af15c220fae8e8e01000f002d0c16b')
    change(HOOK,read(prior,HOOK,len(code)),code,'Replace legacy name copy in place; keep native quantity pass')
    # Native top window: 8 rows, discard command and underline positions
    # intact. Modify only two bytes per row in the existing root, so both
    # bank aliases and all callers automatically see the same renderer.
    assert read(prior,ROOT,9)==bytes.fromhex('060d0c011404030e1c')
    assert read(prior,ROOT+ROOT_LEN-1,1)==b'\0'
    for i in range(ROWS):
        row=ROOT+HEADER_LEN+i*ROW_LEN;name=BUF+i*STRIDE;qty=QTY+i*2
        assert read(prior,row,ROW_LEN)==b'\x02\x14\x10'+u24(name)+b'\x08\x56*\x11\x00'+u24(qty)+b'\r'
        change(row+2,b'\x10',b'\x14','Use far pointer in native card row')
        change(row+7,b'\x56',bytes([COUNT_X]),'One aligned quantity column, same as battle')
    # Verify both high/low aliases at every preview/open/redraw call site.
    for a in CALLERS:
        assert read(prior,a-1,1)==b'\x07' and read(prior,a,3) in (u24(ENTRY),u24(ENTRY-0x800000))
        assert read(out,a-1,4)==read(prior,a-1,4)
    for a in ROOT_REFS:
        assert read(prior,a,3) in (u24(ROOT),u24(ROOT-0x800000))
        assert read(out,a,3)==read(prior,a,3)
    # Native acquisition caps each stack at 9. Native digit formatting and
    # empty-slot *0 behavior are preserved, not reimplemented.
    assert read(prior,0x87A9EB,3)==bytes.fromhex('c90009')
    max_qty=max(width(prior,('*'+str(n)).encode()) for n in range(10))
    assert COUNT_X+max_qty<=RIGHT_EDGE
    names=[]
    for i in range(b.COUNT):
        p=off(0x850000|word(prior,b.TABLE+2*i));n=prior[p:prior.index(0,p)]
        assert n==b.NAMES[i].encode('latin1') and NAME_X+width(prior,n)+4<=COUNT_X
        names.append(width(prior,n))
    # Old card table deliberately retained for shop/acquisition. No combat,
    # scroll/selection, description or discard code changes.
    for a,n in ((0x85F038,0x59),(b.LOOKUP,len(b.lookup())),(b.TABLE,len(b.catalogue(prior))),(0x85F5F2,0x40e),(b.ROOT,77),(0x85FE00,0xa0),(b.MESSAGE,31),(0x879729,0x150),(0x879BD3,0x25),(0x879DCF,0x26),(0x879F16,0x2d),(0x87A9D4,0x40),(0x8793E0,0x290),(0x87A932,0x26),(0x83DFEB,0x3b)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=len(far_lookup()),replaced_name_pass=len(code),unreclaimed_name_pass_bytes=END-HOOK-len(code),max_name_width=max(names),max_quantity_width=max_qty)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    result,report=build(src.read_bytes());dest.write_bytes(result);print(report)
