#!/usr/bin/env python3
"""Regression: both category preview and interactive mode target the same root."""
import sys
from pathlib import Path
from build_field_items_preview import *
from test_field_items import verify

def test(prior, patched):
    assert patched == build(prior)
    # All six actual event call sites invoke the same shared loader/root,
    # including low-bank aliases used by category preview.
    for ref in (PREVIEW_REF, *ROOT_REFS):
        call = read(patched, ref-8, 12)
        assert call[0] == call[4] == 7 and call[11] == 1
        assert int.from_bytes(call[1:4], 'little') | 0x800000 == 0x87A11B
        assert int.from_bytes(call[5:8], 'little') | 0x800000 == 0x80A0AC
        assert int.from_bytes(call[8:11], 'little') | 0x800000 == ROOT
    # Cards category preview stays unchanged, as do event control bytes.
    assert read(patched, 0x819396, 0x12) == read(prior, 0x819396, 0x12)
    assert read(patched, 0x8193BA, 0x11) == read(prior, 0x8193BA, 0x11)
    assert bytes.fromhex('07 1b a1 07 07 ac a0 00 30 cb 08 01') not in patched
    verify(patched)
    print('PASS: all six field item render sites, Cards preview unchanged, delta restricted to two pointer bytes and ROM checksum.')

if __name__ == '__main__':
    test(*(Path(p).read_bytes() for p in sys.argv[1:]))
