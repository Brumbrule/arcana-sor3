# Test25 — field inventory cards (research)

Accepted private Test24b input SHA-256:
`db1944a40fedf86e58408bce19a247db3b3310ddc5b6061b5ac5ec539cdf42f9`.

## Design

The inventory Cards preview, ordinary selected menu, reorder and discard
redraws all use the same native `Show_Card_Menu` routine at `$87:96D2`
and root `$88:CA97` (including their low-bank aliases). Retain the first
pass verbatim: eight native quantities written to `$16DB–$16EA`. Replace
only the name pass at `$87:96E6` with a 44-byte loop that sets a four-byte
far pointer in each of the existing 22-byte row scratch slots at `$15AF +
22*i`. It calls the already validated bounded Test24 lookup at `$85:FC00`
through a four-byte JSL-compatible adapter at `$85:FC0F` (JSR/RTL). The
same seven diagnostic names and empty ID zero are therefore used in field
inventory and battle. There is no second catalogue and no string copy.
Invalid IDs select the empty name; this does not certify invalid gameplay
IDs. The description table, native selection/status results, reorder,
stack count, compaction, discard and acquisition logic remain unchanged.

Keep the original eight one-line rows and header (`Discard`). Each row
in the existing native root changes only direct text call opcode `$10`
to indirect `$14` and quantity X `$56` (86) to `$72` (114), matching the
battle names/count positions (name X=20). Eight rows, no new pagination
or separators: the fixture names fit one line, and the original row/cursor
spacing is retained. The widest name is 89 pixels (end X=109, at least
four pixels before quantity X=114); legal native stack counts 0–9 have
maximum formatted width 19 pixels (end X=133, within the field window's
144-pixel budget). The unchanged native numeric renderer handles counts,
including the original empty-slot behavior. A longer final translation
must be checked against this physical width, not truncated silently.

All seven loader references (`$81:92EB,939A,93DF,9457,946F,948B,94B8`)
and all seven root references (`$81:92FE,93A1,93E6,945E,9476,9492,94BF`)
are checked in the exact private input, both FastROM and low-bank
aliases; none need redirecting because both replacements are in place.
This covers pre-confirmation preview as well as selected menu, avoiding
the missed-alias class of Test17b. Source: [bank 07, native loader and
selection](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3311-L3390),
[bank 01, callers](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_01.asm),
[bank 08, native root](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_08.asm).

ROM allocation: **4 additional bytes** for the adapter, 44-byte name-pass
replacement in its existing 67-byte slot, and 16 single-byte script
replacements plus checksum. The remaining 23 bytes of the old pass are
unreachable from this entry but left unchanged; not yet reclaimed or
counted as free space. Existing quantity/name scratch locations retained;
no additional persistent WRAM or VRAM. Image remains 2 MiB. The new name
pass eliminates per-row name multiplication and repeated character copies;
no quantitative CPU speedup claimed without a full timing measurement.

## Reproduction and bounded checks

```sh
python docs/localization/prototypes/field-cards/build_field_cards.py PRIVATE_TEST24b.sfc PRIVATE_TEST25.sfc
python docs/localization/prototypes/field-cards/test_field_cards.py PRIVATE_TEST24b.sfc
```

Output SHA-256:
`5f365df67f966fe954ecc6a9c7227a0d32256cd3aba3a89edc642d8e644e0395`.

PASS: 22,457 actual instruction-level executions of the native quantity
pass, new name pass and common lookup, both ROM aliases, each physical
row, every low-byte ID and normal stock quantity, full/empty/partial
inventory, duplicate stacks, all raw high counts on valid IDs; exact
writes, unchanged inventory, caller/root checks, width budget, exact ROM
diff and checksum. The latter out-of-range count checks establish memory
safety of the loader, not UI fit or validity of corrupt saves. Local HTML
builder matches output byte-for-byte; incorrect-size and altered ROMs
rejected. Full SNES rendering, interaction and timing need live testing.

## Live-test checklist

- Open Inventory and highlight Cards without A: list visible immediately.
- Confirm Cards, check labels/quantities/description, cursor reaches final
  occupied row and returns, switch Items/Cards and exit/reopen.
- With a disposable copy of a save, move two distinct card stacks and
  discard one unit (cancel and confirm); verify actual ID and quantity.
- Briefly check battle Arcana (Test24b cursor timing remains unchanged).

### Live video evidence — 2026-12-25 (Test25)

Reviewed a 69-second user recording in RASnes9X 1.2. Observed passes:

- 00:03–00:04: the Cards preview is populated before confirming the
  category; six translated names and aligned counters, two native empty
  rows showing x0. 00:05–00:10: selected row and matching descriptions,
  including the last occupied row; no visible overflow.
- 00:15–00:23: reorder changes the order of the water and fog stacks;
  names and descriptions follow the selected cards. 00:25–00:31: discard
  decreases the water stack from 9 to 8, other visible stacks retain 9;
  selection and descriptions continue functioning, then the menu exits.
- 00:45–00:50: battle list reflects the reordered stacks, and fog enables
  escape. 01:00: fog stack reads 8 in the next battle (was 9).
- 01:01–01:09: quantity-selection menu, use of three wind cards, damage
  to two enemies and normal victory/reward sequence. No visible regression
  in the sampled battle card menu or execution path.

These observations support the tested paths, not exhaustive live
certification. The recording does not establish a discard cancellation,
Items/Cards round trip, post-battle wind stock, seventh special-card
entry, or every cursor animation frame. User accepted Test25 and authorized proceeding to Test26 on 2026-12-25. The unobserved cases above remain unverified.

Card acquisition migrated separately in [Test26](../card-acquisition/README.md), pending live validation. Shop names still use the legacy catalogue. Do not remove the fixed catalogue
or release the fixture as a production build. Not for RetroAchievements.
No ROM, native message text, graphics or saves are committed.
