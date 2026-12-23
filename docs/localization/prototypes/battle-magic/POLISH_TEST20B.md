# Test20b — battle Magic visual polish

Incremental research build based on the exact private Test20 image, SHA-256
`34e490329278f3908caf077f0b4b1336af091cd0e3a94320689204bee8da49c9`.
The Test20 video shows missing arrows on page 1, an erroneous right arrow
on the final page, and shifted lower rows of the main battle command menu after
closing Magic. The announcement and result message continuation lines are also
indented. Test20's long-name rendering and actual casting worked in the video.

## Changes

- Correct the previously misidentified native dispatch enum. The original
  routine at $87:863B and both event tables at $85:9B4C / $85:9B71 establish
  0=both, 1=right only, 2=left only, 3=neither. The tests inspect the four
  native event handlers and their visible/hidden OAM tiles before testing
  the new routine. Page validity and movement remain based on adjacent
  two-entry pages. No navigation or cursor-coordinate change.
- Restore line origin X=0 before the end of the Magic render script. Native
  opcode 02 changes both current X and the origin to which CR returns;
  Test20 left X=12 active outside its screen. Reset the spell announcement
  origin after its native setup as well, including when invoked from field
  Magic. The native wording, shared wrapped names, punctuation, and
  spell-result routines are retained. The change addresses the observed
  indentation and available line width; it is not a general new word-wrap
  algorithm. Actual line breaks still need visual confirmation.
- Use the existing gray palette and native dash glyph. Draw a 20-dash
  divider at X=12, Y=28 before drawing the two rows, only if both validated
  entries exist. Its 120px width ends at X=132, clear of the native arrow
  columns. It uses a pointer at offset +8 in the already allocated first
  24-byte scratch record, not new persistent RAM. The second row's cursor
  and left/right arrow sprites remain native; check their spacing live.
- Relocate the 43-byte root and 23-byte divider to checked FF space at
  $88:8398, reclaim Test20's 34-byte root, and extend its existing
  announcement by 2 bytes. Loader grows 28 bytes (86 -> 114).
  Net 62 extra occupied ROM bytes, unchanged 2 MiB image, no new
  persistent WRAM/VRAM, no new spell names or duplicated catalogue.
- All spell mechanics, use checks, spell IDs, name catalogue, field menus,
  encounter rate and existing test-stat fixture are unchanged.

## Reproduction and tests

```sh
python docs/localization/prototypes/battle-magic/build_battle_magic_polish.py PRIVATE_TEST20.sfc PRIVATE_TEST20B.sfc
python docs/localization/prototypes/battle-magic/test_battle_magic_polish.py PRIVATE_TEST20.sfc
```

Output SHA-256:
`ddd1866c191428e106b050092e03864b394596b9ff4b02f0fdceb88157918758`.

PASS: 2,112 arrow states cross-checked against the native event tables,
4,224 adjacent page navigation checks, 32,768 emitted loader opcode
cases, 29 invalid/sparse/high-byte checks, 77 name and punctuation
width checks, script geometry and edit-range/checksum checks. Local
HTML generator reproduces the exact output from the private input
and rejects altered or truncated input. The tests are not a full
SNES PPU, event, or combat-engine emulation. No ROM, native artwork
or private save is committed.

## Live validation

Use Test20b from a fresh emulator session or ordinary save, not a Test20
state captured in combat. Check the first, intermediate, final, and
one-page-only magic lists, including both entries, conditional divider,
native triangle positions, and back/cancel. Verify alignment of the main
combat menu after exiting Magic; cast a long spell and inspect announcement
and damage/defeat messages, then check field Magic. If any remaining line
break is awkward, capture the complete message and identify the word
boundary before introducing a message-specific wrapping change.

### Emulator feedback — 2026-12-23

Arnaud accepted the Test20b presentation (“Ca m'a l'air parfait”) after
recording 1m44s in RASnes9X 1.2. Sampled video frames confirm:

- 00:20 and 01:25: final pages have a left arrow only; the single-entry
  final Sylph page does not display a divider.
- 00:51–00:53: intermediate Sylph pages display both arrows and gray
  dashed separators; the names remain readable in their two-line slots.
- 01:16: the main Rooks battle command menu displays Attack, Weapons and
  Arcana at the same left origin, with the other columns aligned.
- 01:17 / 01:18: Rooks's first magic page displays the right arrow only;
  intermediate pages show both arrows. The gray divider stays between rows.
- 00:57–00:59: Sylph successfully casts a long name, with the announcement
  wrapping at the word boundary and the damage text aligned at the left.
- 01:32–01:39: Rooks casts Summon Fire Spirit; combat effects and the defeat
  message render normally. Encounters and progression continue in the video.

Status: accepted by the user for the observed combat Magic scenarios.
The recording is not an exhaustive regression run: a one-page-only list,
field Magic and all cancellation paths were not independently established
from the sampled frames. No private video or ROM is included in this commit.
