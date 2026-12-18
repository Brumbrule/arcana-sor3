# Shared string routines — targeted padding fix, review draft

**Phase:** static research, proposed four-byte ROM change, not applied. **Baseline:** SoR 3.1b9 `0201d9be52201fba3535e429dc4696cf88d9732a`. Reference disassembly `e9f82636f06fca1aa90efd061892843ab9864b0c` (original Arcana). The fork's runtime source, full build loader and translation overlay remain unchanged. This document and its reproducible host-side test model are for maintainer/user review before any game patch is integrated.

## 1. Findings

There are two shared routines rather than a single common path. Both currently consider two spaces to be the end of a padded name, but leave a single space immediately before the NUL intact. The original source documents the analogous 20-character spell issue ([Code/names_sor_v3.asm L342-L344](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm#L342-L344)). This explains the single-padding-byte anomaly; the exact reported equipment display failure still requires reproduction on an actual SoR ROM.

| Entry | Contract from source | Important behavior |
|---|---|---|
| $87A9B0 Truncate_Strings (far wrapper $87A9AC) | Scans a pre-copied $15AF buffer using 16-bit X and 8-bit A temporarily; returns A to 16-bit, RTS | Writes NUL at first of two consecutive spaces; otherwise stops on NUL. X points to the stopping byte. It does not bound the scan or trim a single final space. |
| $87BE1A Text_to_RAM | Source pointer at DP $00-$02 (24 bit), destination at DP $04-$05 (16 bit, DBR-relative); Y initialized to zero, source index; A temporarily 8 bit; returns by RTL | Advances the destination pointer only for nonterminal bytes, including ordinary spaces. At exit the destination pointer points to NUL, Y equals effective payload length + 1 and A low byte = 0. The destination pointer's low-byte carry into high byte is handled. No capacity argument. |

Evidence: [bank_07.asm L5780-L5827](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5780-L5827), [bank_07.asm L8509-L8562](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L8509-L8562). Entry $87BDFA (Get_Honey_Name) falls through into Text_to_RAM and is referenced by an item script at original bank 05 line 14551 ([bank_05.asm L14547-L14554](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_05.asm#L14547-L14554)). This path must remain valid. Text_to_RAM also has a redundant compare against the $2020 data word; this proposal intentionally leaves it unchanged.

### Caller inventory

All 32 bank files ($00-$1F), the action-script listing and the label listing were searched for direct calls to the two routine labels and explicit target addresses. Found 20 direct copy call/tail-call sites and four calls to Truncate_Strings (three name loaders and its wrapper), as well as the fall-through path above. This is a static candidate inventory, **not** proof that every site is reachable or that every indirect call is accounted for. The b9 and 3.0 released IPS files preserve the call targets at these specific instruction locations (some long calls use FastROM aliases).

| Instruction in SoR | Context / relevant return or destination | Original source |
|---|---|---|
| $85F67E | Card-use message, destination $1598 | [bank_05.asm L15350](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_05.asm#L15350) |
| $85F6E9 | Battle card menu, selected destination from 29-byte-spaced slots $15AF/$15CC/$15E9/$1606 | [bank_05.asm L15404](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_05.asm#L15404) |
| $878154 | Spell names, destinations $15AF/$15C7/$15DF | [bank_07.asm L200](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L200) |
| $87A953 | After card-name load to $15AF | [bank_07.asm L5753](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5753) |
| $87A97D | After item-name load to $15AF | [bank_07.asm L5777](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5777) |
| $87A9A7 | After equipment-name load to $15AF | [bank_07.asm L5801](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5801) |
| $87A9AC | Far wrapper for Truncate_Strings | [bank_07.asm L5805](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5805) |
| $87B4F9 | Party name to $1581 | [bank_07.asm L7352](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7352) |
| $87B517 | Party name to $1598 | [bank_07.asm L7365](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7365) |
| $87B535 | Enemy name to $1581; suffix append uses Y-1 | [bank_07.asm L7378](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7378) |
| $87B582 | Enemy name to $1598; suffix append uses Y-1 | [bank_07.asm L7418](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7418) |
| $87B5D3 | Enemy target name to $1598; suffix append uses Y-1 | [bank_07.asm L7460](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7460) |
| $87BE76 | Item name to $1581, tail call | [bank_07.asm L8575](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L8575) |
| $87BE9A | Status-healed text to $1598, tail call | [bank_07.asm L8590](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L8590) |
| $87C2CB | Spellcasting equipment name to $1598 | [bank_07.asm L9123](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9123) |
| $87C317 | Cast spell name to $1598 | [bank_07.asm L9154](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9154) |
| $87C41A | Death spell phrase to $15AF | [bank_07.asm L9274](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9274) |
| $87C4DC | Status effect phrase to $15AF | [bank_07.asm L9342](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9342) |
| $87C5B0 | Buff/debuff phrase to $1581 | [bank_07.asm L9420](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9420) |
| $87C6AB | Attribute change phrase to $1581 | [bank_07.asm L9528](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9528) |
| $87C6F6 | Status-heal phrase to $1581 | [bank_07.asm L9561](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9561) |
| $87C785 | Attribute change phrase to $1581 (other path) | [bank_07.asm L9619](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9619) |
| $87C95B | Spirit name to $1581 (Ruinous Mission) | [bank_07.asm L9857](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9857) |
| $87C99B | Spirit name to $1581 (card break) | [bank_07.asm L9883](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L9883) |

Three enemy-name paths use Y-1 to append a suffix at the existing terminator, not after it ([bank_07.asm L7367-L7486](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L7367-L7486)). The suffix records begin with an explicit space ([Code/names_sor_v3.asm L101-L110](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm#L101-L110)). With a 15-byte enemy name padded to 16, the legacy copied payload ends in a space, producing two consecutive spaces before the suffix. This follows deterministically from the copy and append logic, but the appearance in the game is not yet emulator-verified. The candidate returns the new correct end offset.

The common helpers do **not** serve all name displays. Equipment list/detail, field/battle item/spell lists, shop-specific readers, enemy lists and other independent copies still use fixed record strides or separate buffers. Fixing these two instructions does not expand any table or window.

## 2. Minimal review candidate (do not integrate yet)

At both sites the accumulator is in 8-bit mode and A holds the byte following a space. Existing `CMP #$20` only matches a second space. Immediate `BIT #$DF` checks whether any bits other than the space bit ($20) are set. Z is set for exactly $00 or $20, and no other 8-bit value. Unlike immediate CMP, immediate BIT updates only Z; it leaves A and C unchanged. See [65816 opcode reference](https://www.undisbeliever.net/snesdev/65816-opcodes.html#bit-test-memory-bits-against-accumulator).

| Instruction address | Expected original bytes | Proposed bytes | Existing branch uses |
|---|---|---|---|
| $87A9C1 | C9 20 (CMP immediate) | 89 DF (BIT immediate) | BEQ to write NUL |
| $87BE48 | C9 20 (CMP immediate) | 89 DF (BIT immediate) | BNE to continue copying |

The FastROM base IPS, SoR 3.0 IPS and SoR 3.1b9 IPS were inspected as headerless LoROM patch records: none writes any of the four bytes at these sites. In the copy routine only $87BE2E is changed by those IPS files (bank alias $87); none changes the Truncate_Strings routine itself. This is corroboration, **not** an actual ROM read. The candidate must fail if the expected bytes are absent.

Review-only Asar sketch (not a file included by main or the translation template):

```asm
arch 65816
lorom

; Single trailing padding space, or the legacy double-space delimiter.
; Assert the existing instructions before touching the ROM.
assert read1($87A9C1) == $C9 && read1($87A9C2) == $20
assert read1($87BE48) == $C9 && read1($87BE49) == $20

org $87A9C1
  BIT.B #$DF

org $87BE48
  BIT.B #$DF
```

Four proposed byte substitutions, same instruction lengths, no relocation, no new ROM allocation, no extra RAM, no changes to IDs, stats or saves. This sketch has not been assembled or applied to a ROM. Do not apply to a ROM of unknown version; guard against wrong input, preserve a backup, verify exact output diff and exercise the test matrix.

### ABI and safety caveat

For Text_to_RAM the original and proposed termination paths both return C=1, A low byte 0, with Y and the destination pointer consistent with the new NUL position (for the changed case, one byte earlier). For Truncate_Strings, a single trailing-space case changes returned C from 0 to 1: the candidate retains C from comparing the current space instead of comparing the following NUL. X is also one lower, as intended. This is **not** a drop-in proof of equivalence for all implicit consumers.

The three directly observed name loaders immediately restore their input A (PLA) and return. Their treasure callers invoke the inventory routines before checking the inventory result. Card addition performs CLC before ADC; item/equipment addition uses comparisons or direct stores, not the incoming C. See [bank_07.asm L5642-L5656](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5642-L5656), [bank_07.asm L5735-L5806](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5735-L5806), [bank_07.asm L5828-L5939](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5828-L5939). No carry dependency was identified there, but script/indirect calls still need tracing. Test return registers/flags in emulator. If any live use depends on legacy C, modify design or restrict the patch to an evidenced safe caller rather than overwrite blindly. The patch also assumes a single space before NUL is padding; inspect every affected phrase for intentional trailing separators. Interior double spaces remain legacy delimiters, intentionally unchanged in this first correction.

## 3. Reproducible static evidence

Run from the root of a SoR checkout:

```sh
python3 docs/localization/tests/test_string_padding.py --repo .
```

The test is a behavioral model derived from the instruction-level analysis, not a CPU emulator. It independently computes effective text prefixes, checks every possible lookahead after a space, confirms termination and destination/Y consistency, models pointer rollover, checks suffix appending and Truncate_Strings' carry difference, and optionally parses the existing name source and three IPS files. It does **not** implement full CPU flags, interrupts, DBR/mirroring, memory bounds, actual game control opcodes or timing. It does not claim that a longer name fits an existing game buffer.

Observed run against the pinned source and released IPS files:

| Suite | Records | Copy-model runs | Changed output | Unchanged output |
|---|---:|---:|---:|---:|
| Synthetic (all 256 lookahead octets plus 6–32-byte fields and edge cases) | 418 | 3,344 | 11 | 407 |
| Existing names/phrases from source (431 literal records) | 431 | 3,448 | 4 | 427 |
| Total | 849 | 6,792 | 15 | 834 |

All assertions passed. The four source rows with a single trailing padding space are lines 188, 189, 441, 442 of names_sor_v3.asm (two menu element labels and two item-use phrases). Not all of these are consumed by the proposed routines; in particular, the unrelated menu element reader has its own copy loop. This is classification of source data, not a claim that four English in-game displays are changed. There were no literal English name records with an interior double space after stripping padding. No full SoR ROM was assembled, patched or run.

### Boundary illustration (synthetic encoded text)

| Meaningful name bytes | 16-byte legacy field | Copied bytes before NUL, legacy | Copied bytes before NUL, proposal |
|---:|---|---:|---:|
| 14 | text + two spaces | 14 | 14 |
| 15 | text + one space | 16 | 15 |
| 16 | text + no space | 16 | 16 |

The same condition applies to a 20-byte spell in a 21-byte field, and a 9-byte card name in a 10-byte field. This removes a padding anomaly, **not** the encoded field size or visible width restriction.

## 4. Next technical design: a new bounded core rather than a global in-place enlargement

Preserve the legacy ABI while migrating individual contexts. Proposed new core interface (conceptual, not a fixed RAM allocation):

- Lookup by unchanged stable ID in a per-category pointer table: each name is NUL-terminated, with a bank-aware pointer. No fixed-width padding in new storage.
- Separate a byte-copy operation (source pointer, destination pointer, explicitly verified capacity including NUL, returned effective length/terminator location, defined error on missing NUL or overflow) from rendering/layout. Do not infer capacity from an adjacent address alone. Do not quietly truncate translated names: the authoring/build process validates encoding and text length in each context or uses a deliberately reviewed wrapping/paged/pointer-rendered layout.
- For contexts using the existing parser, preserve its pointer/control-code semantics; suffix composition reserves the suffix and the NUL and uses the returned terminator. Where a long name cannot fit safely in staging RAM, use a proven direct-pointer rendering approach or redesign a specific window rather than spilling into adjacent cells.
- Migrate one vertical slice at a time (equipment acquisition, then all equipment consumers incl. shops and lists), keeping old names/lookup tables until every reader is verified. For each, profile live WRAM/ROM, CPU flags, DP/DBR, X/Y width, cursor and numeric field positions, and regression-test English before testing French. No arbitrary 32/64-byte authoring ceiling.

## 5. Gate before a game-code commit

Obtain a legally sourced local, unheadered SoR 3.1b9 ROM or produce one using the documented upstream base patch procedure. An emulator/debugger with breakpoints and memory watches, plus Asar, are needed. Neither tool was found on the current execution host and no ROM was present in the scratch workspace. Start by reproducing the old padding behavior with synthetic 14/15/16-byte equipment and 19/20/21-byte spell names; observe both helper paths, suffixes, card and item commands, treasure inventory result, flags at return and adjacent memory. Assemble the isolated candidate against a copy, confirm a four-byte diff and re-run exactly the same scenarios. Get approval for the runtime change before adding it to the active build. See [TEST_PLAN.md](TEST_PLAN.md) and [PROPOSED_CHANGES.md](PROPOSED_CHANGES.md).
