# Test07 – Discard regression (2026-12-19)

Private diagnostic ROM SHA-256: `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`.

Reviewed RASnes9X 1.2 recording 11:38:13, 64.64 s, 1943 frames, 1920 × 1000, approximately 30 fps. Visual review sampled one image per second (65 samples). The tester reported that equipped items could not be discarded.

## Observations

- At ~13 s the unequipped small shield disappears. The dragon and mithril shields compact into the second page; the former third page is no longer needed. Subsequent forward/backward navigation shows the two populated pages and intact separators.
- Equipped items are retained during attempts to discard them. Rooks' stats remain 250/188/100/7%.
- At ~53 s the weapon is unequipped: attack becomes 8 and critical becomes 0%; the other two slots remain 188/100 and continue scrolling.
- At ~57 s the unequipped weapon is discarded. Teefa's Garb of Mages moves into page 1 and page 2 now contains Spirit Bangle and both remaining shields. No persistent stale names, owner labels, separator or numeric corruption observed in sampled frames.

## Native rule confirmed, not a bug

The reference disassembly is available at [bank_07.asm](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L3988-L4054) and [bank_01.asm event](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_01.asm#L5050-L5150). Routine labels are counterintuitive: the Discard event at SNES $819E30 calls $879C79 (key item check) then $879C11 (actually deletes an unequipped inventory entry). The latter masks the owner byte, compares to $FF00 and returns zero without deleting unless it is $FF00. Unequip uses $879C2D to clear the equipment slot and set the owner byte to $FF.

Direct byte comparison of exact private b9 and Test07 ROMs: $879C11–$879C94 unchanged (132 bytes), including both operations and key-item protection; $879F72 inventory compaction unchanged. Within the Discard event $819E30–$819E79, only the upper menu text root pointer at $819E58–59 changed. Within $879C95–$879CAB (selected ID lookup), only the page-offset table address changed for the new four-items-per-page layout. The equipped-item restriction is deliberately native. Key IDs $0D and $0E are also protected (code check, not an emulator test).

Discard/compaction passes visually, including native protection and subsequent unequip/discard. Save/reload still pending. No new ROM or production/main/upstream changes; use separate private fixture saves and disable RA.
