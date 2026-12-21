# Test13 — equipment sale (research)

Exact private Test12b input, verified purchase/browsing/cancel on user's
RASnes9X recording. No full ROM assets distributed and no main build changes.
This migrates the equipment selling list and sale offer/refusal only. Item
sales, trade candidates/messages, cash purchases, inventory and chest paths
are preserved.

The native sale list packs 8 equipment slots per page with owner column, name
column, pager and description. Test13 uses 4 slots per page (8 pages maximum),
two name lines each, preserves the owner and pager, draws up to 3 native-font
gray separators only between occupied rows. Owner X=3, name X=36, Y=20,48,76,104.
The last second line ends at native Y=129. Existing native 4-byte pointer
records for obsolete rows 5–7 are reused for separator pointers, no additional
persistent WRAM or VRAM. Original count assumes the game's packed inventory
(insertion at first empty slot, sale compacts the rest). The native wrap/skip
empty-page logic continues with 8-byte steps instead of 16 bytes.

Equipment sale list at $83DA8F: original ID/count/owner loops preserved;
$83DAB2 canonical pointer helper and $83DB0A separator pass replace only the
legacy name lookup and chain before original count tail. New cursor $83F530
uses 4 row positions; new root $88C340 draws header then separators then rows.
At $83DCC1 the selected name is loaded directly from the shared catalogue
using the existing $15AF scratch pointer; original selected slot, banned IDs
13/14 and price calculation are preserved. Offer/refusal $88C400/$88C450
explicitly support 2-line names. Price appears in the offer (not duplicated
in the browsing list); Sell/Refuse choices on fourth line, dedicated cursor.
The sale transaction $83DD50+, including saturated GP addition, equipped
slot cleanup and inventory compaction, remains byte-identical; the original
allows selling equipped gear and removes it from the character. It must be
confirmed on hardware/emulator before treating this as validated behavior.

385 additional ROM bytes in verified pre-existing FF cavities, same 2 MiB
ROM; no enlargement of shared catalogue or persistent memory. Narrow CPU
model executed real emitted instructions for 264 page/count scenarios and
3840 ID/slot selections, price and no-sale IDs, owner pointers, bounded
writes and byte invariance. Layout and transaction require emulator testing.
No test-only changes to starting money/inventory this time.

    python build_shop_sell.py PRIVATE_TEST12B.sfc PRIVATE_TEST13.sfc
    python test_shop_sell.py PRIVATE_TEST12B.sfc

Output SHA-256: 6a4d866673923914c7985fb3351ab3fd779354b4b9edb892b614a65e3baac87c.
