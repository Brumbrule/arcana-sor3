# Test19 — cast-announcement name lookup (research)

Based on accepted Test18c, exact private input SHA-256
`a9ea2fb6358d94bad73fa642a0c568a4ea1da68e1589935aa9d11824277b1fde`.
This is a display-only experiment, not yet validated in a running emulator.

## Problem and scope

The menu uses the 78-entry variable-length spell catalogue at $89:F2D4,
but the cast announcement routine $87:C2E1 still loads a fixed-stride
spell record into $1598. The cast spell ID is already selected in $1127.
The message's name call is distinct from the spell selection, cost,
targeting, effects, and recovery. No changes are made to these.
The native battle list is not migrated in this step; if the same
announcement path is reached in battle, the resulting display may
also use the new long name while the battle selection still uses
the legacy name. Live verification is necessary in both contexts.

## Change

- JMP hook at $87:C2FB, after native actor name preparation. New 43-byte
  helper in checked FF space at $87:FD50. IDs 1–77 read the pointer
  in the existing catalogue by ID × 2 and store the pointer in the
  old name scratch ($1598–$159B). No additional persistent WRAM or VRAM.
- ID zero or any ID outside the catalogue resumes the original
  fixed-stride path at $87:C2FE, with the original A and flags behavior.
  This preserves the native handling of special IDs, rather than
  inventing new meanings. This is not a claim that the original
  fallback is safe for arbitrary corrupt IDs.
- The 38-byte announcement script, derived from the exact private input
  at build time, retains the native setup, actor call, wording,
  punctuation, and pause/end. Only its spell-call operand changes
  from direct name-buffer call to the existing indirect-call opcode.
  It is placed at $88:FFB0, in checked FF space. The native parser
  entry at $87:C31E accepts its address. The original script stays intact.
- All valid names fit in one or two lines with the punctuation
  included (maximum observed 117 native font pixels, budget 138).
  The full announcement therefore uses at most four lines.
- The result-message path separately reloads the target name via
  $87:C82C; no effect or recovery script is edited.

New ROM allocation: 43 + 38 = 81 bytes, no duplicated spell strings,
and unchanged 2 MiB image size. Four changed regions including the
header checksum. No broad CPU-time improvement is claimed.

## Reproduce / bounded tests

```sh
python docs/localization/prototypes/spell-cast-messages/build_spell_cast_messages.py PRIVATE_TEST18C.sfc PRIVATE_TEST19.sfc
python docs/localization/prototypes/spell-cast-messages/test_spell_cast_messages.py PRIVATE_TEST18C.sfc
python docs/localization/prototypes/field-items/test_field_items.py PRIVATE_TEST19.sfc
```

Output SHA-256: `71f52485250744a195cf88894b06f81ab9c499e7676732823843e9afc65d46b7`.

520 actual helper opcode cases (154 valid and 366 fallback, including
both entry carry states and selected high-word values). All 77 valid
names resolve to identical pointers as the field catalogue, word wrap
is bounded, writes are limited to reused scratch and parser DP,
original fallback is resumed with the correct registers and status,
and changes outside the four authorized regions are prohibited.
The test models the indirect text call and stubs the full text renderer;
it is not a CPU/PPU or event-engine integration test.
Field inventory regression: 432 name/selection/use/guard checks,
576 swaps and 24 discards passed. Field magic regression: 32,931
arrow/description dispatch scenarios and 9,856 cast-ID selections across
four actors and eight pages passed. The local HTML generator independently
reproduces the exact output, rejecting modified or truncated inputs.

## Next live tests

1. Start the new private Test19 build in the emulator from a fresh session
   or a copied normal in-game save. Do not start from a state taken
   inside the previous menu or during an event.
2. In field Magic, cast a usable long-named healing spell (e.g. Rooks'
   diagnostic second-tier healing label, ID $21). Verify that the
   announcement name matches the menu, that punctuation follows the
   last letter, and that recovery and MP cost remain normal.
3. Try a short-named usable spell and a long-name spell on another
   character or a later page. Check arrows, descriptions and recovery.
4. If possible, cast a long-name spell in battle. Record whether the
   announcement uses the new name and whether the effect/result text
   is correct. The battle menu itself is deliberately unchanged.

Keep this a separate research stage. No game ROM, copied message
script or private save is committed. No upstream PR or RA release.
