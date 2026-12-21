# Test14 — equipment barter and owner spacing

Private research delta, exact Test13 input (validated on user recording). No
complete game ROM distributed; offline patcher applies only changed bytes.

## Layout

Equipment sale and barter now draw the owner at X=1 instead of X=3. The
canonical name remains at X=36 to retain the 90-pixel two-line budget. The
longest visible owner name ends at or before X=33 (three-pixel minimum gap).
No actual character name or equipment name is changed.

Equipment barter has three slots per page, each with a two-line name and
owner, native gray separators between occupied rows, and original money /
trade-value footer (Y=106,122). No change to stock, prices, capacity, cash
purchases, selling logic, item barter or other menus. Native barter directly
commits an exchange on selection when affordable; cancel first with B.

## Implementation

$83D7BD loads canonical name pointers in existing $15EF records via $83F560.
Three rows use 12 bytes of name/owner pointers; obsolete name records 4–5
hold separator pointers ($15FB). $83F590 checks the existing absolute count
and byte offset and renders new root $88C4B0, preserving the original native
footer subroutine. Existing $83D756/$83D76E page step becomes six bytes and
previous-page last row 2. $83D9A3 restore divides absolute candidate index
by three and multiplies quotient by six, keeping native cursor flags and
absolute selection. Dedicated $83F630 cursor table. No persistent WRAM or
VRAM added. $83D8AA selected-candidate descriptions and trade value remain
byte-identical. The equipment-specific success code at $83D670 only avoids
the fixed name-copy through $83F600, storing a canonical indirect pointer in
existing name scratch ($15AF). An isolated success script $88C520 displays
the full traded-away name; original pricing and equipped-field cleanup
instructions are unchanged. Equipment-specific success reference only.

## Verification

    python build_shop_trade.py PRIVATE_TEST13.sfc PRIVATE_TEST14.sfc
    python test_shop_trade.py PRIVATE_TEST13.sfc

Narrow 65C816 model executed the emitted/native list routines, 187 pages for
all packed inventory counts 1..32, previous/next page and 528 candidate
restores. Executed original pricing and replacement instructions with the
new success name pointer for 11,520 combinations (120 IDs x 32 slots x 3
cash amounts): 6735 successes, 4593 insufficient-funds, 192 prohibited
items. Verified expected cash saturation, exact inventory replacement,
owner removal, appropriate equipped-slot cleanup for four owner IDs, and
byte invariance of unrelated paths. Not full-system emulation: real display,
controller handling, screen redraw and transaction integration need testing.
234 extra bytes in verified pre-existing FF cavities, ROM unchanged at
2 MiB. Output SHA-256:
24c67573870f99e26461495b6cbb9b257d8c80f4549c62bd4f0563562e224c29.
