#!/usr/bin/env python3
"""Test22: reuse the accepted equipment marquee in the battle Weapons panel.
Requires exact private Test21 input; no game data is shipped.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'battle-magic'))
from build_battle_magic import off,read,u16,u24,sha,word

INPUT='6b443a395f767cbca41f895a5f439733a6ea06d23fc9047d28653268d4f7d42f'
HOOK=0x859C93
NATIVE=0x80A00F
POLL=0x87F780
PANEL=0x88E5D0
PREPARE=0x87A33C
CHECKSUM=0x80FFDC

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test21'
    # Native Weapons opens the shared equipment/stats panel and initializes
    # its three marquee records; the first input test handles A/confirm,
    # the second handles B/cancel. Only the latter gets the prior poll wrapper.
    assert read(prior,0x859C69,12)==b'\x07'+u24(PREPARE)+b'\x07'+u24(0x80A0AC)+u24(PANEL)+b'\x00'
    assert read(prior,0x859C86,9)==b'\x07'+u24(NATIVE)+b'\x80\x00\x0c\x9e\x9c'
    assert read(prior,HOOK-1,12)==b'\x07'+u24(NATIVE)+b'\x00\x80\x0c\xb8\x9c\x1a\x77\x9c'
    assert read(prior,0x87A34A,3)==b'\x4c\x80\xf6'
    assert read(prior,POLL,4)==b'\x22'+u24(NATIVE)
    # Existing field-menu B poll callsites remain exactly as before.
    for a in (0x819CDB,0x819DBE,0x819B2D):assert read(prior,a,3)==u24(POLL)
    # Existing shared layout and fail-closed guard use these geometry values;
    # no attempt to relax them or allocate a second tile renderer.
    assert read(prior,0x818A45,5)==bytes((7,19,18,8,9))
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old
        p=off(a);out[p:p+len(new)]=new;edits.append((hex(a),len(new),why))
    change(HOOK,u24(NATIVE),u24(POLL),'Battle Weapons B/idle poll uses shared equipment marquee')
    p=off(CHECKSUM);old=read(out,CHECKSUM,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(CHECKSUM,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert out.count(255)==prior.count(255) or abs(out.count(255)-prior.count(255))<=4 # header only may change FF count
    return bytes(out),dict(sha256=sha(out),edits=edits,new_code_bytes=0,new_data_bytes=0,rom_bytes=len(out))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    result,report=build(source.read_bytes());dest.write_bytes(result);print(report)
