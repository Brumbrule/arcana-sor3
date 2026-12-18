#!/usr/bin/env python3
"""Synthetic integration test for the standalone patch and offline UI.
Optional Playwright test (requires its installed Chromium). No actual ROM needed.
"""
from pathlib import Path
import argparse
import tempfile
import shutil
import zipfile

ROOT = Path(__file__).resolve().parent
SIZE = 0x200000
SITES = (0x03A9C1, 0x03BE48)
MARKER = b'SOR V3.1B9    '


def fixture():
    data = bytearray([0xA5]) * SIZE
    data[0x7FC7:0x7FC7 + len(MARKER)] = MARKER
    for p in SITES:
        data[p:p+2] = bytes.fromhex('C9 20')
    return bytes(data)


def independently_apply(data, patch):
    assert patch.startswith(b'PATCH') and patch.endswith(b'EOF')
    out = bytearray(data)
    i = 5
    seen = []
    while patch[i:i+3] != b'EOF':
        address = int.from_bytes(patch[i:i+3], 'big')
        length = int.from_bytes(patch[i+3:i+5], 'big')
        assert length == 2
        seen.append((address, patch[i+5:i+5+length]))
        out[address:address+length] = patch[i+5:i+5+length]
        i += 5+length
    assert i+3 == len(patch)
    assert seen == [(p, b'\x89\xDF') for p in SITES]
    return bytes(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='store_true', help='also test the checked HTML application with Playwright/Chromium')
    args = parser.parse_args()
    clean = fixture()
    patch_path = ROOT / 'sor31b9_trim_padding_test.ips'
    expected = independently_apply(clean, patch_path.read_bytes())
    changes = [i for i,(before,after) in enumerate(zip(clean,expected)) if before != after]
    assert changes == [p+i for p in SITES for i in (0,1)]
    assert len(expected) == len(clean)
    with zipfile.ZipFile(ROOT / 'sor31b9_trim_padding_test.zip') as z:
        assert z.testzip() is None
        assert set(z.namelist()) == {patch_path.name, 'apply_checked.html', 'LIRE_MOI.txt'}
        for name in z.namelist():
            assert z.read(name) == (ROOT / name).read_bytes()
    print('PASS: IPS record decoding, exact four-byte diff, archive contents')
    if not args.browser:
        return
    from playwright.sync_api import sync_playwright
    wrong = bytearray(clean); wrong[0x7FC7] = 0
    partial = bytearray(clean); partial[SITES[0]:SITES[0]+2] = b'\x89\xDF'
    bad_opcode = bytearray(clean); bad_opcode[SITES[1]] = 0
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        temp = Path(tmp)
        source = temp / 'synthetic-only.sfc'; source.write_bytes(clean)
        system_chromium = shutil.which("chromium") or shutil.which("chromium-browser")
        browser = pw.chromium.launch(headless=True, **({"executable_path": system_chromium} if system_chromium else {}))
        page = browser.new_page(accept_downloads=True)
        page.goto((ROOT / 'apply_checked.html').as_uri())
        field = page.locator('#rom'); button = page.locator('#apply'); status = page.locator('#status')
        assert not button.is_enabled()
        for name, payload, expected_message in [
            ('short', b'test', 'Taille inattendue'),
            ('copier-header', bytes(512)+clean, 'en-tête de copieur'),
            ('wrong-version', wrong, 'Identifiant de version différent'),
            ('partial', partial, 'Instruction inattendue'),
            ('wrong-instruction', bad_opcode, 'Instruction inattendue'),
            ('already-patched', expected, 'déjà présentes'),
        ]:
            dummy = temp / (name+'.sfc'); dummy.write_bytes(payload)
            field.set_input_files(str(dummy))
            status.wait_for(state='visible')
            page.wait_for_function('(message) => document.querySelector("#status").textContent.includes(message)', arg=expected_message)
            assert not button.is_enabled(), name
        field.set_input_files(str(source))
        page.wait_for_function('!document.querySelector("#apply").disabled')
        assert 'Vérification réussie' in status.text_content()
        with page.expect_download() as downloaded:
            button.click()
        download = downloaded.value
        assert download.suggested_filename == 'synthetic-only-trim-padding-test.sfc'
        target = temp / 'generated.sfc'; download.save_as(target)
        assert target.read_bytes() == expected
        assert source.read_bytes() == clean
        browser.close()
    print('PASS: offline HTML success/download and six refusal scenarios; source untouched; byte-for-byte identical to IPS result')


if __name__ == '__main__':
    main()
