# Test11 — full equipment inventory chest text
Private research delta, not part of active game build. Requires exact Test10 stress ROM (SHA in builder); no ROM or game assets distributed. No upstream change.

Test10 emulator evidence: full equipment inventory used the original short name,
while after freeing a slot, successful collection and equip displayed the shared
long name. The original source for the full-inventory path is distinct from
successful acquisition.

The native success dispatch at $87A887 and insertion routine at $87AA3D are
unchanged. Only $87A8DF (full equipment branch) redirects to $87F5B0. The helper
checks ID at DP $20 (set even on failure by Add_Equipment_to_inventory),
then reads the 16-bit shared canonical pointer from $88E800. It repurposes
four bytes of existing obsolete-on-this-path short-name scratch $15AF..$15B2
as the indirect 24-bit pointer plus zero. It sets DP $00/$02 for the new root
and jumps to the same $87A8F5 native parser entry, preserving the failure
return and omitting success sound/tracker calls. Out-of-range IDs replay
the displaced LDA and return to $87A8E2 without touching the scratch.
No changes to save/inventory capacity, state, success path or other chest types.

At $88FF74, the new 58-byte root copies the original full-message script
from the user's existing ROM and changes only its name-call opcode $10 to
native indirect call $14. The two subroutine calls (setup, name) remain
sequential. The prefix shares the first line of the wrapped name; all 121
modeled entries fit a maximum of four lines, at most 131 of 138 modeled
pixels. The original script is intact for fallback. The source copy is
generated locally, not included in the delivered offline HTML patcher.

41 bytes native helper + 58 bytes script, no new persistent WRAM or VRAM.
Shared text pool: 6062/6143 bytes (81 bytes remain). No change to raster
pool, 120-name table, 2 MiB size, or menu rendering. Checked FF spans in b9
and Test10; checksum recalculated.

    python build_chest_full.py PRIVATE_TEST10.sfc PRIVATE_TEST11.sfc
    python test_chest_full.py PRIVATE_TEST10.sfc

Narrow binary instruction/parser checks passed: 121 full-message paths,
121 existing success paths, four legacy fallback IDs, bounded scratch writes,
exact changed ranges and line budgets, header checksum. Offline HTML
patch logic verified byte-for-byte against Python output and rejects wrong
input. Output SHA-256:
0ee26885d73626301f4adc7e65be6eda0002dca8177479ae095cf7925e71464e.

Still pending full emulator validation: fresh full fixture, chest 3
(mithril) then discard one unequipped item and reopen same chest. Confirm
full name and four-line refusal, intact chest, then collection and equip.
Use separate saves, disable RetroAchievements. The test is not a full SNES
CPU/PPU execution or assertion of compatibility with arbitrary catalogues.
