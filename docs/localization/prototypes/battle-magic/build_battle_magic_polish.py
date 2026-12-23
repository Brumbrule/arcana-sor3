#!/usr/bin/env python3
"""Test20b: repair battle pagination, restore the text origin, and add a divider.
Requires the exact private Test20 image. No original ROM content is bundled.
"""
from pathlib import Path
import sys
import build_battle_magic as b
from build_battle_magic import Asm,off,read,u16,u24,sha,width,word,BUF,STRIDE,TABLE,COUNT,X,Y,REFS

INPUT='34e490329278f3908caf077f0b4b1336af091cd0e3a94320689204bee8da49c9'
ARROWS=0x87FE1F
LOADER=0x87FE74
ROOT=0x888398
ROOT_LIMIT=0x8883EA
OLD_ROOT=b.ROOT
EMPTY=0x88C4AA
MESSAGE=0x88FFB0
SEP_X=12
SEP_Y=28
DASHES=20

def arrows(p):
    # Native dispatch: 0 both, 1 right only, 2 left only, 3 neither.
    # Preserve bounded page probes and absolute selection from Test20.
    a=Asm();a.put(0xae,b.ACTOR,2);a.put(0xbd,b.CUR,2);a.cmp(b.SLOTS);a.branch(0xb0,'none');a.put(0x29,0x001e,2)
    a.cmp(30);a.branch(0xf0,'no_right');a.emit(0x1a,0x1a);a.put(0x20,p&65535,2);a.branch(0xf0,'no_right')
    a.lda(1);a.branch(0x80,'left_check')
    a.label('no_right');a.lda(3)
    a.label('left_check');a.emit(0x48);a.put(0xbd,b.CUR,2);a.put(0x29,0x001e,2);a.branch(0xf0,'return')
    a.emit(0x3a,0x3a);a.put(0x20,p&65535,2);a.branch(0xf0,'return')
    a.emit(0x68);a.cmp(1);a.branch(0xf0,'both');a.lda(2);a.emit(0x6b)
    a.label('both');a.lda(0);a.emit(0x6b)
    a.label('return');a.emit(0x68,0x6b)
    a.label('none');a.lda(3);a.emit(0x6b)
    return a.done()

def root():
    base=b.root()
    # Draw conditional divider before the rows. The name origin is local to
    # this script: opcode 02 changes both the current and CR-reset X.
    return (base[:9]+b'\x01'+bytes([SEP_X,SEP_Y])+b'\x14'+u24(BUF+8)
            +base[9:-1]+b'\x02\x00\x00')

def dash():
    # Match the existing gray palette, shortened to stay inside the arrows.
    return b'\x06\x0e'+b'-'*DASHES+b'\x00'

def loader(rom):
    old=b.loader(b.START)
    assert old[-1]==0x6b
    # X is the second row's validated ID*2 at this point; first row's
    # catalogue pointer equals entry zero if empty/invalid.
    a=Asm();a.emit(0x8a);a.branch(0xf0,'empty')
    a.put(0xad,BUF+4,2);a.cmp(word(rom,TABLE));a.branch(0xf0,'empty')
    a.lda((ROOT+len(root()))&65535);a.branch(0x80,'save')
    a.label('empty');a.lda(EMPTY&65535)
    a.label('save');a.put(0x8d,BUF+8,2);a.lda(ROOT>>16);a.put(0x8d,BUF+10,2);a.emit(0x6b)
    return old[:-1]+a.done()

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact Test20 image'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    old=b.arrows(b.START);new=arrows(b.START)
    change(ARROWS,old,new,'Correct all four native page-arrow states')
    old=b.loader(b.START);new=loader(prior)
    assert LOADER+len(new)<=b.LIMIT
    change(LOADER,old+b'\xff'*(len(new)-len(old)),new,'Set conditional gray separator pointer')
    s=root()+dash();assert ROOT+len(s)<=ROOT_LIMIT
    assert u24(ROOT) not in prior and u24(ROOT-0x800000) not in prior
    assert SEP_X+width(prior,b'-'*DASHES)<=134
    assert Y[0]+25<SEP_Y+4<Y[1]
    change(ROOT,b'\xff'*len(s),s,'Draw divider, two entries, restore CR origin')
    for a in REFS['root']:
        change(a,u24(OLD_ROOT),u24(ROOT),'Battle menu initial and redraw root')
    # Reclaim the obsolete renderer and extend Test19's announcement (the
    # original bytes are derived from the exact private input, not bundled).
    old=b.root();assert read(prior,OLD_ROOT,len(old))==old
    change(OLD_ROOT,old,b'\xff'*len(old),'Reclaim obsolete Test20 renderer')
    original=read(prior,MESSAGE,38)
    assert original[:4]==b'\x10'+u24(0x888F9F) and original[-2:]==b'\x7f\x00'
    new=original[:4]+b'\x02\x00'+original[4:]
    change(MESSAGE,original+b'\xff\xff',new,'Explicit zero origin after native announcement setup')
    # Native spell selection, targeting, use checks, spell effects, names,
    # encounter thresholds and all field/shop menu routines stay unchanged.
    for a,n in ((0x87BE9E,0x54),(0x8789C2,0x3b),(0x85EA4C,0x3c9),(TABLE,b.TABLE_LIMIT-TABLE),
                (b.START,len(b.probe())+len(b.navigation(b.START)))):
        assert read(out,a,n)==read(prior,a,n)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,root_bytes=len(root()),dash_bytes=len(dash()),loader_bytes=len(loader(prior)))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
