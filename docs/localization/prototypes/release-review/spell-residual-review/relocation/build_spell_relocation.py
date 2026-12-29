#!/usr/bin/env python3
"""Move the user's canonical spell directory + strings one byte forward.
Restore an existing compressed-stream terminator; no asset data bundled."""
import hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"combined-catalogue-audit"))
import audit_legacy_catalogues as audit
HASHES={
 "a9572673679983940958616566497fc582a026b9e9983076bd08fcd0440d9eb0":"normal",
 "46df4e35784b90c5a830800f97967526146812028aef0ad2a1b897eddc11e391":"item-chests",
}
OLD=0x89F2D4; NEW=OLD+1; END=0x89F8A2  # exclusive before relocation
COUNT=78; REFS=(0x87FAEA,0x87FC29,0x87FD67,0x87FEB2)
SENTINEL_OPERAND=0x87FED0
HEADER=0x7FDC
GFX_START=0x89F027

def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(data,a,n):return audit.read(data,a,n)
def word(data,a):return int.from_bytes(read(data,a,2),"little")
def ptr(data,base,i):return 0x890000|word(data,base+2*i)
def names(data,base,end):
    pos=audit.offset(end)
    result=[]
    for i in range(COUNT):
        a=ptr(data,base,i)
        need(base+COUNT*2<=a<end,"pointer bounds")
        p=audit.offset(a);q=data.find(b"\0",p,pos)
        need(q>=p,"unterminated name")
        result.append(data[p:q])
    need(result[0]==b"" and all(result[i] for i in range(1,COUNT)),"sentinel/name")
    return result

def build(source):
    need(len(source)==audit.SIZE and audit.sha(source) in HASHES,"exact Test34 required")
    need(read(source,END,1)==b"\xff","destination byte not FF padding")
    need(read(source,0x81BEE6,8)==bytes.fromhex("84 00 04 27 f0 89 00 0c"),"credits descriptor")
    need(ptr(source,OLD,0)==0x89F370,"prior sentinel")
    n=names(source,OLD,END)
    need(ptr(source,OLD,COUNT-1)+len(n[-1])+1==END,"unexpected pool end")
    # Verify the exact four known base readers and the combat sentinel compare.
    for a in REFS:
        need(read(source,a-1,4)==bytes.fromhex("bf d4 f2 89"),f"table reader {a:X}")
    need(read(source,SENTINEL_OPERAND-1,5)==bytes.fromhex("c9 70 f3 f0 05"),"sentinel compare")
    start=audit.offset(OLD);end=audit.offset(END)
    out=bytearray(source)
    out[start+1:end+1]=source[start:end]
    out[start]=0xFF
    for i in range(COUNT):
        p=start+1+2*i;v=word(source,OLD+2*i)+1
        out[p:p+2]=v.to_bytes(2,"little")
    for a in REFS:out[audit.offset(a)]=0xD5
    out[audit.offset(SENTINEL_OPERAND)]=0x71
    out[HEADER:HEADER+4]=b"\xff\xff\0\0"
    c=sum(out)&0xffff
    out[HEADER:HEADER+4]=(c^65535).to_bytes(2,"little")+c.to_bytes(2,"little")
    need(sum(out)&65535==c and len(out)==len(source),"checksum or size")
    allowed=set(range(start,end+1))|{audit.offset(a) for a in REFS}|{audit.offset(SENTINEL_OPERAND)}|set(range(HEADER,HEADER+4))
    need({i for i,(a,b) in enumerate(zip(source,out)) if a!=b}<=allowed,"unexpected edits")
    need(names(out,NEW,END+1)==n,"renamed spell")
    need(all(ptr(out,NEW,i)==ptr(source,OLD,i)+1 for i in range(COUNT)),"wrong relocated pointer")
    need(read(out,GFX_START,OLD-GFX_START)==read(source,GFX_START,OLD-GFX_START),"credits payload changed")
    for s,e in audit.SPANS.values():
        need(read(out,s-1,e-s+3)==read(source,s-1,e-s+3),"candidate changed")
    for p,l in ((0x85E340,22),(0x85E9F4,0xAA)):
        need(read(out,p,l)==read(source,p,l),"protected spells changed")
    need(read(out,0x81BEE6,8)==read(source,0x81BEE6,8),"descriptor changed")
    return bytes(out)
if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:]);assert src.resolve()!=dst.resolve()
    data=build(src.read_bytes());dst.write_bytes(data)
    print(audit.sha(data),hashlib.sha1(data).hexdigest())
