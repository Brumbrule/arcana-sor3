#!/usr/bin/env python3
"""Exact event/routine checks, bounded buffer model, native transaction regression.
No PPU, event timing or full-system emulation."""
from build_trade_footer import *
base=Path(__file__).resolve().parent.parent
for p in ('shop-trade-page','shop-items-trade','shop-items','shop-sell-page'):
    sys.path.insert(0,str(base/p))
import test_shop_trade as equip
import test_shop_items_trade as item
import build_shop_items as items
import build_shop_sell as sell
sell.EMPTY=item.EMPTY=0x88C4AA

def check_display(before,after):
    for a,n in ((0x80A8DE,14),(0x80A8EC,22),(0x80A4E2,43),(0x80A52A,7),
                (0x80BE07,68),(0x80BF82,51),(0x818A45,10),(0x88CCBA,3),
                (0x88CCE3,29),(0x88CD00,54),(0x83F910,17)):
        assert read(before,a,n)==read(after,a,n)
    assert read(after,0x88CCBA,3)==PREFIX
    assert read(after,0x80A52A,7)==bytes.fromhex('20 e2 a4 20 07 be 60')
    assert read(after,0x80A8EC,5)==bytes.fromhex('a5 04 20 2a a5')
    assert read(after,0x80BE43,8)==bytes.fromhex('00 00 ff 00 00 ff ff ff')
    assert read(after,0x80BE37,12)==bytes.fromhex('9d 00 40 e8 e8 88 d0 f8 20 82 bf 60')
    # Model allocation order and the native opcode 0C word-fill:
    # parser 0 occupies 18*8 tiles, parser 1 follows with 18*17 tiles.
    lower,upper=read(after,0x818A45,5),read(after,0x818A4A,5)
    assert tuple(lower[2:4])==(18,8) and tuple(upper[2:4])==(18,17)
    start=0x4000+16*(1+lower[2]*lower[3])
    end=start+16*upper[2]*upper[3]
    assert (start,end)==(0x4910,0x5C30)
    color=word(after,0x80BE43+(((PREFIX[1]*2)>>2)&6))
    assert color==0xffff
    cases=0
    for a in SITES:
        assert read(before,a,8)==OLD_CALL and read(after,a,8)==NEW_CALL
        assert read(before,a-17,17)==read(after,a-17,17)
        assert read(before,a+8,31)==read(after,a+8,31)
        root=0x800000|int.from_bytes(read(after,a+4,3),'little')
        assert root==NEW_ROOT and read(after,root,32)==PREFIX+read(before,OLD_ROOT,29)
        # Exact amount command, original cursor placement and terminator remain.
        assert read(after,root+3+18,11)==bytes.fromhex('01 4b 78 11 04 59 15 00 47 50 00')
        for seed in range(256):
            ram=bytearray([seed])*0x6000
            saved=bytes(ram)
            # Native multiplication and word-fill, model only.
            for p in range(start,end,2):
                ram[p:p+2]=color.to_bytes(2,'little')
            assert ram[:start]==saved[:start] and ram[end:]==saved[end:]
            assert ram[start:end]==b'\xff'*4896
            cases+=1
    return cases

def check_transactions(rom):
    ec=[0,0,0];ic=[0,0,0]
    for ident in range(1,equip.COUNT):
        for slot in (0,15,31):
            owner=(255,0,5,6,8)[slot%5]
            inv=[0xff01]*32;inv[slot]=(owner<<8)|ident
            ch=(slot+ident)%5
            n=word(rom,0x83D2D1+2*ch)
            for coins in (0,500,65535):
                result=equip.check_transaction(rom,inv,slot,ch,(ident+slot)%n,coins,owner)
                ec[result]+=1
    for ident in range(1,item.COUNT):
        for slot in (0,23,47):
            inv=[11]*48;inv[slot]=ident
            ch=(slot+ident)%5
            n=word(rom,items.NATIVE_STOCK_COUNT+2*ch)
            for coins in (0,500,65535):
                result=item.check_trade(rom,inv,slot,ch,(ident+slot)%n,coins)
                ic[result]+=1
    assert all(ec) and all(ic)
    return ec,ic

if __name__=='__main__':
    for path in sys.argv[1:]:
        before=Path(path).read_bytes();after,report=build(before)
        n=check_display(before,after)
        ec,ic=check_transactions(after)
        print(f"PASS {report['variant']}: {n} bounded buffer model cases; equipment transactions {ec}; item transactions {ic} (success/insufficient/prohibited). SHA256 {report['sha256']}")
