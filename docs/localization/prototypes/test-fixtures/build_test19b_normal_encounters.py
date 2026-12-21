#!/usr/bin/env python3
"""Optional Test19b fixture: restore native SoR 3.1b9 encounter thresholds."""
from pathlib import Path
import hashlib
import sys

INPUT='71f52485250744a195cf88894b06f81ab9c499e7676732823843e9afc65d46b7'
ADDRESS=0xC0044  # CPU $98:8044 in headerless LoROM.
CHECKSUM=0x7FDC
BEFORE=bytes.fromhex('a2 64 00 80 03 a2 64 00')
AFTER=bytes.fromhex('a2 14 00 80 03 a2 04 00')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def build(source):
    assert len(source)==0x200000 and sha(source)==INPUT,'Select exact Test19 input'
    assert source[ADDRESS:ADDRESS+8]==BEFORE
    result=bytearray(source)
    result[ADDRESS:ADDRESS+8]=AFTER
    result[CHECKSUM:CHECKSUM+4]=b'\xff\xff\x00\x00'
    check=sum(result)&0xffff
    result[CHECKSUM:CHECKSUM+4]=(check^0xffff).to_bytes(2,'little')+check.to_bytes(2,'little')
    assert result[ADDRESS:ADDRESS+8]==AFTER
    assert sum(result)&0xffff==check
    assert len(result)==len(source)
    changes={p for p,(x,y) in enumerate(zip(source,result)) if x!=y}
    assert changes <= {ADDRESS+1,ADDRESS+6,*range(CHECKSUM,CHECKSUM+4)}
    # All other localization code and debug settings are strictly identical.
    return bytes(result)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data=build(source.read_bytes());dest.write_bytes(data);print(sha(data))
