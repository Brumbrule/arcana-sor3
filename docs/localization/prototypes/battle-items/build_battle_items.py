#!/usr/bin/env python3
"""Test21: consume the existing item catalogue in the battle Item menu.
Only patch the user's exact private Test20b. No original ROM content bundled.
"""
from pathlib import Path
import sys
ROOTDIR=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOTDIR/'battle-magic'))
from build_battle_magic import Asm,off,read,u16,u24,sha,width,word,BUF,STRIDE,ACTOR,CUR,KEY,X,Y
import build_battle_magic_polish as polish

INPUT='ddd1866c191428e106b050092e03864b394596b9ff4b02f0fdceb88157918758'
TABLE=0x88C600;COUNT=18;SLOTS=24;INV=0x13B9;FLAGS=0x05F026
ROOT=polish.ROOT;CURSOR=0x87FE65;SEP=ROOT+len(polish.root());EMPTY=polish.EMPTY
PROBE=0x87F6DE;NAV=0x87F700;ARROWS=0x87FA94;LOADER=0x87FC7A
GUARD=0x87F5D9;INIT=0x87F497;ANNOUNCE=0x87F4A4
MESSAGE=0x88FFD8;OLD_MESSAGE=0x8889AE;MESSAGE_LEN=0x22
ANNOUNCE_REFS=(0x85F1D2,0x85F257,0x85F2AC,0x85F2D5)
REFS={'init':(0x859960,), 'arrows':(0x859967,0x85998c),
      'loader':(0x859975,0x85999a),'root':(0x85997c,0x8599a1),
      'nav':(0x859985,), 'cursor':(0x8599a8,), 'guard':(0x8599cc,)}
OLD={'init':0x878856,'arrows':0x878797,'loader':0x878944,'root':0x88846C,
     'nav':0x87867D,'cursor':0x878800,'guard':0x8789FC}

def probe():
    # A absolute slot -> valid ID or zero. Preserve X/Y; test zero AFTER PLX.
    a=Asm();a.cmp(SLOTS);a.branch(0xb0,'empty');a.emit(0xda,0x0a,0xaa)
    a.put(0xbd,INV,2);a.put(0x29,255,2);a.emit(0xfa)
    a.cmp(COUNT);a.branch(0xb0,'empty');a.cmp(0);a.emit(0x60)
    a.label('empty');a.lda(0);a.emit(0x60)
    return a.done()

def nav():
    # Absolute native battle slot. Two entries per page, preserve row when possible.
    a=Asm();a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'none')
    a.put(0xad,KEY,2);a.put(0x89,0x0c00,2);a.branch(0xd0,'vertical')
    a.put(0x89,0x0200,2);a.branch(0xd0,'left');a.put(0x89,0x0100,2);a.branch(0xd0,'right')
    a.label('none');a.lda(0);a.emit(0x6b)
    a.label('vertical');a.put(0xbd,CUR,2);a.put(0x49,1,2);a.emit(0x48);a.put(0x20,PROBE&65535,2)
    a.branch(0xf0,'skip');a.emit(0x68);a.put(0x9d,CUR,2);a.branch(0x80,'none')
    a.label('skip');a.emit(0x68);a.branch(0x80,'none')
    a.label('left');a.put(0xbd,CUR,2);a.cmp(2);a.branch(0x90,'none');a.emit(0x3a,0x3a);a.branch(0x80,'page')
    a.label('right');a.put(0xbd,CUR,2);a.cmp(SLOTS-2);a.branch(0xb0,'none');a.emit(0x1a,0x1a)
    a.label('page');a.emit(0x48);a.put(0x29,0x001e,2);a.put(0x20,PROBE&65535,2);a.branch(0xf0,'skip')
    a.emit(0x68,0x48);a.put(0x20,PROBE&65535,2);a.branch(0xd0,'choose');a.emit(0x68);a.put(0x29,0x001e,2);a.emit(0x48)
    a.label('choose');a.emit(0x68);a.put(0x9d,CUR,2);a.lda(1);a.emit(0x6b)
    return a.done()

def arrows():
    a=Asm();a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'none');a.put(0x29,0x001e,2)
    a.cmp(SLOTS-2);a.branch(0xf0,'no_right');a.emit(0x1a,0x1a);a.put(0x20,PROBE&65535,2);a.branch(0xf0,'no_right')
    a.lda(1);a.branch(0x80,'left_check')
    a.label('no_right');a.lda(3)
    a.label('left_check');a.emit(0x48);a.put(0xbd,CUR,2);a.put(0x29,0x001e,2);a.branch(0xf0,'return')
    a.emit(0x3a,0x3a);a.put(0x20,PROBE&65535,2);a.branch(0xf0,'return')
    a.emit(0x68);a.cmp(1);a.branch(0xf0,'both');a.lda(2);a.emit(0x6b)
    a.label('both');a.lda(0);a.emit(0x6b)
    a.label('return');a.emit(0x68,0x6b)
    a.label('none');a.lda(3);a.emit(0x6b)
    return a.done()

