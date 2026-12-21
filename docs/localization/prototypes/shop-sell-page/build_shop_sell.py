#!/usr/bin/env python3
"""Test13: isolated equipment-sale list and confirmation, exact Test12b input."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-buy-page'))
from build_shop_buy import Asm,off,read,u16,u24,sha,width,word,name,COUNT,NAME_TABLE,event_ptr
TEST12B='ff13d5c84228ab9ee50ad92815aeed0c9829d33d00599b292b59750ac4c8737d'
NAME_LOADER=0x83F470
SEPARATOR_LOADER=0x83F4A0
OFFER_LOADER=0x83F500
CURSOR=0x83F530
OFFER_CURSOR=0x83F548
ROOT=0x88C340
OFFER=0x88C400
REFUSE=0x88C450
DASH=0x88C490
EMPTY=DASH+23
ROWS=4
NAME_X=36
OWNER_X=3
NAME_Y=(20,48,76,104)
SEP_Y=(42,70,98)
SEP_BUF=0x163F # three old name-pointer records for obsolete rows 5..7
NAME_BUF=0x162F
OWNER_BUF=0x15EF
COLOR_BUF=0x15AF
OFFER_PTR=0x15AF
DASH_STR=b'\x06\x0e'+b'-'*20+b'\0'
assert len(DASH_STR)==23

def canonical(a):
    a.put(0x29,0xff,2);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0);a.label('valid')
    a.emit(0x0a,0xaa);a.put(0xbf,NAME_TABLE,3)

def name_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa)
    a.put(0x99,NAME_BUF,2);a.lda(0x88);a.put(0x99,NAME_BUF+2,2)
    a.put(0x4c,0xDAC5,2);return a.done()

def separator_loader():
    a=Asm()
    for i in range(3):
        a.put(0xa5,0,1);a.cmp(i+2);a.branch(0x90,f'empty{i}');a.lda(DASH&0xffff)
        a.branch(0x80,f'save{i}');a.label(f'empty{i}');a.lda(EMPTY&0xffff);a.label(f'save{i}')
        a.put(0x8d,SEP_BUF+4*i,2);a.lda(0x88);a.put(0x8d,SEP_BUF+4*i+2,2)
    a.lda(1);a.put(0x4c,0xDB0D,2);return a.done()

def offer_loader():
    a=Asm();a.emit(0x48);canonical(a)
    a.put(0x8d,OFFER_PTR,2);a.lda(0x88);a.put(0x8d,OFFER_PTR+2,2)
    # Native tail pulls the original ID, checks no-sale IDs, then uses it
    # to load the price, exactly as before. Absolute selected slot already saved.
    a.put(0x4c,0xDCD9,2);return a.done()

def root(prior):
    # Native header, same pager arrows and background. Set new CR origin only
    # once the header has finished. Render separators first, then each row.
    native=read(prior,0x88E0F2,15)
    assert native==b'\x10'+u24(0x88CCBA)+b'\x1c\x01\x0e\x06<  >\r\x01\x03'
    r=bytearray(native[:-2])
    for i,y in enumerate(SEP_Y):r.extend(b'\x01'+bytes([OWNER_X,y])+b'\x14'+u24(SEP_BUF+4*i))
    r.extend(b'\x02'+bytes([NAME_X]))
    for i,y in enumerate(NAME_Y):
        r.extend(b'\x01'+bytes([OWNER_X,y])+b'\x14'+u24(COLOR_BUF+4*i)+b'\x14'+u24(OWNER_BUF+4*i))
        r.extend(b'\x01'+bytes([NAME_X,y])+b'\x14'+u24(NAME_BUF+4*i))
    r.append(0);return bytes(r)

def offer():
    # The price and existing choice stay distinct from the possibly two-line
    # name. Fourth line has the original action positions, shifted one line.
    return (b'\x10'+u24(0x88CCBA)+b'\x02\x04\x01\x04\x06Offer: '+b'\x11\x00'+u24(0x16DB)+b'GP'
            +b'\x01\x04\x14\x06\x0e\x14'+u24(OFFER_PTR)+b'\x06\x0d\x1c\x01\x20\x30Sell\x08\x52Refuse \x7f\0')

def refuse():
    return (b'\x10'+u24(0x88CCBA)+b'\x02\x04\x01\x04\x06Cannot buy:\r\x06\x0e\x14'+u24(OFFER_PTR)+b'\x06\x0d.\x7f\0')

def build(prior):
    if len(prior)!=0x200000 or sha(prior)!=TEST12B:raise ValueError('Exact validated Test12b input required')
    r=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(r,a,len(old))==old,(hex(a),why,read(r,a,len(old)).hex(),old.hex())
        r[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    def jump(a,old,target,why):change(a,old,b'\x4c'+u16(target&65535),why)
    for a,data,next_a,why in [(NAME_LOADER,name_loader(),SEPARATOR_LOADER,'Canonical sale-list name pointer'),(SEPARATOR_LOADER,separator_loader(),OFFER_LOADER,'Conditional gray separator pointers'),(OFFER_LOADER,offer_loader(),CURSOR,'Canonical selected sale name pointer')]:
        assert a+len(data)<=next_a;write(a,data,why)
    jump(0x83DAB2,b'\x8d\x02\x42',NAME_LOADER,'Only equipment sale name lookup')
    change(0x83DB06,u16(32),u16(16),'4 entries per equipment sale page')
    jump(0x83DB0A,b'\xa9\x01\x00',SEPARATOR_LOADER,'Populate separator scratch; resume original cursor count')
    jump(0x83DCC1,b'\x48\x09\x00',OFFER_LOADER,'Use canonical name in sale offer and refusal')
    for a in (0x83DC15,0x83DC32):change(a,u16(16),u16(8),'4-slot page step; retain native wrap and skip-empty')
    # Original 8-row cursor shape with 4 rows, 2-line baseline. Header
    # selector (E68B) and item-sale cursor remain unchanged.
    cfg=bytes([1,4,4,5,0])+b''.join(bytes([0x80,y,1]) for y in (0x3c,0x58,0x74,0x90))
    write(CURSOR,cfg,'Four two-line sale rows')
    old_cfg=read(prior,0x83E6A1,11);assert old_cfg==bytes.fromhex('02 01 00 02 00 52 bf 00 85 bf 00')
    new_cfg=bytearray(old_cfg);new_cfg[6]+=14;new_cfg[9]+=14
    write(OFFER_CURSOR,new_cfg,'Offer choices one line lower')
    for a in (0x83C720,0x83C853):change(a,event_ptr(0x83E70C),event_ptr(CURSOR),'Equipment-sale cursor reference only')
    change(0x83C7BC,event_ptr(0x83E6A1),event_ptr(OFFER_CURSOR),'Equipment-sale confirmation cursor only')
    for a,data,next_a,why in [(ROOT,root(prior),OFFER,'Equipment-sale rows and separators'),(OFFER,offer(),REFUSE,'Long-name equipment offer'),(REFUSE,refuse(),DASH,'Long-name equipment refusal'),(DASH,DASH_STR+b'\0',EMPTY+1,'Native-font gray dash and empty pointer')]:
        assert a+len(data)<=next_a;write(a,data,why)
    change(0x83C73F,event_ptr(0x88E0F2),event_ptr(ROOT),'Equipment-sale event list')
    change(0x83DC4F,u16(0xE0F2),u16(ROOT&65535),'Equipment-sale page redraw root offset')
    change(0x83DC54,u16(0x08),u16(ROOT>>16),'Equipment-sale page redraw root bank')
    change(0x83C7B1,event_ptr(0x88DECC),event_ptr(OFFER),'Equipment-sale offer event only')
    change(0x83C809,event_ptr(0x88DE9F),event_ptr(REFUSE),'Equipment-sale refusal event only')
    assert OWNER_X+width(prior,DASH_STR[2:-1])<=124
    for i in range(COUNT):
        lines=name(prior,i).split(b'\r');assert len(lines)<=2 and all(NAME_X+width(prior,l)<=126 for l in lines)
        assert width(prior,b'Offer: '+str(word(prior,0x85DE86+2*i)//2).encode()+b'GP')<=126
        assert all(4+width(prior,l)+6<=126 for l in lines)
    for y,next_y,sep in zip(NAME_Y,NAME_Y[1:],SEP_Y):assert y+14+11<sep+4<next_y
    p=off(0x80FFDC);old=read(r,0x80FFDC,4);r[p:p+4]=b'\xff\xff\0\0';chk=sum(r)&65535;r[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(r)==len(prior) and sum(r)&65535==chk
    return bytes(r),dict(sha256=sha(r),edits=edits,extra_rom=sum(n for a,n,_ in edits if a in (NAME_LOADER,SEPARATOR_LOADER,OFFER_LOADER,CURSOR,OFFER_CURSOR,ROOT,OFFER,REFUSE,DASH)))

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();r,rep=build(src.read_bytes());dst.write_bytes(r);print(rep)
