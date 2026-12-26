#!/usr/bin/env python3
"""Test31c: reuse the already verified clear-and-Money script for sale and main menu."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-trade-footer'))
from build_trade_footer import off,read,sha,word,PREFIX,OLD_ROOT,NEW_ROOT,ROOT_LEN,OLD_CALL,NEW_CALL,CHECKSUM,SITES as TRADE_SITES

INPUTS={
    '7b29109cd5dd042a753bd9c618a1300a4aef508eca163c5a44d25b8ff7bd2793':'normal',
    '89556e9dea90112cd34f1de9f3b5e754b69a43e65f35bd9170c52540faf59ddf':'item-chests',
}
# Offer, successful sale (equipment, then consumables); common merchant
# main entry covers cancel/refuse and other return routes. Preserve bank alias.
SALE_SITES=(0x83C78D,0x83C7E2,0x83C8FE,0x83C953)
MAIN=0x83C13F
SITES=SALE_SITES+(MAIN,)

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test31b'
    assert read(prior,NEW_ROOT,ROOT_LEN+len(PREFIX))==PREFIX+read(prior,OLD_ROOT,ROOT_LEN)
    for a in TRADE_SITES:assert read(prior,a,8)==NEW_CALL
    assert read(prior,0x83CA29,5)==bytes.fromhex('00 1a 3c c1 30') # common cancellation tail
    out=bytearray(prior)
    for a in SITES:
        old=bytearray(OLD_CALL);new=bytearray(NEW_CALL)
        if a==MAIN:
            for cmd in (old,new):cmd[3]|=0x80;cmd[6]|=0x80
        assert read(prior,a,8)==old,(hex(a),read(prior,a,8).hex())
        assert read(prior,a+8,2)==b'\x06\x01'
        p=off(a);out[p:p+8]=new
    p=off(CHECKSUM);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&65535;out[p:p+4]=(check^65535).to_bytes(2,'little')+check.to_bytes(2,'little')
    edits=[(hex(a+4),2,'Reuse clear-and-Money footer') for a in SITES]+[(hex(CHECKSUM),4,'Checksum')]
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed and len(out)==len(prior) and sum(out)&65535==check
    assert read(out,0x85EE9A,360)==bytes(360)
    assert read(out,NEW_ROOT,ROOT_LEN+len(PREFIX))==read(prior,NEW_ROOT,ROOT_LEN+len(PREFIX))
    return bytes(out),dict(sha256=sha(out),variant=variant,edits=edits,allocated=0,reclaimed=0,changed=len(changed))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
