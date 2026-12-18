# Standalone experimental single-space padding patch (SoR 3.1b9)

**Review candidate, not an accepted upstream fix.** This directory is deliberately not included from `Code/main_sor_v3.asm` or the translation template. It contains only the research patch, build/verification tooling, and a French user guide. No game ROM, save or translation asset is included.

## Target and scope

Target is an existing **unheadered, already-patched Seal of Rimsala 3.1b9 ROM**, based on upstream commit `0201d9be52201fba3535e429dc4696cf88d9732a` and release `sor_v3.1_b9.ips`. The upstream README describes the correct base patch order. This does not alter IDs, game rules, storage strides, or maximum text length. See [COMMON_STRING_ROUTINES.md](../../COMMON_STRING_ROUTINES.md) for the reasoning, call inventory and ABI caveat (the return carry of `Truncate_Strings` differs on the newly fixed input). The two routines do not cover every display path.

| FastROM address | Headerless LoROM offset | Expected original | Candidate |
|---|---|---|---|
| `$87A9C1` | `0x03A9C1` | `C9 20` (`CMP #$20`) | `89 DF` (`BIT #$DF`) |
| `$87BE48` | `0x03BE48` | `C9 20` | `89 DF` |

Immediate BIT tests the following byte for exactly NUL or space. Both instructions stay two bytes long. Only four bytes change on the expected input; the IPS has two ordinary 2-byte records. The SNES checksum/complement in the header is deliberately not recalculated, so that the experimental binary diff remains four bytes. The ROM digest will change; RetroAchievements recognition and save compatibility are not certified. Do not treat this version as an official supported achievement ROM.

## Distribution

- `sor31b9_trim_padding_test.ips` — 22-byte standard IPS, SHA-256 `f3ee911a0a264971807458c45a0c15e82eea35318dd1d4f19fd91c530d9c5d54`. IPS cannot check source bytes or version.
- `apply_checked.html` — offline checked alternative: reads the user's selected ROM locally and downloads a new copy. Requires 2 MiB size, header substring `SOR V3.1B9    ` at offset `0x7FC7`, and the two expected original instructions. Rejects a copier header, unexpected version/instructions and already applied patch. These are guards, not a whole-ROM fingerprint. It intentionally refuses other versions and modified headers. No network calls or external libraries; the input file remains unchanged.
- `sor31b9_trim_padding_test.zip` — IPS, HTML applier and French `LIRE_MOI.txt` in one convenience package.
- `trim_padding_test.asm` — equivalent review-only Asar source with expected-byte assertions. It **has not been assembled** on the current host; the actual IPS is produced by `build_ips.py`, not Asar. Do not include the ASM in the active loader without review.

## Reproduction and tests

From this directory:

```sh
python3 build_ips.py
python3 build_ips.py --check
python3 verify_package.py
node verify_checked.mjs
```

Verified on synthetic 2 MiB buffers (not an Arcana ROM): exact two IPS records, exactly four differing bytes, no length change, ZIP member integrity and checked HTML JavaScript produces the identical patched output. Six refusal paths tested (wrong size, copier header, wrong version, partial patch, wrong instruction, already applied), input preservation and stale file-selection prevention. The HTML script test uses mocked DOM elements, not a browser renderer. Optional `python3 verify_package.py --browser` requires Playwright/working Chromium; browser launch on the research host was unavailable. No actual game ROM was built, patched or emulated, and no game behavior is certified.

## Real-ROM validation gate

Use a legally obtained personal copy of the already-patched 3.1b9 ROM. The version marker and expected bytes must agree. Keep the unmodified ROM and test with copied/new saves. Compare patched and unpatched ROMs in an emulator, especially the single-padding-byte equipment/spell name case, treasure pickup (carry/inventory behavior), status messages/phrases, and enemy suffixes. The old English ROM may not exhibit the translated 15-byte case. Keep the test separate from RA Hardcore and note the test ROM is not the recognized digest. A successful emulator test and maintainer approval are required before integrating an executable change into the active build. Rollback: discard the test copy and return to the original.
