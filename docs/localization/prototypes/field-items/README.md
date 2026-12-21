# Test17 — field item inventory (research)

Exact private Test16g input. This step migrates the out-of-combat item list to the existing shared 18-entry consumable table at $88C600. The four two-line rows use native gray separators with existing scratch records. Six pages cover the existing 24-item acquisition capacity. The native item usability color pass is retained, reduced to four entries. No extra persistent WRAM or VRAM; 105 bytes of code at $87FBA8 and 94 script bytes at $88C911 in checked pre-existing FF spans.

The native field page offsets at $87A065 become 0,4,...,20. The field description, discard, two-page sort and occupancy calculations use a four-item step. Field item retrieval and use share the offsets; the special ID17 discard check also uses the actual page offset. The field header, cursor type and existing event flow are retained; all five field-list render references point to the new root. Combat item list, chest messages, shop lists, game rules and inventory capacity are unchanged.

Reproduce from the repository root:

```sh
python docs/localization/prototypes/field-items/build_field_items.py PRIVATE_TEST16G.sfc PRIVATE_TEST17.sfc
python docs/localization/prototypes/field-items/test_field_items.py PRIVATE_TEST17.sfc
```

Bounded CPU model: 432 actual name/color/separator/selection/use-index/guard checks; all 576 source/destination pairs in slot swaps; 24 discard positions; bounded scratch writes and native page reads. The checks do not execute the full SNES graphics or event engine. Emulator validation is pending: buy 5–9 mixed items, open field Inventory, traverse pages, check descriptions and two-line cursor, move across pages, use and discard on later pages. Verify the actual selected item and effect, not merely the text. Do not use the test image for RetroAchievements or overwrite ordinary saves.

Output SHA-256: `cb5b09568b4c323768bd67c0798c181398a1ebab07e3469c53ce5cc35a2fd031`.
