# Diagnostic stages Test11–Test17

These are independent incremental research builds for the 3.1b9 localization experiment. They are **not** release builds or an upstream integration. No ROM, emulator state, game artwork, or generated ROM is committed. A private, headerless previous-stage image is required; the builders reject a mismatched input SHA-256. All generated images remain 2 MiB. Never enable RetroAchievements on these diagnostic images.

## Reproduction order

Run each builder from the repository root using Python 3. For each row, pass the previous private SFC as the first argument and a **different** output filename as the second. Start from the exact Test10 image (SHA-256 `a70403af687f6df5b1e7e361b7e3c9a0272bb13e5ff674276ca6278983036d84`).

| Stage | Builder (under `prototypes/`) | Focus | Output SHA-256 |
|---|---|---|---|
| Test11 | [chest-full-name/build_chest_full.py](prototypes/chest-full-name/build_chest_full.py) | Full-inventory equipment chest message | `0ee26885d73626301f4adc7e65be6eda0002dca8177479ae095cf7925e71464e` |
| Test12 | [shop-buy-page/build_shop_buy.py](prototypes/shop-buy-page/build_shop_buy.py) | Equipment buy: long names, two rows | `b73ba68801ba45380c93307edef18b18fca15dcf33ee89b30e37287051603374` |
| Test12b | [shop-buy-polish/build_shop_polish.py](prototypes/shop-buy-polish/build_shop_polish.py) | Equipment buy: underline and separator | `ff13d5c84228ab9ee50ad92815aeed0c9829d33d00599b292b59750ac4c8737d` |
| Test13 | [shop-sell-page/build_shop_sell.py](prototypes/shop-sell-page/build_shop_sell.py) | Equipment resale: four two-line rows and offers | `6a4d866673923914c7985fb3351ab3fd779354b4b9edb892b614a65e3baac87c` |
| Test14 | [shop-trade-page/build_shop_trade.py](prototypes/shop-trade-page/build_shop_trade.py) | Equipment barter: long names and success | `24c67573870f99e26461495b6cbb9b257d8c80f4549c62bd4f0563562e224c29` |
| Test15 | [shop-items/build_shop_items.py](prototypes/shop-items/build_shop_items.py) | Shared consumable name table, purchase and resale | `0997f9ba14cb8676122f698136023c6e831a645ada551c279fcadd7bcfcf5e9b` |
| Test15b | [shop-items-palette/build_shop_items_palette.py](prototypes/shop-items-palette/build_shop_items_palette.py) | Native gray palette in item shop | `30aeaa7ab96958f1967cce8303525513c9ce93437d0dc7f2efbf034c4c23e05f` |
| Test16 | [shop-items-trade/build_shop_items_trade.py](prototypes/shop-items-trade/build_shop_items_trade.py) | Consumable barter, shared names | `3862f1857b5a68b39e3725e4b4707d080d3f38463f42630265d882cfa2dbec34` |
| Test16b | [shop-items-trade/build_frame_fix.py](prototypes/shop-items-trade/build_frame_fix.py) | Item barter frame width | `f02ca95179ba1a0204c1a2cc6f3fd55094ade5acf9d6b8607a2a9e276b356c34` |
| Test16c | [shop-uniform-frame/build_uniform_frame.py](prototypes/shop-uniform-frame/build_uniform_frame.py) | Uniform shop width | `266affb6eca4c959c554359f2bbb1f2c7f8819a5ea6b54c5e0382ba9586bed79` |
| Test16d | [shop-uniform-frame/build_separator_cursor.py](prototypes/shop-uniform-frame/build_separator_cursor.py) | Full-width gray separators and main-menu triangle | `d076a5d5e56406b434e35f629d004ea910b2f732b61193aad45169ca7d82fee6` |
| Test16e | [shop-uniform-frame/build_trade_top.py](prototypes/shop-uniform-frame/build_trade_top.py) | Trade frame top aligned to buy | `fbff8c5faa3907b36eaed34534c7b774c2436b3cf2911ae1d798e810161c0832` |
| Test16f | [shop-uniform-frame/build_text_alignment.py](prototypes/shop-uniform-frame/build_text_alignment.py) | Uniform top, left and right text margins | `4128bbbec69d89820b66dcbc734628389410e15813be326e52a05c8d051a1ba2` |
| Test16g | [shop-uniform-frame/build_money_footer.py](prototypes/shop-uniform-frame/build_money_footer.py) | Money footer height | `d2af3cbb1eb955827c5c39ad1e71a262a2aa49d8c0398c82ab064a981f7b9830` |
| Test17 | [field-items/build_field_items.py](prototypes/field-items/build_field_items.py) | Field consumable inventory, four two-line rows | `cb5b09568b4c323768bd67c0798c181398a1ebab07e3469c53ce5cc35a2fd031` |

## Validation status

- Test11–Test16g: incremental visual tests conducted by the collaborator. Test16g was accepted visually as the shop layout checkpoint; this is not exhaustive emulator regression coverage.
- Test17: bounded 65C816 opcode-model checks passed for 432 name/color/separator/selection scenarios, 576 source/destination swaps and 24 discards; actual emulator render and use remain pending. See [field item notes](prototypes/field-items/README.md).
- No additional persistent WRAM capacity, stock or price rule changes are intended. Test17 uses the existing 24-item acquisition cap and six pages of four entries.
- Keep the original fixed item name table until all other consumers (especially battle and chest text) are separately audited.

### Test17b — field category preview

User confirmed that the native Items list is visible before confirming with A, while Test17 failed to show it. Fixed the missed low-bank alias pointer at `$8193B8` from `$08CB30` to `$08C911`, keeping the bank and unchanged event instructions. All six field item render sites now point to the same script. Bounded name/color/guard, swap and discard suite passes again. Test17b modifies only two pointer bytes plus checksum, introduces no storage or runtime overhead, and awaits emulator verification. See `prototypes/field-items/README.md` for the targeted tests and SHA-256.
