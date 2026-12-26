# Test31 — retired fixed-width consumable-name catalogue audit

## Goal

After Test30 (wide merchant blink), diagnose the last fixed consumable
catalogue before deciding whether its storage can be safely repurposed.
Use the exact normal or CoffresObjets Test30 image. The canonical
18-entry variable-length table at $88:C600 is retained, as are all
game rules, capacity, item IDs, descriptions/effects and diagnostic
chest variants. No power boost or dungeon-entry reset is introduced.

The old 18 x 20-byte span is $85:EE9A–F001 inclusive (360 bytes).
Keep the last terminator at $85:F001 as well as $85:F002 and the
following numerical data. Only the preceding 359 bytes are candidates.
This is a diagnostic zero fill, not a free-space allocation.

## Reference audit

Reviewed the 32 bank ASM sources of SarahShinespark/arcana-disassembly
at e9f82636f06fca1aa90efd061892843ab9864b0c, searching base address,
table symbol, individual record symbols and the former chest and
announcement loader symbols. Eleven original instruction references
were found:

| Original instruction | Consumer | Current redirect |
| --- | --- | --- |
| $83:D3ED | Purchase | $83:D3E1 → $83:F680 (Test15) |
| $83:D73F | Trade success | $83:D734 → $83:F8A0 (Test16) |
| $83:D888 | Trade list | $83:D878 → $83:F820 (Test16) |
| $83:DB46 | Sale list | $83:DB39 → $83:F6B0 (Test15) |
| $83:DD20 | Sale offer | $83:DD10 → $83:F750 (Test15) |
| $87:89A2, $87:89AB | Battle list | Both event references at $85:9975/999A → $87:FC7A (Test21) |
| $87:A179, $87:A182 | Field list | $87:A15F → $87:FBA8 (Test17) |
| $87:A96C | Chest | $87:A873 → $87:F65F (Test29) |
| $87:BE64 | Use announcement | Four event references at $85:F1D2/F257/F2AC/F2D5 → $87:F4A4 (Test21) |

The old instructions are not erased. The native chest wrapper at
$87:A958 still contains its near JSR to $87:A95C; no direct 24-bit
references to either survive in the exact Test30. The former
announcement loader $87:BE5A has no raw 24-bit references. The old
battle loader $87:8944 has one mirrored raw value at $99:991E, inside
the reference's splash-attack graphics data, not a known code caller.

Scanning all mapped ROM mirrors of the exact 2 MiB image yields 134
raw 24-bit values resolving to the 360-byte span including guard.
The six exact base-address matches are obsolete instruction operands
(at $83:DD21, $87:89A3/89AC/A17A/A183/A96D). Many others are
cross-instruction coincidences (e.g. low-word F000 plus bank 05),
graphics or raw data. Some remain unclassified (e.g. $81:CDF9,
$81:E39B, $82:C9C2). The bytewise scan cannot distinguish opcodes,
data or computed/indirect references. Source labels and input hash
do not establish full dynamic reachability.

## Diagnostic build

Verifies exact input hashes, surviving redirects, raw candidate count
and original final NULs. Zeros the 359 candidate bytes; any stale
fixed-stride string reader should see an empty string, but another
kind of reader could still malfunction. Header checksum/complement
recomputed, everything else bit-identical. No allocation, no reclaim,
no ROM-size or runtime speed claim. The earlier 88-byte card
diagnostic area likewise remains reserved.

```sh
python build_item_catalogue_diagnostic.py PRIVATE_TEST30.sfc PRIVATE_TEST31.sfc
python test_item_catalogue_diagnostic.py PRIVATE_TEST30.sfc PRIVATE_TEST30_ITEMS.sfc
```

| Exact output | SHA-256 |
| --- | --- |
| Test31 | a264784a492adc604cc95dd51a356fd97aec5b9f4275c791de636ea157d9ed30 |
| Test31 CoffresObjets | 91701467799b8143fc40ae16df6e2be0e6c16b300bfbda998a8df9d1a75c6789 |

Each variant: 21,151 battle checks (including announcement and native
selection/consumption), 1,032 field checks, 5,057 buy/sale checks,
7,106 trade checks, and 5,932 chest/lookup checks (40,278 counted
cases per variant). All passed on the zero-filled image. Test15/16
harnesses use the Test16g empty-separator pointer, $88:C4AA.
The exact diff, unchanged guard, canonical table and checksum are
verified; both HTML outputs match Python byte-for-byte, and invalid
inputs are rejected. Models are bounded 65C816 opcode checks; not
full-system or full-game emulation. No ROM distributed.

## Live validation

Use Test31 in place of exact Test30 with an ordinary compatible save
outside an active routine. Check purchase, resale and trade names,
field inventory preview/list and field use, battle Items and item
use announcement, and an unopened item chest (fixture 3, 4 or 5).
Watch for empty names, wrong selection or effects, freezes, or other
regressions. Keep Test30. The areas remain reserved until further
review and live regression. Do not equate diagnostic success with
a proof of complete reachability or permission to write new data.

### Live observations — 26 December 2026

Tester reported no dungeon issue in Test31 CoffresObjets. Video showed
equipment menus, entry into Balnia Temple, chest opening and the long
honey name in inventory; money remained at 45,232 GP on entry and
after chest recovery. Successful trades of items and equipment were
also observed; old Money text remained clipped above the correct
updated amount on both success paths. Comparison of their scripts
shows the issue predates the catalogue diagnostic. Correct separately
with Test31b (shop-trade-footer), leaving catalogue neutralization
unchanged. This is sampled live coverage, not proof of all paths.
