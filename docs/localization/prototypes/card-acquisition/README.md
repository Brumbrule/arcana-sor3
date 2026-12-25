# Test26 — chest card acquisition and full-stock refusal

Accepted private Test25 input SHA-256:
`5f365df67f966fe954ecc6a9c7227a0d32256cd3aba3a89edc642d8e644e0395`.

## Design and isolation

The native card-only chest branch at `$87:A866` calls `Load_Card_name`
at `$87:A932`, then native `Add_Card` at `$87:A9D4`. Replace the first
16 bytes of the legacy loader with a short routine preserving the
16-bit ID in A across the shared Test25 far lookup at `$85:FC0F`.
Write the far name pointer into the existing four-byte part of
`$15AF`; return the original ID. No fixed-size name copy, multiplication
or truncation. The native far wrapper `$87:A92E` and near call site stay.
The exact input contains only one other near reference (the wrapper);
no far-wrapper calls were found in the direct call-address scan. This
does not establish coverage of arbitrary indirect/event calls.

On success the branch's existing JMP operand at `$87:A870` selects
a 24-byte card-only handler at `$87:F647`. It retains the original
two native sound and treasure-tracker calls, sets the card-specific
root at `$88:E75F`, then jumps to the existing parser-setup path
`$87:A8F5`. The shared ordinary item-success script/handler are left
unchanged. The full-card failure root `$88:9016` is separate already:
replace its name-call opcode and the space before the quoted name,
leaving the native refusal wording and failure behavior intact.
Both scripts put the quoted name on its own line; the failure remains
four lines. The maximum measured line width for all eight catalogue
entries and both messages is 102 pixels (budget 138). Native message
text is derived from the private input, not included in the repository
as a redistributable game asset.

The card insertion algorithm, cap of 9 per stack, inventory array,
chest locations, map, encounters, other chest types, battle/field
card name consumers, shop, and old catalogue are unchanged in the
normal variant. ID validity remains a gameplay precondition; bounded
name lookup maps invalid IDs to the empty entry, but not a promise of
safe acquisition with invalid IDs.

ROM allocation: **43 bytes** (24 code, 19 script) plus 16-byte in-place
loader replacement, two-byte dispatch operand, two script bytes and
checksum. No new persistent WRAM or VRAM; image remains 2 MiB.
The remaining 22 old loader bytes are unreachable from its entry but
left intact, not counted as reclaimed. No measured CPU speed claim.

Reference: [bank 07 native chest dispatch and acquisition](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5600-L5755).

## Reproduce

```sh
python docs/localization/prototypes/card-acquisition/build_card_acquisition.py PRIVATE_TEST25.sfc PRIVATE_TEST26.sfc
python docs/localization/prototypes/card-acquisition/build_card_acquisition.py PRIVATE_TEST25.sfc PRIVATE_TEST26_CHESTS.sfc --fixture
python docs/localization/prototypes/card-acquisition/test_card_acquisition.py PRIVATE_TEST25.sfc
```

Normal output SHA-256:
`e25007ab4c092884b5428c35d18f46d0d686cd6803031916681beb272ab5a10c`.

Diagnostic-chests output SHA-256:
`edaff4ff53b85f74391221350970de234cd44bf9c62fac5b33f2bce88b008e38`.

PASS: 1,386 bounded instruction-level cases per variant (2,772 total),
including both bank aliases, all legal IDs, each physical slot,
quantities 1–9, all full/partial/empty configurations of the repeated-ID
fixture, duplicate full stacks, invalid-ID lookup edge cases, balanced
stack, exact scratch writes, native insertion and refusal, success-only
sound/tracker contract, correct parser root, exact ROM diff and checksum.
External sound/tracker/parser entry points are stubbed; actual renderer
and tracker persistence require live testing. HTML local generator
matches both Python outputs byte for byte and rejects wrong hash/size.

## Optional early-chest diagnostic scenario

This separate variant changes only three existing test chest content
fields, to exercise success and full-inventory refusal in Balnea 1F.
The normal variant retains the exact Test25 contents and is the next
research base. The previous fixture supplies six distinct stacks of 9
and two empty slots. Start a fresh test game and verify this stock;
avoid using cards during the route. Open in this order:

| Coordinates / facing | Diagnostic content | Expected |
| --- | --- | --- |
| (13,22) south | ID 7 — Amulette d'appel | seventh stack, quantity 1 |
| (13,26) north | ID 1 — Carte des vents | eighth stack, quantity 1 (existing wind stack full) |
| (23,30) south | ID 4 — Carte de feu vif | refusal, no stock change |
| same third chest after reducing a full fire stack by one | ID 4 | successful refill, no repeat award |

The live validation below confirms the refusal, retry and message rendering;
final quantity and persistent chest tracker behavior remain to be checked. If the stock differs, ensure all eight slots are
occupied and the fire stacks are full before the third chest. Verify
ordinary item/GP chest if convenient. No change to encounter tables.
Do not use the test ROMs for RetroAchievements. The shop still uses
the legacy catalogue; migrate separately before removing legacy data.
No ROMs, videos, original graphics or saves are committed.

## Live validation — 2026-12-25 (diagnostic chests)

User recording (Test26, Balnea 1F, 1:55) confirms:
- First chest: full amulet name rendered on one line (around 0:05).
- Both acquisitions: inventory shows the original six stacks of 9 and
  two additional stacks of 1 (amulet and wind, around 1:40).
- Third chest: the full-stock refusal displays correctly on four lines
  (around 1:26), without clipping; the subsequent inventory remains
  full until the player discards one fire card.
- After reducing the fire stack to 8, the player opens the third chest
  again and the success message shows the full fire card name
  (around 1:48), without the refusal. Successful retry is confirmed
  at the message level.
- No visual corruption or freeze observed in these paths.

The recording does not show the final inventory count after the successful
retry, a further acquisition attempt after success, or a save/reload.
Thus exact post-retry quantity and persistent one-time award remain
unverified in live play (the instruction-level tests cover the native
insertion and success-only tracker call contract). No additional ROM
changes in this validation commit.
