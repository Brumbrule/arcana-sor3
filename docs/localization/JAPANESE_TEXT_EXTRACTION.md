# Japanese source-text extraction — initial inventory

**Date:** 27 December 2026  
**Status:** static research and translator's working inventory; not a ROM patch or an exhaustive script dump.  
**Scope:** original Japanese Card Master, not the English Arcana ROM and not Seal of Rimsala 3.1b9.

## 1. Purpose

The French localization research needs a source-language reference independent of the existing English translation. This first experiment extracts the readable Japanese material into a categorized workbook. It is intended for translation, terminology work and later comparison with the corresponding SoR text IDs and scripts.

The workbook remains a private working artifact. Neither the source ROM nor the extracted game text is included in this repository. This document records the method, counts, layout and limitations so that the findings can be evaluated independently.

## 2. Input identification

| Property | Value |
|---|---|
| Local filename | `Card Master - Rimusaria no Fuuin (Japan).sfc` |
| File size | 1,048,576 bytes (1 MiB) |
| Format | Headerless SNES LoROM |
| Internal title | `CARDMASTER` |
| Header file offset | `0x007FC0` |
| SHA-256 | `ea1ffa602fa9628dbd5bc9eafc859d942ff918811b34c23230ee5788a7a3534f` |

All addresses in this file and the workbook are **zero-based raw file offsets**, not 65816 CPU addresses. Intervals use an exclusive end. For example, the standard LoROM low-bank CPU mapping of file offset `0x02D6A8` is `$05:D6A8`. A 512-byte copier header would change physical file offsets; it is not present in the input identified above. Do not copy offsets or field widths to SoR without matching the corresponding tables and verifying the active ROM variant.

The ROM was read only. No bytes, pointers, game rules or executable code were modified.

## 3. Extraction procedure

1. Inspect header and file size; calculate SHA-256 to identify the exact source.
2. Scan for concentrations of valid Shift-JIS sequences (notably lead bytes `0x82` and `0x83`), then inspect candidate sections, surrounding bytes, regular strides, and termination patterns. Scan outside known sections for additional candidates. Reject apparent matches in code or graphics after contextual inspection. This is exploratory reverse engineering, not a proof of complete coverage.
3. Identify structured fixed-width tables and separately identify variable-length text/script regions. For tables, extract each nonempty slot at its physical position, trim alignment padding, and retain repeated labels; never treat identical spellings as identical IDs.
4. Decode readable bytes with Python's `cp932` codec (compatible with the observed Shift-JIS text), including writable ASCII and half-width kana. In variable-length scripts, recognize control bytes **before** interpreting them as text or terminators. Preserve display line breaks and mark probable runtime substitutions. Group related display lines/pages into records instead of treating every physical line as a separate translation entry.
5. Assign records to semantic categories based on their tables and surrounding script context; order them by their original file offsets within each category. Preserve repeated occurrences, including duplicate content at different locations. Omit empty slots from the translation workbook, but retain offsets so a later ID map can recover the slot index where applicable.
6. Write the workbook and reopen it to check the sheet counts, cell contents, and offset columns against the extracted records. The result is a translation aid, not a serialized script format.

### Control-byte treatment in the initial extraction

The following are **working parsing heuristics** derived from byte patterns in these regions. They are not a complete or confirmed specification of the Japanese text interpreter.

| Byte/opcode | Provisional treatment |
|---|---|
| `00` | Record termination when outside a parsed control operand or padding |
| `0D` | Display newline |
| `7F` | Wait/page separation according to script context |
| `01` | Consume 3 bytes including opcode |
| `02`, `04` | Consume 2 bytes including opcode |
| `05` | Consume 3 bytes including opcode |
| `06` | Consume 1 byte |
| `10`, `14` | Consume 4 bytes including opcode |
| `11` | Consume 5 bytes including opcode |
| `1B` | Consume 3 bytes including opcode |

The parser also treats specific story command patterns contextually: `10 48 F5 0C` closes a block; `10 BE F4 0C` and similar observed script patterns may separate display pages/lines. Some script calls and positioning commands are omitted from the readable column. Apparent runtime references using `10`, `11` or `14` with a bank-zero operand are represented by markers in the form `[VAR:10 AF 15 00]`. These are **not literal Japanese text** or a confirmed variable dictionary. Preserve them in the translation pending interpreter validation. In particular, a zero byte inside an operand must not end the record.

