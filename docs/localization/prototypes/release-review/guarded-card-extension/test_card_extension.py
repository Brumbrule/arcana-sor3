from pathlib import Path
import sys, hashlib
from build_card_extension import *

def rejected(fn,src):
    try: fn(src)
    except ValueError: return
    raise AssertionError('unexpected accepted input')

for p in map(Path,sys.argv[1:]):
    src=p.read_bytes(); snapshot=bytes(src); output=build(src)
    assert src==snapshot and rollback(output)==src
    assert output[PSTART:START]==PREFIX and output[START:END]==MARKER
    assert output[PSTART-1]==src[PSTART-1] and output[END]==src[END]
    for first,last in [(0x85EE9A,0x85F001),(0x85E340,0x85EA9D),(0x89F2D4,0x89F8A2),(0x85FC20,0x85FC9D),(0x88C600,0x88C7DB)]:
        lo,hi=offset(first),offset(last)+1
        assert output[lo:hi]==src[lo:hi]
    diffs=[i for i,(a,b) in enumerate(zip(src,output)) if a!=b]
    assert set(diffs)-set(range(HEADER,HEADER+4))==set(range(START,END))
    for fn,data in [(build,src[:100]),(build,output),(build,src+b'\0'),(rollback,src),(rollback,output[:100])]: rejected(fn,data)
    for fn,data,idx in [(build,src,PSTART),(build,src,START),(build,src,offset(0x85F090)),(rollback,output,PSTART),(rollback,output,START),(rollback,output,0x1000),(rollback,output,HEADER)]:
        bad=bytearray(data);bad[idx]^=1;rejected(fn,bytes(bad))
    name=INPUTS[sha(src)]
    outpath=Path(__file__).parent/('test37-'+name+'.sfc');outpath.write_bytes(output)
    print(name, 'input',sha(src),'output',sha(output),hashlib.sha1(output).hexdigest(),'diff bytes',len(diffs),'rollback exact, 12 invalid cases rejected')
