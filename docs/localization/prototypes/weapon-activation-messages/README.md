# Test23 — long equipment activation announcements (research)

Based on Test22 (SHA-256
`0d20196f141345755d40ba91aae1c5daa3bb5b6e5e165c9f037d5c6579e9d056`).
The live Test22 recording confirmed the compact panel was acceptable and
showed the diagnostic long weapon name in the menu but the legacy weapon
name in its activation announcement.

## Scope and design

The active weapon/shield ID is already selected by the native announcement
routine at `$87:C292`, using the acting party slot `$1121`, activation
type `$18C1`, and the low byte of `$1283,X` (weapon) or `$12B3,X`
(shield). Its prior fixed-stride equipment-name copy used scratch `$1598`.
At `$87:C2B2`, replace the native LDX #17 with a JMP to a 40-byte helper
at `$87:F4C0` (checked fill space before `$87:F500`). Valid IDs 1–120
read the already-wrapped shared canonical pointer from `$88:E800` and
put the pointer in the same name scratch; the native actor setup and
parser entry `$87:C2D2` remain. Zero/out-of-catalogue IDs restore entry
status, replay the displaced LDX, and resume the original fixed-record
path and script. No claim that corrupt IDs are safe in the native fallback.

A 29-byte script at `$88:E700` is derived from the exact private input
script at `$88:8907`. Keep the original setup, actor call, wording,
exclamation, pause and end. Explicitly reset X origin as in Test19b,
remove invisible padding at the end of the actor phrase, and change the
name call to the existing indirect opcode. All 120 names fit in one or
two lines, including punctuation (maximum 95 native-font pixels versus
138-pixel conservative message budget). The actor phrase takes one line.
No new strings, font assets, or persistent WRAM/VRAM.

No edits to spell selection or effect data, targeting, cost, recovery,
animation, equipment stats, Test22 menu/poll, encounter rate or other
message handlers. In particular equipment 15 still points to healing
spell ID `$1E`, not offensive spell ID `$17` (Armageddon); see Test22
live feedback. This is a display-only change, not a balance change.
The native result routine reloads its own target name as before.

ROM allocation: 40 code bytes + 29 script bytes = **69 newly occupied ROM
bytes**, plus replacement of the 3-byte hook and 4-byte checksum field.
The ROM remains 2,097,152 bytes. No performance gain asserted.

## Reproduction and bounded tests

```sh
python docs/localization/prototypes/weapon-activation-messages/build_weapon_activation.py PRIVATE_TEST22.sfc PRIVATE_TEST23.sfc
python docs/localization/prototypes/weapon-activation-messages/test_weapon_activation.py PRIVATE_TEST22.sfc
```

Output SHA-256:
`2d4e115aa7144dc366f3a3462a47366f7ffdbf0afe9b71de3ca4d048e964933b`.

PASS: 16,384 instruction-level selection and hook cases (7,680 canonical,
8,704 native fallback), covering all low-byte IDs, both equipment slots,
four actor indexes, two high-byte values, four activation flag values,
and both entry carry states. Verify raw pointer dispatch, exact scratch
writes, the origin reset, original call/wording and exclamation, widths,
original fallback registers/status, unchanged effect tables and event
code, exact write ranges and header checksum. Actor preparation and
text-parser rendering are stubbed; not a full SNES emulator test.
The local HTML generator independently reproduces the binary and rejects
altered/truncated inputs. It locally copies the existing message bytes
rather than distributing any original ROM content.

## Live validation

1. Open a freshly started Test23 or copied ordinary in-game save;
   avoid Test22 save states inside battles or menus.
2. Activate Rooks's weapon via Weapons. The diagnostic long name
   shown in the menu should match the full two-line name in its message.
   The exclamation must follow the final letter, and the group healing
   remains expected.
3. Activate the shield and, if possible, an equipped power on another
   party member. Check full name, cursor/targeting, effects and result
   messages. Check that the normal menu returns correctly.
4. Briefly check ordinary Magic and Items usage for regressions.

### Live feedback (2026-12-23)

Tester reported that everything appeared perfect after two RASnes9X
recordings (53.9 s and 36.9 s). Spot checks of the recordings show:

- First recording, 00:17: Teefa's long diagnostic weapon activation
  name wraps onto two lines and ends with the original exclamation.
  00:20: normal damage and defeat result; 00:30: dungeon view restored.
- First recording, 00:38–00:42: Rooks's compact equipment menu scrolls;
  the activation announcement displays his complete diagnostic weapon
  name across two lines with the exclamation after the final letter.
  His native healing result remains visible (63 HP recovered).
- Second recording, 00:10–00:20: Teefa's long equipment list, complete
  two-line activation announcement for diagnostic equipment ID 096,
  native accuracy-increase result and normal battle menu return.

Status: automated checks passed; live spot checks and tester feedback
passed for the recorded equipment activation cases. Accepted as the
research baseline; this is not exhaustive emulator or campaign coverage.
Research branch only; no ROM, native artwork, private saves, recordings,
or original message script committed.
