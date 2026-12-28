#!/usr/bin/env python3
"""One-byte correction of obsolete out-of-range trade-name fallback."""
import hashlib
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"combined-catalogue-audit"))
import audit_legacy_catalogues as audit
PATCH=0x83D873
HEADER=0x7FDC

def build(source):
    # Existing audit validates exact ROM identity, reserved spans and every guard.
    audit.require(len(source)==audit.SIZE and audit.sha(source) in audit.HASHES,"exact Test32b required")
    audit.require(audit.read(source,0x83D86A,17)==bytes.fromhex("e0 60 00 90 05 a9 00 00 80 07 bf b9 13 00 4c 20 f8"),"unexpected trade guard")
    p=audit.offset(PATCH)
    out=bytearray(source);out[p]=4
    out[HEADER:HEADER+4]=b"\xff\xff\0\0"
    c=sum(out)&0xFFFF
    out[HEADER:HEADER+4]=(c^65535).to_bytes(2,"little")+c.to_bytes(2,"little")
    audit.require(sum(out)&0xFFFF==c,"checksum")
    allowed={p,*range(HEADER,HEADER+4)}
    audit.require({i for i,(a,b) in enumerate(zip(source,out)) if a!=b}<=allowed,"unexpected edits")
    return bytes(out)

if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve()
    data=build(src.read_bytes());dst.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(),hashlib.sha1(data).hexdigest())
