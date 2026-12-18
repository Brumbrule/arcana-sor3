#!/usr/bin/env python3
"""Build/verify the four-byte research IPS. No ROM input or game assets needed."""
from pathlib import Path
import argparse
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
SITES = (0x87A9C1, 0x87BE48)
EXPECTED = bytes((0xC9, 0x20))
REPLACEMENT = bytes((0x89, 0xDF))
IPS_NAME = 'sor31b9_trim_padding_test.ips'
ZIP_NAME = 'sor31b9_trim_padding_test.zip'


def lorom_offset(address):
    bank, offset = address >> 16, address & 0xFFFF
    if not (0x80 <= bank <= 0x9F and offset >= 0x8000):
        raise ValueError(f'not a supported FastROM LoROM address: {address:06X}')
    return ((bank & 0x7F) << 15) | (offset & 0x7FFF)


def ips_bytes():
    return b'PATCH' + b''.join(lorom_offset(a).to_bytes(3, 'big') + struct.pack('>H', len(REPLACEMENT)) + REPLACEMENT for a in SITES) + b'EOF'


def build_zip():
    with zipfile.ZipFile(ROOT / ZIP_NAME, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name in (IPS_NAME, 'apply_checked.html', 'LIRE_MOI.txt'):
            info = zipfile.ZipInfo(name, (2026, 12, 18, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (ROOT / name).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify existing IPS and package against sources without rewriting')
    args = parser.parse_args()
    patch = ips_bytes()
    if args.check:
        assert (ROOT / IPS_NAME).read_bytes() == patch
        with zipfile.ZipFile(ROOT / ZIP_NAME) as z:
            assert set(z.namelist()) == {IPS_NAME, 'apply_checked.html', 'LIRE_MOI.txt'}
            for name in z.namelist():
                assert z.read(name) == (ROOT / name).read_bytes()
    else:
        (ROOT / IPS_NAME).write_bytes(patch)
        build_zip()
    print(f'{IPS_NAME}: {len(patch)} bytes; four explicitly written ROM bytes')
    for a in SITES:
        print(f'${a:06X} -> file offset 0x{lorom_offset(a):06X}: {EXPECTED.hex(" ")} -> {REPLACEMENT.hex(" ")}')


if __name__ == '__main__':
    main()
