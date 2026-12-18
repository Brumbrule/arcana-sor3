#!/usr/bin/env python3
"""Independent narrow binary checks; NOT a full 65C816 or SNES emulator."""
from build_variable_names import *

def read(rom,a,n):
    return rom[off(a):off(a)+n]

def word(rom,a):
    return int.from_bytes(read(rom,a,2),'little')

def zstring(rom,a):
    assert NAME_TABLE+4*COUNT<=a<POOL_LIMIT
    start=off(a); end=rom.index(0,start,off(POOL_LIMIT))
    return rom[start:end]

def text_script(rom,a):
    """Interpret only the exact existing parser opcodes used by this fixture.
    Check single-level subroutine returns, pause + end, and ROM bounds."""
    assert read(rom,a,4)==b'\x10'+u24(SETUP_SCRIPT)
    a+=4
    result=bytearray()
    while a<POOL_LIMIT:
        op=read(rom,a,1)[0]; a+=1
        if op==0x10:
            addr=int.from_bytes(read(rom,a,3),'little'); a+=3
            assert addr>>16==0x88
            name=zstring(rom,addr)
            assert all(c==0x0d or 0x20<=c<=0x7e or 0xe0<=c<=0xff for c in name)
            result.extend(name)
        elif op==0x7f:
            assert read(rom,a,1)==b'\0'
            return bytes(result)
        else:
            assert op==0x0d or 0x20<=op<=0x7e
            result.append(op)
    raise AssertionError('no pause/end')

def run_helper(rom,id):
    """Execute the actual emitted narrow opcode subset, clobber A/X/DP
    during the two native JSLs to verify the stacked pointer survives."""
    pc=SUCCESS_JUMP
    a=x=0
    dp={0x20:id}
    stack=[]
    calls=[]
    c=False
    def fetch(n):
        nonlocal pc
        v=int.from_bytes(read(rom,pc,n),'little'); pc+=n; return v
    for _ in range(40):
        if pc in (0x87A900,0x87A8F5):
            assert not stack
            return pc,dp,calls
        op=fetch(1)
        if op==0x4c: pc=0x870000|fetch(2)
        elif op==0xa5: a=dp[fetch(1)]
        elif op==0xc9: c=a>=fetch(2)
        elif op==0xb0:
            delta=fetch(1)
            if c:pc+=delta if delta<128 else delta-256
        elif op==0x0a: a=(a<<1)&0xffff
        elif op==0xaa: x=a
        elif op==0xbf: a=word(rom,fetch(3)+x)
        elif op==0x48:stack.append(a)
        elif op==0x68:a=stack.pop()
        elif op==0xa9:a=fetch(2)
        elif op==0x85:dp[fetch(1)]=a
        elif op==0x22:
            addr=fetch(3)
            assert addr in (0x809C47,0x9885D2)
            if addr==0x809C47:assert a==10
            calls.append(addr)
            a=x=0xCAFE
            dp.update({0:0xABCD,2:0x1234,0x20:0xFFFF})
        else: raise AssertionError(hex(op))
    raise AssertionError('no exit')

def verify(base,rom,manifest,debug):
    original=legacy_names(base)
    assert len(rom)==len(base) and sha(rom)==manifest['rom_sha256']
    assert sum(rom)&0xffff==word(rom,0x80FFDE)
    assert word(rom,0x80FFDC)^word(rom,0x80FFDE)==0xffff
    permitted=set()
    for e in manifest['edits']:
        start=off(int(e['address'],16))
        permitted.update(range(start,start+e['length']))
    assert all(i in permitted for i,(a,b) in enumerate(zip(base,rom)) if a!=b)
    # The original call to Load_Equipment_name / Add_Equipment / BEQ full
    # remains unchanged; only the 3-byte success JMP is changed.
    assert read(rom,0x87A87E,9)==read(base,0x87A87E,9)
    assert read(rom,0x87A87E,9)==bytes.fromhex('8a 20 86 a9 20 3d aa f0 58')
    assert read(rom,0x87A8DF,0x0c)==read(base,0x87A8DF,0x0c)
    assert read(rom,0x888FEE,19)==read(base,0x888FEE,19)
    assert read(rom,0x87AA3D,0x24)==read(base,0x87AA3D,0x24)
    assert read(rom,SETUP_SCRIPT,15)==read(base,SETUP_SCRIPT,15)
    for i in range(COUNT):
        expected=OVERRIDES[i][0].encode('latin1') if i in OVERRIDES else original[i]
        name=0x880000|word(rom,NAME_TABLE+i*2)
        script=0x880000|word(rom,SCRIPT_TABLE+i*2)
        assert zstring(rom,name)==expected
        pc,dp,calls=run_helper(rom,i)
        assert pc==0x87A8F5 and dp[0]|(dp[2]<<16)==script
        assert calls==[0x809C47,0x9885D2]
        result=text_script(rom,script)
        # Replacing display-only newlines with spaces reconstructs name.
        assert result.replace(b'\r',b' ')==b'Found "'+expected+b'".'
        lines=result.split(b'\r')
        assert len(lines)<=MAX_LINES
        assert all(width(base,line)<=LINE_PIXELS for line in lines)
        old=read(base,LEGACY+17*i,17)
        if debug and i in OVERRIDES:
            old=OVERRIDES[i][1].encode('latin1').ljust(16,b' ')+b'\0'
        assert read(rom,LEGACY+17*i,17)==old
    for i in (121,255,256,0xffff):
        pc,dp,calls=run_helper(rom,i)
        assert pc==0x87A900 and dp=={0x20:i} and not calls
    assert (read(rom,HOOK,4)!=read(base,HOOK,4))==debug
    assert (read(rom,0x988044,8)!=read(base,0x988044,8))==debug
    for index,i in [(3,81),(4,86),(2,85)]:
        pos=0x988AA3+index*12
        assert read(rom,pos,8)==read(base,pos,8)
        assert read(rom,pos+8,4)==(struct.pack('<2H',2,i) if debug else read(base,pos+8,4))
    print('PASS',f'debug={debug}: 121 canonical names, scripts, pointer dispatches, width checks; 4 fallback IDs; legacy paths and checked edits')

if __name__=='__main__':
    base=Path(sys.argv[1]).read_bytes()
    for debug in (False,True):
        rom,manifest=build(base,debug)
        verify(base,rom,manifest,debug)
    for many in (b'W'*100, b'a '*1000):
        try: layout(base,many)
        except AssertionError: pass
        else: raise AssertionError('oversized layout was not rejected')
    print('PASS overlong unbreakable and multi-page messages rejected, not truncated')
