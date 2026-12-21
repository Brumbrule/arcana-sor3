#!/usr/bin/env python3
"""Test16f: shop text margins and baseline; retain equipment-owner column."""
from pathlib import Path
import sys
from build_uniform_frame import off, read, sha, u16, width, event_ptr
from build_separator_cursor import NEW_EMPTY
base=Path(__file__).resolve().parent.parent
for p in ('shop-items-trade','shop-items','shop-trade-page','shop-sell-page'):
    sys.path.insert(0,str(base/p))
import build_shop_items_trade as it
import build_shop_items as si
import build_shop_trade as et
import build_shop_sell as es
import build_shop_buy as buy

INPUT='fbff8c5faa3907b36eaed34534c7b774c2436b3cf2911ae1d798e810161c0832'
MARGIN=6
OWNER_X=MARGIN
EQUIP_NAME_X=41
PRICE_X=75
TEXT_WIDTH=144
TOP_Y=6
TRADE_Y=(6,34,62)
TRADE_SEP_Y=(28,56)
TRADE_CURSOR_Y=(0x2e,0x4a,0x66)

def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT
    out=bytearray(source);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def root(a,old,pairs,why):
        assert read(source,a,len(old))==old,(hex(a),why)
        new=old
        for before,after in pairs:
            assert new.count(before)==1,(hex(a),before,new.count(before))
            assert len(before)==len(after)
            new=new.replace(before,after,1)
        change(a,old,new,why)
    def xy(x,y):return bytes([1,x,y])
    def cr(x):return bytes([2,x])
    # Buy list (both categories). Original two-row root now calls the
    # gray subscript between rows. Single last page uses a distinct root.
    full=buy.root()
    full=full[:7]+b'\x01\x03\x2f\x10\x90\xc4\x88\x06\x0d'+full[7:]
    for a,old,nrows in [(buy.SCRIPT,full,2),(si.BUY_ONE,si.one_root(),1)]:
        pairs=[(cr(buy.NAME_X),cr(MARGIN))]
        for y,py in zip(buy.NAME_Y[:nrows],buy.PRICE_Y[:nrows]):
            pairs.extend([(xy(buy.NAME_X,y),xy(MARGIN,y)),(xy(buy.PRICE_X,py),xy(PRICE_X,py))])
        root(a,old,pairs,'Common left margin and right-aligned currency')
    # Trade lists: names, separator and red underline move together 3px up.
    # No changes to the footer (Money / Trade Value), selection semantics or pagers.
    for a,old,oldx,newx,owner in [(it.ROOT,it.root(),it.NAME_X,MARGIN,False),(et.ROOT,et.root(),et.NAME_X,EQUIP_NAME_X,True)]:
        pairs=[(cr(oldx),cr(newx))]
        for y,newy in zip(it.SEP_Y,TRADE_SEP_Y):
            pairs.append((xy(3,y),xy(3,newy)))
        for y,newy in zip(it.NAME_Y,TRADE_Y):
            pairs.append((xy(oldx,y),xy(newx,newy)))
            if owner:pairs.append((xy(et.OWNER_X,y),xy(OWNER_X,newy)))
        root(a,old,pairs,'Trade top baseline and common left margin')
    cursor=read(source,et.CURSOR,14)
    assert cursor==bytes.fromhex('01 03 04 03 00 80 31 01 80 4d 01 80 69 01')
    new=bytearray(cursor)
    for i,y in enumerate(TRADE_CURSOR_Y):new[6+i*3]=y
    change(et.CURSOR,cursor,bytes(new),'Move every shared trade selection underline 3px up')
    # All six callers still share the same cursor table.
    for a in (0x83C2EE,0x83C3B2,0x83C3E6,0x83C595,0x83C64C,0x83C684):
        assert read(source,a,3)==event_ptr(et.CURSOR)
    # Sale: reserve existing y=6 pager header (names start one text line later).
    # Common margins. Owner column same in both equipment trade and sale.
    old=es.root(source)
    for y in es.NAME_Y:
        old=old.replace(xy(es.OWNER_X,y),xy(et.OWNER_X,y),1)
    pairs=[(cr(es.NAME_X),cr(EQUIP_NAME_X))]
    for y in es.NAME_Y:pairs.extend([(xy(et.OWNER_X,y),xy(OWNER_X,y)),(xy(es.NAME_X,y),xy(EQUIP_NAME_X,y))])
    root(es.ROOT,old,pairs,'Equipment sale owner and name columns match trade')
    pairs=[(cr(si.SELL_X),cr(MARGIN))]+[(xy(si.SELL_X,y),xy(MARGIN,y)) for y in si.SELL_Y]
    root(si.SELL_ROOT,si.sale_root(),pairs,'Item sale uses common left margin')
    # Numeric opcode 11 04 uses five slots, including leading blank glyph 60.
    # All ten digits and that blank have identical width (9px), currency 17px.
    assert {width(source,bytes([d])) for d in b'0123456789`'}=={9}
    assert width(source,b'GP')==17
    assert PRICE_X+5*9+17==137<TEXT_WIDTH
    for a,n in [(0x88CCE3,29),(0x88CD00,54)]:
        footer=read(source,a,n)
        assert b'\x01\x4b' in footer
        assert read(out,a,n)==footer
    # Check every canonical long name, including ones not yet encountered in the video.
    # Names are never changed, so their prevalidated line wrap remains in place.
    owners=[read(source,0x85D625+8*i,8).split(b'\0')[0].rstrip(b' ') for i in range(10)]
    assert OWNER_X+max(width(source,o) for o in owners)+3<=EQUIP_NAME_X
    for i in range(et.COUNT):
        lines=et.name(source,i).split(b'\r')
        assert len(lines)<=2 and all(EQUIP_NAME_X+width(source,l)<=137 for l in lines)
    for i in range(si.COUNT):
        p=off(0x880000|si.word(source,si.TABLE+2*i));label=source[p:source.index(b'\0',p)]
        assert all(MARGIN+width(source,l)<=137 for l in label.split(b'\r'))
    assert TOP_Y==buy.NAME_Y[0]==TRADE_Y[0]
    assert all(s-y==22 for y,s in zip(TRADE_Y,TRADE_SEP_Y))
    assert es.NAME_Y[0]==TOP_Y+14 and si.SELL_Y==es.NAME_Y
    # Preserve same offset between each second line and underline as Test16e.
    assert all(newy-oldy==newc-oldc==-3 for newy,oldy,newc,oldc in zip(TRADE_Y,it.NAME_Y,TRADE_CURSOR_Y,(0x31,0x4d,0x69)))
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xffff;out[p:p+4]=old
    change(0x80FFDC,old,u16(check^0xffff)+u16(check),'Header checksum')
    allowed={i for a,n,_ in edits for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(source,out)))
    assert len(out)==len(source) and sum(out)&0xffff==check
    return bytes(out),dict(sha256=sha(out),edits=edits,margin=MARGIN,currency_right=137,trade_baseline=TOP_Y)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
