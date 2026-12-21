#!/usr/bin/env python3
"""Test15, isolated consumable purchase/sale name migration; exact private Test14 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-trade-page'))
import build_shop_trade as trade
from build_shop_trade import Asm,off,read,u16,u24,sha,width,word,event_ptr
from build_shop_sell import DASH,EMPTY,OFFER,OFFER_CURSOR,REFUSE
import build_shop_buy as buy
TEST14='24c67573870f99e26461495b6cbb9b257d8c80f4549c62bd4f0563562e224c29'
# Provisional diagnostic labels, not final translation. IDs, prices and native
# use/descriptions remain untouched; only the shop display reads this table.
LABELS=['','Anneau de retour au sanctuaire','Eau de vie bienfaisante','Sac de couchage de voyage','Grande tente de campagne','Miel fortifiant de puissance','Miel de sagesse ancienne','Miel de résistance renforcée','Miel vif de grande agilité','Miel de vitalité suprême','Miel de mana spirituel','Herbes médicinales supérieures','Médicament de guérison','Fiole d’argent purifié','Fiole d’or enchantée','Larmes de la jeune fille','Baume de la lune argentée','Joyau enchanté de lumière']
COUNT=len(LABELS)
TABLE=0x88C600; LIMIT=0x88C880
BUY_ONE=0x88C560; BUY_ROOTS=0x83F640
BUY_START=0x83F650; BUY_LOADER=0x83F680
SELL_LOADER=0x83F6B0; SELL_SEP=0x83F6E0; SELL_OFFER=0x83F750; SELL_CURSOR=0x83F780
SELL_ROOT=0x88C880; SELL_X=8; SELL_Y=(20,48,76,104); SEP_Y=(42,70,98)
NAME_BUF=0x15EF; COLOR_BUF=0x15AF; SEP_BUF=0x15FF; OFFER_BUF=0x15AF
NATIVE_STOCK_COUNT=0x83D461; NATIVE_STOCK=0x83D46B; NATIVE_PRICE=0x83D49F

def catalogue(r):
    out=bytearray(COUNT*2); names=[]
    for i,txt in enumerate(LABELS):
        b=txt.replace('’',"'").encode('latin1'); choices=[(b,)] if width(r,b)<=104 else []
        words=b.split(b' ')
        choices.extend((b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words)))
        lines=min((l for l in choices if max(width(r,t) for t in l)<=104),key=lambda l:(len(l),max(width(r,t) for t in l),-width(r,l[0])))
        assert len(lines)<=2
        p=TABLE+len(out);out[2*i:2*i+2]=u16(p&65535);name=b'\r'.join(lines);names.append(name);out.extend(name+b'\0')
    assert TABLE+len(out)<=LIMIT;return bytes(out),names

def canonical(a):
    a.put(0x29,0xff,2);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0);a.label('valid');a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3)

def buy_start():
    a=Asm();a.put(0xad,0x1883,2);a.emit(0x0a,0x38);a.put(0xfd,0x09a3,2);a.cmp(4);a.branch(0x90,'one');a.put(0xa0,2,2);a.branch(0x80,'loop');a.label('one');a.put(0xa0,0,2);a.label('loop');a.put(0x4c,0xD3DC,2);return a.done()

def buy_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa);a.put(0x9d,0x15AF,2);a.lda(0x88);a.put(0x9d,0x15B1,2);a.put(0x4c,0xD3F7,2);return a.done()

def sell_loader():
    a=Asm();a.emit(0xda);canonical(a);a.emit(0xfa);a.put(0x99,NAME_BUF,2);a.lda(0x88);a.put(0x99,NAME_BUF+2,2);a.put(0x4c,0xDB4C,2);return a.done()

def sell_sep():
    a=Asm()
    for i in range(3):
        a.put(0xa5,0,1);a.cmp(i+2);a.branch(0x90,f'empty{i}');a.lda(DASH&65535);a.branch(0x80,f'save{i}');a.label(f'empty{i}');a.lda(EMPTY&65535);a.label(f'save{i}')
        a.put(0x8d,SEP_BUF+4*i,2);a.lda(0x88);a.put(0x8d,SEP_BUF+4*i+2,2)
    a.lda(2);a.put(0x4c,0xDB66,2);return a.done()

def sell_offer():
    a=Asm();a.emit(0x48);canonical(a);a.put(0x8d,OFFER_BUF,2);a.lda(0x88);a.put(0x8d,OFFER_BUF+2,2);a.put(0x4c,0xDD28,2);return a.done()

def one_root():
    # First item only, no ghost price or separator on the odd final page.
    r=buy.root();assert len(r)==46;return r[:7+17]+r[-5:]

def sale_root():
    r=bytearray(b'\x10'+u24(0x88CCBA)+b'\x1c\x01\x0e\x06<  >\r')
    for i,y in enumerate(SEP_Y):r.extend(b'\x01\x03'+bytes([y])+b'\x14'+u24(SEP_BUF+4*i))
    r.extend(b'\x06\x0d\x02'+bytes([SELL_X]))
    for i,y in enumerate(SELL_Y):r.extend(b'\x01'+bytes([SELL_X,y])+b'\x14'+u24(COLOR_BUF+4*i)+b'\x14'+u24(NAME_BUF+4*i))
    r.append(0);return bytes(r)

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==TEST14
    r=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(r,a,len(old))==old,(hex(a),why,read(r,a,len(old)).hex(),old.hex())
        r[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    def jump(a,old,target,why):change(a,old,b'\x4c'+u16(target&65535),why)
    cat,names=catalogue(prior)
    for a,data,next_a,why in [(BUY_ROOTS,u16(BUY_ONE&65535)+u16(buy.SCRIPT&65535),BUY_START,'Item purchase roots, 1 or 2 entries'),(BUY_START,buy_start(),BUY_LOADER,'Bound purchase name/price loads to one or two'),(BUY_LOADER,buy_loader(),SELL_LOADER,'Canonical consumable purchase name pointer'),(SELL_LOADER,sell_loader(),SELL_SEP,'Canonical consumable sale name pointer'),(SELL_SEP,sell_sep(),SELL_OFFER,'Conditional sale separators'),(SELL_OFFER,sell_offer(),SELL_CURSOR,'Canonical consumable sale offer pointer'),(BUY_ONE,one_root(),TABLE,'Single-item purchase page'),(TABLE,cat,LIMIT,'17 provisional long consumable names and empty ID'),(SELL_ROOT,sale_root(),0x88C9F4,'Four two-line sale entries and native pager')]:
        assert a+len(data)<=next_a,(hex(a),len(data),hex(next_a));write(a,data,why)
    for a in (0x83D38D,0x83D3A5):change(a,u16(8),u16(4),'Two stock words per buy page')
    change(0x83D393,u16(3),u16(1),'Previous page last local row')
    jump(0x83D3D9,b'\xa0\x06\x00',BUY_START,'Do not read past odd stock count')
    jump(0x83D3E1,b'\x09\x00\x14',BUY_LOADER,'Replace fixed item name lookup, retain native prices')
    change(0x83D414,u16(8),u16(4),'Clamp purchase script index to two items')
    change(0x83D419,u16(6),u16(2),'Clamp to two entries')
    change(0x83D41D,u24(0x83D42E),u24(BUY_ROOTS),'Item-specific one/two-item script table')
    for a in (0x83C43D,0x83C4E9,0x83C562):change(a,event_ptr(0x83E6CD),event_ptr(buy.CURSOR),'Share validated two-row cursor')
    for a in (0x83C4ED,0x83C566):change(a,event_ptr(0x83DA71),event_ptr(buy.RESTORE),'Share validated two-row restore')
    # Item barter itself remains untouched; only returning to its parent buy
    # list needs the new page/row masks and cursor positions.
    change(0x83DA3E,u16(3),u16(1),'Item barter cancel return local buy row')
    change(0x83DA6A,u16(0xfffc),u16(0xfffe),'Item barter cancel return buy page')
    change(0x83DA4C,b'\xbf'+u24(0x83E6D2),b'\xbf'+u24(buy.CURSOR+5),'Item barter cancel return buy cursor X')
    change(0x83DA59,b'\xbf'+u24(0x83E6D3),b'\xbf'+u24(buy.CURSOR+6),'Item barter cancel return buy cursor Y')
    jump(0x83DB39,b'\x8d\x02\x42',SELL_LOADER,'Item-specific sale-list long name lookup')
    change(0x83DB5F,u16(32),u16(16),'Only four sale pointer rows')
    jump(0x83DB63,b'\xa9\x02\x00',SELL_SEP,'Conditional separators; native count tail preserved')
    for a in (0x83DC67,0x83DC84):change(a,u16(16),u16(8),'Four-item sale page step, native wrap/skip empty')
    cfg=bytes([1,4,4,6,0])+b''.join(bytes([0x80,y,1]) for y in (0x3c,0x58,0x74,0x90));write(SELL_CURSOR,cfg,'Four rows, retain item two-index header offset')
    for a in (0x83C8AD,0x83C9BF):change(a,event_ptr(0x83E70C),event_ptr(SELL_CURSOR),'Item-only sale cursor')
    change(0x83C8C2,event_ptr(0x88E190),event_ptr(SELL_ROOT),'Item-only sale root event')
    change(0x83DC9B,u16(0xE190),u16(SELL_ROOT&65535),'Item sale page redraw')
    jump(0x83DD10,b'\x48\x09\x00',SELL_OFFER,'Canonical sale offer; preserve selected slot and banned item')
    change(0x83C922,event_ptr(0x88DECC),event_ptr(OFFER),'Share validated long-name offer')
    change(0x83C97A,event_ptr(0x88DE9F),event_ptr(REFUSE),'Share validated long-name refusal')
    change(0x83C92D,event_ptr(0x83E6A1),event_ptr(OFFER_CURSOR),'Share validated offer cursor')
    for name in names:
        lines=name.split(b'\r');assert all(buy.NAME_X+width(prior,l)<=124 and SELL_X+width(prior,l)<=126 and 4+width(prior,l)+6<=126 for l in lines)
    for ch in range(5):
        count=word(prior,NATIVE_STOCK_COUNT+2*ch);stock=0x830000|word(prior,NATIVE_STOCK+2*ch);price=0x830000|word(prior,NATIVE_PRICE+2*ch)
        assert 0<count<=13 and all(0<word(prior,stock+2*i)<COUNT for i in range(count))
        assert all(buy.PRICE_X+width(prior,str(word(prior,price+2*word(prior,stock+2*i))).encode()+b'GP')<=124 for i in range(count))
    p=off(0x80FFDC);old=read(r,0x80FFDC,4);r[p:p+4]=b'\xff\xff\0\0';chk=sum(r)&65535;r[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(r)==len(prior) and sum(r)&65535==chk
    return bytes(r),dict(sha256=sha(r),edits=edits,catalogue_bytes=len(cat),new_cavity_bytes=sum(n for a,n,_ in edits if a in (BUY_ROOTS,BUY_START,BUY_LOADER,SELL_LOADER,SELL_SEP,SELL_OFFER,SELL_CURSOR,BUY_ONE,TABLE,SELL_ROOT)),names=[n.decode('latin1') for n in names])

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();r,rep=build(src.read_bytes());dst.write_bytes(r);print(rep)
