#!/usr/bin/env python3
"""Build a private, one-shot Test32b audit fixture, not a release ROM."""
from pathlib import Path
import hashlib, json, sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'combat-padding'))
from build_combat_fixture import Asm,assignments,make_wrapper,off,sha,u16,HOOK,WRAPPER,SETUP

INPUTS={
    '46d033c57ab15d39b3e53d015cc9f1ad6b41ca0a3ee4057d51a8b78ef0c3acca':'normal',
    '088b593b764cba773483dcfb70b87eb38e03d288002205309dd63c82da6dc9a2':'item-chests',
}
ORIGINAL=bytes.fromhex('ad 73 15 0a')
DEBUG=bytes.fromhex('22 00 f0 83')
CHECKSUM=0x80FFDC
RESERVED_END=0x83F3A9 # exclusive old setup + equipment expansion extent
RESERVED_HASH='d96a16568857bfda73ff3440011a17d126092df37a6afccd8ca0a93389d43f9b'
LEVEL=0x137B
STAT_BASES=(0x1223,0x123B,0x1253,0x126B,0x12F3,0x130B,0x1323,0x133B,0x1363,0x137B,0x1393,0x139B)
STATS={base+i for base in STAT_BASES for i in (0,2,4)}|{0x1353,0x135B}
SLOTS={base+i for base in (0x1283,0x129B,0x12B3,0x12CB) for i in (0,2,4)}
EQUIP_BASE=0x1419
EQUIP_WORDS={EQUIP_BASE+2*i for i in range(32)}
SPELL_BASES=(0x1459,0x1499,0x14D9)
SPELL_WORDS={base+2*i for base in SPELL_BASES for i in range(32)}
ALLOW=STATS|SLOTS|EQUIP_WORDS|SPELL_WORDS
# Actual lists from the pinned input's native progression tables, excluding
# their zero sentinel. Never add unsupported IDs 78..81 to a player's list.
TABLES=((0x85C8D3,13),(0x85C8E1,7),(0x85C903,12))
CANDIDATES=((0x85F038,0x85F090),(0x85EE9A,0x85F001),(0x85E356,0x85E9F4))
PROTECTED=((0x85E340,0x85E356),(0x85E9F4,0x85EA4C),(0x85EA4C,0x85EA9E))
EFFECTS={15:0x1E,90:0x14,29:0x02,96:0x41}

def read(b,a,n):return bytes(b[off(a):off(a)+n])
def words(b,a,n):return tuple(int.from_bytes(read(b,a+2*i,2),'little') for i in range(n))

def native_lists(prior):
    lists=[]
    for a,n in TABLES:
        d=read(prior,a,n+1)
        assert d[0]==0 and len(set(d[1:]))==n and all(1<=x<=77 for x in d[1:])
        lists.append(tuple(d[1:]))
    assert 77 in lists[0] and 23 in lists[2]
    return tuple(lists)

def nonzero_assignments(prior):
    d={k:v for k,v in assignments().items() if k in STATS|SLOTS|EQUIP_WORDS}
    for base,ids in zip(SPELL_BASES,native_lists(prior)):
        d.update({base+2*i:v for i,v in enumerate(ids)})
    assert set(d)<=ALLOW
    return d

def expected(prior):
    d={k:0 for k in SPELL_WORDS}
    d.update({k:0xFF00 for k in EQUIP_WORDS})
    d.update(nonzero_assignments(prior))
    assert set(d)==ALLOW
    return d

def setup(prior):
    a=Asm()
    # Existing wrapper already verifies Galia & starting party and
    # restores A/X/Y/P. A second guard allows one-time setup on level 1.
    # BNE jumps over JSR to the immediate RTS; matching level calls body.
    a.read(LEVEL);a.cmp(1);a.branch(0xD0,'skip')
    body=SETUP+len(a.b)+4
    a.put(0x20,body&0xFFFF,2);a.label('skip');a.emit(0x60)
    assert SETUP+len(a.b)==body
    a.clear(EQUIP_BASE,32,0xFF00)
    for base in SPELL_BASES:a.clear(base,32,0)
    groups={}
    for addr,val in nonzero_assignments(prior).items():groups.setdefault(val,[]).append(addr)
    for v,addrs in groups.items():a.writes(v,addrs)
    a.emit(0x60)
    return a.done()

def build(prior):
    variant=INPUTS.get(sha(prior))
    if len(prior)!=0x200000 or variant is None:raise ValueError('Select exact normal or item-chest Test32b')
    assert read(prior,HOOK,4)==ORIGINAL
    wrapper=make_wrapper(); assert read(prior,WRAPPER,len(wrapper))==wrapper
    assert sha(read(prior,SETUP,RESERVED_END-SETUP))==RESERVED_HASH
    for a,b in CANDIDATES:assert not any(read(prior,a,b-a))
    for ident,effect in EFFECTS.items():assert read(prior,0x85E2C7+ident,1)==bytes([effect])
    assert read(prior,0x988044,8)==bytes.fromhex('a2 14 00 80 03 a2 04 00')
    new=setup(prior); assert SETUP+len(new)<=RESERVED_END
    out=bytearray(prior)
    p=off(HOOK);out[p:p+4]=DEBUG
    p=off(SETUP);out[p:p+len(new)]=new
    p=off(CHECKSUM);out[p:p+4]=b'\xff\xff\0\0'
    check=sum(out)&0xFFFF;out[p:p+4]=u16(check^65535)+u16(check)
    allowed=set(range(off(HOOK),off(HOOK)+4))|set(range(off(SETUP),off(SETUP)+len(new)))|set(range(p,p+4))
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed and len(out)==len(prior) and sum(out)&65535==check
    for a,b in CANDIDATES+PROTECTED:assert read(prior,a,b-a)==read(out,a,b-a)
    assert read(prior,SETUP+len(new),RESERVED_END-SETUP-len(new))==read(out,SETUP+len(new),RESERVED_END-SETUP-len(new))
    return bytes(out),dict(variant=variant,sha256=sha(out),sha1=hashlib.sha1(out).hexdigest(),
        actual_changed_bytes=len(changed),setup_bytes=len(new),allowed_wram_words=len(ALLOW),
        allocated=0,reclaimed=0,spell_ids=native_lists(prior))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
