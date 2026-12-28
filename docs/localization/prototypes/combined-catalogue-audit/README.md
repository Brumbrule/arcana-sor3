# Combined legacy catalogue audit — Test32b

## Decision

**2,141 candidate bytes neutralized; 0 bytes reclaimed; 0 bytes allocated.**
This is a read-only audit, not a Test33 patch. Do not treat zero-filled regions as a free-space allocator. The existing Test32b hashes remain unchanged.

| Catalogue | CPU span (inclusive, LoROM) | Bytes | Raw 24-bit values resolving inside span | Raw 24-bit original-base matches | Raw 16-bit original-base matches |
|---|---|---:|---:|---:|---:|
| Cards | $85:F038–F08F | 88 | 48 | 3 | 27 |
| Items | $85:EE9A–F000 | 359 | 134 | 6 | 15 |
| Spells | $85:E356–E9F3 | 1,694 | 173 | 5 | 11 |
| Total | Three separate ranges | 2,141 | 355 | 14 | 53 |

The base of the spell table ($85:E340) lies outside the candidate range. The base counts overlap the inside-span counts for cards/items; do not sum them as independent hits.

## Exact images and reproduction

Both headerless 2 MiB Test32b images were reconstructed locally through the previous validated patch chain; their documented SHA-256 values match exactly. Both their corresponding Test32 baselines also match their hashes. No ROM image, game graphics, dialogue or music is included.

- Normal: `46d033c57ab15d39b3e53d015cc9f1ad6b41ca0a3ee4057d51a8b78ef0c3acca`
- Item-chest fixture: `088b593b764cba773483dcfb70b87eb38e03d288002205309dd63c82da6dc9a2`

Run with Python 3 (standard library only):

```sh
python audit_legacy_catalogues.py /path/to/Test32b.sfc --prior /path/to/Test32.sfc > audit.json
```

The optional baseline validates the exact intended zero-fill diff and excludes unrelated changes. The script refuses wrong hashes and verifies the checksum/complement, all 2,141 candidate bytes, 32 redirection/guard checks, 104 canonical table entries (8 card, 18 item, 78 spell), their NUL terminators and range bounds, 120 compact equipment raster entries and the raw pointer inventories.

Both variants pass. The raw reference inventories are identical for the two Test32b variants and their prior Test32 counterparts. The normal and fixture Test32b differ only by six fixture bytes and four checksum bytes. Each Test32 -> Test32b comparison contains 1,621 actually changed bytes, all within the spell zero-fill range or checksum fields. Special spell record 0 ($85:E340–E355), records 78–81 ($85:E9F4–EA4B) and flags ($85:EA4C–EA9D) remain unchanged. The new name table and raster ranges do not overlap any candidate area.

## Method and reference inventory

`references.csv` lists all 355 sliding 3-byte little-endian values that resolve inside the candidate ranges under the scanner's ordinary LoROM alias mapping. It records source CPU address, numerical match, classification, historical disassembly label, comparison of the surrounding 13-byte window with the reference image, and equipment ID when a raster was positively identified. The labels describe the historical source, not necessarily the current meaning of repurposed bytes.

Historical instruction/data context was checked against [Sarah's disassembly](https://github.com/SarahShinespark/arcana-disassembly/tree/e9f82636f06fca1aa90efd061892843ab9864b0c) and the existing diagnostic patch lineage. An unaligned sequence of bytes is not necessarily a pointer; even a real old-address operand does not demonstrate that execution reaches it. The scanner is not an exhaustive 65C816 dataflow analysis or DMA trace.

### Important findings

- **15 repeated card matches are generated raster payload, not name references.** Nine in bank $84 and six in $8D are exactly within decoded Test10 raster bounds. The table at $84:E800 identifies equipment IDs 4, 12, 20, ... 116. The repeating 264-byte stride (22 × 12 scanlines) explains the pattern; the historical graphics labels alone would have been misleading.
- **19 confirmed surviving old-base operands** (two card, eleven item, six spell) are distinguished from raw matches. The checked redirections/guards cover their existing migration paths. Some short operands use a bank from execution context; a third byte may instead be the next instruction. The existence of these operands is a reason to require runtime validation, not a reason to assert live reads or to erase more code. The six old spell operands include fallback/special-ID handling; the preserved records and flags must not be allocated.
- Several raw values cross instruction boundaries (including branch bytes), are script opcodes followed by a same-bank jump, or combine adjacent words. New code from the Test15b/26 and later patch lineage was distinguished from historical graphics labels. The CSV deliberately retains review categories for these contexts rather than certifying every match as unreachable.
- Unchanged reference data and a few modified graphics-related data locations remain review candidates. The original source label plus an unchanged byte window is not proof that the value is irrelevant. Indirect/computed addresses, reads via bank-register state and DMA are outside the scope of the raw scan.

## Dynamic observations

[Session 01](../dynamic-catalogue-audit/session-01-results.md) exercised all three new catalogues on exact Test32b without candidate hits. [Session 02](../late-spell-fixture/session-02-results.md) used the separately pinned LateAudit fixture, exercising battle/nonbattle casts, the highest canonical spell ID, and all four targeted gear-to-effect mappings without candidate hits. Each trace stands on its own exact ROM identity; the later trace is a spell-focused positive control, not a second all-catalogue test. No allocation or release has been approved.

## Release gate

1. Keep all three spans reserved in the free-space ledger. Do not change the protected spell records, terminators, flags or adjacent occupied regions.
2. Perform a targeted dynamic audit on exact Test32b, with read watchpoints covering all aliases of the three spans (including relevant CPU/DMA accesses). Record accessing PC, caller, bank/register context and spell/item/card ID for any hit; distinguish genuine legacy accesses from debugger inspection. Exercise later-game spell IDs, special spell records 0 and 78–81, spell effects used via equipment, card combinations, inventory/shops/chests, and battle/out-of-battle text.
3. Investigate any actual read. Only after reviewing surviving paths and unresolved data contexts should a narrowly scoped allocation proposal mark individual spans reclaimed, with bounds, ownership and regression evidence. A zero-hit trace is coverage-limited evidence, not proof of all possible game states.

No new playable build was generated; existing functional tests remain applicable only to the paths actually exercised. No additional early-game manual retest is required solely for this static audit.

## Subsequent residual reference review — Test33

The [review](../release-review/README.md) covers the original 355 far-value rows and adds retired-reader entry scans. It identifies an actual alternate Trade entry at $83:D872, repaired by a one-byte branch change in both Test33 variants. The first 88-byte card span is eligible only for a guarded trial; 2,053 bytes remain held. No candidate bytes allocated or production-reclaimed. See the [ledger](../release-review/ledger.json) for the current gate.
