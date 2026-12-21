#!/usr/bin/env python3
"""Narrow instruction/parser checks, not full emulator."""
from build_chest_full import *
from test_variable_names import run_helper,text_script
import struct

def simulate_failure(rom,ident):
    # Execute the real newly emitted instructions, including old fallback,
    # against sentinel-filled WRAM. The original insertion routine
    # stores ident in $20 and returns A=0 on the full branch.
    ram=bytearray(b'\xa7'*0x2000)
    struct.pack_into('<H',ram,0x20,ident)
    original=bytes(ram)
    pc=HOOK; a=x=0; carry=False; trace=[]
    def fetch(n):
        nonlocal pc
        value=int.from_bytes(read(rom,pc,n),'little');pc+=n
        return value
    def store(addr,value):
        struct.pack_into('<H',ram,addr,value);trace.append(addr)
    for _ in range(50):
        if pc==RETURN:break
        op=fetch(1)
        if op==0x4c:pc=0x870000|fetch(2)
        elif op==0xa5:a=int.from_bytes(ram[fetch(1):][:2],'little')
        elif op==0xc9:carry=a>=fetch(2)
        elif op==0xb0:
            d=fetch(1)
            if carry:pc+=d if d<128 else d-256
        elif op==0x0a:a=(a*2)&0xffff
        elif op==0xaa:x=a
        elif op==0xbf:a=word(rom,fetch(3)+x)
        elif op==0x8d:store(fetch(2),a)
        elif op==0xa9:a=fetch(2)
        elif op==0x85:store(fetch(1),a)
        elif op==0x80:
            d=fetch(1);pc+=d if d<128 else d-256
        else:raise AssertionError((hex(pc),hex(op)))
    else:raise AssertionError('no return')
    assert ram[0x1419:0x1459]==original[0x1419:0x1459]
    assert ram[0x18e3:0x18eb]==original[0x18e3:0x18eb]
    addr=int.from_bytes(ram[:3],'little')
    if ident>=COUNT:
        assert addr==0x089082 and trace==[0,2] and ram[BUFFER:BUFFER+17]==original[BUFFER:BUFFER+17]
        return
    assert trace==[BUFFER,BUFFER+2,0,2]
    allowed={q for start in trace for q in (start,start+1)}
    assert all(i in allowed or a==b for i,(a,b) in enumerate(zip(ram,original)))
    assert addr==SCRIPT
    ptr=int.from_bytes(ram[BUFFER:BUFFER+3],'little')
    assert ptr==(0x880000|word(rom,NAME_TABLE+2*ident))
    # Root setup and indirect name call are sequential, not nested.
    script=read(rom,addr,SCRIPT_N)
    assert script[CALL_OFFSET:CALL_OFFSET+4]==b'\x14'+u24(BUFFER)
    start=off(ptr)
    data=rom[start:rom.index(0,start,off(POOL_LIMIT))]
    assert data==name(rom,ident)
    msg=script[4:CALL_OFFSET]+data+script[CALL_OFFSET+4:-2]
    assert len(msg.split(b'\r'))<=4
    assert all(width(rom,L)<=LINE_PIXELS for L in msg.split(b'\r'))
    assert script[-2:]==b'\x7f\0'
    return msg

def main():
    before=Path(sys.argv[1]).read_bytes()
    after,report=build(before)
    assert sha(after)==report['sha256']
    assert read(after,0x87AA3D,0x24)==read(before,0x87AA3D,0x24) # insertion unchanged
    assert read(after,0x87A87E,12)==read(before,0x87A87E,12) # dispatch and success unchanged
    assert read(after,OLD_SCRIPT,SCRIPT_N)==read(before,OLD_SCRIPT,SCRIPT_N)
    edits=[(HOOK,3),(HELPER,len(helper())),(SCRIPT,SCRIPT_N),(0x80FFDC,4)]
    allowed={i for s,n in edits for i in range(off(s),off(s)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,after)))
    for ident in range(COUNT):
        simulate_failure(after,ident)
        pc,dp,calls=run_helper(after,ident)
        assert pc==RETURN and calls==[0x809C47,0x9885D2]
        script=dp[0]|(dp[2]<<16)
        assert text_script(after,script)==text_script(before,script)
    for bad in (121,255,256,65535):simulate_failure(after,bad)
    for i in (85,81,86):
        print(f'ID {i}: '+simulate_failure(after,i).decode('latin1').replace('\r',' / '))
    assert word(after,0x80FFDC)^word(after,0x80FFDE)==0xffff
    assert len(before)==len(after)==0x200000
    print('PASS: 121 full-path + 121 success-path cases; 4 fallback IDs; bounded scratch writes; exact changed ranges; width/checksum.')
    print(report)
if __name__=='__main__':main()
