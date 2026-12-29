# Spell residual review and Test34 cast-announcement guard (29 December 2026)

**Disposition remains unchanged:** 447 catalogue bytes (88 cards + 359 items) eligible for separately guarded supervised trials only; 1,694 spell-name bytes held. No candidate bytes allocated; no production bytes reclaimed. This test extends Test33, not the original game and not the release branch.

## Why this step

The old spell-name records 1–77 are neutralized at $85:E356–E9F3. Record 0 ($85:E340–E355), special records 78–81 ($85:E9F4–EA4B) and learning flags ($85:EA4C–EA9D) remain live/protected. The native fallback windows at $87:8161–8175 and $87:C2FE–C31D are **not free code**. The first is a learning fallback; the second is a cast-announcement fallback. The obsolete battle and field reader windows were also inventoried, including the actual start $87:886F, not $87:8870.

The Test33 announcement helper routes ID 0 and every ID >=78 to the fixed-size legacy record calculation. The native 16-bit binary calculation is `(0xE340 + 22*ID) & 0xFFFF`; 1,617 invalid 16-bit IDs (82–65,535) calculate a start address within the held region. This is a defensive, theoretical invalid-ID path, **not an observed gameplay glitch**, nor a claim that arbitrary IDs arise in normal use.

Test34 changes only the 48-byte window $87:FD50–FD7F (43-byte previous helper plus five verified FF padding bytes) and the four-byte SNES header checksum pair. 47 physical bytes differ in each build. This consumes five previously unused helper padding bytes, outside the 2,141 candidate bytes; it does not expand the ROM. Route ID 0 or 78–81 through exactly the old native fallback; route IDs 1–77 through the canonical pointers as before; route >=82 to the canonical empty ID 0 instead of the native multiply/copy. Learning, spells, equipment, statistics, encounter rate, chest contents, Trade and other behavior are otherwise untouched. No test fixture is injected into the normal build.

## Static review

Both exact Test33 variants have identical catalogue and reader-window inventories.
- 173 raw far-shaped values pointing into the spell candidate region: 106 lie in bounded compressed/A​PU packet contexts (29 prior descriptor-backed, 3 prior direct calls, 7 prior historical framing, 24 newly descriptor-shaped, 23 newly historical framing, 20 APU packet payload). Counts are classifications of raw byte locations, not executed readers. No resource output is decoded.
- 67 other raw locations: 12 prior instruction boundary contexts, 3 adjacent word contexts, 1 event command context, 50 historical label-only/context, and 1 still-open historical data context ($91:FF14). These do not all have verified current consumers.
- 11 exact 16-bit old-base occurrences: six known retained reader operands and five non-reader contexts ($8E:9BFC in a verified event decompression source; $94:BB7C and $97:AF45 in previous descriptor-bounded streams; $97:D3D3 and $9A:DE04 in newly descriptor-shaped bounded streams). The two new descriptor-shaped contexts have matching source/length/framing; a live callsite is not established for every such descriptor.
- 9 same-bank old-record-word occurrences: pointer-word crossing, pointer-bounded event blocks, and unaligned numeric tables. Historical table/block consumers are not all established. No unconditional proof of absence of computed access.
- Window inventory: 134 far-shaped and 192 same-bank near-shaped values; many are resource or historical instruction/data contexts, not verified executable transfers. Two near references are confirmed native fallback JMP operands. Test34 changes only the cast one from $87:FD79 to $87:FD7E (target still $87:C2FE); far/near inventory counts stay identical. No tail code released.
- 41 additional descriptor-shaped stream candidates and 41 exact historical-boundary framed streams. Framing validates bounded commands/counts; does not itself establish a live consumer. The report retains uncertain contexts as such.

## Reproduce privately

From this directory, with the existing sibling item audit, combined catalogue audit and prior CSV in their repository locations:

```sh
python audit_spell_residuals.py PRIVATE_TEST33.sfc
python audit_spell_residuals.py PRIVATE_TEST33_ITEMS.sfc
python test_cast_guard.py PRIVATE_TEST33.sfc PRIVATE_TEST33_ITEMS.sfc
python build_cast_guard.py PRIVATE_TEST33.sfc PRIVATE_TEST34.sfc
node test_html.mjs delivery/Creer_Test34_Arcana.html PRIVATE_TEST33.sfc PRIVATE_TEST34.sfc
texlua test_audit_test34_mock.lua delivery/audit_test34_mesen.lua
```

