# Test12 — equipment purchase list (first shop migration)

Private isolated research delta; requires exact Test11 stress ROM. No active
build changes, no game ROM/assets distributed. Test11's full chest path was
validated in the user's RASnes9X test: refusal with full name over four lines,
discard, collection, equip and scrolling.

## Scope

Only equipment purchase browsing uses long names in Test12. No changes to
the item shop list, selling or barter candidate rendering, descriptions,
prices, purchase/trade transaction logic, stock IDs or inventory capacity.
The latter lists/messages are separate consumers to audit later. The same
120-name catalogue, 32 equipment slots, debug dungeon-entry setup,
marquee and chest paths remain. No new persistent WRAM / VRAM.

The equipment purchase shop originally uses four entries per page, each
with one name line and one price line. That leaves insufficient width for
a long second name line beside a five-digit GP value. This experiment uses
two entries per page, with two name lines and a dedicated price line;
original money footer is preserved. Six pages in Galia (12 entries), up
to ten in later chapters. Names are read directly from the canonical
wrapped pointer table; no duplicate text or raster for any name.

## Native paths

Native $83D240..D266 computes chapter stock pointer and byte offset.
$83D267 jumps to a new helper at $83F400, which writes the existing
four-byte name-pointer records at $15AF and $15B3 (bank $88). It uses
$88E800 and the original per-entry stock ID. The original price lookup,
price scratch $16DB/$16DD, and loop continue at $83D282. The loop bound
becomes 4 bytes, so it only reads two stock words. Stock sizes are unchanged
and even in all five chapters; the whole-stock selection remains absolute.

New shop-specific cursor table at $83F440: 1 column, 2 rows, page flag,
initial size 2; retain first and third original arrow coordinates.
Weapon events at $83C19E/C246/C2BB point to the new table. The shared
generic input checker remains unchanged. Equipment-specific back/fwd
handlers use 4-byte stock offsets and local last row 1. Payment-cancel
and failure return events use a two-row derivative of the native helper
at $83F450, copied from the user's ROM; masks FFFE/1. Equipment trade-cancel
helper $83DA03 uses same masks and new cursor coordinates to restore buy
display before re-opening payment choice. Item shop references are
unchanged.

Root script $88C2D8: existing speaking setup, instant render, native
02 sets line origin to X=20. Name absolute coordinates (20,6),(20,60)
with existing opcode 14; native CR advances 14 pixels. Prices start
(62,34),(62,88), same native numeric formatter and GP suffix. The money
footer retains its original Y=120 through the native subroutine. This
is a separate script because the original buy list script serves item
shopping too. All code/data cavities are FF in exact b9 and Test11.
The previous bank-88 name pool retains its 81-byte margin; new script
occupies a separate 46-byte verified free range.

## Reproduce

    python build_shop_buy.py PRIVATE_TEST11.sfc PRIVATE_TEST12.sfc
    python test_shop_buy.py PRIVATE_TEST11.sfc

Narrow CPU/parser models checked the emitted loader and original price
loop on all 40 pages/80 stock entries across all chapters, no overread,
line widths within 124 pixels, stock selection forward/back and return
mask arithmetic for every index, byte identity of other paths and
checksum. The HTML patcher separately verifies exact input/output hashes
and copies source bytes for the native helper. Output SHA-256:
b73ba68801ba45380c93307edef18b18fca15dcf33ee89b30e37287051603374.
This is not full emulation; in particular real cursor, graphics layout,
parser transfer timing, buying, insufficient funds, full inventory and
trade cancellation require user testing.

No extra convenience modifications before Galia shop entry: existing debug
setup still activates on dungeon entry, not shop entry. Start fresh with
separate saves and disable RetroAchievements. The initial evaluation can
focus on the Galia list and cash/cancel with available GP; a full-inventory
case may be deferred if the existing debug fixture cannot reach the shop.
