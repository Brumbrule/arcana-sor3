#!/usr/bin/env python3
"""Static behavioral model for the proposed two-instruction padding fix.

Not a 65C816 emulator, ROM builder, or executable game patch. Models only
the relevant string-copy/trim contract as documented in COMMON_STRING_ROUTINES.md.
Uses synthetic byte strings and optionally reads the existing name source/IPS
files in the maintainer's own checkout. No ROM or game assets required.
"""
import argparse
import re
from collections import Counter
from pathlib import Path

SPACE, NUL = 0x20, 0
PATCH_SITES = (0x87A9C1, 0x87BE48)

def terminates_after_space(lookahead, candidate):
    # 65C816 BIT #$DF sets Z exactly when the masked byte is zero;
    # neither A nor C is changed by immediate BIT.
    return (lookahead & 0xDF) == 0 if candidate else lookahead == SPACE

def expected_plain_prefix(record, candidate):
    """Independent literal oracle: first NUL or double space ends a name."""
    prefix = record.split(b"\x00", 1)[0].split(b"  ", 1)[0]
    return prefix.removesuffix(b" ") if candidate else prefix

def model_trim(record, candidate, carry=False):
    """Truncate_Strings: observes X, carry and NUL position in copied RAM."""
    ram = bytearray(record)
    x = 0
    while True:
        a = ram[x]
        if a == NUL:  # LDA then BEQ, carry unchanged
            return bytes(ram), x, carry
        carry = a >= SPACE  # CMP #$20
        if a == SPACE:
            lookahead = ram[x + 1]
            if not candidate:
                carry = lookahead >= SPACE  # legacy CMP #$20
            if terminates_after_space(lookahead, candidate):
                ram[x] = NUL
                return bytes(ram), x, carry
        x += 1

def model_copy(record, candidate, start=0x1581):
    """Text_to_RAM: $04 advances on copied nonterminal bytes, Y includes NUL.

    DBR, DP, M/X widths and entry state are assumed as in the disassembly.
    The extra CMP against Dbl_Space is redundant under the observed $2020
    constant, so the model does not execute this unreachable comparison.
    The loop is deliberately NOT a bounded new copy routine.
    """
    y, ptr = 0, start
    writes = {}
    while True:
        a = record[y]
        writes[ptr] = a
        if a == NUL:
            return writes, ptr, y + 1, True
        if a == SPACE and terminates_after_space(record[y + 1], candidate):
            writes[ptr] = NUL
            return writes, ptr, y + 1, True
        y += 1
        ptr = (ptr + 1) & 0xFFFF

def check_record(record, counts, starts=(0x1581, 0x15AF, 0x15FF, 0xFFFE)):
    legacy = expected_plain_prefix(record, False)
    fixed = expected_plain_prefix(record, True)
    changed = legacy != fixed
    old_ram, old_x, old_c = model_trim(record, False)
    new_ram, new_x, new_c = model_trim(record, True)
    assert old_ram.split(b"\x00", 1)[0] == legacy
    assert new_ram.split(b"\x00", 1)[0] == fixed
    assert (old_x, new_x) == (len(legacy), len(fixed))
    assert old_ram[:old_x] == record[:old_x]
    assert new_ram[:new_x] == record[:new_x]
    assert old_ram[old_x] == new_ram[new_x] == 0
    assert new_ram[new_x+1:] == record[new_x+1:]
    if changed:
        # Legacy lookahead CMP #$20 on NUL clears C; candidate BIT retains
        # C from the comparison with the current space. Known callers must
        # not rely on the old C value for this newly changed input.
        assert (old_c, new_c) == (False, True)
    else:
        assert old_c == new_c
    for start in starts:
        for candidate, prefix in ((False, legacy), (True, fixed)):
            writes, end, y, carry = model_copy(record, candidate, start)
            desired = prefix + b"\0"
            assert len(writes) == len(desired)
            assert all(writes[(start+i) & 0xFFFF] == b
                       for i, b in enumerate(desired))
            assert end == (start+len(prefix)) & 0xFFFF
            assert y == len(prefix)+1 and carry
            # Enemy suffix callers use DEY to get the NUL position.
            assert y-1 == len(prefix)
            assert (start+len(desired)) & 0xFFFF not in writes
            counts["copy runs"] += 1
    counts["records"] += 1
    counts["shortened records"] += changed
    counts["unchanged records"] += not changed

