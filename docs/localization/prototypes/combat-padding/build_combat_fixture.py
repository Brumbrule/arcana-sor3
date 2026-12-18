#!/usr/bin/env python3
"""Private SoR 3.1b9 battle-message A/B fixture builder (headerless LoROM).
Not part of game build. Requires user's own verified, patched b9 ROM.
"""
from pathlib import Path
import hashlib, struct, sys, json

BASE_SHA = 'fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc'
HOOK = 0x83E254
WRAPPER = 0x83F000
SETUP = 0x83F040
TRIM = 0x87A9C1
COPY = 0x87BE48

def off(a):
    assert a & 0x8000 and a >> 16 < 0xC0
    return ((a >> 16) & 0x7f)*0x8000+(a & 0x7fff)
def u16(v): return struct.pack('<H',v)
def u24(v): return v.to_bytes(3,'little')
def sha(b): return hashlib.sha256(b).hexdigest()

# Small explicit assembler for the debug-only helper. Instructions represented
# by known opcodes; branch displacements fixed up after constructing each block.
class Asm:
    def __init__(self): self.b=bytearray(); self.labels={}; self.fix=[]
    def emit(self,*o): self.b.extend(o)
    def put(self,op,v,n): self.emit(op); self.b.extend(v.to_bytes(n,'little'))
    def lda(self,v): self.put(0xA9,v,2)
    def read(self,w): self.put(0xAF,0x7E0000+w,3)
    def store(self,w): self.put(0x8F,0x7E0000+w,3)
    def cmp(self,v): self.put(0xC9,v,2)
    def branch(self,op,label): self.emit(op,0); self.fix.append((len(self.b)-1,label))
    def label(self,n): self.labels[n]=len(self.b)
    def writes(self,v,addresses):
        self.lda(v)
        for a in addresses: self.store(a)
    def clear(self,start,words,v):
        self.put(0xA2,2*(words-1),2); self.lda(v)
        label=f'clear_{start:04x}'; self.label(label)
        self.put(0x9F,0x7E0000+start,3); self.emit(0xCA,0xCA)
        self.branch(0x10,label)
    def done(self):
        for i,k in self.fix:
            delta=self.labels[k]-(i+1); assert -128<=delta<=127
            self.b[i]=delta&255
        return bytes(self.b)

def make_wrapper():
    a=Asm()
    # Preserve registers/flags, use explicit WRAM long addresses. The original
    # Dungeon_Enter is a 16-bit native routine (A/X/Y); replay its first 4 bytes.
    a.emit(0x08,0xC2,0x30,0x48,0xDA,0x5A) # PHP; REP #$30; PHA; PHX; PHY
    # Only from Galia, and only the original full starting party (Rooks,
    # Sylph, Teefa, empty). Skip for other chapters/party configurations.
    for addr,val in [(0x1573,0),(0x155B,0),(0x155D,1),(0x155F,5),(0x1561,9)]:
        a.read(addr); a.cmp(val); a.branch(0xD0,'restore')
    a.put(0x20,SETUP & 0xFFFF,2) # JSR setup (same ROM bank)
    a.label('restore'); a.emit(0x7A,0xFA,0x68,0x28) # PLY; PLX; PLA; PLP
    a.emit(0xAD,0x73,0x15,0x0A,0x6B) # displaced LDA $1573; ASL A; RTL
    return a.done()

# Exact WRAM assignments. Owner ID stored in high byte for equipped equipment,
# matching stage_select.asm. No ring; keep conventional high-end gear.
EQUIPMENT=[0x000F,0x003A,0x005A,0x051D,0x0541,0x0560]
ROOKS_SPELLS=[0x21,0x38,0x4B,0x34,0x4D,0x4C,0x22,0x31,0x3D,0x18,0x1B,0x1A,0x19]
SYLPH_SPELLS=[0x01,0x02,0x03,0x43,0x3F,0x28,0x25]
TEEFA_SPELLS=[0x20,0x2D,0x3E,0x0D,0x0E,0x11,0x24,0x15,0x21,0x39,0x16,0x17]

def assignments():
    d={}
    for base in [0x12F3,0x130B,0x1323,0x133B,0x1393,0x139B]:
        for i in [0,2,4]: d[base+i]=999
    d[0x1353]=d[0x135B]=999 # backup of Sylph's HP and MP
    for base in [0x1223,0x123B,0x1253,0x126B]:
        for i in [0,2,4]:d[base+i]=255
    for i in [0,2,4]:
        d[0x137B+i]=60
        d[0x1363+i]=0xFFFF # no immediate EXP underflow at max level
    for base,values in [(0x1283,[0x000F,0,0x051D]),(0x129B,[0x003A,0,0x0541]),(0x12B3,[0x005A,0,0x0560]),(0x12CB,[0,0,0])]:
        for i,v in enumerate(values):d[base+2*i]=v
    d[0x1559]=50000
    for i,v in enumerate(EQUIPMENT):d[0x1419+2*i]=v
    for i,v in enumerate([0x0901,0x0902,0x0903,0x0904,0x0905,0x0906]):d[0x13A9+2*i]=v
    for i,v in enumerate([11]*8+[13]*4+[14]*4+[1,3,3]):d[0x13B9+2*i]=v
    for base,values in [(0x1459,ROOKS_SPELLS),(0x1499,SYLPH_SPELLS),(0x14D9,TEEFA_SPELLS)]:
        for i,v in enumerate(values):d[base+2*i]=v
    return d