def loader(rom):
    # Same 24-byte record layout as accepted Magic renderer; native item flags.
    a=Asm();a.put(0xa0,0,2)
    a.label('row');a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'empty')
    a.put(0x29,0x001e,2);a.put(0xc0,0,2);a.branch(0xf0,'first');a.emit(0x1a)
    a.label('first');a.put(0x20,PROBE&65535,2);a.branch(0x80,'colour')
    a.label('empty');a.lda(0)
    a.label('colour');a.emit(0xaa);a.put(0xbf,FLAGS,3);a.put(0x89,2,2);a.branch(0xf0,'grey');a.lda(0x0d06);a.branch(0x80,'save')
    a.label('grey');a.lda(0x0e06)
    a.label('save');a.put(0x99,BUF,2);a.lda(0);a.put(0x99,BUF+2,2)
    a.emit(0x8a,0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x99,BUF+4,2);a.lda(TABLE>>16);a.put(0x99,BUF+6,2)
    a.emit(0x98,0x18);a.put(0x69,STRIDE,2);a.emit(0xa8);a.put(0xc0,2*STRIDE,2);a.branch(0xd0,'row')
    a.emit(0x8a);a.branch(0xf0,'no_sep')
    a.put(0xad,BUF+4,2);a.cmp(word(rom,TABLE));a.branch(0xf0,'no_sep')
    a.lda(SEP&65535);a.branch(0x80,'save_sep')
    a.label('no_sep');a.lda(EMPTY&65535)
    a.label('save_sep');a.put(0x8d,BUF+8,2);a.lda(0x88);a.put(0x8d,BUF+10,2);a.emit(0x6b)
    return a.done()

def initial():
    # Original event test returns 1 for an empty slot, 0 for an available item.
    a=Asm();a.put(0x20,PROBE&65535,2);a.branch(0xf0,'empty');a.lda(0);a.emit(0x6b)
    a.label('empty');a.lda(1);a.emit(0x6b);return a.done()

def guard():
    # Same native item usability bit, but do not consult flag table out of bounds.
    a=Asm();a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.put(0x20,PROBE&65535,2);a.branch(0xf0,'no')
    a.emit(0xaa);a.put(0xbf,FLAGS,3);a.put(0x89,2,2);a.branch(0xf0,'no')
    a.lda(1);a.emit(0x6b)
    a.label('no');a.lda(0);a.emit(0x6b);return a.done()

def announcement():
    # Event has already selected the item ID ($18C3). Four specific announcement
    # callers use this pointer; later result routines load their actor normally.
    a=Asm();a.put(0xad,0x18c3,2);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0)
    a.label('valid');a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x8d,0x1581,2)
    a.lda(0x88);a.put(0x8d,0x1583,2);a.emit(0x6b);return a.done()

def message(rom):
    old=read(rom,OLD_MESSAGE,MESSAGE_LEN)
    assert old[14:18]==b'\x10\x81\x15\x00' and old[-1]==0
    return old[:14]+b'\x02\x00\x14'+old[15:]

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test20b'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why,read(out,a,len(old)).hex(),old.hex())
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    def write(a,data,limit,why):
        assert a+len(data)<=limit,(hex(a),len(data),hex(limit))
        change(a,b'\xff'*len(data),data,why)
    pieces=[(PROBE,probe(),NAV,'Bounded item slot reader'),(NAV,nav(),0x87F780,'Two-item page navigation'),
            (ARROWS,arrows(),0x87FB40,'Native directional triangle state'),(LOADER,loader(prior),0x87FD00,'Shared Magic renderer records and item palette'),
            (GUARD,guard(),0x87F600,'Bounded selected-item use check'),(INIT,initial(),ANNOUNCE,'Empty-inventory event check'),
            (ANNOUNCE,announcement(),0x87F500,'Shared item name pointer for use announcement')]
    for a,data,lim,why in pieces:write(a,data,lim,why)
    addrs=dict(init=INIT,arrows=ARROWS,loader=LOADER,root=ROOT,nav=NAV,cursor=CURSOR,guard=GUARD)
    for k,locations in REFS.items():
        for a in locations:
            assert read(out,a-1,1)==(b'\x80' if k=='root' else b'\x07')
            change(a,u24(OLD[k]),u24(addrs[k]),'Battle Item event '+k)
    msg=message(prior);write(MESSAGE,msg,0x890000,'Native use announcement with indirect name and reset X')
    for a in ANNOUNCE_REFS:
        assert read(prior,a-1,1)==b'\x07' and read(prior,a+3,4)==b'\x07\xac\xa0\x80'
        change(a,u24(0x87BE5A),u24(ANNOUNCE),'Item announcement name pointer only')
        change(a+7,u24(OLD_MESSAGE),u24(MESSAGE),'Item announcement script only')
    for i in range(COUNT):
        p=off(0x880000|word(prior,TABLE+2*i));name=prior[p:prior.index(0,p)]
        assert len(name.split(b'\r'))<=2 and all(X+width(prior,l)<=134 for l in name.split(b'\r'))
        assert all(width(prior,l)<=144 for l in name.split(b'\r'))
    assert read(out,ROOT,len(polish.root())+len(polish.dash()))==read(prior,ROOT,len(polish.root())+len(polish.dash()))
    # Native deletion, compaction, item flags, effect scripts, and capacity stay untouched.
    for a,n in ((0x878A24,12),(0x879F44,0x30),(FLAGS,COUNT),(0x87AA18,0x22),
                (TABLE,0x1dc),(0x87FD80,0x180),(0x85F2F1,0x40),(0x8789FC,0x28)):
        assert read(out,a,n)==read(prior,a,n)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,code_bytes=sum(len(v) for _,v,_,_ in pieces),script_bytes=len(msg))
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
