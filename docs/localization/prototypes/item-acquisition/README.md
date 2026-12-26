# Test29 — consumable chest names

## Goal

After the shared card catalogue / shop palette checkpoint (Test28c),
migrate the remaining observed consumable-chest consumer to the existing
18-entry variable-length item-name catalogue at `$88:C600`. Both success
and full-inventory refusal should use the same name as shops, field and
battle menus. No translation finalization or data reclamation yet.

## Implementation

- Native item chest dispatch at `$87:A872` already receives the item ID.
  Change its JSR operand at `$87:A874` to a new 26-byte loader at
  `$87:F65F` in a verified FF span (ends before `$87:F680`). The loader
  bounds the ID, reads the 16-bit canonical pointer, writes the existing
  `$15AF–15B2` scratch and returns the original ID in A.
- Keep the original loader `$87:A95C` and far wrapper intact for any
  unresolved callers. In the exact Test28c there are two raw near-call
  matches (the chest dispatch and wrapper), and no direct long-call
  matches to the wrapper. This does not exclude computed pointers.
- Change the item-only success jump operand at `$87:A87C` to reuse
  the already implemented card success handler at `$87:F647` and
  text root `$88:E75F`. Native sound/tracker/parser entry remain.
  Card callers and the common success handler are unchanged.
- The item-only full root at `$88:904C` now uses the same indirect
  name and line-break layout. Condense the English refusal sentence
  to "Can't carry more items." so that each two-line name and the full
  refusal fit four lines (maximum modeled width 129 / 138 pixels).
  It preserves the failure meaning and does not change item capacity.
- The native insertion at `$87:AA18` remains unchanged and scans the
  same 24 slots. The old fixed 360-byte item catalogue at `$85:EE9A`,
  the normal equip/card/GP chest paths and Test28c card-shop palette
  are unchanged. The old item table is still reserved pending separate
  consumer/reference audit and live validation. No new persistent RAM
  or VRAM; image remains 2 MiB. Only 26 formerly FF bytes occupied;
  script edited in place. No claimed runtime speedup.

Reference: [bank 07 chest dispatch and item loader](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5600-L5845).

## Reproduce

Both exact Test28c input variants are supported; normalize the three
temporary card chest fields when building from the chest fixture. The
normal output restores the original content; an optional disposable
item fixture changes only the three content type/ID fields, no geometry.

```sh
python build_item_acquisition.py PRIVATE_TEST28C.sfc PRIVATE_TEST29.sfc
python build_item_acquisition.py PRIVATE_TEST28C.sfc PRIVATE_TEST29_ITEMS.sfc --fixture
python test_item_acquisition.py PRIVATE_TEST28C.sfc PRIVATE_TEST28C_CARDS.sfc
```

| Exact output | SHA-256 |
| --- | --- |
| Test29 | `fc92edba8fed98d5be573e41757616cdc32d80574796dd7cb1717c52f8ec2598` |
| Test29 CoffresObjets | `1352efde2f1d9cafb078a52e89340bb23f27daf7678be080aecb8af16825f7ae` |

For each of four input/output combinations, 4,964 actual bounded
instruction-level dispatches (4,896 success, 68 full) and 968 invalid/zero
lookup cases passed: both ROM mirrors, D=$0000 and $1E00, every available
slot (including a high-byte-only empty slot), full capacity, unchanged
remaining inventory, balanced stack, exact scratch writes and correct
sound/tracker/parser handoffs. 23,728 total executions. The external
sound/tracker/parser calls are stubbed; actual rendering, timing and
persistence require emulator verification. Output hash, header checksum,
exact diff and bad-input checks pass. The local HTML generator matches
both Python outputs byte for byte from both inputs.

## In-game test

Use the diagnostic version only for this test; fresh game or save
before opening the three chests. Initial GP, encounters and stats
are unmodified from Test28c. Buy consumables (not cards) to reach the
native 24-item capacity before opening the first box.

| Chest | Coordinates / facing | Diagnostic item ID |
| --- | --- | --- |
| 3 | (23,30), south | 11 |
| 4 | (13,22), south | 7 |
| 5 | (13,26), north | 17 |

1. Open chest 3 while the item inventory is full. Verify the complete
   two-line item name, refusal, and no inventory mutation.
2. Free exactly one item slot, reopen chest 3, verify acquisition, list
   entry and empty chest on reopening. Check counts across the retry.
3. Free room and open chests 4 and 5; optionally use an acquired item.
4. Verify other normal chest types if convenient. No need to retest the
   already accepted full card shop palette path unless a regression appears.

No ROM, original asset bundle or save is distributed. Live verification
is pending; continue from normal Test29 after acceptance.
