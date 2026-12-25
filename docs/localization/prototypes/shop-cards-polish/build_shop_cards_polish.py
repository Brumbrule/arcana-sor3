#!/usr/bin/env python3
"""Test27c: fix healer list separator and real direct-page last-row regression.
Private exact Test27b input, no original ROM or game assets shipped.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-cards-wrap'))
import build_shop_cards_wrap as wrap
from build_shop_cards_wrap import off,read,u16,sha,width,word,HELPER,ROOT4,ROOT3
INPUT='ff56cec77c775f655f10c89885168cc722ebf8b8e3b9b3985b797c091159635b'
GRAY=bytes.fromhex('07 40 a1 00 90 95 0d 02 02 00')
YELLOW=bytes.fromhex('07 40 a1 00 8e 95 0d 02 02 00')
# Preserve complete native event commands, including operands.
# Gray on entry; yellow when cancelling/closing and before either failure dialogue.
HOOKS=(
    (0x83C040,bytes.fromhex('07 d9 df 83'),GRAY),
    (0x83C097,bytes.fromhex('07 f9 9c 80 94 e7 83'),YELLOW),
    (0x83C0EC,bytes.fromhex('07 23 e5 83 02 00 07 00'),YELLOW),
    (0x83C10E,bytes.fromhex('07 23 e5 83 02 00 07 00'),YELLOW),
)
EVENTS=0x83F9F0
NEW_DASHES=b'-'*12

def jump(a):return b'\x1a'+u16(a&65535)

def root(count=2):
    if count==1:return wrap.root(1)
    before=bytes([1,3,wrap.SEPARATOR_Y,6,0x0e])+wrap.DASHES
    after=bytes([1,0,wrap.SEPARATOR_Y,6,0x0e])+NEW_DASHES
    assert wrap.root(2).count(before)==1
    return wrap.root(2).replace(before,after)

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test27b'
    out=bytearray(prior);edits=[]
    def change(a,before,after,why):
        assert len(before)==len(after) and read(out,a,len(before))==before,(hex(a),why)
        q=off(a);out[q:q+len(after)]=after;edits.append((hex(a),len(after),why))
    assert read(prior,HELPER,len(wrap.loader()))==wrap.loader()
    # STA $00 stored the choice pointer in *direct page*, which the real
    # game initializes at $1E00. The absolute LDA $0000 read unrelated RAM.
    # Reuse the same 3-byte slot with LDA dp $00 plus NOP, so branch offsets
    # and all following code remain exactly the same.
    assert read(prior,HELPER+0x0e,8)==bytes.fromhex('85 00 ad 00 00 c9 50 e0')
    change(HELPER+0x10,b'\xad\0\0',b'\xa5\0\xea','Use real direct-page choice pointer to select one-card final page')
    assert read(prior,ROOT4,len(wrap.root(2)))==wrap.root(2)
    assert read(prior,ROOT3,len(wrap.root(1)))==wrap.root(1)
    assert width(prior,NEW_DASHES)==wrap.RIGHT==72
    rr=root(2);assert len(rr)==len(wrap.root(2))+1 and ROOT4+len(rr)<=ROOT3
    change(ROOT4,read(prior,ROOT4,len(rr)),rr,'Full native 72-pixel separator at X=0')
    # Exactly the existing equipment/consumable list gray palette, restored
    # to the original healer yellow on every exit and failure path.
    assert read(prior,0x0D9590,2)==b'\x31\x46' and read(prior,0x0D958E,2)==b'\xff\x03'
    assert read(prior,0x83C190,10)==GRAY and read(prior,0x83C72A,10)==GRAY
    where=EVENTS
    for a,command,palette in HOOKS:
        wrapper=palette+command+jump(a+len(command))
        change(where,b'\xff'*len(wrapper),wrapper,'Healer-only native palette command, displaced event, resume')
        change(a,command,jump(where)+command[3:],'Same-bank event jump; continue after full displaced command')
        where+=len(wrapper)
    assert where<0x83FF00
    # Preserve native purchase / description / cursor / movement and all
    # existing other shop paths, canonical names, page-4 root and transfer.
    for a,n in ((wrap.DESC,0xaa),(wrap.CURSOR,17),(wrap.PREV,0x3a),
                (ROOT3,len(root(1))),(0x83E760,0x84),(0x85FC00,0x1a0),
                (0x83C130,0x9e0),(0x8796D2,0x57),(0x85F038,0x59)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);hdr=read(out,0x80FFDC,4)
    out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=hdr
    change(0x80FFDC,hdr,u16(chk^65535)+u16(chk),'Header checksum')
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=where-EVENTS,separator_px=72)
if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
