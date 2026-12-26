#!/usr/bin/env python3
"""Test28b: optional three-chest fixture on the exact diagnostic Test28."""
from build_card_catalogue_diagnostic import off, read, sha, START, GUARD, SIZE, CHECKSUM
from pathlib import Path
import sys, json, struct

INPUT='6dceda9c7fdcffe1c17e5e1e0ed95dcc5de7e90bb98006fc5642b534a8d3caae'
# Chest numbers in native table order. Only type and item ID change.
CHESTS=((3,0x988AC3,85,4),(4,0x988ACF,81,7),(5,0x988ADB,86,1))
def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact Test28'
    assert read(prior,START,SIZE+1)==bytes(SIZE+1)
    out=bytearray(prior)
    edits=[]
    for number,address,old_id,new_id in CHESTS:
        assert read(prior,address,4)==struct.pack('<HH',2,old_id)
        q=off(address)
        out[q:q+4]=struct.pack('<HH',0,new_id)
        edits.append((hex(address),4,f'Temporary card fixture, chest {number}'))
        assert out[q-8:q]==prior[q-8:q]  # location and facing
    q=off(CHECKSUM)
    out[q:q+4]=b'\xff\xff\0\0'
    chk=sum(out)&0xffff
    out[q:q+4]=struct.pack('<HH',chk^65535,chk)
    edits.append((hex(CHECKSUM),4,'Header checksum'))
    allowed={q for addr,n,_ in edits for q in range(off(int(addr,16)),off(int(addr,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert read(out,START,SIZE+1)==bytes(SIZE+1)
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=0,reclaimed=0,fixture=True)
if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
