#!/usr/bin/env python3
"""Test27b — wrap shared card names for the actual 72-pixel healer column.
Private exact Test27 input. No game ROM/assets bundled.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-cards'))
import build_shop_cards as old
from build_shop_cards import b,f,Asm,off,read,u16,u24,sha,width,word,IDS,ENTRY,HOOK,END,PREV,NEXT,DESC,BUY,CHOICES,PRICES,QTY,BUF,ROOT4,ROOT3
INPUT='6e282fadd3dbff32c8d5b5660510c1fa0e11259ed6ef39ddb8a23989987f2cfd'
HELPER=0x83F920
SPLITS=0x83F9C0
RENDER=0x83F9D0
CURSOR=0x83E729
ROW2=ROOT3
STRIDE=32
SCRIPT_PTR=BUF+2*STRIDE
NAME_X=6
PRICE_X=10
RIGHT=72 # native transfer descriptor: 9 tiles
NAME_Y=(6,60)
PRICE_Y=(34,88)
SEPARATOR_Y=47
DASHES=b'-'*11

def names(rom):
    result=[]
    for i in range(b.COUNT):
        p=off(0x850000|word(rom,b.TABLE+i*2))
        n=rom[p:rom.index(0,p)]
        assert len(n)<STRIDE
        assert n==b.NAMES[i].encode('latin1')
        if width(rom,n)<=RIGHT-NAME_X:
            split=0xffff; lines=[n]
        else:
            ss=[j for j,c in enumerate(n) if c==32 and
                max(width(rom,n[:j]),width(rom,n[j+1:]))<=RIGHT-NAME_X]
            assert ss,('name needs another layout',n)
            split=ss[-1];lines=[n[:split],n[split+1:]]
        assert b' '.join(lines)==n
        result.append((n,split,lines))
    return result

def row(i):
    return (bytes([1,NAME_X,NAME_Y[i],0x10])+u24(BUF+STRIDE*i)+
            bytes([1,PRICE_X,PRICE_Y[i],0x11,4])+u24(QTY+2*i)+b'GP')

def root(count=2):
    # The native text interpreter has only one return slot. Do not nest the
    # row/number subroutine calls inside another text subscript.
    r=b'\x10'+u24(0x88CCBA)+bytes([0x1c,2,NAME_X])
    if count==2:
        r+=bytes([1,3,SEPARATOR_Y,6,0x0e])+DASHES+b'\x06\x0d'
    r+=row(0)
    if count==2:r+=row(1)
    return r+b'\x10'+u24(0x88CCE3)+b'\0'

def renderer():
    # Consume exactly the same four event bytes as the original setup
    # (ignored root pointer, then text context). Pass the selected root to
    # the original far parser entry, with its normal calling convention.
    a=Asm();a.put(0x22,0x809B07,3);a.put(0x22,0x809AF8,3);a.put(0x22,0x809AF8,3)
    a.emit(0x48);a.put(0xad,SCRIPT_PTR,2);a.put(0x85,0,1)
    a.put(0xad,SCRIPT_PTR+2,2);a.put(0x85,2,1);a.emit(0x68)
    a.put(0x5c,0x80A688,3);return a.done()

def loader():
    a=Asm()
    a.put(0xf4,0x8083,2);a.emit(0xab)
    a.put(0xae,0x103f,2);a.put(0xbd,0x09a3,2)
    a.emit(0x18);a.put(0x69,CHOICES&65535,2);a.put(0x85,0,1)
    # The last page has one slot: select the one-row root and
    # begin at Y=0 instead of Y=2. Absolute selection stays native.
    a.put(0xad,0,2);a.cmp((CHOICES&65535)+12);a.branch(0xf0,'last')
    a.put(0xa0,2,2);a.lda(ROOT4&65535);a.branch(0x80,'pointer')
    a.label('last');a.put(0xa0,0,2);a.lda(ROOT3&65535)
    a.label('pointer');a.put(0x8d,SCRIPT_PTR,2);a.lda(0x88);a.put(0x8d,SCRIPT_PTR+2,2)
    a.label('row');a.emit(0x98,0x48) # save stock-row byte offset
    a.put(0xb1,0,1);a.emit(0x0a,0xaa)
    a.put(0xbd,PRICES&65535,2);a.put(0x99,QTY,2)
    a.put(0xbd,SPLITS&65535,2);a.emit(0x48,0x8a,0x4a)
    a.put(0x22,f.FAR_LOOKUP,3);a.emit(0xaa,0x68,0x85,2,0x8a,0x18,0x65,2,0x85,2)
    # X is the canonical bank-85 source; DP2 is the selected split address.
    # Convert saved row 0/2 into scratch offset 0/32. A becomes 8-bit,
    # indexes stay 16-bit. No new persistent RAM: existing display scratch.
    a.emit(0x68,0x48,0x0a,0x0a,0x0a,0x0a,0xa8,0xe2,0x20)
    a.label('copy');a.put(0xbf,0x850000,3);a.put(0xe4,2,1);a.branch(0xd0,'store');a.put(0xa9,13,1)
    a.label('store');a.put(0x99,BUF,2);a.emit(0xe8,0xc8);a.put(0xc9,0,1);a.branch(0xd0,'copy')
    a.emit(0xc2,0x20,0x68,0xa8,0x88,0x88);a.branch(0x10,'row')
    a.emit(0xab,0x6b)
    return a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test27'
    out=bytearray(prior);edits=[]
    def change(a,before,after,why):
        assert len(before)==len(after) and read(out,a,len(before))==before,(hex(a),why)
        q=off(a);out[q:q+len(after)]=after;edits.append((hex(a),len(after),why))
    assert read(prior,HOOK,len(old.loader()))==old.loader()
    assert read(prior,b.TABLE,len(b.catalogue(prior)))==b.catalogue(prior)
    assert read(prior,f.FAR_LOOKUP,len(f.far_lookup()))==f.far_lookup()
    assert read(prior,0x83E760,7)==bytes.fromhex('43 04 01 09 0e 00 00')
    assert PRICE_Y[-1]+14<=14*8
    assert 3+width(prior,DASHES)<=RIGHT
    assert all(PRICE_X+width(prior,(f'{p:4d}GP').encode())<=RIGHT for p in (10,30,100,350,9999))
    layout=names(prior)
    code=loader();assert HELPER+len(code)<=SPLITS
    table=b''.join(u16(s) for _,s,_ in layout)
    change(HELPER,b'\xff'*len(code),code,'Healer-only shared name copy and wrap')
    change(SPLITS,b'\xff'*len(table),table,'Per-ID split offsets; no duplicated name strings')
    render=renderer();assert SPLITS+len(table)<=RENDER
    change(RENDER,b'\xff'*len(render),render,'Select native text root without nested parser calls')
    change(HOOK,read(prior,HOOK,4),b'\x5c'+u24(HELPER),'Jump from native loader to wrapping helper')
    for a,before,after in [(0x83DFB6,8,4),(0x83DFBC,3,1),(0x83DFCE,8,4)]:
        change(a,u16(before),u16(after),'Native two-row page step and previous last row')
    orig=read(prior,CURSOR,17)
    assert orig==bytes.fromhex('01 04 04 04 00 5f 20 06 5f 3b 06 5f 56 06 5f 71 06')
    cfg=bytes.fromhex('01 02 04 07 00 5f 2e 06 5f 64 06')
    change(CURSOR,orig[:len(cfg)],cfg,'Two cursor rows; underline second name line; native width')
    r1=old.validate_root(prior,ROOT4,4);r2=old.validate_root(prior,ROOT3,3)
    r=root(2);s=root(1);assert len(r)<=len(r1) and len(s)<=len(r2)
    change(ROOT4,r1[:len(r)],r,'Two-card root, direct name and number calls')
    change(ROOT3,r2[:len(s)],s,'One-card final root without separator or second price')
    for a in (0x83C045,0x83C074,0x83C089):
        before=read(prior,a,3);assert before in (u24(0x80A0AC),u24(0x00A0AC))
        change(a,before,u24(RENDER if before[2]&0x80 else RENDER&0x7fffff),'Healer-only event parser setup')
    # Original portrait transfer, cleanup and payment events remain intact;
    # purchase/GP/description routines and generic input checker unchanged.
    for a,n in ((0x83E317,0x1e1),(DESC,0xaa),(0x83C02B,0x1a),(0x83C048,0x2c),(0x83C077,0x12),(0x83C08C,3),
                (0x83C08F,0xa1),(0x83E760,0x84),(0x85FC00,0x1a0),
                (0x8796D2,0x57),(0x85F038,0x59),(0x88CCE3,0x1c)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old_header=read(out,0x80FFDC,4)
    out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old_header
    change(0x80FFDC,old_header,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=len(code)+len(table)+len(render),helper=len(code),table=len(table),renderer=len(render),root_bytes=len(r),second_bytes=len(s),line_widths=[[width(prior,l) for l in ls] for _,_,ls in layout])

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
