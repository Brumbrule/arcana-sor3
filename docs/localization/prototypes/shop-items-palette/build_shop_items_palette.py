#!/usr/bin/env python3
"""Test15b: scope the native gray text color to consumable shop lists."""
from pathlib import Path
import hashlib,sys
TEST15='0997f9ba14cb8676122f698136023c6e831a645ada551c279fcadd7bcfcf5e9b'
def sha(r):return hashlib.sha256(r).hexdigest()
def off(a):return (a&0x7f0000)//2+(a&0x7fff)
def read(r,a,n):return r[off(a):off(a)+n]
def u16(a):return (a&0xffff).to_bytes(2,'little')
def jump(a):return b'\x1a'+u16(a)
GRAY=bytes.fromhex('07 40 a1 00 90 95 0d 02 02 00')
YELLOW=bytes.fromhex('07 40 a1 00 8e 95 0d 02 02 00')
BUY_CALL=bytes.fromhex('07 b0 d3 03')
SALE_CALL=bytes.fromhex('07 19 db 03')
TRADE_ENTRY=bytes.fromhex('07 c9 9c 00 02')
# First draw, return from payment, refusal/full, and barter cancel; sale
# initial draw and return from pager header. Restore original yellow for
# native item barter, which is not yet migrated. Offer already sets yellow.
HOOKS=[(a,BUY_CALL,GRAY) for a in (0x83C444,0x83C4F2,0x83C56B,0x83C5EE)]+[(a,SALE_CALL,GRAY) for a in (0x83C8B0,0x83C9C2)]+[(0x83C588,TRADE_ENTRY,YELLOW)]
CAVITY=0x83F7A0

def build(prior):
    if len(prior)!=0x200000 or sha(prior)!=TEST15:raise ValueError('Exact Test15 required')
    assert read(prior,0x83C190,10)==read(prior,0x83C72A,10)==GRAY
    assert read(prior,0x83C419,10)==read(prior,0x83C914,10)==read(prior,0x83C96C,10)==YELLOW
    assert read(prior,0x0D9590,2)==b'\x31\x46' and read(prior,0x0D958E,2)==b'\xff\x03'
    r=bytearray(prior);edits=[];where=CAVITY
    def edit(a,old,new,why):
        assert len(old)==len(new) and read(r,a,len(old))==old,(hex(a),why)
        r[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    for a,command,palette in HOOKS:
        wrapper=palette+command+jump(a+len(command))
        edit(where,b'\xff'*len(wrapper),wrapper,'Native palette then displaced event command then resume')
        edit(a,command,jump(where)+command[3:],'Same-bank event jump; trailing command bytes unreachable')
        where+=len(wrapper)
    assert where<=0x83F900
    assert read(r,0x88C2D8,72)==read(prior,0x88C2D8,72)
    assert read(r,0x88C490,24)==read(prior,0x88C490,24)
    assert read(r,0x88C880,100)==read(prior,0x88C880,100)
    for a in (0x83C914,0x83C96C,0x83C6B6):assert read(r,a,10)==YELLOW
    a=0x80FFDC;p=off(a);old=read(r,a,4);r[p:p+4]=b'\xff\xff\0\0';chk=sum(r)&65535;r[p:p+4]=old
    edit(a,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(r)==len(prior) and sum(r)&65535==chk
    return bytes(r),{'sha256':sha(r),'edits':edits,'new_cavity_bytes':where-CAVITY}

if __name__=='__main__':
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();r,rep=build(src.read_bytes());dst.write_bytes(r);print(rep)
