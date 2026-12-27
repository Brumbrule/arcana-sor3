# Test32 — learned spell names / legacy spell catalogue audit

## Objective and scope

Continue from the two validated Test31c variants. The field and battle Magic
lists and cast announcements already use the shared variable-length spell
catalogue at $89:F2D4 (78 pointers, IDs 0–77). The native learning announcement
was still copying 22-byte fixed records into its own scratch slots. Test32
migrates only that display path. It does not neutralize or reuse any legacy
spell name byte, change level/experience tables, spell effects, MP, learning
rules, shop, encounter rate or save data.

## Source and binary audit

Reference: SarahShinespark/arcana-disassembly, commit
e9f82636f06fca1aa90efd061892843ab9864b0c; the hack's
Code/names_sor_v3.asm and exact Test31c private binaries. Addresses use the
fast-bank LoROM aliases. Source scan of all 32 reference bank assembly files
identified the following fixed catalogue access paths:

| Original reader | Current disposition |
|---|---|
| $87:8161, base immediate at $87:8168 | Learning names at $87:813E, reached by native level-up ($87:8035) and party/spirit level synchronization ($87:8066), also near/far wrapper $87:813A. Migrated by Test32, retaining special-ID fallback. |
| $87:88CD / $87:88D6 | Old battle list reader; active events at $85:9B55 / $85:9B7A already redirected. |
| $87:A1FD / $87:A206 | Old field list reader; normal entry reaches hook $87:A1E3 to $87:FC11. |
| $87:C305 | Native cast-announcement fallback; hook $87:C2FB to $87:FD50 handles 1–77 via canonical pointers. Retain fallback and legacy special records. |

The old catalogue (82 x 22 = 1,804 bytes, $85:E340–EA4B) has a distinct
82-byte flag table beginning $85:EA4C. The new catalogue covers 0–77; IDs
78–81 exist in the old table but are not in the current level-progression
lists. The exact nine progression lists have 81 learning events in levels
0–60, each with one spell. All actual learned IDs lie in 1–77. Native code
can support up to three learned spells at once; Test32 preserves the three
slots and their display order.

The **1,694-byte** span $85:E356–E9F3 (IDs 1–77) is a diagnostic
candidate only. Record zero and IDs 78–81 are excluded; their bytes and
the flag table remain untouched. As in earlier audits, literal/source
reference analysis cannot prove absence of all computed pointers, so
neutralization is a distinct next-stage experiment only after live validation.
Together with the 359-byte item and 88-byte card candidates from Test31
and Test28, the cumulative diagnostic candidates would be 2,141 bytes.
None of these are available for allocation yet.

## Implementation

- Keep the original loader loop, its register saves/restores, list ordering
  and three 24-byte scratch records at $15AF, $15C7, $15DF.
- $87:8149: redirect the near lookup to $87:FADA. Valid IDs use the shared
  pointer table; invalid IDs >=82 resolve to the canonical empty entry.
  IDs 78–81 resume native fixed-record pointer resolution.
- $87:8154: replace the native text-copy call with a new long pointer writer.
  Canonical IDs use four bytes per existing slot. For 78–81 use the native
  trimmed copy in the remaining 20 bytes (actual longest is 19 chars + NUL);
  the first four bytes point into that same slot. No new persistent WRAM.
- $88:8EA6, $88:8EB1, $88:8EBC: change only the name expansion opcode from
  direct (10) to indirect (14). Preserve the message, palette, punctuation,
  timing and the original script sequence.
- $88:8E8F: learned-spell-specific copy of native setup controls at $88:8EE1
  with explicit line-origin reset (02 00), as for the prior cast fix.
  No extra nested parser call. The rest of the text script is unchanged.
- 68 bytes of new helper code and 17 bytes of setup in verified FF ranges:
  85 bytes allocated, 0 reclaimed, 98 actual byte differences including
  checksum and hooks. ROM remains 2 MiB. No new ROM text payload.

