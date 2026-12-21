#!/usr/bin/env python3
"""Test12b: isolated graphical correction for the verified Test12 buy menu."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-buy-page'))
import build_shop_buy as shop
from build_shop_buy import off, read, u16, sha, width
TEST12='b73ba68801ba45380c93307edef18b18fca15dcf33ee89b30e37287051603374'
CURSOR_Y_DELTA=14  # one native line
SEPARATOR_X=shop.NAME_X
SEPARATOR_Y=47
DASHES=b'-'*17
# Native position command, gray color and dash font; restore native white
# before item names, descriptions and original money footer. Draw first.
SEPARATOR=b'\x01'+bytes([SEPARATOR_X,SEPARATOR_Y])+b'\x06\x0e'+DASHES+b'\x06\x0d'

def root():
    r=shop.root()
    return r[:7]+SEPARATOR+r[7:]

def build(prior):
    if len(prior)!=0x200000 or sha(prior)!=TEST12:
        raise ValueError('Exact validated Test12 input required')
    out=bytearray(prior);edits=[]
    def edit(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    for i,old in enumerate((0x20,0x56)):
        edit(shop.CURSOR+6+3*i,bytes([old]),bytes([old+CURSOR_Y_DELTA]),'Underline second name line')
    old=shop.root();new=root()
    assert SEPARATOR_X+width(prior,DASHES)<=124
    # 12-pixel glyph boxes. No overlap with preceding price, second name,
    # money footer or cursor. Dash actually has ink at glyph row 4.
    assert shop.PRICE_Y[0]+11<SEPARATOR_Y and SEPARATOR_Y+11<shop.NAME_Y[1]
    edit(shop.SCRIPT,old+b'\xff'*(len(new)-len(old)),new,'Draw native gray separator then restore white')
    a=0x80FFDC;p=off(a);before=read(out,a,4);out[p:p+4]=b'\xff\xff\0\0'
    checksum=sum(out)&0xffff;out[p:p+4]=before
    edit(a,before,u16(checksum^0xffff)+u16(checksum),'SNES header checksum')
    assert len(out)==len(prior) and sum(out)&0xffff==checksum
    return bytes(out),dict(sha256=sha(out),extra_rom=len(SEPARATOR),edits=edits)

if __name__=='__main__':
    inp,dest=map(Path,sys.argv[1:]);assert inp.resolve()!=dest.resolve()
    out,report=build(inp.read_bytes());dest.write_bytes(out);print(report)
