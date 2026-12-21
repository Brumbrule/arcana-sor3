# Test18b — field spell pagination isolation

Reported in Test18 after entering the first dungeon: navigating from Rooks' first spell page to the second freezes for approximately one minute, then the second page is rendered incorrectly. Exact cause remains unconfirmed. The native CPU model had already computed the correct four spell IDs and name pointers; it does not emulate the complete event VM, PPU, or timing.

Test18b confines the change to the field page-turn event: replace an unbounded page-skip loop with a single native routine that examines at most eight pages and returns to the initial page when all are empty. Preserve the native first-slot occupancy rule and arrow direction. Move the event's second wait before the loader, so its scratch pointers are prepared immediately before rendering (matching the inventory ordering). No changes to the name catalogue, layout, GP, combat or other menu paths.

The builder requires the exact Test18 input SHA-256 (2d11084454a0512d18e7a84b7227b424dc1c6a0b7478b91ca022cc033604de95); output SHA-256 533316446dbe756d4dc555337fdda83c001d545b8ace6264a2e271da7b063002. Native routine at $87:FD00, event at $81:9A94, header checksum updated. The old event bytes after the new jump are unreachable by that path.

Validation: 16,384 native CPU-model cases across all 256 occupancy masks, four actors, eight starting pages and either direction. Exact Rooks test fixture checked through pages 2, 3, 4, 1, 2 and back; loader pointers checked. Local HTML patch independently reproduced builder output and rejected altered input. Real emulator confirmation is required: Rooks page 1→2→1 first, then all pages and another actor. If still abnormal, record the freeze and resulting page for event/PPU investigation. The change is diagnostic, not a confirmed fix.

Run: `python build_field_magic_paging.py private-test18.sfc private-test18b.sfc` and `python test_field_magic_paging.py private-test18.sfc`. No game ROM is distributed.
