# Test28 — retired fixed-width card-name catalogue audit

## Goal and scope

The five consumers migrated in Test24–27f are the battle list, battle use
announcement, field inventory/preview, acquisition/refusal messages, and healer
card shop. All now use the same canonical catalogue (bounded lookup at
`$85:FC00`, far adapter at `$85:FC0F`, pointer table at `$85:FC20`).

The legacy fixed-stride table occupies `$85:F038–F090` inclusive (89 bytes
including its last terminator). Treat only `$85:F038–F08F` (88 bytes) as a
reclamation candidate. Retain the terminating zero at `$85:F090` and the
following data. This prototype does not allocate or reclaim those bytes.

## Static review

Reference: SarahShinespark/arcana-disassembly at
`e9f82636f06fca1aa90efd061892843ab9864b0c`; searched all 32 bank ASM
sources and reviewed direct symbol/address operands in instructions and data
directives. Six original instruction references were found:
`$03:E00D`, `$05:F66C`, `$05:F6D4`, `$07:970A`, `$07:9713`,
`$07:A942`. The first four have been replaced in the migrated builds. The
last two remain in the trailing bytes after the new routines return
(`$87:9711` RTL, `$87:A941` RTS); no live entry into these tails was
identified. This does not constitute a complete proof of reachability.

A bytewise 24-bit scan of the exact 2 MiB Test27f includes all mapped ROM
mirrors (excluding WRAM banks). It finds 48 possible raw values resolving to
the old span including its guard. Most are not pointers: instruction
boundary coincidences, compressed credits/background/enemy art,
sound, font data, repeated graphical patterns. For example, `$81:D9E3`
belongs to the compressed credits data (DATA8_01C270 in the reference).
The remaining raw data candidates at `$91:FE41`, `$95:B03C`,
`$9D:B269`, `$9D:E1D3` are not definitively classified. Short operands
were also searched in the disassembly; raw 16-bit byte matches can be
operands in another bank, graphics, or adjacent instruction bytes. Neither
scan proves absence of computed/indirect references. A comprehensive trace
of the game is not available.

## Diagnostic, not free-space allocation

The builder verifies the exact input SHA-256, source guard, two legacy
instruction tails, and raw-candidate count. It zeros only the 88 candidate
bytes, not the guard or later data. A stale string reader should see an empty
name; an arbitrary stale reader could still malfunction. Header checksum
and complement are recomputed. The rest of the ROM is bit-identical.
Original ROM contents are not distributed. Size remains 2,097,152 bytes,
with zero new space allocated and zero bytes officially reclaimed.

Run:
```sh
python build_card_catalogue_diagnostic.py private-test27f.sfc private-test28.sfc
python test_card_catalogue_diagnostic.py private-test27f.sfc
```

Input SHA-256:
`32850090fe24aedf2f13ef5e2e46f530abcb8d7a2507f3f69cc6518d2b5dab63`.
Output SHA-256:
`6dceda9c7fdcffe1c17e5e1e0ed95dcc5de7e90bb98006fc5642b534a8d3caae`.

## Game validation needed before any reuse

Start with Test27f and generate Test28 locally. Retain the prior version.
Check the healer across all pages (and a purchase); inventory and preview;
battle card menu and use announcement; a naturally occurring card chest
(including full-inventory refusal if practical). Report blank names, freezes,
or regressions. Use a fresh game or a compatible save rather than a state
captured during an active routine. Full graphics rendering, timing, arbitrary
game routes and computed pointers are outside the bounded instruction tests.
Never consider successful harness tests alone conclusive for freeing bytes.

The audit is intentionally conservative: space is held in reserve until
the remaining uncertainty is reviewed and live regression is complete.

## Automated results (exact Test27f → Test28)

All 50,132 bounded scenarios passed: 18,387 battle loader executions,
774 announcements, 22,457 field loader executions, 1,386 card acquisition
dispatch/loader runs, 640 healer loader/transitions, 56 directional inputs,
48 parser root handoffs, 14 descriptions and 6,370 purchase scenarios.
Checksum, exact diff and input immutability also pass. The local HTML
generator produces the identical Test28 and rejects altered/truncated
inputs. No live-game validation has yet been reported for Test28.
