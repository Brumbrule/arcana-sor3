#!/usr/bin/env python3
"""Read-only combined reference audit on exact private Test32b images.

No ROM contents or copyrighted assets are emitted. A matching raw word is
not evidence of an executed access. The diagnostic ranges remain reserved.
"""
import argparse
import hashlib
import json
from pathlib import Path

SIZE = 0x200000
SPANS = {
    "cards": (0x85F038, 0x85F090),
    "items": (0x85EE9A, 0x85F001),
    "spells": (0x85E356, 0x85E9F4),
}
BASE = {"cards": 0x85F038, "items": 0x85EE9A, "spells": 0x85E340}
CANONICAL = {
    "cards": (0x85FC20, 8, 0x85FC20 + 126),
    "items": (0x88C600, 18, 0x88C600 + 476),
    "spells": (0x89F2D4, 78, 0x89FFFF),
}
HASHES = {
    "46d033c57ab15d39b3e53d015cc9f1ad6b41ca0a3ee4057d51a8b78ef0c3acca":
        ("normal", "19710075e8723c0da64f07ce2b28e27205d6b9cc14093613d4d632774fb3622d"),
    "088b593b764cba773483dcfb70b87eb38e03d288002205309dd63c82da6dc9a2":
        ("item-chests", "ce1df6fc5158c53c04d93c70b20424689a957298a63b3310710a59058939e99d"),
}
# Surviving base operands (not necessarily executed).
OLD_WORD_SITES = {
    "cards": {0x879714, 0x87A943},
    "items": {0x83D3EE, 0x83D740, 0x83D889, 0x83DB47, 0x83DD21,
              0x8789A3, 0x8789AC, 0x87A17A, 0x87A183, 0x87A96D, 0x87BE65},
    "spells": {0x878169, 0x8788CE, 0x8788D7, 0x87A1FE, 0x87A207, 0x87C306},
}
# Compare exact surviving redirections and guards rather than assuming
# that all historical loader bytes were physically deleted.
GUARDS = {
    0x879711: "6b e8 bf 38 f0 85", 0x87A941: "60 bf 38 f0 85",
    0x83E00D: "0f fc 85", 0x85F66C: "85 00 8d", 0x85F6D4: "3e f7 85",
    0x83D3E1: "4c 80 f6", 0x83D734: "4c a0 f8",
    0x83D878: "4c 20 f8", 0x83DB39: "4c b0 f6", 0x83DD10: "4c 50 f7",
    0x87A15F: "4c a8 fb", 0x87A873: "20 5f f6",
    0x859975: "7a fc 87", 0x85999A: "7a fc 87",
    0x85F1D2: "a4 f4 87", 0x85F257: "a4 f4 87",
    0x85F2AC: "a4 f4 87", 0x85F2D5: "a4 f4 87",
    0x87A1E3: "4c 11 fc", 0x859B55: "74 fe 87",
    0x859B7A: "74 fe 87", 0x87C2FB: "4c 50 fd",
    0x878149: "20 da fa", 0x878154: "22 f8 fa 87",
    0x87FADA: "c9 4e 00 90 08 c9 52 00",
    0x87FD50: "08 ad 27 11 c9 01 00 90 1b c9 4e 00",
    0x888EA6: "14 af 15 00", 0x888EB1: "14 c7 15 00",
    0x888EBC: "14 df 15 00", 0x888E8F: "e1 8e 88",
    0x85F090: "00", 0x85F001: "00 00 00",
}
EXPECTED = {"cards": (48, 3, 27), "items": (134, 6, 15), "spells": (173, 5, 11)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def offset(address):
    return ((address >> 16) & 0x3F) * 0x8000 + (address & 0x7FFF)


def address(offset_):
    return 0x808000 + (offset_ // 0x8000 << 16) + offset_ % 0x8000


def mapped(address_):
    """Ordinary 2 MiB LoROM aliases; SRAM/CPU I/O/WRAM excluded."""
    bank, word = address_ >> 16, address_ & 0xFFFF
    if bank in (0x7E, 0x7F):
        return None
    if word < 0x8000 and (not bank & 0x40 or bank & 0x7F >= 0x70):
        return None
    return offset(address_)


def read(data, at, n):
    return data[offset(at):offset(at) + n]


def overlap(start, end):
    return any(offset(s) < end and start < offset(e) for s, e in SPANS.values())


def scan(data):
    result = {k: {"inside24": [], "base24": [], "base16": []} for k in SPANS}
    ranges = {k: (offset(s), offset(e)) for k, (s, e) in SPANS.items()}
    for p in range(len(data) - 1):
        word = data[p] | data[p + 1] << 8
        far = word | data[p + 2] << 16 if p + 2 < len(data) else None
        target = mapped(far) if far is not None else None
        for k, (start, end) in ranges.items():
            if word == BASE[k] & 0xFFFF:
                result[k]["base16"].append(address(p))
            if target is not None:
                if start <= target < end:
                    result[k]["inside24"].append((address(p), far))
                if target == offset(BASE[k]):
                    result[k]["base24"].append((address(p), far))
    return result


def verify(data, prior=None):
    digest = sha(data)
    require(len(data) == SIZE and digest in HASHES, "Select an exact Test32b image")
    variant, expected_prior = HASHES[digest]
    checksum = int.from_bytes(data[0x7FDE:0x7FE0], "little")
    require(sum(data) & 0xFFFF == checksum and
            int.from_bytes(data[0x7FDC:0x7FDE], "little") == checksum ^ 0xFFFF,
            "ROM checksum mismatch")
    for k, (s, e) in SPANS.items():
        require(not any(read(data, s, e - s)), f"{k}: not all zero")
    for a, raw in GUARDS.items():
        expected = bytes.fromhex(raw)
        require(read(data, a, len(expected)) == expected, f"Guard differs at {a:06X}")
    canonical = {}
    for k, (table, count, limit) in CANONICAL.items():
        ranges = []
        for i in range(count):
            a = (table & 0xFF0000) | int.from_bytes(read(data, table + 2 * i, 2), "little")
            require(table + 2 * count <= a < limit, f"{k} ID {i}: pointer out of pool")
            start = offset(a)
            end = data.index(0, start, offset(limit)) + 1
            require(not overlap(start, end), f"{k} ID {i}: overlaps candidate region")
            ranges.append((start, end))
        require(ranges[0][1] == ranges[0][0] + 1, f"{k}: empty sentinel")
        canonical[k] = {"entries": count, "max_end_offset_exclusive": max(e for _, e in ranges)}
    # Test10 compact raster metadata: decode actual pointers and row lengths.
    rasters = {}
    for i in range(121):
        m = int.from_bytes(read(data, 0x84E800 + i * 4 + 2, 2), "little")
        if m:
            require(0xE800 + 121 * 4 <= m < 0xFFFF, "Invalid raster metadata")
            raw = read(data, 0x840000 | m, 4)
            start, stride = int.from_bytes(raw[:3], "little"), raw[3]
            end = offset(start) + stride * 12
            require(stride and start & 0xFFFF >= 0x8000 and
                    end <= (offset(start) // 0x8000 + 1) * 0x8000 and
                    not overlap(offset(start), end), "Invalid/overlapping raster")
            rasters[i] = (start, stride)
    require(len(rasters) == 120 and len(set(rasters.values())) == 120, "Unexpected raster layout")
    hits = scan(data)
    for k, found in hits.items():
        count = tuple(len(found[f]) for f in ("inside24", "base24", "base16"))
        require(count == EXPECTED[k], f"{k}: reference inventory changed: {count}")
        require(OLD_WORD_SITES[k] <= set(found["base16"]), f"{k}: missing legacy operand")
    raster_hits = {}
    for p, q in hits["cards"]["inside24"]:
        for i, (start, stride) in rasters.items():
            if offset(start) <= offset(p) and offset(p) + 3 <= offset(start) + stride * 12:
                raster_hits[p] = i
    require(len(raster_hits) == 15, "Expected 15 raw matches in existing diagnostic rasters")
    prior_result = None
    if prior is not None:
        require(len(prior) == SIZE and sha(prior) == expected_prior, "Wrong exact Test32 baseline")
        allowed = set(range(offset(0x85E356), offset(0x85E9F4))) | set(range(0x7FDC, 0x7FE0))
        changed = {i for i, (a, b) in enumerate(zip(data, prior)) if a != b}
        require(changed <= allowed and len(changed) == 1621, "Unexpected Test32b diff")
        require(scan(prior) == hits, "Raw reference inventory changed by zero-fill")
        prior_result = {"actual_changed_bytes": len(changed), "special_spell_records_and_flags_unchanged": True}
    return {
        "variant": variant, "sha256": digest, "rom_bytes": len(data),
        "zero_filled_candidate_bytes": sum(e-s for s,e in SPANS.values()),
        "reclaimed_bytes": 0, "allocated_bytes": 0, "guard_checks": len(GUARDS),
        "canonical": canonical, "raster_count": len(rasters),
        "raw_card_hits_inside_rasters": {f"{p:06X}": i for p,i in raster_hits.items()},
        "prior_comparison": prior_result,
        "raw_reference_inventory": hits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--prior", type=Path, help="Optional exact Test32 baseline")
    args = parser.parse_args()
    try:
        result = verify(args.rom.read_bytes(), args.prior.read_bytes() if args.prior else None)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Audit failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