def ips_byte_map(path, addresses):
    """Read only explicitly written bytes at selected headerless LoROM addresses."""
    data = path.read_bytes()
    assert data[:5] == b"PATCH", path
    targets = {((a >> 16) & 0x7F)*0x8000 + (a & 0x7FFF): a
               for a in addresses}
    out, i = {}, 5
    while data[i:i+3] != b"EOF":
        offset = int.from_bytes(data[i:i+3], "big")
        size = int.from_bytes(data[i+3:i+5], "big")
        i += 5
        if size:
            for loc, addr in targets.items():
                if offset <= loc < offset+size:
                    out[addr] = data[i+loc-offset]
            i += size
        else:
            size = int.from_bytes(data[i:i+2], "big")
            value = data[i+2]
            for loc, addr in targets.items():
                if offset <= loc < offset+size:
                    out[addr] = value
            i += 3
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="existing SoR checkout (optional)")
    args = parser.parse_args()
    # Predicate check for every possible encoded byte, including accented
    # glyphs, controls and each possible lookahead after a space.
    assert [b for b in range(256) if terminates_after_space(b, True)] == [0, 0x20]
    assert [b for b in range(256) if terminates_after_space(b, False)] == [0x20]
    counts = Counter()
    for b in range(256):
        check_record(bytes([0x41, SPACE, b, 0x42, NUL]), counts)
    for width in (6, 7, 10, 12, 16, 19, 21, 23, 32):
        for length in range(width+1):
            check_record(b"A"*length+b" "*(width-length)+b"\0", counts)
    for row in (b"\0", b" A\0", b"A B\0", b"A  B\0", b"\xe9\x20\0",
                b"\xe9\x20\xe8\0", b"A\x20\x20\0"):
        check_record(row, counts)
    # Test the original 15-byte-equipment and 20-byte-spell edge cases.
    assert expected_plain_prefix(b"A"*15+b" \0", True) == b"A"*15
    assert expected_plain_prefix(b"A"*20+b" \0", True) == b"A"*20
    # Enemy suffix starts at returned terminator, not after a stale pad.
    row = b"A"*15+b" \0"
    for candidate in (False, True):
        got, ptr, y, carry = model_copy(row, candidate)
        suffix = b" A\0"
        for i, b in enumerate(suffix):
            got[(0x1581+y-1+i) & 0xFFFF] = b
        display = bytes(got[j] for j in sorted(got)).split(b"\0")[0]
        assert display == b"A"*15 + (b" A" if candidate else b"  A")
    print("Synthetic cases:", dict(counts))
    if args.repo:
        rows = (args.repo/"Code/names_sor_v3.asm").read_text(encoding="utf-8").splitlines()
        source_counts = Counter()
        changed_lines = []
        for line_num, line in enumerate(rows, 1):
            m = re.match(r'^\s*db\s+"([^"]*)"\s*,\s*\$00', line, re.I)
            if not m:
                continue
            record = m.group(1).encode("ascii") + b"\0"
            check_record(record, source_counts)
            if expected_plain_prefix(record, False) != expected_plain_prefix(record, True):
                changed_lines.append(line_num)
        print("Source cases:", dict(source_counts), "shortened source lines:", changed_lines)
        for file in ("fastrom_kando_a16.ips","sor_v3.ips","sor_v3.1_b9.ips"):
            addresses = [a+i for a in PATCH_SITES for i in (0,1)]
            hits = ips_byte_map(args.repo/file, addresses)
            # IPS non-overwrite is necessary, not sufficient, for a patch.
            # The prototype must also assert the actual original ROM bytes.
            assert not hits, (file, hits)
            print(file, ": neither candidate instruction is overwritten")
    print("PASS — static model only; actual ROM and emulator tests are still required.")

if __name__ == "__main__":
    main()
