#!/usr/bin/env python3
"""Test07: slower timing only. Exact Test06 private diagnostic input."""
from pathlib import Path
import hashlib, json, sys

TEST06_SHA = 'd0f610ac4840652948510d0d4b9108ec4b32f99bd6ca26750fa92e7297287aac'
STEP = 2
WAIT = 120
NAME = 'Arcana_SOR_3.1b9_Defilement_Pixel_Test07.sfc'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def off(a):
    return ((a >> 16) & 0x7f) * 0x8000 + (a & 0x7fff)

def build(prior):
    assert len(prior) == 0x200000 and sha(prior) == TEST06_SHA
    r = bytearray(prior)
    # Assert neighboring instructions, not just immediate-value bytes.
    a = off(0x87F872)
    assert r[a:a+8] == bytes.fromhex('a9 01 00 80 03 a9 3c 00')
    r[a+1] = STEP
    r[a+6] = WAIT
    p = off(0x80FFDC)
    r[p:p+4] = b'\xff\xff\x00\x00'
    check = sum(r) & 0xffff
    r[p:p+4] = (check ^ 0xffff).to_bytes(2, 'little') + check.to_bytes(2, 'little')
    assert sum(r) & 0xffff == check
    diff = [i for i,(x,y) in enumerate(zip(prior,r)) if x!=y]
    assert set(diff) <= {a+1,a+6,*range(p,p+4)} and {a+1,a+6} <= set(diff)
    result = bytes(r)
    return result, dict(prior_sha256=TEST06_SHA,sha256=sha(result),size=len(r),
                        step_polls=STEP,dwell_polls=WAIT,changed_offsets=[f'0x{x:06X}' for x in diff])

def verify(base,actual):
    # Rebuild from the private b9 input with the original Test06 builder,
    # changing only its timing constants in this process. Run its existing
    # exhaustive opcode/viewport regression suite against the slower settings.
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-pixel-marquee'))
    import build_pixel_marquee as p
    import test_pixel_marquee as t
    p.STEP = t.STEP = STEP
    p.WAIT = t.WAIT = WAIT
    independently_rebuilt,_ = p.build(base)
    assert independently_rebuilt == actual
    t.verify(base)
    print('PASS: independently rebuilt slow ROM matches the two-immediate patch byte-for-byte')

if __name__ == '__main__':
    if len(sys.argv) not in (3,4):
        raise SystemExit('Usage: build_slow_marquee.py PRIVATE_TEST06.sfc OUTPUT_DIR [PRIVATE_BASE_3.1b9.sfc]')
    original=Path(sys.argv[1]).read_bytes()
    rom,meta=build(original)
    if len(sys.argv)==4:
        verify(Path(sys.argv[3]).read_bytes(),rom)
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    (dest/NAME).write_bytes(rom)
    (dest/'slow_marquee_manifest.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