CLEAR=[(0x1419,32,0xFF00),(0x13A9,8,0),(0x13B9,48,0),(0x1459,32,0),(0x1499,32,0),(0x14D9,32,0)]

def make_setup():
    a=Asm()
    for start,words,v in CLEAR: a.clear(start,words,v)
    groups={}
    for addr,val in assignments().items(): groups.setdefault(val,[]).append(addr)
    for v,addrs in groups.items(): a.writes(v,addrs)
    a.emit(0x60) # RTS to wrapper
    return a.done()

# Source names are checked against the exact ROM before replacement.
ENEMIES=[('Barium','Limon des caves'),('Pickpocket','Fripon des rues'),('Thief','Voleur des rues'),('Goblin','Gobelin de cave'),('Orc','Orc des tunnels'),('Dog','Chien de combat'),('Wolf','Loup de la nuit'),('Saurian','Lézard des bois'),('Lizardman','Lézard des murs'),('Chimera','Chimère du vent'),('Pudding','Gelée des caves')]
SPELLS=[('Lightning Shot','Trait de foudre vif'),('Lightning Volley','Eclair du vent léger'),('Lightning Barrage','Eclair du vent rapide')]

def record(s,w):
    b=s.encode('latin1'); assert len(b)<=w
    return b.ljust(w,b' ')+b'\0'

def build(base):
    assert len(base)==0x200000 and sha(base)==BASE_SHA, 'Wrong b9 input hash/size'
    a=bytearray(base); manifest=[]
    def edit(addr,old,new,why):
        assert len(old)==len(new); p=off(addr)
        assert bytes(a[p:p+len(old)])==old, f'Unexpected bytes at {addr:06X}'
        a[p:p+len(new)]=new
        manifest.append(dict(address=f'{addr:06X}',offset=f'{p:06X}',reason=why,old_hex=old.hex(),new_hex=new.hex()))
    # Both fixtures retain the already-tested Truncate_Strings patch.
    edit(TRIM,b'\xC9\x20',b'\x89\xDF','Previously tested trim-padding fix, common to A and B')
    for i,(old,new) in enumerate(ENEMIES):
        assert len(new.encode('latin1'))==15
        edit(0x859FE9+i*17,record(old,16),record(new,16),'15-byte enemy + padding; suffix case')
    for i,(old,new) in enumerate(SPELLS,1):
        assert len(new.encode('latin1'))==18+i
        edit(0x85E340+i*22,record(old,21),record(new,21),f'{18+i}-byte spell case')
    edit(0x85F038+11,b'Wind Card\0\0',record('Carte Air',10),'9-byte card with one trailing padding byte')
    edit(0x85EE9A+11*20,record('Herbs',19),record('Herbes médicinales',19),'18-byte item with one trailing padding byte')
    wrapper=make_wrapper(); setup=make_setup()
    assert WRAPPER+len(wrapper)<=SETUP and SETUP+len(setup)<0x83F600
    edit(HOOK,bytes.fromhex('ad 73 15 0a'),b'\x22'+u24(WRAPPER),'Dungeon_Enter hook')
    edit(WRAPPER,b'\xff'*len(wrapper),wrapper,'Debug wrapper (unused FF span in exact b9 ROM)')
    edit(SETUP,b'\xff'*len(setup),setup,'Debug WRAM setup (unused FF span in exact b9 ROM)')
    # Normal encounter odds 1/6 instead of 1/20, high 1/3 instead of 1/4.
    edit(0x988044,bytes.fromhex('a2 14 00 80 03 a2 04 00'),bytes.fromhex('a2 06 00 80 03 a2 03 00'),'Faster encounter sampling for both fixtures')
    # Recalculate A header checksum; preserve checksum fields identically in B
    # so the byte diff is limited to the exact second instruction.
    p=0x7FDC; old=bytes(a[p:p+4]); a[p:p+4]=b'\xff\xff\x00\x00'
    checksum=sum(a)&0xFFFF; a[p:p+4]=u16(checksum^0xFFFF)+u16(checksum)
    assert sum(a)&0xFFFF==checksum
    manifest.append(dict(address='00FFDC',offset=f'{p:06X}',reason='Common A header checksum',old_hex=old.hex(),new_hex=bytes(a[p:p+4]).hex()))
    b=bytearray(a); p=off(COPY); assert b[p:p+2]==b'\xC9\x20'; b[p:p+2]=b'\x89\xDF'
    assert [i for i,(x,y) in enumerate(zip(a,b)) if x!=y]==[p,p+1]
    return bytes(a),bytes(b),manifest

if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: build_combat_fixture.py BASE_3.1b9.sfc OUTPUT_FOLDER')
    base=Path(sys.argv[1]).read_bytes(); dest=Path(sys.argv[2]); dest.mkdir(parents=True,exist_ok=True)
    a,b,manifest=build(base)
    for name,data in [('Arcana_SOR_3.1b9_Combat_A.sfc',a),('Arcana_SOR_3.1b9_Combat_B.sfc',b)]:
        (dest/name).write_bytes(data); print(name,sha(data),len(data))
    (dest/'combat_fixture_manifest.json').write_text(json.dumps({'base_sha256':BASE_SHA,'fixture_A_sha256':sha(a),'fixture_B_sha256':sha(b),'shared_edits':manifest,'B_only':{'address':'87BE48','old_hex':'c920','new_hex':'89df'}},indent=2)+'\n')
    print('Wrapper/setup lengths:',len(make_wrapper()),len(make_setup()))
