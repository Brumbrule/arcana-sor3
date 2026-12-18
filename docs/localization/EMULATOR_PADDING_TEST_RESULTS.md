# Trim-padding prototype — first emulator A/B results

**Date:** 2026-12-18 (user-local date). **Baseline:** SoR 3.1b9, `0201d9be52201fba3535e429dc4696cf88d9732a`. **Prototype:** `00ab43a40d48a99e5386d56dffdeba9fbb835c8b`.

## Fixture and procedure

Two private, headerless test ROM copies were prepared from the same b9 base. Both contain identical temporary French equipment-name and treasure-content edits for three early Balnia Temple chests. ROM A is the control; ROM B differs from ROM A only in the four bytes of the experimental padding correction (including identical ROM header checksum fields, intentionally preserved for the isolated comparison).

| Instruction | A | B |
|---|---|---|
| $87A9C1, Truncate_Strings | C9 20 | 89 DF |
| $87BE48, Text_to_RAM | C9 20 | 89 DF |

Fixture SHA-256 values recorded at preparation:

- A: `ecaf286a7d58397719c2a43492e0ad1f33e3395a71f04d98239f7e2cad3554ae`
- B: `7ff4a94a983edc5e66862664d3e74d0163851e141b132895cd1a2590fb63691e`

The user manually opened the same three chests in each ROM in an emulator, supplying a screenshot of each resulting treasure message. The emulator/version, runtime traces and a post-run ROM hash were not supplied. These results are visual observations, not an instrumented emulator test.

## Observations

| Chest | Item ID (decimal) | Encoded name length (bytes, excluding padding and NUL) | A: observed message | B: observed message |
|---|---:|---:|---|---|
| 3 | 81 | 14 | `Found "Petit bouclier".` | `Found "Petit bouclier".` |
| 4 | 86 | 15 | `Found "Bouclier dragon ".` | `Found "Bouclier dragon".` |
| 5 | 85 | 16 | `Found "Bouclier argenté".` | `Found "Bouclier argenté".` |

The 15-byte name's extra trailing padding space is visible before the closing quotation mark in A and absent in B. For the 14- and 16-byte examples there is no visible truncation or padding regression. The accented é is correctly rendered in both 16-byte examples. In the treasure-message context all three expected B outcomes were observed. ROM binaries and user screenshots are not included in this repository.

## Follow-up: ROM B equipment menu

Four additional user screenshots show the acquired shields in Rooks' equipment list, first unequipped and then successively equipped. Names remain complete in the list and the lower equipment panel; the accented character renders correctly. The equipment-owner label moves from one shield to the next, and the previous shield remains in the list.

| Equipped shield | Displayed attack | Displayed physical defense | Displayed magical defense | Displayed critical rate |
|---|---:|---:|---:|---:|
| None | 32 | 9 | 0 | 3% |
| Petit bouclier (14 bytes) | 32 | 12 | 0 | 3% |
| Bouclier dragon (15 bytes) | 32 | 42 | 25 | 3% |
| Bouclier argenté (16 bytes) | 32 | 36 | 20 | 3% |

No visible equipment-menu issue was observed. This is a ROM B-only smoke test: displayed stat changes are observed, not independently verified against source stat tables or a ROM A equip sequence. Memory inspection remains pending. The 16-byte French name approaches the right boundary of the list and the stat-icon column in the lower panel. Future variable-length storage must address rendered pixel width separately rather than assume that longer strings fit the existing UI.


Three further screenshots show (1) explicit unequip, with the three shields still listed and display stats returning to 32/9/0/3%; (2) a subsequent inventory check showing the same three unequipped shields and stats after the requested save/reload procedure; and (3) re-equipping the 15-byte Bouclier dragon, restoring 32/42/25/3%. The user supplied these in response to the in-game save/reload and re-equip instructions, but the exact save/reload method was not independently confirmed or instrumented. No visible inventory loss or equip/unequip issue was observed. This completes the requested visual treasure/equipment smoke-test sequence; persistent-save behavior remains conditional on the actual reload method. ROM A equipment-menu comparison, full caller coverage and debugger traces remain outstanding.

## Scope and next tests

This reproduces the single-padding-byte bug and supports the correction in the treasure acquisition display path, which uses Truncate_Strings according to the static caller audit. It does **not** independently validate Text_to_RAM or all callers, confirm all inventory behavior, registers/flags or adjacent RAM, or raise the equipment-name length ceiling. The carry-flag difference documented in [COMMON_STRING_ROUTINES.md](COMMON_STRING_ROUTINES.md) remains an open review item. No integration into the runtime build is implied.

Next:
- If further equipment regression checks are needed, explicitly confirm native save/reload method, compare ROM A and source stat tables, and inspect memory.
- Exercise Text_to_RAM independently (spell names at 19/20/21 bytes, card/item messages, enemy suffix composition) with matched A/B fixtures and, where possible, debugger traces and return-flag checks.
- Keep player-level, equipment and other convenience changes for future diagnostic fixtures separate from the candidate production patch, matched between A and B where relevant.

This is a research-only record for maintainer review prior to any production change or upstream pull request.