The extraction does not attempt to rebuild missing dialogue or normalize the text into the English version. One incomplete beginning was left incomplete rather than reconstructed.

## 4. Output workbook

Private filename: `Arcana_Japonais_Textes_Extraits.xlsx`.

Each worksheet contains one category; each populated data row represents an extracted occurrence or script record. Row 1 is the header. The workbook was delivered with no French translations yet.

| Column | Header | Purpose |
|---|---|---|
| A | Texte original | Decoded source text with preserved display line breaks and provisional variable markers |
| B | Traduction française | Initially blank, for the translator |
| C | Début ROM (hex) | Start of the source span |
| D | Fin exclue (hex) | Exclusive end of the source span |
| E | Contexte | Subcategory or extraction context |

Columns C–D are provenance, not guaranteed allocation bounds. A fixed-width record normally includes its padding and terminator in the span; variable-length script spans use the extraction boundaries and may exclude terminators or surrounding commands. The difference between C and D is **not** a translation-length budget. A reinsertable format will need exact original bytes, control operands and resolved references.

### Verified inventory (24 worksheets)

| Worksheet (French name) | Extracted records |
|---|---:|
| Équipement - noms | 120 |
| Équipement - descriptions | 100 |
| Sorts - noms | 81 |
| Sorts - descriptions | 81 |
| Objets - noms | 17 |
| Objets - descriptions | 17 |
| Cartes - noms | 7 |
| Cartes - descriptions | 8 |
| Personnages | 40 |
| Ennemis | 80 |
| Lieux | 39 |
| Classes et éléments | 20 |
| États et caractéristiques | 27 |
| Interface et menus | 32 |
| Combat | 93 |
| Coffres et utilisation | 11 |
| Auberges et boutiques | 62 |
| Tavernes - dialogues | 27 |
| Histoire et dialogues | 372 |
| Introduction | 9 |
| Chapitres | 5 |
| Épilogue | 7 |
| Textes techniques | 3 |
| Anglais interne | 34 |
| **Total** | **1,292** |

The total counts populated source records, not unique strings, physical lines, characters, or confirmed in-game messages. The `Anglais interne` sheet includes English fragments found in the Japanese image; their runtime use is unverified. It is intentionally separated from the Japanese translation corpus.

## 5. Original Japanese ROM text map

Raw file offsets, end exclusive. These are identified source windows/tables, not continuous free regions or safe overwrite ranges. Some windows contain script control bytes, pointers, alignment or other data. Blank slots and placeholder names must be taken into account when linking tables to IDs.

### Structured names and labels

| Start | End | Stride | Content |
|---|---|---:|---|
| `0x029FDF` | `0x02A04D` | 11 | Character table: 10 slots, 9 nonempty |
| `0x02A04D` | `0x02A59D` | 17 | 80 enemies |
| `0x02A5A0` | `0x02A5B8` | 3 | Enemy suffix labels A–H |
| `0x02A5B8` | `0x02A662` | 17 | Character classes |
| `0x02A662` | `0x02A8F9` | 17 | 39 locations |
| `0x02A8F9` | `0x02A90B` | 3 | Elements |
| `0x02A90B` | `0x02A94A` | 9 | Status labels |
| `0x02D65B` | `0x02D697` | 6 | Half-width auxiliary names; 5 nonempty |
| `0x02D6A8` | `0x02DEA0` | 17 | 120 equipment entries |
| `0x02E363` | `0x02E63C` | 9 | 81 spell names |
| `0x02EA00` | `0x02EA3C` | 5 | Stat labels |
| `0x02EA45` | `0x02EADE` | 9 | 17 consumable item names |
| `0x02EB1F` | `0x02EB6C` | 11 | 7 card names |

Equipment grouping within its contiguous 120-record table:

| Start | End | Subcategory | Physical records |
|---|---|---|---:|
| `0x02D6A8` | `0x02D950` | Weapons | 40 |
| `0x02D950` | `0x02DBF8` | Armor / robes | 40 |
| `0x02DBF8` | `0x02DCB3` | Shields | 11 |
| `0x02DCB3` | `0x02DD4C` | Bracelets | 9 |
| `0x02DD4C` | `0x02DEA0` | Rings | 20 |

The original Japanese table widths differ from the English/SoR source layouts (especially spells and consumables). Do not carry the Japanese stride into the hack. See [the SoR text-engine audit](TEXT_ENGINE_AUDIT.md) for its own independently identified tables.

