#!/usr/bin/env python3
"""Test14: equipment barter long names; exact, private, validated Test13 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-sell-page'))
import build_shop_sell as sell
from build_shop_sell import Asm,off,read,u16,u24,sha,width,word,name,COUNT,NAME_TABLE,event_ptr,canonical
TEST13='6a4d866673923914c7985fb3351ab3fd779354b4b9edb892b614a65e3baac87c'
OWNER_X=1; NAME_X=36
NAME_Y=(9,37,65); SEP_Y=(31,59)
OWNER_BUF=0x15AF; NAME_BUF=0x15EF; SEP_BUF=0x15FB
NAME_LOADER=0x83F560; SEP_LOADER=0x83F590; SUCCESS_LOADER=0x83F600; CURSOR=0x83F630
ROOT=0x88C4B0; SUCCESS=0x88C520
ROWS=3

def name_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa)
    a.put(0x99,NAME_BUF,2);a.lda(0x88);a.put(0x99,NAME_BUF+2,2)
    a.put(0x4c,0xD7D0,2);return a.done()

def sep_loader():
    a=Asm()
    # X is the byte index immediately after the 3 visible slots.
    # count >= X/2-1 means a second entry; >= X/2 means a third.
    # $00 is original scratch immediately overwritten by the root pointer.
    a.emit(0x8a,0x4a,0x3a,0x85,0x00)
    for i in range(2):
        if i:a.emit(0xe6,0x00)
        a.put(0xad,0x1883,2);a.emit(0xc5,0x00);a.branch(0x90,f'empty{i}')
        a.lda(sell.DASH&0xffff);a.branch(0x80,f'save{i}');a.label(f'empty{i}');a.lda(sell.EMPTY&0xffff);a.label(f'save{i}')
        a.put(0x8d,SEP_BUF+4*i,2);a.lda(0x88);a.put(0x8d,SEP_BUF+4*i+2,2)
    a.lda(ROOT&0xffff);a.put(0x4c,0xD80C,2);return a.done()

def success_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa)
    a.put(0x8d,OWNER_BUF,2);a.lda(0x88);a.put(0x8d,OWNER_BUF+2,2)
    # Original equipped-slot cleanup and replacement begin here. The old
    # name-copy JSR was display-only; the offer uses the old equipment ID.
    a.put(0x4c,0xD687,2);return a.done()

def root():
    r=bytearray(b'\x10'+u24(0x88CCBA)+b'\x1c')
    for i,y in enumerate(SEP_Y):r.extend(b'\x01\x03'+bytes([y])+b'\x14'+u24(SEP_BUF+4*i))
    r.extend(b'\x06\x0d\x02'+bytes([NAME_X]))
    for i,y in enumerate(NAME_Y):
        r.extend(b'\x01'+bytes([OWNER_X,y])+b'\x14'+u24(OWNER_BUF+4*i))
        r.extend(b'\x01'+bytes([NAME_X,y])+b'\x14'+u24(NAME_BUF+4*i))
    r.extend(b'\x10'+u24(0x88CD36)+b'\0');return bytes(r)

def success():
    return b'\x10'+u24(0x88CCBA)+b'\x02\x04\x01\x04\x06Traded:\r\x06\x0e\x14'+u24(OWNER_BUF)+b'\x06\x0d\x7f\0'

def build(prior):
    if len(prior)!=0x200000 or sha(prior)!=TEST13:raise ValueError('Exact validated Test13 input required')
    r=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(r,a,len(old))==old,(hex(a),why,read(r,a,len(old)).hex(),old.hex())
        r[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    def jump(a,old,target,why):change(a,old,b'\x4c'+u16(target&65535),why)
    # Improve owner/name gap without making the already 90px names wrap
    # or changing the validated separators, cursor or column origin.
    old=sell.root(prior);new=bytearray(old)
    for y in sell.NAME_Y:
        pattern=b'\x01'+bytes([sell.OWNER_X,y])+b'\x14'; hits=[i for i in range(len(old)) if old[i:i+4]==pattern]
        assert len(hits)==1;new[hits[0]+1]=OWNER_X
    change(sell.ROOT,old,bytes(new),'Revente: espace entre propriétaire et nom (owner x=1)')
    for a,data,next_a,why in [(NAME_LOADER,name_loader(),SEP_LOADER,'Canonical equipment trade name'),(SEP_LOADER,sep_loader(),SUCCESS_LOADER,'Trade separator pointers in unused row records'),(SUCCESS_LOADER,success_loader(),CURSOR,'Canonical traded-away equipment name')]:
        assert a+len(data)<=next_a;write(a,data,why)
    jump(0x83D7BD,b'\x8d\x02\x42',NAME_LOADER,'Trade-list fixed name lookup only')
    change(0x83D805,u16(24),u16(12),'Three equipment trade rows')
    jump(0x83D809,b'\xa9\x03\xdf',SEP_LOADER,'Load separators and new text root; native footer remains')
    for a in (0x83D75E,0x83D776):change(a,u16(12),u16(6),'Three-slot trade page step')
    change(0x83D764,u16(5),u16(2),'Previous trade page last row')
    change(0x83D9AC,b'\x06',b'\x03','Restore absolute candidate: divide by three')
    change(0x83D9BF,u16(0x0C00),u16(0x0600),'Restore candidate page offset: multiply by six')
    cfg=bytes([1,3,4,3,0])+b''.join(bytes([0x80,y,1]) for y in (0x31,0x4d,0x69))
    write(CURSOR,cfg,'Three two-line trade rows')
    for a in (0x83C2EE,0x83C3B2,0x83C3E6):change(a,event_ptr(0x83E6DE),event_ptr(CURSOR),'Equipment-only trade cursor')
    jump(0x83D670,b'\x09\x00\x11',SUCCESS_LOADER,'Trade success display only; no pricing or cleanup changes')
    for a,data,next_a,why in [(ROOT,root(),SUCCESS,'Trade list, owner, names, native footer'),(SUCCESS,success(),0x88C560,'Full traded-away name success')]:
        assert a+len(data)<=next_a;write(a,data,why)
    change(0x83C427,event_ptr(0x88DE5E),event_ptr(SUCCESS),'Equipment-only traded success event')
    owners=[read(prior,0x85D625+8*i,8).split(b'\0')[0].rstrip(b' ') for i in range(10)]
    assert max(OWNER_X+width(prior,b) for b in owners)<=NAME_X-3
    for i in range(COUNT):
        lines=name(prior,i).split(b'\r');assert len(lines)<=2 and all(NAME_X+width(prior,l)<=126 for l in lines)
    assert NAME_Y[-1]+14+11<106
    for y,next_y,sep in zip(NAME_Y,NAME_Y[1:],SEP_Y):assert y+14+11<sep+4<next_y
    p=off(0x80FFDC);old=read(r,0x80FFDC,4);r[p:p+4]=b'\xff\xff\0\0';chk=sum(r)&65535;r[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(r)==len(prior) and sum(r)&65535==chk
    return bytes(r),dict(sha256=sha(r),edits=edits,extra_rom=sum(n for a,n,_ in edits if a in (NAME_LOADER,SEP_LOADER,SUCCESS_LOADER,CURSOR,ROOT,SUCCESS)))

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();r,rep=build(src.read_bytes());dst.write_bytes(r);print(rep)
