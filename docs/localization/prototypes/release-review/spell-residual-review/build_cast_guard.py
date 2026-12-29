#!/usr/bin/env python3
"""Build a guarded spell-announcement test from the user's exact Test33.
No ROM is bundled. The helper is an independent bounded-ID check."""
import hashlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"combined-catalogue-audit"))
import audit_legacy_catalogues as audit
HASHES={
 "7638d28b0ac0481d1ae20592edf8450dba6af9df906014b4e80c4fac496364e3":"normal",
 "56826ba80c09e41d39718a3cfa8ba57ed35c2dbb9b2672048b8d5a7e9e139f80":"item-chests",
}
START=0x87FD50
HEADER=0x7FDC
OLD=bytes.fromhex("08 ad 27 11 c9 01 00 90 1b c9 4e 00 b0 16 28 0a aa bf d4 f2 89 8d 98 15 a9 89 00 8d 9a 15 a9 b0 ff 4c 1e c3 28 ad 27 11 4c fe c2 ff ff ff ff ff")
NEW=bytes.fromhex("08 ad 27 11 f0 23 c9 4e 00 90 08 c9 52 00 90 19 a9 00 00 28 0a aa bf d4 f2 89 8d 98 15 a9 89 00 8d 9a 15 a9 b0 ff 4c 1e c3 28 ad 27 11 4c fe c2")
assert len(OLD)==len(NEW)==48

def build(source):
    audit.require(len(source)==audit.SIZE and audit.sha(source) in HASHES,"exact Test33 required")
    audit.require(audit.read(source,START,48)==OLD,"unexpected helper or end padding")
    audit.require(audit.read(source,0x87C2FB,3)==bytes.fromhex("4c 50 fd"),"unexpected hook")
    p=audit.offset(START)
    out=bytearray(source)
    out[p:p+48]=NEW
    out[HEADER:HEADER+4]=b"\xff\xff\0\0"
    c=sum(out)&0xFFFF
    out[HEADER:HEADER+4]=(c^65535).to_bytes(2,"little")+c.to_bytes(2,"little")
    audit.require(sum(out)&0xFFFF==c,"checksum")
    allowed=set(range(p,p+48))|set(range(HEADER,HEADER+4))
    audit.require({i for i,(a,b) in enumerate(zip(source,out)) if a!=b}<=allowed,"unexpected edits")
    for s,e in audit.SPANS.values():
        audit.require(not any(audit.read(out,s,e-s)),"candidate changed")
    for a, raw in audit.GUARDS.items():
        if a!=START: audit.require(audit.read(out,a,len(bytes.fromhex(raw)))==bytes.fromhex(raw),f"other guard differs {a:X}")
    return bytes(out)

if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve()
    data=build(src.read_bytes());dst.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(),hashlib.sha1(data).hexdigest())
