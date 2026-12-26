#!/usr/bin/env python3
"""Test27e: reuse the existing merchant Money footer at the healer."""
from pathlib import Path
import sys
from build_shop_cards_polish import off,read,u16,sha,ROOT4,ROOT3,root,wrap
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'shop-uniform-frame'))
from build_trade_top import footprint
from build_money_footer import parse_dma

INPUT='8f5a0db6d858ce4fe0eec682e289381590ce6df5b6575e050b7de723e6015bb9'
OLD_FOOTER=0x83E767
NEW_FOOTER=0x83F900
OLD_RESTORE=0x83E794
NEW_RESTORE=0x83F910
OLD_LIST=0x83E760
NEW_LIST=0x83FA40
FOOTER_EVENT=0x83BEEA
LIST_EVENT=0x83C04E
RESTORE_EVENTS=(0x83C00B,0x83FA0B)

def ptr(a):return a.to_bytes(3,'little')
def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test27d'
    out=bytearray(prior);edits=[]
    def change(a,before,after,why):
        assert len(before)==len(after) and read(out,a,len(before))==before,(hex(a),why)
        q=off(a);out[q:q+len(after)]=after;edits.append((hex(a),len(after),why))
    old_footer=bytes.fromhex('20 06 01 20 02 00 00')
    new_footer=bytes.fromhex('00 06 01 20 03 00 00')
    old_list=bytes.fromhex('43 04 01 09 0e 00 00')
    new_list=bytes.fromhex('43 04 01 09 0d 00 00')
    assert read(prior,OLD_FOOTER,7)==old_footer and read(prior,NEW_FOOTER,7)==new_footer
    assert read(prior,OLD_LIST,7)==old_list
    assert footprint(new_footer)-footprint(old_footer)=={(x,16) for x in range(32)}
    assert footprint(old_list)-footprint(new_list)=={(x,15) for x in range(3,12)}
    assert 16+wrap.PRICE_Y[-1]+12<=15*8
    # Reuse known native descriptor and shop-only restore, leaving native
    # descriptor addresses and unrelated users unchanged.
    assert read(prior,FOOTER_EVENT,7)==b'\x07\x07\x9d\x80'+ptr(OLD_FOOTER)
    change(FOOTER_EVENT+4,ptr(OLD_FOOTER),ptr(NEW_FOOTER),'Healer footer: one more tile row above unchanged Money line')
    assert read(prior,LIST_EVENT,7)==b'\x07\x07\x9d\x80'+ptr(OLD_LIST)
    change(NEW_LIST,b'\xff'*7,new_list,'Private healer list rectangle; preserve decorative row above Money')
    change(LIST_EVENT+4,ptr(OLD_LIST),ptr(NEW_LIST),'Use shorter black rectangle for healer only')
    assert parse_dma(read(prior,OLD_RESTORE,9))==[(0,960,0x7f0000,0x0440)]
    # Test27b accidentally allocated its loader over the FF terminator of
    # Test16g's shop restore. FF is structural here, not free space.
    restore=bytes.fromhex('00 80 03 00 00 7f 40 04 01 40 00 5f 87 03 00 06 ff')
    assert read(prior,NEW_RESTORE,17)==restore[:-1]+b'\xf4'
    helper=wrap.loader()
    helper=helper[:0x10]+b'\xa5\0\xea'+helper[0x13:] # Test27c's DP correction
    assert wrap.HELPER==NEW_RESTORE+16 and read(prior,wrap.HELPER,len(helper)+1)==helper+b'\xff'
    assert wrap.HELPER+1+len(helper)<=wrap.SPLITS
    change(wrap.HELPER,helper+b'\xff',b'\xff'+helper,'Restore DMA sentinel; relocate unchanged relative-branch loader one byte')
    change(wrap.HOOK,b'\x5c'+ptr(wrap.HELPER),b'\x5c'+ptr(wrap.HELPER+1),'Advance sole loader entry point by one byte')
    assert parse_dma(read(out,NEW_RESTORE,17))==[(0,896,0x7f0000,0x0440),(1,64,0x03875f,0x0600)]
    for a in RESTORE_EVENTS:
        assert read(prior,a,7)==b'\x07\xf9\x9c\x80'+ptr(OLD_RESTORE)
        change(a+4,ptr(OLD_RESTORE),ptr(NEW_RESTORE),'Preserve black footer when returning from Mending or Cards')
    # Previous separator, final page, price text, cursor, selection, common
    # footer script, other merchants and transaction routines unchanged.
    for a,n in ((ROOT4,len(root(2))),(ROOT3,len(root(1))),(0x88CCE3,29),
                (wrap.CURSOR,17),(wrap.DESC,0xaa),(wrap.ENTRY,wrap.HOOK-wrap.ENTRY),
                (wrap.HOOK+4,0x5a),(wrap.SPLITS,0x2c),(OLD_LIST,14),(NEW_FOOTER,7),
                (0x83C130,0x9e0),(0x83BBB0,7),(0x83BE2A,7),(0x83BBC9,7)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    h=off(0x80FFDC);old=read(prior,0x80FFDC,4)
    out[h:h+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[h:h+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=7,relocated_loader_bytes=len(helper),footer_height=24,restore_bytes=960)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
