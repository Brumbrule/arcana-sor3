#!/usr/bin/env python3
from build_shop_items_palette import *
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shop-items'))
import test_shop_items as prev

def check_event(rom,entry,command,palette):
    # Model script 1A absolute same-bank JMP and 07 palette/native calls.
    # Native 1A handler $009140 only changes the script PC, not result.
    pc=entry;calls=[];color=None;result=0xBEEF
    for _ in range(4):
        code=read(rom,pc,1)[0]
        if code==0x1a:
            pc=(pc&0xff0000)|int.from_bytes(read(rom,pc+1,2),'little')
        elif read(rom,pc,4)==GRAY[:4]:
            c=read(rom,pc,10);assert c==palette
            addr=int.from_bytes(c[4:7],'little');dest=0x420+2*c[7];n=int.from_bytes(c[8:10],'little')
            assert dest==0x424 and n==2
            color=int.from_bytes(read(rom,addr,n),'little');calls.append('palette');pc+=10;result=0
        else:
            assert read(rom,pc,len(command))==command;calls.append('native');pc+=len(command);result=0x1234
    assert pc==entry+len(command) and calls==['palette','native'] and result==0x1234
    assert color==(0x4631 if palette==GRAY else 0x03ff)

def main():
    prior=Path(sys.argv[1]).read_bytes();after,rep=build(prior)
    for a,c,p in HOOKS:check_event(after,a,c,p)
    allowed={i for a,n,_ in rep['edits'] for i in range(off(a),off(a)+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,after)))
    # Both original yellow sale-confirmation and refusal palette commands.
    for a in (0x83C914,0x83C96C,0x83C6B6):assert read(after,a,10)==YELLOW
    print('PASS: all seven local event paths, exact native gray/yellow and continued original execution.')
    # Run previous Test15 real CPU routine tests against the corrected image.
    test14=Path(sys.argv[2]).read_bytes();base,base_rep=prev.build(test14);assert base==prior
    prev.build=lambda _: (after,{'edits':base_rep['edits']+rep['edits']})
    sys.argv=[sys.argv[0],sys.argv[2]];prev.main()
if __name__=='__main__':main()
