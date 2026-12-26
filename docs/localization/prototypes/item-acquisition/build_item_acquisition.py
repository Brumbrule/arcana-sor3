#!/usr/bin/env python3
"""Test29: use the shared item names in chest success and full-inventory refusal."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'card-acquisition'))
from build_card_acquisition import Asm,off,read,u16,u24,sha,width,word
INPUTS={
    '27903b254c9262a0fc0945607798ef4b7eacd9986edf8d51fe287be1e291e6b6':False,
    '8e57fb2f8941d00f190f89872a4c02114e8d99688975fd74a33488368100f191':True,
}
ENTRY=0x87A872
LOADER=0x87F65F
LOADER_END=0x87F680
SUCCESS=0x87F647
ROOT=0x88E75F
FULL_ROOT=0x88904C
BUF=0x15AF
TABLE=0x88C600
COUNT=18
INV=0x13B9
SLOTS=24
# Temporary locations, not part of the production base.
# Chest number, content address, original equipment ID, Test28c card ID, Test29 item ID
CHESTS=((3,0x988AC3,85,4,11),(4,0x988ACF,81,7,7),(5,0x988ADB,86,1,17))

def loader():
    # A holds original item ID. Store a bounded far pointer, then return
    # the original ID. The native item insertion still controls capacity.
    a=Asm();a.emit(0x48);a.cmp(COUNT);a.branch(0x90,'valid');a.lda(0)
    a.label('valid');a.emit(0x0a,0xaa);a.put(0xbf,TABLE,3)
    a.put(0x8d,BUF,2);a.lda(TABLE>>16);a.put(0x8d,BUF+2,2)
    a.emit(0x68,0x60);return a.done()

def failure_script(prior):
    old=read(prior,FULL_ROOT,54)
    success=read(prior,ROOT,19)
    assert old[:17]==read(prior,0x888FEE,17)
    assert old[-2:]==success[-2:]==b'\x7f\x00'
    assert old[17:]==b"\rBut, I can't carry\rany more items.\x7f\x00"
    # Same existing "Found" + quoted name, but compact last sentence to
    # fit two-line item names in the native four-line message window.
    return success[:-2]+b"\rCan't carry more items."+old[-2:]

def names(rom):
    for i in range(COUNT):
        p=off(0x880000|word(rom,TABLE+2*i))
        end=rom.index(0,p)
        assert end-p<=40
        yield rom[p:end]

def build(prior,fixture=False):
    key=sha(prior)
    assert len(prior)==0x200000 and key in INPUTS,'Select exact private Test28c (either variant)'
    from_cards=INPUTS[key]
    out=bytearray(prior);edits=[]
    def change(a,before,after,why):
        assert len(before)==len(after) and read(out,a,len(before))==before,(hex(a),why)
        q=off(a);out[q:q+len(after)]=after
        edits.append((hex(a),len(after),why))
    assert read(prior,ENTRY,12)==bytes.fromhex('8a 20 5c a9 20 18 aa f0 58 4c 00 a9')
    assert read(prior,SUCCESS,24)==bytes.fromhex('a9 0a 00 22 47 9c 80 22 d2 85 98 a9 5f e7 85 00 a9 88 00 85 02 4c f5 a8')
    assert read(prior,ROOT,19)[11:15]==b'\x14'+u24(BUF)
    assert read(prior,0x87A8D3,12)==bytes.fromhex('a9 4c 90 85 00 a9 08 00 85 02 80 16')
    code=loader();assert LOADER+len(code)<=LOADER_END
    change(LOADER,b'\xff'*len(code),code,'Item chest-only bounded canonical pointer loader')
    change(ENTRY+2,u16(0xa95c),u16(LOADER&65535),'Only native item chest name-loader call')
    change(ENTRY+10,u16(0xa900),u16(SUCCESS&65535),'Reuse existing card success handler; no extra script/code copy')
    fail=failure_script(prior)
    assert len(fail)<=54
    change(FULL_ROOT,read(prior,FULL_ROOT,len(fail)),fail,'Full item message: pointer, quoted long name, concise refusal')
    widths=[]
    for name in names(prior):
        for script in (read(prior,ROOT,19),fail):
            expanded=script[4:11]+name+script[15:-2]
            lines=expanded.split(b'\r')
            assert len(lines)<=4 and all(width(prior,l)<=138 for l in lines)
            widths.extend(width(prior,l) for l in lines)
    # Legacy loader/wrapper/table and all other chest branches preserved.
    for a,n in ((0x87A958,42),(0x87AA18,34),(0x87A866,12),(0x87A87E,12),
                (0x87A8D3,12),(0x87A900,46),(SUCCESS,24),(ROOT,19),
                (0x85EE9A,360),(TABLE,476),(0x85F038,89),(0x83FA01,62),
                (0x888FEE,19),(0x889016,54),(0x889082,54)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    for num,a,original,card,item in CHESTS:
        old=u16(0 if from_cards else 2)+u16(card if from_cards else original)
        target=u16(1 if fixture else 2)+u16(item if fixture else original)
        assert read(prior,a,4)==old
        if old!=target:change(a,old,target,f'Temporary item fixture chest {num}' if fixture else f'Restore normal chest {num}')
        assert read(prior,a-8,8)==read(out,a-8,8)
    q=off(0x80FFDC);old=read(out,0x80FFDC,4)
    out[q:q+4]=b'\xff\xff\x00\x00';chk=sum(out)&0xffff;out[q:q+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    allowed={q for a,n,_ in edits for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert len(out)==len(prior) and sum(out)&65535==chk
    assert all(a==b or p in allowed for p,(a,b) in enumerate(zip(prior,out)))
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=len(code),reclaimed=0,max_line_width=max(widths),fixture=fixture)

if __name__=='__main__':
    args=sys.argv[1:];fixture='--fixture' in args
    src,dest=map(Path,[a for a in args if a!='--fixture'])
    assert src.resolve()!=dest.resolve()
    data,report=build(src.read_bytes(),fixture);dest.write_bytes(data);print(report)
