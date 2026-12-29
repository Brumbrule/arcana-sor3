# Test33 — item catalogue residual review (29 December 2026)

Read-only static review on the two exact Test33 research images, with no ROM
modification or allocation. The original catalogue is still a 359-byte held
candidate, not an available region. Prior live Trade observations and the
intermittent visual issue are recorded separately.

## Reproduction and safeguards

Run from this directory on locally supplied images:

```sh
python test_item_residuals.py
python audit_item_residuals.py /path/to/normal-Test33.sfc > normal.json
python audit_item_residuals.py /path/to/item-chests-Test33.sfc > fixture.json
```

The script pins the SHA-256, 2 MiB size, header checksum, candidate zero fill,
previous guard signatures and Test33's corrected branch. It counts compressed
command input/output bounds and checks the actual descriptor's output length
and mapped LoROM source (including $00–$3F mirrors). It never materializes
decompressed data. The 25 stream triples are pinned to this build, not a
general-purpose asset inventory. It also checks the previous CSV against the
actual item raw-match inventory. Both private Test32b inputs were independently
rebuilt by the existing Test33 builder; results were byte-for-byte identical
with the supplied Test33 images. Seven synthetic parser tests pass, including
ten malformed stream cases. The report is identical for both variants apart
from identity. No ROM, graphics, raw compressed data, or save is included.

## Findings

- 32 of 134 previously inventoried raw 24-bit item catalogue matches are
  inside descriptor-bounded compressed streams. This includes 12 of 13
  specifically open historical data contexts, the modified font context, and
  one open literal-db context. The other 18 already had likely historical
  payload labels. The 25 input streams terminate at their pinned lengths,
  produce the expected output counts and use bounded back-references.
- Two suspicious item transfer-shaped patterns ($87:DDFC, $97:E884) and
  one adjacent spell transfer-shaped pattern ($87:DDB4) are contained within
  descriptor-bounded graphics streams. The two streams start at $87:DBCC
  and $97:E629, end exclusively at $87:DE8D and $97:EB4D, and have descriptors
  at $81:BE20 and $97:E620. The matched bytes are part of the compressed
  resource, not evidence of instruction-aligned transfer. This is a static
  classification, not a proof of absence of all possible code execution.
- Three raw same-bank words ($85:EBB2, EBB4, EBCA) occur at unaligned
  positions crossing the 16-bit numeric Spell_Power entries
  ($85:EB4B–EC00), whose actual indexed long reader is at $80:C85E.
  They are not aligned item name record pointers.
- $83:F7D0 is an old event-command layout with a local destination at
  $83:C56F, not a long reference to the retired name catalogue.
- An expanded raw old-reader-window scan adds 65 far and 205 same-bank
  word matches, **not** 270 demonstrated accesses. Five far matches fall
  inside the verified compressed streams. Four near words are paired-bank
  textual references ($83:DEEF, DF09; $87:991F, 9AC3), with actual banks
  $88 (or its $08 alias), not $83/$87. Two other near words are previously
  verified JMP rejoins, not novel entries into the retired calculations.
- Critical boundary correction: historical inspected window
  $87:8944–89C2 inclusive included the first byte of the live
  Is_Spell_Battle_Usable handler. At $87:89C1 the preceding routine returns,
  and the $85:9BAC event entry points to $87:89C2, the next routine.
  Refine the inspected half-open interval to [$87:8944, $87:89C2).
  There is one far match in the old window at that live boundary. This
  is not a stale item-reader call and must never be treated as reclaimable
  code. The other old-reader windows are scan bounds, not executable
  free-space declarations.

Historical cross-reference: SarahShinespark/arcana-disassembly commit
`e9f82636f06fca1aa90efd061892843ab9864b0c`.
Bank 00 lines 10717–10724, bank 05 lines 13657–13749 (numeric table)
and line 4373 (spell handler pointer), bank 07 lines 14531–15237
(credits stream), bank 17 lines 23887–23902 (chapter stream descriptor).
Current bytes and descriptors are checked against the private Test33
images. A historical label alone is not considered consumer proof.

## Remaining work / decision

Four exact base-word contexts ($9D:84FA, D2EB, DB5B; $9F:903E) are
still unresolved. $9F:EC55 shop-related data and the $8B:E100
historical font-bank transfer-shaped pattern also remain formally open.
Further unclassified raw matches and indirect event entry points must
be reviewed; the expanded scan has 59 far and 199 near entries still
marked pending (some may be duplicate/opcode/data matches). A
validated numeric or compressed context does not authorize an
allocation or a change to the original game data. No additional testing
by the player is required for this static stage.

Ledger unchanged: 88 bytes eligible for guarded trial, 359 items + 1,694
spells held, 2,141 total candidates, 0 allocated, 0 production-reclaimed.
Do not overwrite any of these areas as part of this audit.

**Subsequent disposition:** [follow-up audit](../item-residual-followup/README.md) resolves the four exact item base words and the shop context, and promotes 359 bytes to the guarded trial tier; no production allocation. This page preserves the initial findings.
