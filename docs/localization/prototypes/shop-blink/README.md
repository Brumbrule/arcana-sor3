# Test30 — wide blinking underline in merchant buy and item-trade lists

Base: exact emulator-validated Test29b, normal and CoffresObjets variants.
The user elected not to use the optional Test29c combat boost. This is
a cursor-only delta; no ROM image distributed.

## Diagnosis

Test29's 11:41:03 recording shows an indented, shorter red underline
while confirming a purchase in Items and Weapons. Test16c widened the
static buy cursor (shared table `$83:F440`) by changing both rows to
frame 1 but did not change the separate blinking-object parameters.
The three-row shared trade cursor (`$83:F630`) likewise uses frame 1.
The equipment-trade refusal paths already instantiate a frame-1 blink;
the two item-trade refusal paths still instantiate frame 6.

The event command `07 23 E5 03 02 00 06 00 23 02` calls native
`$83:E523`. Object ID 2 is passed as the first word, and the second
word is assigned to sprite var0 via `$062B`. The current object's
position is copied unchanged. Its native event script uses var0 to
select one of the blinking animation loops, alternating the selected
frame with a hidden frame. Frames 1 and 6 have the same native timing
but different sprite geometry; frame 1 has the exact geometry of the
steady expanded underline. No artwork or sprite data is duplicated.

## Four single-byte changes

| Event argument address | Old | New | Context |
| --- | --- | --- | --- |
| `$83:C21A` | 06 | 01 | Equipment purchase payment selection |
| `$83:C4BD` | 06 | 01 | Consumable purchase payment selection |
| `$83:C62F` | 06 | 01 | Consumable trade insufficient-funds refusal |
| `$83:C66C` | 06 | 01 | Consumable trade prohibited-item refusal |

Equipment-trade refusal (already 01), sale, card-shop, sprite data,
cursor tables, prices, buying/selling/exchange rules, names, chest
contents, encounter rate, and the Test29b dungeon-entry fix are
unchanged. No additional ROM or WRAM allocated and no area reclaimed.
Only header checksum bytes change besides the four event arguments.
Output remains exactly 2 MiB.

## Validation

Per variant, the bounded test exercises 576 event cases (both ROM bank
aliases, every native object-slot offset, the two purchase rows and
three trade rows, both unchanged equipment-trade paths as controls).
It executes the sprite-spawn prefix through the allocator handoff,
checks exact argument consumption, copied position, permitted WRAM
writes, and native blinking-frame selection. The old frame-6
geometry is reproduced in the pre-change cases. After patching,
the visible blink frame is identical to the static cursor frame,
with unchanged seven/seven native timing arguments. Invalid
input rejected; exact binary diff and checksum verified; the local
HTML generator matches both outputs byte-for-byte.

This is not full-system SNES emulation: visual alignment and controller
behavior still require the user's in-game test.

| Exact output | SHA-256 | Changed bytes |
| --- | --- | --- |
| Test30 | `3cdd8f51d682565b70072685ed4dd8311ece862f954385a5f951f217428e66a3` | 8 |
| Test30 CoffresObjets | `7217f870b9e889dbd55f862d8b65398d12043ee9ba7a1e2c569b469f1bf52a19` | 6 |

```sh
python build_shop_blink.py PRIVATE_TEST29B.sfc PRIVATE_TEST30.sfc
python test_shop_blink.py PRIVATE_TEST29B.sfc PRIVATE_TEST29B_ITEMS.sfc
```

In-game test: for Items and Weapons, check both rows before and during
payment selection, cancel, change pages, and complete a purchase.
If reachable, check an item-trade refusal. The blink must have the same
extent/position as the steady underline, without changing its timing.

## Live validation — 2026-12-26

The user's 17:40:28 recording shows equipment and item buy lists, the
payment-selection step and return to normal navigation. The user explicitly
confirmed the purchase procedure works; the completed purchase itself was
not recorded. No item-trade refusal was demonstrated in this recording,
so that particular visual case remains covered by the bounded tests only.
