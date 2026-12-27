#!/usr/bin/env python3
"""Test32: migrate learned-spell announcements, leave the old catalogue intact."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-magic'))
from build_field_magic import Asm,off,read,u16,u24,sha,width,word,TABLE,COUNT,TABLE_LIMIT

INPUTS={
    '66bf4e81423f4008385c0f9217b183252621b3a176e73efad2349d36663c8e96':'normal',
    'fd4002d34650fb02d7a1208c627323f6f94dde6b128fd0066fbca2941052863e':'item-chests',
}
LEGACY=0x85E340; LEGACY_COUNT=82; STRIDE=22
RESOLVE_HOOK=0x878149; WRITE_HOOK=0x878154
HELPER=0x87FADA; HELPER_END=0x87FB40
SCRIPTS=(0x888EA6,0x888EB1,0x888EBC)
SLOTS=(0x15AF,0x15C7,0x15DF); SLOT_BYTES=24
SETUP_CALL=0x888E8F; OLD_SETUP=0x888F9F; NEW_SETUP=0x888EE1; SETUP_LEN=15
CHECKSUM=0x80FFDC

def code():
    a=Asm()
    # Full 16-bit identifier, no truncation into a different spell.
    a.cmp(COUNT);a.branch(0x90,'canonical')
    a.cmp(LEGACY_COUNT);a.branch(0x90,'legacy')
    a.lda(0)
    a.label('canonical')
    a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x85,0,1)
    a.lda(TABLE>>16);a.put(0x85,2,1);a.emit(0x60)
    a.label('legacy');a.put(0x4c,0x8161,2)
    writer=HELPER+len(a.done())
    # Caller still loops over the native three 24-byte scratch records.
    a.put(0xa6,4,1);a.put(0xa5,2,1);a.cmp(5);a.branch(0xf0,'special')
    a.put(0x9d,2,2);a.put(0xa5,0,1);a.put(0x9d,0,2);a.emit(0x6b)
    # Original-only IDs 78..81: use native trimming in the remaining
    # 20 bytes, write a WRAM pointer in the first four bytes.
    a.label('special');a.emit(0x8a,0x18);a.put(0x69,4,2)
    a.put(0x85,4,1);a.put(0x9d,0,2);a.lda(0);a.put(0x9d,2,2)
    a.put(0x5c,0x87BE1A,3) # Native long routine returns to original JSL caller.
    return a.done(),writer

def progression(r):
    result=[]
    for actor in range(9):
        counts=0x850000|word(r,0x8780F2+actor*2)
        names=0x850000|word(r,0x878116+actor*2)
        assert word(r,0x878104+actor*2)==5 and word(r,0x878128+actor*2)==5
        index=1
        for lv,n in enumerate(read(r,counts,61)):
            assert n<=3
            if n:
                ids=tuple(read(r,names+index,n));index+=n
                assert all(0<i<COUNT for i in ids)
                result.append((actor,lv,ids))
    return result

def canonical(r,i):
    a=0x890000|word(r,TABLE+2*i)
    assert TABLE+2*COUNT<=a<TABLE_LIMIT
    p=off(a);return r[p:r.index(0,p,off(TABLE_LIMIT))]

def legacy(r,i):
    data=read(r,LEGACY+STRIDE*i,STRIDE)
    assert data[-1]==0 and 0 not in data[:-1]
    return data[:-1].rstrip(b' ')

def build(prior):
    variant=INPUTS.get(sha(prior))
    assert len(prior)==0x200000 and variant,'Select exact Test31c'
    assert read(prior,0x87813E,35)==bytes.fromhex('3a0aa8a200005adab9b511206181fada bf7681878504221abe87fa7ae8e8888810e460')
    assert all(word(prior,0x878176+i*2)==p for i,p in enumerate(SLOTS))
    entries=progression(prior)
    assert len(entries)==81 and sum(len(e[2]) for e in entries)==81
    assert canonical(prior,0)==b''
    maximum=0
    for i in range(COUNT):
        s=canonical(prior,i)+b'.'
        assert len(s.split(b'\r'))<=2
        maximum=max(maximum,*(width(prior,l) for l in s.split(b'\r')))
    for i in range(COUNT,LEGACY_COUNT):
        s=legacy(prior,i)
        assert len(s)+1<=SLOT_BYTES-4
        # The native trim routine treats pairs of spaces specially.
        assert b'  ' not in s and b'\r' not in s
        maximum=max(maximum,width(prior,s+b'.'))
    assert maximum<=138
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        p=off(a);out[p:p+len(new)]=new;edits.append((hex(a),len(new),why))
    new,writer=code();assert HELPER+len(new)<=HELPER_END
    change(HELPER,b'\xff'*len(new),new,'Learning pointer resolver and scratch writer')
    change(RESOLVE_HOOK,b'\x20\x61\x81',b'\x20'+u16(HELPER&65535),'Resolve learned IDs against canonical table')
    change(WRITE_HOOK,b'\x22\x1a\xbe\x87',b'\x22'+u24(writer),'Store pointer, rather than copying fixed name')
    for a,p in zip(SCRIPTS,SLOTS):
        assert read(prior,a,4)==b'\x10'+u24(p)
        change(a,b'\x10',b'\x14','Use indirect scratch pointer')
    # No extra nested text-parser calls. Clone only the native setup controls
    # from the provided input, plus an explicit origin reset.
    setup=read(prior,OLD_SETUP,SETUP_LEN)
    assert setup[-1]==0 and setup[:2]==b'\x06\x0d'
    new_setup=setup[:-1]+b'\x02\x00\x00'
    change(NEW_SETUP,b'\xff'*len(new_setup),new_setup,'Learning-specific native setup with line origin reset')
    change(SETUP_CALL,u24(OLD_SETUP),u24(NEW_SETUP),'Use local setup only for learned-spell message')
    p=off(CHECKSUM);old=read(out,CHECKSUM,4)
    out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(CHECKSUM,old,u16(chk^65535)+u16(chk),'Checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    changed={i for i,(a,b) in enumerate(zip(prior,out)) if a!=b}
    assert changed<=allowed
    assert read(out,LEGACY,LEGACY_COUNT*STRIDE+LEGACY_COUNT)==read(prior,LEGACY,LEGACY_COUNT*STRIDE+LEGACY_COUNT)
    assert read(out,TABLE,TABLE_LIMIT-TABLE)==read(prior,TABLE,TABLE_LIMIT-TABLE)
    assert progression(out)==entries
    return bytes(out),dict(sha256=sha(out),variant=variant,edits=edits,helper_bytes=len(new),setup_bytes=len(new_setup),allocated=len(new)+len(new_setup),reclaimed=0,changed=len(changed),progression_events=len(entries),max_line_pixels=maximum,candidate_bytes=(COUNT-1)*STRIDE)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(json.dumps(report,indent=2))
