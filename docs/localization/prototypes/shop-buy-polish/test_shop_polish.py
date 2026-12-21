#!/usr/bin/env python3
"""Narrow parser/coordinate/byte invariance checks; not full SNES emulation."""
from build_shop_polish import *
from test_shop_buy import simulate_page, render, navigation

def main():
    prior=Path(sys.argv[1]).read_bytes();after,report=build(prior)
    assert read(after,shop.SCRIPT,len(root()))==root()
    # The existing root is byte-identical after the extra separator pass.
    script=read(after,shop.SCRIPT,len(root()));assert script[:7]+script[7+len(SEPARATOR):]==shop.root()
    assert script[7:7+len(SEPARATOR)]==b'\x01\x14\x2f\x06\x0e'+b'-'*17+b'\x06\x0d'
    assert width(after,DASHES)==102 and SEPARATOR_X+102<=124
    # Verify both cursor bytes, spacing, and all other native configuration.
    old=read(prior,shop.CURSOR,11);cfg=read(after,shop.CURSOR,11)
    assert cfg==bytes.fromhex('01 02 04 02 00 80 2e 05 80 64 05')
    for i in range(2):
        assert cfg[6+3*i]-old[6+3*i]==14
        assert cfg[6+3*i]-shop.NAME_Y[i]==40
    # Original event restoration and trade cancel pointers still refer to
    # the private equipment-buy table and use the exact same row indexing.
    for a in (0x83C19E,0x83C246,0x83C2BB):assert read(after,a,3)==shop.event_ptr(shop.CURSOR)
    assert read(after,0x83DA22,4)==b'\xbf'+shop.u24(shop.CURSOR+6)
    assert read(after,shop.RESTORE,30)==read(prior,shop.RESTORE,30)
    entries=pages=0
    for ch in range(5):
        stock=0x830000|shop.word(after,shop.SHOP_TABLE+2*ch);n=shop.word(after,shop.SHOP_SIZES+2*ch)
        navigation(prior,n)
        for page in range(n//2):
            ram=simulate_page(after,stock,page)
            assert ram==simulate_page(prior,stock,page)
            # Original name/price script still works unchanged after the
            # new root prefix; color restore is explicitly verified above.
            render(prior,ram);pages+=1
        for i in range(n):assert cfg[6+3*(i&1)]==0x2e+0x36*(i&1)
        entries+=n
    allowed={i for a,n,_ in report['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,after)))
    assert len(after)==len(prior) and sum(after)&65535==shop.word(after,0x80FFDE)
    print(f'PASS: {pages} pages / {entries} stock entries; both cursor rows, direct and restored; native gray/white switch; price and name positions untouched; no other byte changes except checksum.')
    print(report)
if __name__=='__main__':main()
