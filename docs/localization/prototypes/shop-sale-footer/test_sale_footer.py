#!/usr/bin/env python3
"""Verify exact event edits, buffer model and bounded native sale/offer/trade regressions."""
from build_sale_footer import *
from test_trade_footer import check_transactions
base=Path(__file__).resolve().parent.parent
import test_shop_sell as equip
import test_shop_items as item
equip.EMPTY=item.EMPTY=0x88C4AA

def verify_display(before,after):
    for a,n in ((0x80A8DE,14),(0x80A8EC,22),(0x80A4E2,43),(0x80A52A,7),
                (0x80BE07,68),(0x80BF82,51),(0x818A45,10),(0x88CCBA,3),
                (OLD_ROOT,ROOT_LEN),(NEW_ROOT,ROOT_LEN+3),(0x83F910,17),
                (0x83DD50,0x9b),(0x83D5FE,0x14d)):
        assert read(before,a,n)==read(after,a,n)
    for a in (*SITES,*TRADE_SITES):
        c=read(after,a,8)
        assert c[:3]==NEW_CALL[:3] and c[3]==(0x80 if a==MAIN else 0)
        assert c[6]==(0x88 if a==MAIN else 0x08) and c[7]==1
        root=0x800000|int.from_bytes(c[4:7],'little')
        assert root==NEW_ROOT and read(after,root,32)==PREFIX+read(before,OLD_ROOT,ROOT_LEN)
        assert read(after,a+8,15)==read(before,a+8,15)
    assert read(after,0x83CA2A,3)==bytes.fromhex('1a 3c c1')
    # Both sale successes also reach the common main entry (C13C -> C13F).
    for a in (0x83C7E2,0x83C953):
        assert read(after,a+22,3)==bytes.fromhex('1a 3c c1')
    lower,upper=read(after,0x818A45,5),read(after,0x818A4A,5)
    start=0x4000+16*(1+lower[2]*lower[3]);end=start+16*upper[2]*upper[3]
    assert (start,end)==(0x4910,0x5C30)
    color=word(after,0x80BE43+(((PREFIX[1]*2)>>2)&6))
    assert color==0xffff
    count=0
    for a in SITES:
        for seed in range(256):
            ram=bytearray([seed])*0x6000;saved=bytes(ram)
            ram[start:end]=color.to_bytes(2,'little')*((end-start)//2)
            assert ram[:start]==saved[:start] and ram[end:]==saved[end:]
            assert ram[start:end]==b'\xff'*4896
            count+=1
    return count

def verify_sales(rom):
    pages=offers=0;results=[0,0]
    for n in range(33):
        inv=[0xff00|(i%120+1 if i<n else 0) for i in range(32)]
        for p in range(8):
            equip.check_page(rom,inv,p);pages+=1
    for ident in range(1,equip.COUNT):
        for slot in (0,3,15,31):
            inv=[0xff01]*32;inv[slot]=ident
            c=equip.check_page(rom,inv,slot//4);c.wr(0x1885,slot%4+1)
            c.writes.clear()
            result=c.run(0x83DCAB);assert c.rd(0x189f)==2*slot
            assert c.ptr(equip.OFFER_PTR)==0x880000|word(rom,equip.NAME_TABLE+2*ident)
            assert result==(1 if ident in (13,14) else 0)
            if not result:assert c.rd(0x16DB)==c.rd(0x18A1)==word(rom,0x85DE86+2*ident)//2
            assert all(c.rd(0x1419+2*k)==v for k,v in enumerate(inv));offers+=1
    for ch in range(5):
        for ident in range(1,item.COUNT):
            for slot in (0,3,15,23):
                inv=[11]*24+[0]*24;inv[slot]=ident
                for coins in (0,500,65535):results[item.check_sale(rom,inv,slot,ch,coins)]+=1
    return pages,offers,results

if __name__=='__main__':
    for p in sys.argv[1:]:
        before=Path(p).read_bytes();after,rep=build(before)
        n=verify_display(before,after);pages,offers,results=verify_sales(after);ec,ic=check_transactions(after)
        print(f"PASS {rep['variant']}: {n} buffer model cases; {pages} equipment pages; {offers} equipment offers; item sales {results}; equipment trades {ec}; item trades {ic}; SHA256 {rep['sha256']}")
