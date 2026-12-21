#!/usr/bin/env python3
"""Test16: private diagnostic item barter layout, exact Test15b input."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-items'))
import build_shop_items as items
from build_shop_items import Asm,off,read,u16,u24,sha,width,word,event_ptr,canonical,TABLE,COUNT,DASH,EMPTY
import build_shop_trade as trade
TEST15B='30aeaa7ab96958f1967cce8303525513c9ce93437d0dc7f2efbf034c4c23e05f'
# Item trade uses the first 6 old indirect-pointer slots at $15AF.
# Retain the first three for names and use two now-obsolete slots for separators.
NAME_BUF=0x15AF; SEP_BUF=0x15BB; ROOT=0x88C8E0
NAME_LOADER=0x83F820; SEP_LOADER=0x83F850; SUCCESS_LOADER=0x83F8A0
NAME_X=12; SEP_X=3; NAME_Y=(9,37,65); SEP_Y=(31,59)
ROWS=3; CURSOR=trade.CURSOR; SUCCESS=trade.SUCCESS; RESTORE=0x83D9A3

def name_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa)
    a.put(0x99,NAME_BUF,2);a.lda(0x88);a.put(0x99,NAME_BUF+2,2)
    a.put(0x4c,0xD88E,2);return a.done()

def sep_loader():
    a=Asm();a.emit(0x8a,0x4a,0x3a,0x85,0x00)
    for i in range(2):
        if i:a.emit(0xe6,0x00)
        a.put(0xad,0x1883,2);a.emit(0xc5,0x00);a.branch(0x90,f'empty{i}')
        a.lda(DASH&65535);a.branch(0x80,f'save{i}');a.label(f'empty{i}');a.lda(EMPTY&65535);a.label(f'save{i}')
        a.put(0x8d,SEP_BUF+4*i,2);a.lda(0x88);a.put(0x8d,SEP_BUF+4*i+2,2)
    a.lda(ROOT&65535);a.put(0x4c,0xD89C,2);return a.done()

def success_loader():
    a=Asm();canonical(a)
    a.put(0x8d,NAME_BUF,2);a.lda(0x88);a.put(0x8d,NAME_BUF+2,2)
    # Resume untouched native inventory replacement, with old item already
    # priced and new stock ID and absolute slot still in original scratch.
    a.put(0x4c,0xD74B,2);return a.done()

def root():
    r=bytearray(b'\x10'+u24(0x88CCBA)+b'\x1c')
    for i,y in enumerate(SEP_Y):r.extend(b'\x01'+bytes([SEP_X,y])+b'\x14'+u24(SEP_BUF+4*i))
    r.extend(b'\x06\x0d\x02'+bytes([NAME_X]))
    for i,y in enumerate(NAME_Y):r.extend(b'\x01'+bytes([NAME_X,y])+b'\x14'+u24(NAME_BUF+4*i))
    r.extend(b'\x10'+u24(0x88CD36)+b'\0');return bytes(r)

def build(prior):
    if len(prior)!=0x200000 or sha(prior)!=TEST15B:raise ValueError('Exact validated Test15b required')
    r=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(r,a,len(old))==old,(hex(a),why,read(r,a,len(old)).hex(),old.hex())
        r[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    def jump(a,old,target,why):change(a,old,b'\x4c'+u16(target&65535),why)
    for a,data,next_a,why in [(NAME_LOADER,name_loader(),SEP_LOADER,'Item barter canonical name loader'),(SEP_LOADER,sep_loader(),SUCCESS_LOADER,'Conditional gray separators in two old pointer slots'),(SUCCESS_LOADER,success_loader(),0x83F900,'Item barter canonical success name'),(ROOT,root(),0x88C9F4,'Three two-line item trade rows; native footer')]:
        assert a+len(data)<=next_a,(hex(a),len(data),hex(next_a));write(a,data,why)
    jump(0x83D878,b'\x09\x00\x14',NAME_LOADER,'Replace fixed item name lookup only')
    change(0x83D895,u16(24),u16(12),'Three trade rows, six original pointer records reduced to three')
    jump(0x83D899,b'\xa9\xbe\xe0',SEP_LOADER,'Write separator pointers and new text root; keep native footer')
    for a in (0x83D822,0x83D83A):change(a,u16(12),u16(6),'Three-slot item trade page step')
    change(0x83D828,u16(5),u16(2),'Previous trade page last row')
    assert read(prior,CURSOR,14)==bytes.fromhex('01 03 04 03 00 80 31 01 80 4d 01 80 69 01')
    for a in (0x83C595,0x83C64C,0x83C684):change(a,event_ptr(0x83E6F5),event_ptr(CURSOR),'Reuse validated three-row trade cursor')
    for a in (0x83C650,0x83C688):change(a,event_ptr(0x83D9CE),event_ptr(RESTORE),'Reuse validated absolute candidate index/row/page restoration')
    # Test15b's explicit yellow reset at item trade entry is now gray;
    # success still intentionally uses the independently existing yellow reset.
    assert read(prior,0x83F806,10)==bytes.fromhex('07 40 a1 00 8e 95 0d 02 02 00')
    change(0x83F80A,b'\x8e',b'\x90','Native equipment gray palette at item barter entry')
    assert read(r,0x83C6B6,10)==bytes.fromhex('07 40 a1 00 8e 95 0d 02 02 00')
    jump(0x83D734,b'\x09\x00\x14',SUCCESS_LOADER,'After native price arithmetic, replace fixed success-text copying')
    change(0x83C6C4,event_ptr(0x88DE5E),event_ptr(SUCCESS),'Reuse shared two-line traded-away success script')
    # Geometry: same row heights/cursor/footer as verified equipment barter.
    for i in range(COUNT):
        p=off(0x880000|word(prior,TABLE+2*i));label=prior[p:prior.index(b'\0',p)]
        lines=label.split(b'\r');assert len(lines)<=2 and all(NAME_X+width(prior,l)<=126 for l in lines)
    assert SEP_X+width(prior,b'-'*20)<=126 and NAME_Y[-1]+14+11<106
    for y,next_y,sep in zip(NAME_Y,NAME_Y[1:],SEP_Y):assert y+14+11<sep+4<next_y
    # No edits to native selected-item description, value or stock replacement.
    for a,n in [(0x83D6D0,0x64),(0x83D74B,11),(0x83D945,0x55),(0x83DA3A,0x37),(0x83D9A3,0x2b),(0x88C520,len(trade.success())),(0x88CD36,0x23),(0x88C2D8,72),(0x88C880,83)]:assert read(r,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old=read(r,0x80FFDC,4);r[p:p+4]=b'\xff\xff\0\0';chk=sum(r)&65535;r[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(r)==len(prior) and sum(r)&65535==chk
    return bytes(r),dict(sha256=sha(r),edits=edits,extra_rom=sum(n for a,n,_ in edits if a in (NAME_LOADER,SEP_LOADER,SUCCESS_LOADER,ROOT)))

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();r,rep=build(src.read_bytes());dst.write_bytes(r);print(rep)
