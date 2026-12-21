#!/usr/bin/env python3
"""Test17, field item inventory only; private incremental patch."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-items'))
from build_shop_items import Asm,off,read,u16,u24,sha,width,word,TABLE,COUNT
INPUT='d2af3cbb1eb955827c5c39ad1e71a262a2aa49d8c0398c82ab064a981f7b9830'
HOOK=0x87A15F; LOADER=0x87FBA8; ROOT=0x88C911
ROWS=4; PAGES=6; STRIDE=22; BUF=0x15AF; INV=0x13B9
DASH=0x88C490; EMPTY=0x88C4AA; PAGETABLE=0x87A065
ROOT_REFS=(0x81952B,0x819658,0x819671,0x8196A5,0x819714)
MULT_REFS=(0x879791,0x879BF8,0x879E36,0x879E54,0x87A460)
# Native item list header (arrows and Discard); same screen and controls.
HEADER=bytes.fromhex('06 0d 0c 01 14 04 03 0e 1c')+b'<     >'+bytes.fromhex('08 50')+b'Discard\r'
X=20; Y=(18,46,74,102); SEP_Y=(40,68,96)
def loader():
    a=Asm();a.put(0x20,0xA059,2);a.put(0xa0,0,2)
    a.label('row');a.emit(0xda);a.put(0xbd,INV,2);a.put(0x29,0xff,2)
    a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0);a.label('valid')
    a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x99,BUF+4,2)
    a.lda(0x88);a.put(0x99,BUF+6,2);a.lda(0);a.put(0x99,BUF+2,2)
    a.emit(0xfa)
    # Gray separator when both adjacent slots are occupied. Never read beyond
    # the last row of the page, including physical slot 23.
    a.put(0xc0,STRIDE*(ROWS-1),2);a.branch(0xf0,'empty')
    for addr in (INV,INV+2):
        a.put(0xbd,addr,2);a.put(0x29,0xff,2);a.branch(0xf0,'empty')
        a.cmp(COUNT);a.branch(0xb0,'empty')
    a.lda(DASH&65535);a.branch(0x80,'save')
    a.label('empty');a.lda(EMPTY&65535);a.label('save')
    a.put(0x99,BUF+8,2);a.lda(0x88);a.put(0x99,BUF+10,2)
    a.emit(0xe8,0xe8,0x98,0x18);a.put(0x69,STRIDE,2);a.emit(0xa8)
    a.put(0xc0,STRIDE*ROWS,2);a.branch(0xd0,'row');a.emit(0x6b)
    return a.done()
def root():
    out=bytearray(HEADER)
    for i,y in enumerate(SEP_Y):
        out.extend(b'\x01\x04'+bytes([y])+b'\x14'+u24(BUF+i*STRIDE+8))
    # Each call returns before the next, keeping native one-slot script stack.
    # CR resets to the same X on wrapped canonical names.
    out.extend(b'\x02'+bytes([X]))
    for i,y in enumerate(Y):
        p=BUF+i*STRIDE
        out.extend(b'\x01'+bytes([X,y])+b'\x10'+u24(p)+b'\x14'+u24(p+4))
    return bytes(out)+b'\0'
def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why,read(out,a,len(old)).hex(),old.hex())
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    # This hack caps item acquisition at 24 words; native menu's six pages
    # are retained, but four rows now cover exactly the allowed capacity.
    assert read(prior,0x83D5BE,3)==b'\xe0\x30\x00'
    assert read(prior,0x87AA27,3)==b'\xe0\x30\x00'
    change(PAGETABLE,b''.join(u16(i*8) for i in range(PAGES)),b''.join(u16(i*ROWS) for i in range(PAGES)),'Field-only page offsets; shared field item use target lookup')
    for a in MULT_REFS:
        prefix=read(prior,a,6);assert prefix in (bytes.fromhex('ad b9 11 a2 08 00'),bytes.fromhex('ad bb 11 a2 08 00'))
        change(a+4,b'\x08',b'\x04','Field item description, discard, sort (both pages), occupancy')
    # Special item #17 discard protection originally used hardcoded page
    # cases; use the same actual page table as selection and item retrieval.
    change(0x87A0F0,bytes.fromhex('ad b9 11 f0 0d c9 01 00 f0 05 a9 20 00 d0 03 a9 10 00'),
        b'\xad\xb9\x11\x0a\xaa\xbf'+u24(PAGETABLE)+b'\xea'*9,'Special item discard protection uses actual absolute slot')
    change(0x87941D,b'\xc9\x0a\x00',b'\xc9\x06\x00','Field list navigation stops at row four')
    change(0x879633,bytes([0x2c,0x3a,0x48,0x56]),bytes([0x3a,0x56,0x72,0x8e]),'Native underline at end of two-line row')
    change(0x87A159,b'\xc0\xb0\x00',b'\xc0\x58\x00','Same native item usability colors, four rows')
    change(HOOK,b'\x20\x59\xa0',b'\x4c'+u16(LOADER&65535),'Replace fixed-width name copy with shared long-name pointer')
    code=loader();script=root();assert len(code)<0x100 and len(script)<0x140
    write(LOADER,code,'Field item pointer writer and conditional separators')
    write(ROOT,script,'Field item root, four two-line rows and native header')
    assert read(prior,0x88CB30,len(HEADER))==HEADER
    for a in ROOT_REFS:
        assert read(prior,a-4,8)==b'\x07\xac\xa0\x80'+u24(0x88CB30)+b'\x01'
        # Last two callers use 00/01? assert independently on build.
        change(a,u24(0x88CB30),u24(ROOT),'Field list render and redraw')
    for id in range(COUNT):
        p=off(0x880000|word(prior,TABLE+id*2));lines=prior[p:prior.index(0,p)].split(b'\r')
        assert len(lines)<=2 and all(X+width(prior,l)<=144 for l in lines)
    assert 4+width(prior,b'-'*23)<=144
    assert all(y+25<s+4<ny for y,ny,s in zip(Y,Y[1:],SEP_Y))
    # No extra persistent RAM, no item data/price/use logic edits beyond
    # field slot calculation; spell/cardless combat lookup unchanged.
    assert read(out,TABLE,0x1dc)==read(prior,TABLE,0x1dc)
    assert read(out,0x878900,0x800)==read(prior,0x878900,0x800)
    assert read(out,0x87AA27,3)==read(prior,0x87AA27,3)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,loader_bytes=len(code),root_bytes=len(script))
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
