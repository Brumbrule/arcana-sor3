# Proposed localization architecture

**Research only — not a patch.** Baseline: Seal of Rimsala 3.1b9, `0201d9be52201fba3535e429dc4696cf88d9732a`. Reference disassembly: `e9f82636f06fca1aa90efd061892843ab9864b0c` (original Arcana, not the hack). Addresses below use the FastROM alias ($80–$9F) for SoR where appropriate; original disassembly addresses use $00–$1F. IPS comparison is static, not an emulator trace.

This is an options document for maintainer review, not an implementation decision. The user-facing goal is faithful editable French text, without manual counting/padding. Existing resources, credits and English behavior should stay intact.

## Recommended sequence

1. **Baseline and characterize**: build/patch 3.1b9 using official method; identify ROM checksum, Asar version and IPS provenance; separately test 3.0 if RA needs it. Establish repeatable emulator captures and memory guards. Verify the actual instruction bytes at candidate readers. Do not change any executable code yet.
2. **Template refresh**: align localization overlay with b9, separate text-only assets from hotkey/event/game logic, validate encoding and document version-specific compatibility. Establish how original and translated ROMs identify themselves; never impersonate a recognized ROM hash.
3. **Small isolated padding fix**: confirm TE-01 in equipment, spell and item contexts; implement/test only the relevant copy/trim semantics, retaining IDs, register width, flags, stack, DP/DBR, carry conventions and returned index/pointer requirements. A safe fix must not alter intended script whitespace.
4. **Variable-length names vertical slice**: select equipment (known issue, multiple contexts), or a smaller shared reader after profiling. Use a table of per-ID pointers to NUL-terminated encoded strings, preferably 24-bit where cross-bank access is required. Preserve zero/blank/reserved IDs. First compare ROM overhead, bank fit, and CPU costs. Do not delete the old tables until all readers are migrated and tested.
5. **Replace all reached fixed-stride readers**: include shops, selection lists, equip details, treasure pickup, combat item/spellcasting gear, field and battle lists, enemy suffix composition, status and area names as appropriate. For each migrate in a focused commit that enumerates exact hook addresses and call conventions. Use bounded copies with known destination capacity (or pointer-aware rendering with proven lifetimes); never blindly grow existing WRAM cells. Handle empty string, invalid ID, maximum safe source length, missing NUL and bank boundary explicitly.
6. **Layout independently from storage**: measure glyph widths using actual font table and account for control bytes. Choose dynamic column positioning, window redesign, wrapping/paging or a safe two-line/detail display by context; preserve numeric fields and cursor-to-item mapping. Avoid arbitrary authoring cap, but reject overflow at build time or use an intentional safe fallback. Keep English default layout unchanged where possible.
7. **Descriptions/story and credits**: reuse existing pointer-based formats rather than imposing the name architecture everywhere. Preserve opcode streams, variables, control flow, line and page breaks. Audit bank-local regions and allocate reviewed space. Credits retain every attribution, with graphics/timing checked separately.
8. **Translator workflow**: human-readable text keyed by stable IDs/context; tool encodes characters, emits assembly, validates unique/missing keys, reserved IDs, terminators, control tokens, bank fit and context-specific pixel widths; wraps where supported or reports precise actionable locations, without silently cutting words. Keep source translations separate from generated artifacts and technical patches. Retain the maintainers' existing template as a supported path if feasible.
9. **Compatibility and review**: establish before/after English regression and French suite. Do not change gameplay/save/achievement-observed variables; compare relevant traces. RA recognition/support is external and requires separate confirmation/approval; a French ROM has a different hash, even if game behavior matches.

## Alternatives and tradeoffs

| Option | Benefits | Risks |
|---|---|---|
| Fixed 32/64-byte records | Easy data generation | Changes every stride, wastes ROM/WRAM, still caps names; unsafe without full layout changes. Not recommended as global solution. |
| Per-ID 16-bit offsets in one bank | Compact table and simple lookup | Requires a validated bank allocation; cannot silently cross a bank. |
| Per-ID 24-bit pointers | Flexible storage/banks, stable ID-to-name lookup | More pointer bytes and instructions, must preserve call ABI and validate LoROM addressing. Recommended candidate, not yet chosen by maintainer. |
| Direct pointer-driven rendering | Avoids duplicating text in small RAM cells | Lifetime/parser/state changes; suffixes/formatting and existing script consumers may still need safe staging. |
| Bounded copies into reviewed staging RAM | Small migration steps, preserves existing parser | Need prove live ranges, capacity, and avoid truncate-by-default; can combine with overflow-aware display. |

## Acceptance and review gates

- One purpose per commit, English explanations, source addresses, build instructions and test evidence. Technical infrastructure changes separate from translation. Upstream code and authorship preserved.
- No changes on main, no upstream pull request until explicit approval. Documentation commits may live on research/text-engine. Before any code change, produce a small readable diff and identify affected surfaces, rollback and test plan.
- A complete unrestricted-text solution is **not** established by this audit. Actual screen fit, available ROM/WRAM, supported glyphs and behavior under emulation remain constraints.