### Inline strings, scripts and narrative

| Start | End | Observed content |
|---|---|---|
| `0x02F51E` | `0x02F575` | Card use, Japanese region |
| `0x02FA79` | `0x02FAD5` | English fragments |
| `0x03C56D` | `0x03C59A` | Inline combat phrases |
| `0x03C620` | `0x03C64D` | Inline combat phrases |
| `0x03C733` | `0x03C74F` | Stat phrases |
| `0x03C792` | `0x03C79E` | Element phrases |
| `0x03C7D1` | `0x03C7E5` | Status phrases |
| `0x040000` | `0x040FCC` | Major combat, interface, treasure and usage script region |
| `0x040FCC` | `0x041163` | Card descriptions |
| `0x0411AA` | `0x041466` | Item descriptions |
| `0x04149A` | `0x042B26` | Spell descriptions |
| `0x042B35` | `0x044B49` | Equipment descriptions |
| `0x044B53` | `0x044F5B` | Menu text |
| `0x044F60` | `0x046544` | Shops, inns and taverns (mixed window) |
| `0x04574E` | `0x045DDC` | Tavern dialogue within the preceding window |
| `0x046546` | `0x046570` | Speaker labels |
| `0x046579` | `0x0466F3` | Short dialogue |
| `0x0466FD` | `0x046771` | Technical/music-test text |
| `0x062010` | `0x067232` | Main story script |
| `0x067232` | `0x0674C0` | Speaker label region |
| `0x067551` | `0x0677BD` | English fragments |
| `0x0677C2` | `0x067A20` | English speaker labels |
| `0x0B8136` | `0x0B8295` | Prologue |
| `0x0B877E` | `0x0B8B26` | Additional introduction |
| `0x0B9081` | `0x0B913B` | Chapter titles |
| `0x0C1E8E` | `0x0C1F24` | Scripted combat messages |
| `0x0C5055` | `0x0C51E7` | Epilogue |

## 6. Validation and open questions

- **Verified:** source image identity, size and checksum; no ROM changes; successful workbook generation, reopening, matching rows and counts; 24 worksheets and 1,292 extracted records.
- **Not verified:** full interpreter opcode semantics, pointer reachability, runtime order, speaker attribution for all dialogue, correspondence between name and description IDs, and exhaustive in-game coverage.
- The 120 equipment names and 100 description records, or 7 card names and 8 description records, must not be joined by row position alone. Verify pointer/ID mapping and reserved slots.
- Some apparent text may be unused. Conversely, graphical text, credits, title-screen graphics, compressed or differently encoded strings and isolated or highly fragmented scripts may remain unextracted. Review these separately.
- No emulator tests were performed for this original-ROM extraction; the emulator results elsewhere in this branch apply to the SoR experiments only.
- The readable text column omits some control codes and cannot be used to reconstruct the ROM byte for byte. The original image remains the reference for source bytes.

## 7. Recommended next steps

1. Review the Japanese decoding, variable markers, duplicate entries and context labels; preserve original column A and the offset columns while filling column B.
2. Trace the Japanese interpreter and pointer tables against the identified regions, recording the raw record, script address and semantic stable ID in a machine-readable manifest; validate each control-byte length and record boundary.
3. Map Japanese entries to the SoR 3.1b9 files and their IDs independently (see [TEXT_ENGINE_AUDIT.md](TEXT_ENGINE_AUDIT.md)). Do not assume that Japanese and English variants necessarily enumerate or describe all content identically, or that new SoR material has a matching original Japanese row.
4. Build a deterministic extraction/export tool using the validated grammar, with synthetic fixtures and a round-trip test for unchanged text. Keep game-ROM input local and excluded from Git.
5. Only after the ID/pointer map and grammar are confirmed, connect translations to the variable-length catalogues and script format. Enforce the font/encoding, pixel width, page layout and physical ROM allocation budgets separately from the editable workbook.
6. Test every migrated text consumer in an emulator, including battle, menus, shops, spell descriptions, story, prologue and endings; audit title and credits separately and preserve original attribution.

Related research: [TEXT_ENGINE_AUDIT.md](TEXT_ENGINE_AUDIT.md), [MAINTAINER_REVIEW.md](MAINTAINER_REVIEW.md), [MEMORY_MAP.md](MEMORY_MAP.md), [TEST_PLAN.md](TEST_PLAN.md).
