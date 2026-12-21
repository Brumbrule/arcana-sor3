#!/usr/bin/env python3
"""Test17b: use the long-name root for the field inventory category preview."""
import sys
from pathlib import Path
from build_field_items import off, read, sha, u16, ROOT, ROOT_REFS, root

INPUT = 'cb5b09568b4c323768bd67c0798c181398a1ebab07e3469c53ce5cc35a2fd031'
PREVIEW_REF = 0x8193B8
PREVIEW_CALL = bytes.fromhex('07 1b a1 07 07 ac a0 00 30 cb 08 01')
CHECKSUM = 0x80FFDC

def build(prior):
    assert len(prior) == 0x200000 and sha(prior) == INPUT
    # The category-preview event uses low-bank aliases ($07 / $08), unlike
    # the five interactive list events. Keep its call flags, bank and flow.
    start = PREVIEW_REF - 8
    assert read(prior, start, len(PREVIEW_CALL)) == PREVIEW_CALL
    assert read(prior, ROOT, len(root())) == root()
    assert all(read(prior, ref, 3) == ROOT.to_bytes(3, 'little') for ref in ROOT_REFS)
    out = bytearray(prior)
    p = off(PREVIEW_REF)
    out[p:p+2] = u16(ROOT & 0xFFFF)
    p = off(CHECKSUM)
    out[p:p+4] = b'\xff\xff\x00\x00'
    checksum = sum(out) & 0xFFFF
    out[p:p+4] = u16(checksum ^ 0xFFFF) + u16(checksum)
    assert sum(out) & 0xFFFF == checksum
    assert len(out) == len(prior)
    assert {i for i,(old,new) in enumerate(zip(prior,out)) if old != new} <= set(range(off(PREVIEW_REF),off(PREVIEW_REF)+2)) | set(range(p,p+4))
    return bytes(out)

if __name__ == '__main__':
    source,dest = map(Path,sys.argv[1:]); assert source.resolve() != dest.resolve()
    output = build(source.read_bytes()); dest.write_bytes(output); print(sha(output))
