# Test33 item residual follow-up — 29 December 2026

**Decision: the 359-byte old item-name span ($85:EE9A–F000 inclusive)
is eligible for a separately guarded, supervised trial only.** No item
or card candidate is allocated, overwritten, or declared production-free.
Both exact Test33 variants were audited in place. The previous report
remains a historical record of the held state.

## Four exact-base contexts resolved

All four raw 16-bit words equal to the old item base have an actual
non-item consumer. The live audio-loading entry at $80:D182 selects
$1D:8001 (LoROM mirror of $9D:8001) and calls the packet loader
$80:D2AB. The loader reads a word length, stops on zero, transmits a
destination word and the bounded payload, then advances to the next
packet. The $9D:8001 packet contains 32,760 payload bytes, with payload
[$9D:8005, $9D:FFFD) and zero-length terminator at $9D:FFFD.
This encloses the words at $9D:84FA, D2EB and DB5B.

The live indexed pointer table at $80:D20B (40 four-byte entries, read
at $80:D1E6) selects a packet at $9F:8A6F with payload
[$9F:8A73, $9F:9232), enclosing $9F:903E. All four words are inside
transport payloads, not aligned CPU pointers to the item catalogue.

The audit checks actual instruction signatures and walks packet length
headers only. It also checks the fixed audio-load roots (including the
separate $80:D310 loader and $80:D157 call): 45 distinct roots, 50
bounded payload intervals. It does **not** decode, copy, play, or output
audio/sample/music bytes. The local user-supplied image is the only
source of packet contents or lengths. No audio resources are fetched
or redistributed.

## Last open shop graphics context

The actual shop decompress routine $83:D108 sets source bank $1F,
source word $D7D9, destination offset $2440 and calls $80:8762.
The private stream at $9F:D7D9 terminates exactly at $9F:FB30
(exclusive); 9,047 compressed bytes, 11,424 output bytes counted,
1,297 commands. This proves structural containment of the raw item
match $9F:EC55 in that graphic resource rather than an item reader.
The preceding direct call at $83:D0FB likewise covers the stage-select
stream at $86:8001.

There are 32 additional bounded compressed streams in this pass:
23 descriptor-backed, two explicit direct-call-backed, seven with
exact historical resource boundaries but not independently proven
consumers. The grammar checker counts input/output and back-reference
bounds, but does not materialize decoded assets. These graphics checks
and the packet boundaries resolve an additional **29 of the 134**
item catalogue raw-value matches (22 audio, 7 compressed), in addition
to the prior 32 descriptor-backed matches. The prior 24 instruction
boundary and six redirected-operand rows are separate categories.

## Old-reader window follow-up

Rechecked all 258 previously pending raw window matches on Test33,
also retaining the 12 dispositions established earlier. The scan is
deliberately unaligned and its counts are not counts of executed calls.

| Disposition of previously pending near words | Count |
|---|---:|
| Adjacent historical instruction/data fields; actual opcode/width context | 164 |
| Current instruction context | 16 |
| Descriptor-bounded compressed resources | 11 |
| Non-control operand | 3 |
| Long call to a different bank | 3 |
| Long jump to a different address | 1 |
| Known internal wrapper call | 1 |
| Total | 199 |

The known internal call at $87:A959 belongs to the retained
$87:A958 chest wrapper (JSR $A95C). It is not evidence that the wrapper
has become reachable. The three apparent near calls at $87:8D78,
8DE2, 8E27 are actual long calls to $80:8979. The live spell-handler
boundary $87:89C2 remains excluded from the retired-item scan context.
No code-tail bytes become free.

| Disposition of previously pending far values | Count |
|---|---:|
| Adjacent historical instruction/data fields | 7 |
| APU packet payload | 7 |
| Descriptor-bounded compressed resource | 16 |
| Direct-call-bounded compressed resource | 1 |
| Structurally framed historical compressed range | 7 |
| Historical payload label only (not consumer proof) | 21 |
| Total | 59 |

The 21 label-only examples remain lower-confidence, particularly the
four matches in the historical Kanji bank, including the operand of the
opcode-shaped $8B:E100 sequence, as well as sprite, palette, tileset and
bulk graphics contexts. The actual runtime consumer of every such
resource is not formally established. These are not known aligned
native entries. The historical instruction/data boundaries are
cross-referenced at the pinned upstream revision and the current opcode
and width checks are reproducible; they are not a full control-flow
proof, particularly for event scripts or computed transfers.

## Trial threshold and next steps

The four formerly unresolved exact base words and the last open shop
data context now have actual consumer/bounds evidence. Together with
the 11 redirected historical name readers, the corrected Trade fallback,
previous bounded tests of field, battle, merchant and chest paths, and
the prior sampled live checks without candidate hits, the evidence is
sufficient to promote the item region to the **same limited trial tier
as cards**. This is a conservative engineering threshold for an
experiment, not a proof of absence of stale reads.

For a real trial, specify a new owner or a sentinel pattern, exact
range and size, check input hashes and adjacent protected bytes, make a
separate reversible patch, and monitor physical ROM reads/exec at the
trial ranges with positive controls. Withdraw the trial on any unexpected
access, crash, or visual regression. The intermittent Trade underline
remains documented as not reproduced, not fixed by this review. No
trial patch or new player test is issued here; examine the remaining
spell span first to plan a combined monitored trial.

| Candidate | Bytes | State |
|---|---:|---|
| Cards | 88 | Guarded trial eligible, unallocated |
| Items | 359 | Guarded trial eligible, unallocated |
| Spells | 1,694 | Held |
| Total | 2,141 | 447 eligible, 1,694 held; zero production-reclaimed |

Preserve $85:F090, $85:F001 and following numeric data, and the protected
spell records/flags from the earlier ledger. No ROM size change.

## Reproduce

Run in this directory alongside the earlier item-residual-review
directory:

```sh
python test_item_followup.py
python audit_item_followup.py PRIVATE_Test33.sfc > normal.json
python audit_item_followup.py PRIVATE_Test33_CoffresObjets.sfc > fixture.json
```

Six synthetic packet-framing tests pass (including malformed cases).
Both exact images produced identical results apart from SHA-256 and
variant; a changed input was rejected. The prior guard/checksum/zero-fill
and 134-value inventory validations run first. The JSON report records
both identities and the derived disposition. No ROM or other game's
assets are published.

Historical reference: SarahShinespark/arcana-disassembly commit
`e9f82636f06fca1aa90efd061892843ab9864b0c`.
Bank 00 lines 12005–12009, 12020–12039, 12081–12096, 12179–12215,
12233–12295 (audio loading); bank 03 lines 13368–13387 (shop decompression);
all-labels.csv (addresses and label names only). source-contexts.json
and far-labels.json store relevant address, label/mnemonic, source line
and field-length metadata, not asset contents.
