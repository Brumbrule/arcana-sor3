#!/usr/bin/env python3
"""Test18: out-of-combat spell list. Requires an exact private predecessor."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'field-items'))
from build_field_items import Asm,off,read,u16,u24,sha,width,word,DASH,EMPTY
INPUT='ecf16e613bd15d461ad3db644d30ae6e2924a5b8ce474a1145ae3056b3ef36b7'
GP_INPUT='91a4aa09aabaf8566fdd0b12073b4f82652df33331ed7dfc0fc37fd02365ba8b'
LEGACY=0x85E340; COUNT=78
TABLE=0x89F2D4; TABLE_LIMIT=0x89FFFF
LOADER=0x87FC11; ROOT=0x88C96F
BUF=0x15AF; STRIDE=24; SPELLS=0x1459; ROWS=4; PAGES=8
X=20; Y=(18,46,74,102); SEP_Y=(40,68,96)
ROOT_REFS=(0x819860,0x8198BF,0x819955,0x819A50,0x819AAC)
MULT_REFS=(0x87982B,0x879856,0x879DF5,0x879E7A,0x879EA4,0x87A489)
# Diagnostic names only. Remaining names are extracted from the private ROM.
LABELS={
    0x01:'Trait de foudre fulgurante',
    0x02:'Salve de foudre du vent léger',
    0x03:'Déferlement de foudre céleste',
    0x20:'Soin de lumière bienfaisante',
    0x21:'Soin de lumière régénératrice',
    0x22:'Guérison totale des blessures',
    0x24:'Guérison de tous les compagnons',
    0x38:'Affaiblissement de la force ennemie',
    0x3E:'Fuite hors du champ de bataille',
    0x43:'Barrière protectrice du vent',
    0x4B:'Dissipation de la pétrification',
    0x4C:"Renaissance de l'esprit élémentaire",
    0x4D:'Porte des dimensions lointaines',
}

def catalogue(r):
    names=[];out=bytearray(COUNT*2)
    for i in range(COUNT):
        record=read(r,LEGACY+22*i,22)
        assert record[-1]==0 and 0 not in record[:-1]
        name=LABELS[i].encode('latin1') if i in LABELS else record[:-1].rstrip(b' ')
        lines=[name] if width(r,name)<=120 else []
        words=name.split(b' ')
        if not lines:
            choices=[(b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words))]
            choices=[v for v in choices if max(width(r,t) for t in v)<=120]
            assert choices, (i,name)
            lines=min(choices,key=lambda l:(max(width(r,t) for t in l),-width(r,l[0])))
        wrapped=b'\r'.join(lines)
        assert all(X+width(r,l)<=144 for l in lines)
        out[2*i:2*i+2]=u16((TABLE+len(out))&65535)
        out.extend(wrapped+b'\0');names.append(wrapped)
    assert TABLE+len(out)<TABLE_LIMIT
    return bytes(out),names

def loader():
    # Native first pass sets palette controls at each scratch record.
    # This second pass writes pointers rather than fixed-length bytes.
    a=Asm();a.put(0x20,0xA21D,2);a.put(0xa0,0,2)
    a.label('row');a.emit(0xda);a.put(0xbd,SPELLS,2);a.put(0x29,0xff,2)
    a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0);a.label('valid')
    a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3);a.put(0x99,BUF+4,2)
    a.lda(TABLE>>16);a.put(0x99,BUF+6,2);a.lda(0);a.put(0x99,BUF+2,2)
    a.emit(0xfa)
    a.put(0xc0,STRIDE*(ROWS-1),2);a.branch(0xf0,'empty')
    for addr in (SPELLS,SPELLS+2):
        a.put(0xbd,addr,2);a.put(0x29,0xff,2);a.branch(0xf0,'empty')
        a.cmp(COUNT);a.branch(0xb0,'empty')
    a.lda(DASH&65535);a.branch(0x80,'save')
    a.label('empty');a.lda(EMPTY&65535);a.label('save')
    a.put(0x99,BUF+8,2);a.lda(0x88);a.put(0x99,BUF+10,2)
    a.emit(0xe8,0xe8,0x98,0x18);a.put(0x69,STRIDE,2);a.emit(0xa8)
    a.put(0xc0,STRIDE*ROWS,2);a.branch(0xd0,'row');a.emit(0x6b)
    return a.done()

def root():
    out=bytearray(bytes.fromhex('06 0d 0c 01 14 04 03 0e 1c')+b'<     >\r')
    for i,y in enumerate(SEP_Y):
        out.extend(b'\x01\x04'+bytes([y])+b'\x14'+u24(BUF+i*STRIDE+8))
    out.extend(b'\x02'+bytes([X]))
    for i,y in enumerate(Y):
        p=BUF+i*STRIDE
        out.extend(b'\x01'+bytes([X,y])+b'\x10'+u24(p)+b'\x14'+u24(p+4))
    return bytes(out)+b'\0'

def build(prior):
    assert len(prior)==0x200000 and sha(prior) in (INPUT,GP_INPUT)
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why,read(out,a,len(old)).hex(),old.hex())
        out[off(a):off(a)+len(new)]=new;edits.append((a,len(new),why))
    def write(a,data,why):change(a,b'\xff'*len(data),data,why)
    data,names=catalogue(prior)
    code=loader();script=root();assert len(code)<0x100 and ROOT+len(script)<=0x88C9F4
    write(TABLE,data,'Variable spell catalogue, derived locally from private ROM')
    write(LOADER,code,'Field-only spell pointer writer and separators')
    write(ROOT,script,'Four two-line field spell entries')
    for a in MULT_REFS:
        prefix=read(prior,a,6)
        assert prefix in (bytes.fromhex('ad b9 11 a2 08 00'),bytes.fromhex('ad bb 11 a2 08 00'))
        change(a+4,b'\x08',b'\x04','Field spell description, use guard, swap, occupancy page step')
    change(0x8794E8,b'\xc9\x09\x00',b'\xc9\x05\x00','Two arrow positions plus four spell rows')
    change(0x87967B,bytes.fromhex('2c 3a 48 56'),bytes.fromhex('3a 56 72 8e'),'Native underline at end of two-line row')
    change(0x879FD9,b'\xc9\x03\x00',b'\xc9\x07\x00','Wrap next page at eight pages')
    change(0x879FEF,b'\xa9\x03\x00',b'\xa9\x07\x00','Wrap previous page at eight pages')
    # 32 original word slots per actor, four entries per page.
    change(0x87A220,bytes.fromhex('0a aa bf 36 a2 87 0a'),bytes.fromhex('0a 0a 0a ea ea ea ea'),'Field list absolute byte offset = page * 8')
    change(0x87A1DD,b'\xc0\xc0\x00',b'\xc0\x60\x00','Native palette pass runs for four spell rows')
    change(0x87A1E3,b'\x20\x1d\xa2',b'\x4c'+u16(LOADER&65535),'Replace the fixed-stride name-copy pass')
    # The field execution event $85:F34B calls this routine, which used a
    # boolean page check (0 or 8). Preserve the distinct c1==2 path.
    change(0x87BEB5,bytes.fromhex('ad b9 11 f0 03 a9 08 00'),bytes.fromhex('ad b9 11 0a 0a ea ea ea'),'Field actual cast index = page * 4 + local row')
    for a in ROOT_REFS:
        assert read(prior,a-4,4)==b'\x07\xac\xa0\x80'
        change(a,u24(0x88CB83),u24(ROOT),'Field spell render/redraw')
    # No remaining direct root pointer, including slow-bank alias.
    assert u24(0x88CB83) not in out[:0x60000] and u24(0x08CB83) not in out[:0x60000]
    # Preserve the already-validated V2 test GP regardless of which input
    # is selected. These are fixture values, NOT general game changes.
    for a in (0x81808B,0x818354):
        old=read(out,a,2);assert old in (u16(500),u16(50000))
        if old!=u16(50000):change(a,old,u16(50000),'Optional test GP initialization')
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\x00\x00';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert read(out,LEGACY,COUNT*22)==read(prior,LEGACY,COUNT*22)
    assert read(out,0x85EA4C,0x3c9)==read(prior,0x85EA4C,0x3c9)
    assert read(out,0x87886E,0x83)==read(prior,0x87886E,0x83)
    assert all(y+25<s+4<ny for y,ny,s in zip(Y,Y[1:],SEP_Y))
    return bytes(out),dict(sha256=sha(out),edits=edits,catalogue_bytes=len(data),loader_bytes=len(code),root_bytes=len(script),test_labels=len(LABELS))

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:]);assert source.resolve()!=dest.resolve()
    data,report=build(source.read_bytes());dest.write_bytes(data);print(report)
