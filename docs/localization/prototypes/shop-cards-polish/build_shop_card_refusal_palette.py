#!/usr/bin/env python3
"""Test28c: preserve gray card-shop separators through both refusal outcomes."""
from pathlib import Path
import sys
from build_shop_cards_polish import off, read, sha, word, u16, GRAY, YELLOW, jump

INPUTS = {
    '6dceda9c7fdcffe1c17e5e1e0ed95dcc5de7e90bb98006fc5642b534a8d3caae': 'clean',
    'a4ab821e0d3a13d02ec024094fbd2b65f88991017c635cfdfa0ddb87dc1f4416': 'chest-fixture',
}
ENTRY = 0x83F9F0
EXIT = 0x83FA01
REFUSALS = ((0x83C0EC, 0x83FA15), (0x83C10E, 0x83FA2A))
RESTORE = bytes.fromhex('07 f9 9c 80 10 f9 83')
REFUSAL_NATIVE = bytes.fromhex('07 23 e5 83 02 00 07 00')

def build(prior):
    variant = INPUTS.get(sha(prior))
    assert len(prior) == 0x200000 and variant, 'Select exact private Test28 or Test28b'
    out = bytearray(prior)
    edits = []
    def change(a, before, after, why):
        assert len(before) == len(after) and read(out, a, len(before)) == before, (hex(a), why)
        p = off(a)
        out[p:p+len(after)] = after
        edits.append((hex(a), len(after), why))
    assert read(prior, 0x0D9590, 2) == b'\x31\x46'
    assert read(prior, 0x0D958E, 2) == b'\xff\x03'
    assert read(prior, ENTRY, 17) == GRAY + bytes.fromhex('07 d9 df 83') + jump(0x83C044)
    assert read(prior, 0x83C0B7, 12) == bytes.fromhex('07 60 e0 83 11 03 c3 c0 ec c0 0e c1')
    assert read(prior, 0x83C097, 3) == jump(EXIT)
    # First restore the list background, then restore the native yellow palette.
    # This avoids requesting yellow while the obsolete list is still on-screen.
    change(EXIT, YELLOW + RESTORE, RESTORE + YELLOW, 'Request background restore before native palette')
    assert read(prior, EXIT+17, 3) == jump(0x83C09E)
    for entry, wrapper in REFUSALS:
        assert read(prior, entry, 3) == jump(wrapper)
        assert read(prior, wrapper, 21) == YELLOW + REFUSAL_NATIVE + jump(entry+8)
        change(wrapper+4, YELLOW[4:5], GRAY[4:5], 'Keep separator gray during refusal')
    # No new commands, allocations, or changed purchase, text, or chest data.
    h = off(0x80FFDC)
    old = read(out, 0x80FFDC, 4)
    out[h:h+4] = b'\xff\xff\x00\x00'
    chk = sum(out) & 65535
    out[h:h+4] = old
    change(0x80FFDC, old, u16(chk^65535)+u16(chk), 'Header checksum')
    allowed = {p for a,n,_ in edits for p in range(off(int(a,16)),off(int(a,16))+n)}
    assert len(out) == len(prior) and sum(out)&65535 == chk
    assert all(a == b or p in allowed for p,(a,b) in enumerate(zip(prior,out)))
    return bytes(out), dict(variant=variant, sha256=sha(out), edits=edits, changed=sum(a!=b for a,b in zip(prior,out)), allocated=0)

if __name__ == '__main__':
    src,dest = map(Path,sys.argv[1:])
    assert src.resolve() != dest.resolve()
    data,report = build(src.read_bytes())
    dest.write_bytes(data)
    print(report)
