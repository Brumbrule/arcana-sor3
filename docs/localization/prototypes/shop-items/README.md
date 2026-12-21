# Test15 — consumable shop purchase and resale

Exact private Test14 input. Isolated diagnostic delta only. No full ROM or
assets distributed; no main-branch change. Seventeen provisional French
long consumable labels, not final translations. Shared 18-entry pointer
catalogue (including empty ID) occupies 476 bytes at $88C600. Each label
is wrapped at word boundaries into at most two 104-pixel lines using the
native font width table. Original fixed labels remain in use outside the
purchase and resale surfaces until those separate consumers are migrated.

## Purchase

Reuse validated equipment two-entry cursor/restore and two-item text
layout, including the native price and money formatter and gray separator.
Single-entry root at $88C560 for odd final stock page. $83D3D9 gets a bounded
start-row loader, $83D3E1 loads canonical name into old pointer slots;
original price loop at $83D3F7 retained. Avoid reading past actual item stock
on final odd pages. Original stock count and price tables unchanged;
page step four bytes, previous row 1. Item trade cancellation restores
correct buy page/row; actual item trade display/transactions are unchanged.

## Resale

Four two-line entries with native arrow header, gray separators, no owner
column. $83DB39 reads canonical names into old records and $83DB63 uses
three obsolete name records for conditional separators. Native two-index
header offset and 24-slot purchase capacity remain; page step eight bytes
and original wrap/skip-empty navigation. $83DD10 redirects selected name to
canonical pointer in existing $15AF; shares validated equipment offer,
refusal, and choice cursor. Original prohibition ID17, chapter-dependent
half-price and sale compaction unchanged. The price appears in offer only.

803 bytes of pre-existing FF cavities used; size 2 MiB unchanged, no new
persistent RAM/VRAM. No new debug money or inventory.

## Verification

    python build_shop_items.py PRIVATE_TEST14.sfc PRIVATE_TEST15.sfc
    python test_shop_items.py PRIVATE_TEST14.sfc

Focused 65C816 model executed the emitted/native code for 27 stock pages
(4 odd final pages), 212 native page transitions, 50 return selections from
item barter, 600 cash purchases (237 success/284 insufficient/79 full),
300 sale page/count scenarios and 4080 sale transactions or offers
(3840 success, 240 prohibited). Checked original prices, inventory mutation,
correct name pointers, single-row bounds, saturation and untouched paths.
This is not full-system emulation: real display/input and event integration
need validation. Scope does not yet include item barter, inventory names,
chests, in-combat use text or other item name consumers.

Output SHA256:
0997f9ba14cb8676122f698136023c6e831a645ada551c279fcadd7bcfcf5e9b.
