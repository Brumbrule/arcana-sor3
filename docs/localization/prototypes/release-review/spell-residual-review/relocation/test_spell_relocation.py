#!/usr/bin/env python3
"""ROM-bound verification and bounded 65816 cast model, not an emulator."""
from pathlib import Path
import sys,hashlib
# Sibling spell-residual-review contains the prior helper model.
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from test_cast_guard import run
from build_spell_relocation import *
# Prior count-only decompressor check, never materializes graphics.
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"item-residual-review"))
from audit_item_residuals import count_stream

def test(data,original):
    out=build(data)
    payload=read(out,GFX_START,OLD-GFX_START+1)
    assert payload==read(original,GFX_START,len(payload))
    assert count_stream(payload,1024)==214
    # Compare every valid/invalid cast path from Test34 including writes,
    # normalized only for the relocated table pointer and string pointer.
    cases=0
    for i in range(65536):
        old=run(data,i);new=run(out,i)
        if old[0]==0x87C31E:
            # Result pointer +1; final A/X/Y/P and branch identical. The
            # intermediate LDA pointer's NZ flags are superseded by final LDA.
            w=dict(old[5]);w[0x1598]+=1
            r=[old[6][0]+1]
            assert new==(*old[:5],w,r),(i,old,new)
        else: assert new==old,(i,old,new)
        cases+=1
    for a in REFS:
        assert read(out,a-1,4)==bytes.fromhex("bf d5 f2 89")
    assert read(out,SENTINEL_OPERAND-1,5)==bytes.fromhex("c9 71 f3 f0 05")
    for i in range(COUNT):
        assert names(out,NEW,END+1)[i]==names(data,OLD,END)[i]
    # Candidate pointer scan diff is reported, not suppressed.
    prev=audit.scan(data); nxt=audit.scan(out)
    assert prev==nxt,[(k,field,len(prev[k][field]),len(nxt[k][field])) for k in prev for field in prev[k] if prev[k][field]!=nxt[k][field]]
    return out,cases
if __name__=="__main__":
    original=Path(sys.argv[1]).read_bytes()
    assert audit.sha(original)=="819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e","exact private Test07 reference required"
    for path in map(Path,sys.argv[2:]):
        d=path.read_bytes();out,cases=test(d,original)
        print(path.name,"PASS",cases,"cast IDs, 78 identical strings, 214 compressed commands, 1024 output count, diff",sum(a!=b for a,b in zip(d,out)),audit.sha(out),hashlib.sha1(out).hexdigest())
