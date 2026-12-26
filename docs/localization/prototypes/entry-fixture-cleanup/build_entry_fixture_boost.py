#!/usr/bin/env python3
"""Test29c: restore the debug combat boost, never reset purchased stock."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat-padding'))
from build_combat_fixture import Asm,assignments,make_wrapper,make_setup,off,sha,u16,WRAPPER,SETUP,HOOK
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'item-acquisition'))
from build_item_acquisition import read,word,CHESTS
INPUTS={
    'f3f054bd0863f074ebd3a7b43880a8251bd6081d7df56552c7fabf77f857a817':'normal',
    'e7b21a9f49911cb6f0a20d2a7ede2d870c8e84829f24fac1d07ddb2ad471078f':'item-chests',
}
ORIGINAL=bytes.fromhex('ad 73 15 0a')
DEBUG=bytes.fromhex('22 00 f0 83')
# Same values as previous debug-only fixture, but only actor stat fields and
# spells. No writes to equipped IDs, card/item/equipment stock, or gold.
STAT_BASES=(0x1223,0x123B,0x1253,0x126B,0x12F3,0x130B,0x1323,0x133B,0x1363,0x137B,0x1393,0x139B)
STATS={base+i for base in STAT_BASES for i in (0,2,4)}|{0x1353,0x135B}
SPELL_BASES=(0x1459,0x1499,0x14D9)
SPELL_WORDS={base+2*i for base in SPELL_BASES for i in range(32)}
ALLOW=STATS|SPELL_WORDS

def expected():
    d={k:0 for k in SPELL_WORDS}
    d.update({k:v for k,v in assignments().items() if k in ALLOW})
    assert set(d)==ALLOW
    return d

def boost_setup():
    a=Asm()
    for base in SPELL_BASES:a.clear(base,32,0)
    groups={}
    for addr,val in assignments().items():
        if addr in ALLOW:groups.setdefault(val,[]).append(addr)
    for v,addrs in groups.items():a.writes(v,addrs)
    a.emit(0x60)
    return a.done()

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test29b'
    assert read(prior,HOOK,4)==ORIGINAL
    wrapper=make_wrapper(); old_setup=make_setup(); setup=boost_setup()
    assert read(prior,WRAPPER,len(wrapper))==wrapper
    # Previous fixture was extended after its former RTS; preserve unused
    # remainder and other reservations, no new allocation or reclamation.
    assert read(prior,SETUP,len(old_setup)-1)==old_setup[:-1]
    assert len(setup)<len(old_setup)
    out=bytearray(prior)
    p=off(HOOK);out[p:p+4]=DEBUG
    p=off(SETUP);out[p:p+len(setup)]=setup
    assert read(out,SETUP+len(setup),len(old_setup)-len(setup))==read(prior,SETUP+len(setup),len(old_setup)-len(setup))
    for _,a,original,_,item in CHESTS:
        assert read(out,a,4)==u16(1 if variant=='item-chests' else 2)+u16(item if variant=='item-chests' else original)
    p=off(0x80FFDC);out[p:p+4]=b'\xff\xff\x00\x00'
    chk=sum(out)&0xffff;out[p:p+4]=u16(chk^65535)+u16(chk)
    allowed=set(range(off(HOOK),off(HOOK)+4))|set(range(off(SETUP),off(SETUP)+len(setup)))|set(range(p,p+4))
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,out)))
    return bytes(out),dict(sha256=sha(out),variant=variant,changed=sum(a!=b for a,b in zip(prior,out)),setup_bytes=len(setup),allocated=0,reclaimed=0)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes());dest.write_bytes(data);print(report)
