#!/usr/bin/env python3
"""Binary and limited opcode/script models. Not a full SNES emulator."""
from build_inventory_fixture import *

def z(rom,addr):
    start=off(addr); end=rom.index(0,start,off(POOL_LIMIT))
    return rom[start:end]

def run_loader(rom,inventory,page):
    """Run actual emitted pointer-writer bytes with a synthetic 32-slot page.
    Preserve sentinel RAM bytes; verify stack and write addresses."""
    ram=bytearray(b'\x5a'*65536)
    struct.pack_into('<H',ram,0x11b9,page)
    for i,v in enumerate(inventory): struct.pack_into('<H',ram,0x1419+2*i,v)
    # Model original (preserved) color+owner passes, using exact name records.
    for i in range(ROWS):
        item=inventory[page*ROWS+i]
        owner=((item>>8)+1)&255
        row=ROW_BUFFER+i*ROW_STRIDE
        color=0x0d if i%2==0 else 0x0e # both colors, no gameplay claim
        ram[row:row+2]=bytes([6,color])
        char=read(rom,0x85D625+owner*8,8)
        assert len(char)==8 and char[-1]==0 and 0 not in char[:-1]
        ram[row+2:row+11]=char[:-1]+b'\x08\x2e'
    original=bytes(ram)
    a=x=y=0
    pc=HOOK; short=False; c=False; zero=False; stack=[]; writes=set()
    def fetch(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little');pc+=n;return v
    def nz(v):
        nonlocal zero
        zero=(v==0)
    def rw(addr): return int.from_bytes(ram[addr:addr+2],'little')
    for _ in range(300):
        op=fetch(1)
        if op==0x4c: pc=0x870000|fetch(2)
        elif op==0xad: a=rw(fetch(2));nz(a)
        elif op==0x0a: c=bool(a&0x8000);a=(a*2)&0xffff;nz(a)
        elif op==0xaa: x=a;nz(x)
        elif op==0xbf: a=word(rom,fetch(3)+x);nz(a)
        elif op==0xa0: y=fetch(2);nz(y)
        elif op==0xda: stack.append(x)
        elif op==0xbd: a=rw(fetch(2)+x);nz(a)
        elif op==0x29: a&=fetch(2);nz(a)
        elif op==0xc9: v=fetch(2);c=(a>=v);zero=(a==v)
        elif op in (0x90,0xd0):
            delta=fetch(1)
            if (not c if op==0x90 else not zero):pc+=delta if delta<128 else delta-256
        elif op==0xa9:
            a=fetch(1 if short else 2);nz(a)
        elif op==0x99:
            addr=fetch(2)+y;n=1 if short else 2
            ram[addr:addr+n]=a.to_bytes(n,'little')
            writes.update(range(addr,addr+n))
        elif op==0xe2: assert fetch(1)==0x20;short=True
        elif op==0xc2: assert fetch(1)==0x20;short=False
        elif op==0xfa:x=stack.pop();nz(x)
        elif op==0xe8:x=(x+1)&0xffff;nz(x)
        elif op==0x98:a=y;nz(a)
        elif op==0x18:c=False
        elif op==0x69:a=(a+fetch(2)+int(c))&0xffff;nz(a)
        elif op==0xa8:y=a;nz(y)
        elif op==0xc0:v=fetch(2);c=(y>=v);zero=(y==v)
        elif op==0x6b:break
        else:raise AssertionError(f'Unsupported opcode {op:02x} at {pc-1:06x}')
    else:raise AssertionError('no RTL')
    expected={ROW_BUFFER+i*ROW_STRIDE+j for i in range(ROWS) for j in range(11,16)}
    assert writes==expected and not stack and not short
    assert all(ram[i]==original[i] for i in range(65536) if i not in expected)
    return ram

def render(rom,ram):
    """Trace root script text calls, exact coordinates, 1-slot stack.
    The existing b9 renderer/VWF is NOT executed."""
    assert read(rom,OLD_SCRIPT,len(OLD_HEADER))==OLD_HEADER
    script=OLD_SCRIPT+len(OLD_HEADER)
    assert read(rom,script,2)==b'\x02\x04';script+=2
    result=[]
    for i in range(ROWS):
        assert read(rom,script,3)==b'\x01\x04'+bytes([18+28*i])
        script+=3
        assert read(rom,script,1)==b'\x10'
        row=int.from_bytes(read(rom,script+1,3),'little')
        assert row==ROW_BUFFER+i*ROW_STRIDE
        script+=4
        # The owner subroutine must end before the independent indirect call.
        assert ram[row:row+2] in (b'\x06\x0d',b'\x06\x0e')
        assert ram[row+9:row+12]==b'\x08\x2e\0'
        assert read(rom,script,1)==b'\x14'
        p=int.from_bytes(read(rom,script+1,3),'little')
        assert p==row+12
        name_ptr=int.from_bytes(ram[p:p+3],'little')
        assert ram[p+3]==0 and name_ptr>>16==0x88
        display=z(rom,name_ptr)
        lines=display.split(b'\x0d\x08\x2e')
        assert len(lines)<=2 and all(width(rom,L)<=NAME_PIXELS for L in lines)
        assert all(0x20<=c<=0x7e or 0xe0<=c<=0xff for L in lines for c in L)
        result.append((ram[row+2:row+9],name_ptr,b' '.join(lines)))
        script+=4
    assert read(rom,script,1)==b'\0'
    return result

def verify(base,rom,m,debug):
    prior,first=vn.build(base,debug)
    assert sha(rom)==m['sha256']
    assert len(rom)==len(prior)==0x200000
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    addresses=set()
    for e in m['edits']:
        start=off(int(e['address'],16)); addresses.update(range(start,start+e['length']))
    assert all(i in addresses for i,(a,b) in enumerate(zip(rom,prior)) if a!=b)
    assert read(rom,0x87A340,0xC5)==read(prior,0x87A340,0xC5) # lower panel native
    assert read(rom,0x88E5D0,0x55)==read(prior,0x88E5D0,0x55) # lower panel script
    assert read(rom,LEGACY,COUNT*17)==read(prior,LEGACY,COUNT*17)
    assert read(rom,0x87A87E,12)==read(prior,0x87A87E,12) # chest success hook unchanged
    assert read(rom,NAME_TABLE,first['pool_bytes'])==read(prior,NAME_TABLE,first['pool_bytes'])
    # Native paging operands, all seven active table references, wrap,
    # selection bound, colors/owner loop bounds, and cursor bottom edges.
    for addr in PAGE_REF+[EMPTY_REF]:assert read(rom,addr,4)==b'\xbf'+u24(PAGE_TABLE)
    assert read(rom,0x879588,3)==b'\xc9\x07\0'
    assert read(rom,0x87A001,3)==b'\xc9\x07\0' and read(rom,0x87A017,3)==b'\xa9\x07\0'
    assert read(rom,0x87A28E,3)==b'\xc0\x74\0' and read(rom,0x87A2E6,3)==b'\xc0\x76\0'
    assert read(rom,0x8796BE,4)==bytes([0x3a,0x56,0x72,0x8e])
    # Verify page/selection index algebra for current + stored-page sort,
    # equip/discard slot index, next-slot read, empty-page check.
    seen=set()
    for page in range(PAGES):
        offset=word(rom,PAGE_TABLE+2*page)
        assert offset==page*ROWS
        for select in range(4,8):
            idx=offset+select-4
            seen.add(idx);assert 0<=idx<32
            assert idx*2==page*8+(select-4)*2
            if select<7: assert idx+1==offset+select-3
    assert seen==set(range(32))
    # Every name ID at every row of each page, varying owner/color;
    # invalid IDs test only our lookup (native earlier passes still use ID).
    checks=0
    for start in range(0,COUNT,32):
        inv=[(((0,5,0xff,8)[i%4])<<8)|((start+i)%COUNT) for i in range(32)]
        for page in range(PAGES):
            ram=run_loader(rom,inv,page)
            for i,(owner,ptr,name) in enumerate(render(rom,ram)):
                item=inv[page*ROWS+i];id=item&0xff
                expected=z(prior,0x880000|word(prior,NAME_TABLE+2*id))
                assert name==expected
                assert owner==read(rom,0x85D625+(((item>>8)+1)&255)*8,7)
                checks+=1
    inv=[0xff00]*32
    for page in range(PAGES):
        for _,_,name in render(rom,run_loader(rom,inv,page)):assert name==b''
    inv=[0xffff]*32
    for _,_,name in render(rom,run_loader(rom,inv,0)):assert name==b''
    # Run the existing narrow debug-helper CPU model, including the appended
    # stores, to check exact WRAM assignments and original guard behavior.
    if debug:
        from test_debug_fixture import CPU, CLEAR, assignments
        expected={}
        for first,words,v in CLEAR:
            for i in range(words): expected[first+2*i]=v
        expected.update(assignments())
        for slot,id in enumerate((81,86,85),6):expected[0x1419+slot*2]=0xff00|id
        c=CPU(rom,0,[0,1,5,9]);c.run()
        assert c.writes==set(expected) and all(c.word(addr)==v for addr,v in expected.items())
        c=CPU(rom,1,[0,1,5,9]);c.run();assert not c.writes
    print(f'PASS debug={debug}: {checks} displayed entries, 32 empty slots, lookup fallback; page/selection operands, stack/WRAM boundaries, unchanged prior assets')

if __name__=='__main__':
    base=Path(sys.argv[1]).read_bytes()
    for debug in (False,True):
        rom,m=build(base,debug)
        verify(base,rom,m,debug)
