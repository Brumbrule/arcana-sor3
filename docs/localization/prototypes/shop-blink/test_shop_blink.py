#!/usr/bin/env python3
"""Bounded event/CPU test: verify sprite arguments and native animation dispatch."""
from build_shop_blink import *
import itertools

SPAWN=0x83E523
OBJECT_TABLE=0x80A1D6
MAP_TABLE=0x80A31A
# Execute the actual $83:E523 prefix until its JML to native sprite
# allocation. Native argument reader is modeled as consuming two bytes.
# No claim to emulate allocator, PPU, event scheduler, or controller.
def spawn(rom,site,obj,xy,alias):
    pc=SPAWN-alias
    event=read(rom,site,10)
    assert event[:4]==OLD[:4] and event[8:]==bytes.fromhex('23 02')
    args=event[4:8];i=0;a=x=y=0;stack=[];ram=bytearray(b'\xa7'*0x2000);writes=set()
    def f(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little');pc+=n;return v
    def rd(addr):return int.from_bytes(ram[addr:addr+2],'little')
    def put(addr,v):ram[addr:addr+2]=u16(v);writes.add(addr)
    put(0x103f,obj);put(0x06f7+obj,xy[0]);put(0x071b+obj,xy[1]);writes.clear()
    before=bytes(ram)
    for _ in range(50):
        op=f(1)
        if op==0x9c:put(f(2),0)
        elif op==0xa9:a=f(2)
        elif op==0x8d:put(f(2),a)
        elif op==0xae:x=rd(f(2))
        elif op==0x22:
            assert f(3)==0x809B07
            a=int.from_bytes(args[i:i+2],'little');i+=2
        elif op==0x48:stack.append(a)
        elif op==0x29:a&=f(2)
        elif op==0x0d:a|=rd(f(2))
        elif op==0x09:a|=f(2)
        elif op==0xbc:y=rd(f(2)+x)
        elif op==0xbd:a=rd(f(2)+x)
        elif op==0xaa:x=a
        elif op==0x68:a=stack.pop()
        elif op==0x5c:
            assert f(3)==0x808d24 and i==4 and not stack
            assert writes=={0x637,0x639,0x635,0x62b,0x62d,0x62f,0x631,0x633}
            assert rd(0x635)==0x4000|obj and rd(0x639)==0x24 and rd(0x637)==0
            assert all(rd(p)==0 for p in (0x62d,0x62f,0x631,0x633))
            assert all(v==w or q in writes or q-1 in writes for q,(v,w) in enumerate(zip(ram,before)))
            assert (x,y)==xy and a==2
            return rd(0x62b)
        else:raise AssertionError((hex(pc-1),hex(op)))
    raise AssertionError('No spawn handoff')

def animation(rom,kind):
    # Native $808D24 initializes object's var0 with $062B and selects
    # script/tilemap via object ID 2. Script 24 00 loads that var0;
    # 11 0A dispatches into the native animation loop.
    def ptr(table):return int.from_bytes(read(rom,table+2*3,3),'little')|0x800000
    script=ptr(OBJECT_TABLE);maps=ptr(MAP_TABLE)
    assert read(rom,script,4)==bytes.fromhex('24 00 11 0a')
    loop=(script&0xff0000)|word(rom,script+4+2*kind)
    on,frame,offop,hidden,jump,lo,hi=read(rom,loop,7)
    assert (on,offop,hidden,jump)==(0x37,0x37,0xff,0x1a) and (lo|hi<<8)==loop&65535
    assert frame==kind
    def spritemap(f):return (maps&0xff0000)|word(rom,maps+2*f)
    mapaddr=spritemap(frame);raw=[];p=mapaddr
    for k in range(32):
        entry=read(rom,p,5);raw.append(entry);p+=5
        if entry[0]&2:break
    else:raise AssertionError('Unterminated spritemap')
    return frame,tuple(raw),(on&7,offop&7)

def verify(prior):
    out,report=build(prior)
    expected=animation(out,1);old=animation(prior,6)
    assert len(expected[1])==9 and len(old[1])==7
    assert expected[2]==old[2]==(7,7) and expected[1]!=old[1]
    cases=0
    for site,kind in [(p,'buy') for p in list(SITES)[:2]]+[(p,'trade') for p in list(SITES)[2:]+list(EQUIP_TRADE)]:
        table=BUY_CURSOR if kind=='buy' else TRADE_CURSOR
        rows=read(out,table+1,1)[0]
        for row,obj,alias in itertools.product(range(rows),range(0,0x24,2),(0,0x800000)):
            x,y,normal=read(out,table+5+3*row,3)
            assert normal==1 and x==0x80
            # Reproduce old narrower animation wherever old selector 6
            # was used, and prove identical sprite and anchor after patch.
            former=animation(prior,spawn(prior,site,obj,(x,y),alias))
            assert former==(old if site in SITES else expected)
            actual=animation(out,spawn(out,site,obj,(x,y),alias))
            assert actual==animation(out,normal)==expected
            cases+=1
    # Exact output includes no change outside 4 event-argument bytes
    # and checksum, so transaction, chest and other menus remain intact.
    assert word(out,0x80ffdc)^word(out,0x80ffde)==65535
    assert sum(out)&65535==word(out,0x80ffde)
    bad=bytearray(prior);bad[42]^=1
    for invalid in (bad,prior[:100]):
        try:build(invalid)
        except AssertionError:pass
        else:raise AssertionError('Bad input accepted')
    print(f"PASS {report['variant']}: {cases} row/object/alias cases; native wide animation, same anchor and blink timing; four exact argument edits; checksum and input rejection.")

if __name__=='__main__':
    for p in sys.argv[1:]:verify(Path(p).read_bytes())
