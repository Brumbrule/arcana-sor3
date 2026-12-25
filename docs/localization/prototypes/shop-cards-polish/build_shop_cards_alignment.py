#!/usr/bin/env python3
"""Test27d: correct the observed three-pixel separator offset only."""
from pathlib import Path
import sys
from build_shop_cards_polish import off,read,u16,sha,ROOT4,ROOT3,root,wrap,NEW_DASHES
INPUT='6de68ee09bbfabe01297bd2f51489f4ba2e1d31a3a88bd77479e1e2873d50c2d'

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test27c'
    assert read(prior,ROOT4,len(root(2)))==root(2)
    assert read(prior,ROOT3,len(root(1)))==root(1)
    old=bytes([1,0,wrap.SEPARATOR_Y,6,0x0e])+NEW_DASHES
    assert root(2).count(old)==1
    # Video measurements: X=0 clips the first dash and leaves a gap at right.
    # X=3 matches the black panel's native left margin with a full first dash.
    addr=ROOT4+root(2).index(old)+1
    out=bytearray(prior);out[off(addr)]=3
    h=off(0x80FFDC);out[h:h+4]=b'\xff\xff\0\0'
    chk=sum(out)&65535;out[h:h+4]=u16(chk^65535)+u16(chk)
    assert sum(out)&65535==chk
    assert read(out,ROOT4,len(root(2)))==root(2).replace(old,bytes([1,3])+old[2:])
    assert read(out,ROOT3,len(root(1)))==root(1)
    assert {i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}<={off(addr),*range(h,h+4)}
    assert len(out)==len(prior)
    return bytes(out),dict(sha256=sha(out),edits=[(hex(addr),1,'Shift separator 3 pixels right'),('0x80ffdc',4,'Header checksum')],allocated=0)
if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
