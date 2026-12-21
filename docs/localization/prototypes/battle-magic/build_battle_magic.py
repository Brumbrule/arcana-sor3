#!/usr/bin/env python3
"""Test20: two-row battle magic menu, retaining native absolute spell indexes.
Requires exact private Test19b; no ROM or native game assets included.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-magic'))
from build_field_magic import Asm,off,read,u16,u24,sha,width,word,TABLE,COUNT,TABLE_LIMIT,BUF,STRIDE,SPELLS
INPUT='863c4dbccb7fcfb712a3b0720f617d4ec30f29945dc51b2be901129c4928824e'
START=0x87FD80; LIMIT=0x87FF00; ROOT=0x88FFD6
ACTOR=0x103F; CUR=0x09C7; MEMBER=0x09EB; KEY=0x29
ROWS=2; SLOTS=32; X=12; Y=(6,34)
REFS={'loader':(0x859B55,0x859B7A),'nav':(0x859B65,), 'arrows':(0x859B47,0x859B6C), 'cursor':(0x859B88,), 'root':(0x859B5C,0x859B81)}
OLD={'loader':0x87886F,'nav':0x878521,'arrows':0x87863B,'cursor':0x878800,'root':0x888446}

def probe():
    # A = absolute index. Return valid low-byte spell ID or zero; preserve X/Y.
    a=Asm();a.cmp(SLOTS);a.branch(0xb0,'empty');a.emit(0xda,0x0a,0x48)
    a.put(0xae,ACTOR,2);a.put(0xbd,MEMBER,2);a.cmp(4);a.branch(0xb0,'bad_actor')
    a.emit(0x0a,0xaa);a.put(0xbf,0x87A572,3);a.put(0x85,0,1)
    a.emit(0x68,0x18);a.put(0x65,0,1);a.emit(0xaa);a.put(0xbd,SPELLS,2);a.put(0x29,255,2)
    a.emit(0xfa);a.cmp(COUNT);a.branch(0xb0,'empty');a.cmp(0);a.emit(0x60)
    a.label('bad_actor');a.emit(0x68,0xfa);a.label('empty');a.lda(0);a.emit(0x60)
    return a.done()

def navigation(p):
    a=Asm();a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'none')
    a.put(0xad,KEY,2);a.put(0x89,0x0c00,2);a.branch(0xd0,'vertical')
    a.put(0x89,0x0200,2);a.branch(0xd0,'left');a.put(0x89,0x0100,2);a.branch(0xd0,'right')
    a.label('none');a.lda(0);a.emit(0x6b)
    a.label('vertical');a.put(0xbd,CUR,2);a.put(0x49,1,2);a.emit(0x48);a.put(0x20,p&65535,2)
    a.branch(0xf0,'skip');a.emit(0x68);a.put(0x9d,CUR,2);a.branch(0x80,'none')
    a.label('skip');a.emit(0x68);a.branch(0x80,'none')
    a.label('left');a.put(0xbd,CUR,2);a.cmp(2);a.branch(0x90,'none');a.emit(0x3a,0x3a);a.branch(0x80,'page')
    a.label('right');a.put(0xbd,CUR,2);a.cmp(30);a.branch(0xb0,'none');a.emit(0x1a,0x1a)
    a.label('page');a.emit(0x48);a.put(0x29,0x001e,2);a.put(0x20,p&65535,2);a.branch(0xf0,'skip')
    a.emit(0x68,0x48);a.put(0x20,p&65535,2);a.branch(0xd0,'choose');a.emit(0x68);a.put(0x29,0x001e,2);a.emit(0x48)
    a.label('choose');a.emit(0x68);a.put(0x9d,CUR,2);a.lda(1);a.emit(0x6b)
    return a.done()

def arrows(p):
    # Native event dispatch 0=no arrows, 1=left, 2=both, 3=right.
    a=Asm();a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'none');a.put(0x29,0x001e,2)
    a.cmp(30);a.branch(0xf0,'no_right');a.emit(0x1a,0x1a);a.put(0x20,p&65535,2);a.branch(0xf0,'no_right')
    a.lda(3);a.branch(0x80,'left_check')
    a.label('no_right');a.lda(0)
    a.label('left_check');a.emit(0x48);a.put(0xbd,CUR,2);a.put(0x29,0x001e,2);a.branch(0xf0,'return')
    a.emit(0x3a,0x3a);a.put(0x20,p&65535,2);a.branch(0xf0,'return')
    a.emit(0x68);a.cmp(3);a.branch(0xf0,'both');a.lda(1);a.emit(0x6b)
    a.label('both');a.lda(2);a.emit(0x6b)
    a.label('return');a.emit(0x68,0x6b)
    a.label('none');a.lda(0);a.emit(0x6b)
    return a.done()

def cursor():
    # Row parity selects native row 0 or row 2 coordinates. Native item cursor unchanged.
    a=Asm();a.put(0xac,ACTOR,2);a.put(0xb9,CUR,2);a.put(0x29,1,2);a.emit(0x0a,0x0a,0xaa);a.put(0x4c,0x880b,2);return a.done()

def loader(p):
    # Two 24-byte native scratch records. Palette control and far name pointer.
    a=Asm();a.put(0xa0,0,2)
    a.label('row');a.put(0xae,ACTOR,2);a.put(0xbd,CUR,2);a.cmp(SLOTS);a.branch(0xb0,'empty')
    a.put(0x29,0x001e,2);a.put(0xc0,0,2);a.branch(0xf0,'first');a.emit(0x1a)
    a.label('first');a.put(0x20,p&65535,2);a.branch(0x80,'colour')
    a.label('empty');a.lda(0)
    a.label('colour');a.emit(0xaa);a.put(0xbf,0x85EA4C,3);a.put(0x89,2,2);a.branch(0xf0,'grey');a.lda(0x0d06);a.branch(0x80,'save')
    a.label('grey');a.lda(0x0e06)
    a.label('save');a.put(0x99,BUF,2);a.lda(0);a.put(0x99,BUF+2,2)
    a.emit(0x8a,0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x99,BUF+4,2);a.lda(TABLE>>16);a.put(0x99,BUF+6,2)
    a.emit(0x98,0x18);a.put(0x69,STRIDE,2);a.emit(0xa8);a.put(0xc0,ROWS*STRIDE,2);a.branch(0xd0,'row');a.emit(0x6b)
    return a.done()

def root():
    out=bytearray(bytes.fromhex('06 0d 0c 01 00 06 03 0e 1c'))
    out.extend(b'\x02'+bytes([X]))
    for i,y in enumerate(Y):
        p=BUF+i*STRIDE
        out.extend(b'\x01'+bytes([X,y])+b'\x10'+u24(p)+b'\x14'+u24(p+4))
    return bytes(out)+b'\0'

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact Test19b image'
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(new)]=new;edits.append((hex(a),len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    blocks={'probe':probe(),'nav':navigation(START),'arrows':arrows(START),'cursor':cursor(),'loader':loader(START)}
    addrs={};pos=START
    for k,data in blocks.items():
        addrs[k]=pos;assert pos+len(data)<=LIMIT;write(pos,data,k);pos+=len(data)
    addrs['root']=ROOT;s=root();assert ROOT+len(s)<=0x890000;write(ROOT,s,'two-row battle spell display')
    for k,locations in REFS.items():
        for a in locations:
            assert read(out,a-1,1)==(b'\x80' if k=='root' else b'\x07')
            change(a,u24(OLD[k]),u24(addrs[k]),'battle spell event '+k)
    for ident in range(COUNT):
        ptr=0x890000|word(prior,TABLE+ident*2);assert TABLE+2*COUNT<=ptr<TABLE_LIMIT
        q=off(ptr);name=prior[q:prior.index(0,q,off(TABLE_LIMIT))];lines=name.split(b'\r')
        assert len(lines)<=2 and all(X+width(prior,l)<=134 for l in lines)
    assert read(out,0x87BE9E,0x54)==read(prior,0x87BE9E,0x54) # native cast-ID path
    assert read(out,0x8789C2,0x3B)==read(prior,0x8789C2,0x3B) # native use guard
    assert read(out,0x85EA4C,0x3C9)==read(prior,0x85EA4C,0x3C9) # spell mechanics
    assert read(out,TABLE,TABLE_LIMIT-TABLE)==read(prior,TABLE,TABLE_LIMIT-TABLE)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\x00\x00';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),addresses=addrs,code_bytes=pos-START,root_bytes=len(s),edits=edits)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    result,report=build(source.read_bytes());dest.write_bytes(result);print(report)