## Automated verification

Run against either exact Test31c private input:
```sh
python build_spell_learning.py private-test31c.sfc private-test32.sfc
python test_spell_learning.py private-test31c.sfc
```

Both variants passed 1,635 bounded CPU-model scenarios each (actual native
learning loop, helper opcodes and native fallback trimming, with multiplication
service modeled; all 256 byte IDs and 16-bit invalid samples in every 1–3 slot
position; all 81 configured learning events). Checks cover order, pointer
contents, 4 special IDs, scratch bounds and unused slots, stack balance,
register width at return, message opcode targets, origin reset, the full
unchanged legacy name / flag and canonical regions, progression tables,
checksum and a strict edited-range allowlist. The longest canonical or special
name line with punctuation measures 117 pixels under the existing font width
model (budget 138). The offline HTML was also checked in Node for byte-exact
output for both inputs, immutability and rejection of invalid input.

This is not full emulation of the SNES text renderer, combat state machine,
or native level/party synchronization. In particular, hypothetical multi-name
learning is tested at the loader boundary, not in the full renderer. Live
verification still required.

| Variant | Test32 SHA-256 |
|---|---|
| Normal | 19710075e8723c0da64f07ce2b28e27205d6b9cc14093613d4d632774fb3622d |
| Item-chest fixture | ce1df6fc5158c53c04d93c70b20424689a957298a63b3310710a59058939e99d |

## Live test (pending)

Prefer the normal variant, a regular save before level-up (not a save state
captured inside a menu or battle event), or a new game. Rooks learns a new spell
at level 3 (ID 33), a long canonical label. Observe the complete message,
line breaks, punctuation, and the return to exploration; find the learned
spell in Magic and test it. If feasible, observe another actor's learning.
After this is validated, Test32b can neutralize candidate IDs 1–77 without
touching reserved records, with separate regression tests before any reuse.

### Live validation — 27 December 2026, 09:53 CET

Test32 CoffresObjets recording (102.9 s): Rooks reaches level 2. At
approximately 84–88 s, Sylph's learned-spell announcement renders the
complete canonical ID 67 name across two lines, in the native yellow
palette with punctuation and no visible overflow. Exploration resumes;
at approximately 94–102 s the same full two-line name is displayed in
Sylph's field Magic list, with its description and MP cost of 4. The
spell is grayed out in the field menu; no successful cast is visible in
this recording. This is a live pass of the shared learning display path
for a long wrapped name. Rooks level 3, party-join synchronization and
full multi-name renderer cases are not observed. The legacy catalogue
remains intact pending the separate neutralization diagnostic.

### Additional live validation — 27 December 2026, 09:56 CET

Second CoffresObjets recording (172.4 s): Teefa reaches level 2 at
~115.5 s, and her ID 32 learned name is fully rendered in yellow on two
lines at ~117.5 s. At ~126–130 s the field Magic menu shows the complete
name and MP16; casting on Rooks reduces Teefa's current MP from 35 to 19,
and Rooks' HP rises from 121 to 163. Rooks reaches level 3 and learns
ID 33: the full two-line yellow learned name with punctuation is visible
at ~158.3 s. Field Magic shows its description and MP24 at ~164.5 s.
Its complete two-line cast announcement is visible at ~166.5–167.5 s;
Rooks' MP drops from 30 to 6, Teefa's HP rises from 82 to 131, and the
normal recovery message is displayed. The actual HP increase is capped
at her maximum, irrespective of the reported nominal recovery amount.
No visible text clipping or progression error on these observed paths.
Together with Sylph's prior live test, the targeted learning change
passes for the three initial characters; field casting is confirmed for
both new healing spells. Party-join synchronization, special legacy IDs
and hypothetical multi-name renderer cases are still not observed live.
Proceed with the separate Test32b legacy-table neutralization diagnostic
while retaining record zero, special IDs and flags.
