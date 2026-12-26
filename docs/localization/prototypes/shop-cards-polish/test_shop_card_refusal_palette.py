#!/usr/bin/env python3
"""Check exact script paths and native purchase outcomes on both Test28 bases."""
from build_shop_card_refusal_palette import *
from build_shop_cards_polish import wrap, root, ROOT3, ROOT4
from test_shop_cards import purchase
import itertools

def trace(rom, entry, alias):
    pc=entry-alias
    calls=[]
    for _ in range(4):
        command=read(rom,pc,1)
        if command==b'\x1a':
            pc=(pc&0xff0000)|word(rom,pc+1)
        elif read(rom,pc,4)==GRAY[:4]:
            args=read(rom,pc,10)
            assert args in (GRAY,YELLOW)
            src=int.from_bytes(args[4:7],'little')
            assert args[7:]==b'\x02\x02\x00'
            calls.append(word(rom,src));pc+=10
        else:
            native={0x83C040:bytes.fromhex('07 d9 df 83'),
                    0x83C097:RESTORE,
                    0x83C0EC:REFUSAL_NATIVE,
                    0x83C10E:REFUSAL_NATIVE}[entry]
            assert read(rom,pc,len(native))==native
            calls.append('native');pc+=len(native)
    assert pc==entry+{0x83C040:4,0x83C097:7,0x83C0EC:8,0x83C10E:8}[entry]-alias
    return calls

def main(paths):
    for path in paths:
        prior=Path(path).read_bytes()
        after,report=build(prior)
        results=[0,0,0]
        for alias in (0,0x800000):
            for entry,_ in REFUSALS:
                assert trace(prior,entry,alias)==[0x03ff,'native']
                assert trace(after,entry,alias)==[0x4631,'native']
            assert trace(after,0x83C040,alias)==[0x4631,'native']
            assert trace(after,0x83C097,alias)==['native',0x03ff]
        # Render roots: unchanged separator, only on two-row pages.
        # Test27d adjusted alignment; compare the exact existing roots.
        for a,n in ((ROOT4,len(root(2))),(ROOT3,len(root(1))),
                    (0x88CFBF,0x33),(0x88CFF2,0x30),(0x83F910,17),
                    (0x83FA40,17),(0x83E729,17)):
            assert read(after,a,n)==read(prior,a,n)
        # Native refusal texts preserve their original default color control.
        assert read(after,0x88CFBF,4)==read(after,0x88CFF2,4)==bytes.fromhex('10 ba cc 88')
        for idx,alias in itertools.product(range(7),(0,0x800000)):
            ident=wrap.IDS[idx]
            price=word(after,wrap.PRICES+2*ident);other=(ident%7)+1
            stocks=[[0x900|other]*8,[0x900|ident]*8,[0]*8]
            for row in range(8):
                for qty in range(1,10):
                    v=[0x900|other]*8;v[row]=qty*256|ident;stocks.append(v)
                v=[0x900|ident]*8;v[row]=0;stocks.append(v)
                v=[0x900|other]*8;v[0]=0;v[row]=0x800|ident;stocks.append(v)
            for s,coins in itertools.product(stocks,(0,price-1,price,price+1,65535)):
                results[purchase(after,idx,s,coins,alias)]+=1
        assert all(results)
        bad=bytearray(prior);bad[42]^=1
        for invalid in (bad, prior[:100]):
            try: build(invalid)
            except AssertionError: pass
            else: raise AssertionError('Bad input accepted')
        print(f"PASS {report['variant']}: 8 event paths, {sum(results)} native purchase executions, success/broke/full {results}, exact diff, checksum, invalid inputs.")
        print(report)

if __name__=='__main__':main(sys.argv[1:])
