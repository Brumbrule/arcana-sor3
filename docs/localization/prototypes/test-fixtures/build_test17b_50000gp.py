#!/usr/bin/env python3
"""Optional private Test17b fixture: new-game GP only, not a localization stage."""
from pathlib import Path
import hashlib
import sys

BASE_SHA = 'ecf16e613bd15d461ad3db644d30ae6e2924a5b8ce474a1145ae3056b3ef36b7'
GP_IMMEDIATE = 0x808B  # SNES $81:808B, operand of LDA #$01F4
CHECKSUM = 0x7FDC

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build(source):
    assert len(source) == 0x200000 and sha(source) == BASE_SHA
    # Native new-game initialization: LDA #$01F4; STA $1559.
    assert source[GP_IMMEDIATE-1:GP_IMMEDIATE+5] == bytes.fromhex('a9 f4 01 8d 59 15')
    result=bytearray(source)
    result[GP_IMMEDIATE:GP_IMMEDIATE+2] = (50000).to_bytes(2,'little')
    result[CHECKSUM:CHECKSUM+4] = b'\xff\xff\x00\x00'
    checksum=sum(result)&0xffff
    result[CHECKSUM:CHECKSUM+4]=(checksum^0xffff).to_bytes(2,'little')+checksum.to_bytes(2,'little')
    assert result[GP_IMMEDIATE-1:GP_IMMEDIATE+5] == bytes.fromhex('a9 50 c3 8d 59 15')
    assert sum(result)&0xffff == checksum
    assert {i for i,(before,after) in enumerate(zip(source,result)) if before!=after} <= set(range(GP_IMMEDIATE,GP_IMMEDIATE+2)) | set(range(CHECKSUM,CHECKSUM+4))
    return bytes(result)

if __name__ == '__main__':
    source,dest=map(Path,sys.argv[1:]); assert source.resolve()!=dest.resolve()
    rom=build(source.read_bytes()); dest.write_bytes(rom); print(sha(rom))
