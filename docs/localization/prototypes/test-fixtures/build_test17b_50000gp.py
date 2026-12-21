#!/usr/bin/env python3
"""Optional private Test17b fixture: new-game GP only, not a localization stage."""
from pathlib import Path
import hashlib
import sys

BASE_SHA = 'ecf16e613bd15d461ad3db644d30ae6e2924a5b8ce474a1145ae3056b3ef36b7'
PREVIOUS_SHA = 'f84adef6807fb275a7187795b5fd70da7d084e895375ceea6c376b618feb68d3'
GP_EVENT = 0x8354  # SNES $81:8354, event command 16 sets word $1559
GP_IMMEDIATE = 0x808B  # SNES $81:808B, operand of LDA #$01F4
CHECKSUM = 0x7FDC

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build(source):
    assert len(source) == 0x200000 and sha(source) in (BASE_SHA, PREVIOUS_SHA)
    # Native new-game initialization: LDA #$01F4; STA $1559.
    assert source[GP_IMMEDIATE-1:GP_IMMEDIATE+5] in (bytes.fromhex('a9 f4 01 8d 59 15'), bytes.fromhex('a9 50 c3 8d 59 15'))
    # Separate event initializer used by the title/new-game flow.
    assert source[GP_EVENT-3:GP_EVENT+2] == bytes.fromhex('16 59 15 f4 01')
    result=bytearray(source)
    for addr in (GP_IMMEDIATE, GP_EVENT):
        result[addr:addr+2] = (50000).to_bytes(2,'little')
    result[CHECKSUM:CHECKSUM+4] = b'\xff\xff\x00\x00'
    checksum=sum(result)&0xffff
    result[CHECKSUM:CHECKSUM+4]=(checksum^0xffff).to_bytes(2,'little')+checksum.to_bytes(2,'little')
    assert result[GP_IMMEDIATE-1:GP_IMMEDIATE+5] == bytes.fromhex('a9 50 c3 8d 59 15')
    assert result[GP_EVENT-3:GP_EVENT+2] == bytes.fromhex('16 59 15 50 c3')
    assert sum(result)&0xffff == checksum
    assert {i for i,(before,after) in enumerate(zip(source,result)) if before!=after} <= set(range(GP_IMMEDIATE,GP_IMMEDIATE+2)) | set(range(CHECKSUM,CHECKSUM+4)) | set(range(GP_EVENT,GP_EVENT+2))
    return bytes(result)

if __name__ == '__main__':
    source,dest=map(Path,sys.argv[1:]); assert source.resolve()!=dest.resolve()
    rom=build(source.read_bytes()); dest.write_bytes(rom); print(sha(rom))
