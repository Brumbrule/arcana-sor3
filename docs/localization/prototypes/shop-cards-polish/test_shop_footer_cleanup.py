#!/usr/bin/env python3
"""Model actual event descriptor references and reproduce the visible black band."""
from build_shop_footer_cleanup import *
from build_shop_cards_footer import OLD_FOOTER,RESTORE_EVENTS

def background():
    # One unique value per decor tile, representing its position in saved WRAM.
    return {(x,y):('decor',x,y) for y in range(2,19) for x in range(32)}
def blackout(rom,t,a):
    for xy in footprint(read(rom,a,7)):t[xy]='black'
def restore(rom,t,event):
    cmd=read(rom,event,7)
    assert cmd[:4] in (b'\x07\xf9\x9c\x80',b'\x07\xf9\x9c\0')
    a=int.from_bytes(cmd[4:],'little')
    for mode,c,src,dst in parse_dma(read(rom,a,9)):
        assert mode==0
        for i in range(c//2):
            s=(src-0x7f0000)//2+0x40+i
            d=dst-0x400+i
            t[d%32,d//32]=('decor',s%32,s//32)

def main():
    before=Path(sys.argv[1]).read_bytes();after,rep=build(before)
    decor=background()
    # Reproduce 100% of residual tiles observed in the video: 32 tiles
    # in row 16, all lower rows restored. Then validate four actual event
    # callers on new 3-row footer and unchanged 8 on old 2-row footer.
    for a in CLEANUP_EVENTS:
        t=background();blackout(before,t,NEW_FOOTER);restore(before,t,a)
        assert {xy for xy,v in t.items() if v=='black'}=={(x,16) for x in range(32)}
        for _ in range(10):
            t=background();blackout(after,t,NEW_FOOTER);restore(after,t,a)
            assert t==decor
    for a in UNCHANGED_EVENTS:
        for _ in range(10):
            t=background();blackout(after,t,OLD_FOOTER);restore(after,t,a)
            assert t==decor
    for a in RESTORE_EVENTS:
        assert read(before,a,7)==read(after,a,7)
    # Scope: preserve all live list/header/return and common code by exact diff.
    print('PASS: reproduced 32 residual black tiles on all 4 old paths; 40 enlarged-footer and 80 native-footer cleanup cycles restored every decor tile.')
    print(rep)

if __name__=='__main__':main()