The Python helper instruction model checks every 16-bit identifier plus all supported native 16-bit P-flag combinations for every valid ID, comparing exit PC, registers, flags, stack and pointer writes/reads against Test33. 70,784 modeled cases per variant (141,568 total), zero mismatches; all 65,454 invalid IDs avoid legacy fallback. This is a bounded helper model, not a full SNES emulator; the legacy start-address arithmetic assumes binary mode and is not an observed invalid game ID. Candidate scanner result, neighboring helper at FD80, protected spell records and learning flags remain identical. HTML result byte-exact for both variants; truncated and modified sources refused. Read-only Mesen Lua mock passes both hashes, 18 callbacks, mirrors, positive controls and cast marker counters. Actual Mesen rendering still requires user validation.

| Variant | Test34 SHA-1 | SHA-256 |
|---|---|---|
| Normal | ef1a2067fea46419187bfd7d5468ee02efdd390b | a9572673679983940958616566497fc582a026b9e9983076bd08fcd0440d9eb0 |
| Item-chests | 24cb459e4d4b16486b37d23c1228f7a7c5e7da15 | 46df4e35784b90c5a830800f97967526146812028aef0ad2a1b897eddc11e391 |

## Supervised user test

Create Test34 locally from exact same Test33 variant; don't edit/load a different variant. Start from a regular compatible save outside menus/combat (avoid relying on an active save state). In Mesen 2.1.1 load `delivery/audit_test34_mesen.lua`. Open the spell menu, cast one or two different available spells with Rooks/Teefa/Sylph in combat; check full spell messages and correct MP/damage/healing. If convenient, cast outside combat or trigger a level-up to test additional paths, but no need to replay the whole dungeon or force invalid/special IDs. Return final CAD_SUMMARY, and note visual issues. Expected: `cast_entry` and `cast_canonical` increase if this announcement path was exercised, `cast_invalid=0`, `old_spells=0/0`; `cast_native` may remain zero (protected 0/78–81 paths not deliberately forced). `active=1/3` is possible for spell-only coverage and does not invalidate this targeted test. Preserve existing card/item coverage from earlier sessions, but do not claim new combined coverage. If a candidate hit or invalid marker is observed, stop and investigate. No production reclamation based on this alone.


**Optional preparation of current test save:** [one-shot Mesen test party helper](boost/README.md), for when Rooks/Teefa/Sylph lack usable spells or gear. No new ROM build or change to candidate spans. Explicit diagnostic-only WRAM mutation, separate from the read-only audit; back up test save first.


**Live result:** [Session 01](session-01-live-casts.md) — 17/17 canonical cast announcements in item-chests Test34, zero old-region hits, zero invalid-ID markers. Targeted valid path passes; visual confirmation and residual review pending. No new allocations.


**Subsequent result:** user confirmed no visual or behavioral anomaly in Test34. [Test35 relocation](relocation/README.md) independently repairs the credits terminator at $89:F2D4 (canonical directory now $89:F2D5), and closes 42 residual catalogue contexts. Test34 table address remains historical; the Test35 monitor follows the shifted directory. No candidate allocation; targeted Test35 live check pending.


**Test35 targeted runtime session, 30 December 2026:** [Session 01](relocation/session-01-live.md): 8,400 frames, 3,158 shifted canonical spell reads, 130 protected spell-flag reads, 5/5 canonical cast paths, no obsolete catalogue hits, mapping errors or invalid cast markers. One of three controls active as expected in the focused spell session. Visual confirmation pending; credits not rendered in this test. 447 trial-eligible bytes, 1,694 held; zero allocation or production reclamation.


## Test35 confirmation and guarded trial disposition — 30 December 2026

Tester expressly confirmed no visual or behavioral anomaly in the targeted Test35 session. Together with the preceding static and live evidence, this supports promoting the 1,694 retired spell-name bytes at $85:E356–E9F3 to **guarded trial eligibility only**. All three retired catalogue ranges are now eligible for separately supervised trials (2,141 bytes total: 88 cards + 359 items + 1,694 spells). No bytes are allocated or production-reclaimed. Nine historical label-only spell catalogue contexts remain, so this is not exhaustive proof of all consumers; credits have not been newly observed visually. Before actual reuse, use an exact-hash, independently reversible experimental build, specify ownership and size, protect neighbouring terminators/special records/flags and retain the candidate read/exec audit. Stop and investigate any unexpected access or regression. No ROM modified by this signoff.
