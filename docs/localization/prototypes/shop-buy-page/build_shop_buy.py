#!/usr/bin/env python3
"""Test12: isolated equipment-buy list, two rows per page. Private Test11 input."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'chest-full-name'))
from build_chest_full import Asm,off,u16,u24,sha,width,COUNT,NAME_TABLE,read,word,name
TEST11='0ee26885d73626301f4adc7e65be6eda0002dca8177479ae095cf7925e71464e'
LOADER=0x83F400
CURSOR=0x83F440
RESTORE=0x83F450
SCRIPT=0x88C2D8
OLD_CURSOR=0x83E6CD
OLD_RESTORE=0x83DA71
SHOP_TABLE=0x83D2DB
SHOP_SIZES=0x83D2D1
PRICES=0x85DE86
ROWS=2
NAME_X=20
PRICE_X=62
NAME_Y=(6,60)
PRICE_Y=(34,88)
# Event script pointers use original slow-bank encoding; native long reads
# and text parser use the mapped fast bank like the baseline.
def event_ptr(a):return u24(a&0x7fffff)
def loader():
    a=Asm()
    a.emit(0x98,0x0a,0xaa,0xda) # TYA; ASL; TAX; PHX (row pointer offset)
    a.emit(0xb1,0x00) # LDA ($00),Y, current stock ID from native table
    a.cmp(COUNT);a.branch(0x90,'valid')
    a.lda(0)
    a.label('valid');a.emit(0x0a,0xaa)
    a.put(0xbf,NAME_TABLE,3)
    a.emit(0xfa)
    a.put(0x9d,0x15AF,2)
    a.lda(0x88);a.put(0x9d,0x15B1,2)
    a.put(0x4c,0xD282,2) # Original pricing and iteration; no new DP writes
    return a.done()
def root():
    out=bytearray(b'\x10'+u24(0x88CCBA)+b'\x1c\x02'+bytes([NAME_X]))
    for i,(y,py) in enumerate(zip(NAME_Y,PRICE_Y)):
        out.extend(b'\x01'+bytes([NAME_X,y])+b'\x14'+u24(0x15AF+4*i))
        out.extend(b'\x01'+bytes([PRICE_X,py])+b'\x11\x04'+u24(0x16DB+2*i)+b'GP')
    out.extend(b'\x10'+u24(0x88CCE3)+b'\0')
    return bytes(out)

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==TEST11
    out=bytearray(prior);edits=[];copies=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new
        edits.append((a,len(new),why))
    def write(a,data,why):
        change(a,b'\xff'*len(data),data,why)
    # Copy native cursor and event helper rather than modifying shared item
    # shop routines. Two rows, same original first and third cursor entries.
    old=read(prior,OLD_CURSOR,17)
    assert old==bytes.fromhex('01 04 04 04 00 80 20 05 80 3b 05 80 56 05 80 71 05')
    cfg=bytes([1,2,4,2,0])+old[5:8]+old[11:14]
    write(CURSOR,cfg,'Equipment-buy cursor data (two rows)')
    # Clone native event helper then change just the page/local row masks.
    old=read(prior,OLD_RESTORE,30)
    assert old[14:17]==b'\x29\xfc\xff' and old[23:26]==b'\x29\x03\0'
    write(RESTORE,old,'Copy private native return helper')
    copies.append((RESTORE,OLD_RESTORE,len(old)))
    change(RESTORE+15,b'\xfc',b'\xfe','Page base: even index')
    change(RESTORE+24,b'\x03',b'\x01','Local row: index mod 2')
    for a in (0x83C19E,0x83C246,0x83C2BB):
        change(a,event_ptr(OLD_CURSOR),event_ptr(CURSOR),'Equipment-only cursor setup')
    for a in (0x83C24A,0x83C2BF):
        change(a,event_ptr(OLD_RESTORE),event_ptr(RESTORE),'Equipment-only return after payment/cancel')
    # Trade cancel returns to payment menu after redraw; this helper is
    # referenced only by the equipment trade event, not item trade.
    for a,old,new in [(0x83DA07,b'\x03',b'\x01'),(0x83DA33,b'\xfc',b'\xfe')]:
        change(a,old,new,'Equipment trade-cancel row/page masks')
    change(0x83DA15,b'\xbf'+u24(OLD_CURSOR+5),b'\xbf'+u24(CURSOR+5),'Trade cancel cursor X')
    change(0x83DA22,b'\xbf'+u24(OLD_CURSOR+6),b'\xbf'+u24(CURSOR+6),'Trade cancel cursor Y')
    change(0x83D21D,b'\x08\0',b'\x04\0','Previous page: two stock words')
    change(0x83D223,b'\x03\0',b'\x01\0','Previous page: last row index 1')
    change(0x83D235,b'\x08\0',b'\x04\0','Next page: two stock words')
    change(0x83D290,b'\x08\0',b'\x04\0','Pointer/price loader stops after two rows')
    assert read(prior,0x83D267,27)==bytes.fromhex('98 0a aa b1 00 09 00 11 8d 02 42 a9 05 00 9d b1 15 a9 7d d6 18 6d 16 42 9d af 15')
    change(0x83D267,b'\x98\x0a\xaa',b'\x4c'+u16(LOADER&0xffff),'Replace fixed name lookup only')
    code=loader();assert LOADER+len(code)<=CURSOR
    write(LOADER,code,'Load canonical pointer; original price loop unchanged')
    script=root();write(SCRIPT,script,'Two two-line names and independent price lines')
    change(0x83D296,u16(0xDF61),u16(SCRIPT&0xffff),'Equipment buy list root')
    change(0x83D29B,u16(0x08),u16(SCRIPT>>16),'Equipment buy list bank')
    # Same names, stock and prices across all five chapters.
    catalogue=[]
    for ch in range(5):
        n=word(prior,SHOP_SIZES+ch*2);base=0x830000|word(prior,SHOP_TABLE+ch*2)
        assert n%ROWS==0 and 0<n<=20
        for i in range(n):
            ident=word(prior,base+2*i);assert 0<ident<COUNT
            lines=name(prior,ident).split(b'\r')
            price=word(prior,PRICES+ident*2)
            assert len(lines)<=2 and all(NAME_X+width(prior,l)<=124 for l in lines)
            assert PRICE_X+width(prior,str(price).encode()+b'GP')<=124
            catalogue.append((ch,i,ident,price))
    # No changes to the success/full/broke transaction or item/trade/sell scripts.
    p=off(0x80FFDC);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff;out[p:p+4]=u16(check^0xffff)+u16(check)
    edits.append((0x80FFDC,4,'Header checksum'))
    assert sum(out)&0xffff==check and len(out)==len(prior)
    return bytes(out),dict(sha256=sha(out),stock_entries=len(catalogue),new_loader=len(code),root_bytes=len(script),changes=edits,copies=copies)
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
