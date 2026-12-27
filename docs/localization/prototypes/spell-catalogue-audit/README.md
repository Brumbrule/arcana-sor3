# Test32b — diagnostic zero-fill of obsolete spell names

## Scope

Build from either exact Test32 image after emulator validation of learned
spell announcements for Sylph, Teefa and Rooks and field casting for Teefa
and Rooks. This follows the earlier card and item catalogue diagnostics.

Only IDs 1–77 in the fixed 82-record spell-name table are zero-filled:
$85:E356–E9F3 inclusive (1,694 bytes). The NUL terminators were already zero,
so 1,617 catalogue bytes actually change. The 22-byte record zero at
$85:E340–E355, IDs 78–81 at $85:E9F4–EA4B, and the 82-byte flags at
$85:EA4C–EA9D are preserved byte-for-byte. The canonical table at $89:F2D4,
native progression data, all code, spell effects, MP, stats, encounters,
shops, and both chest variants remain intact.

No new code, scripts, artwork or music, no new RAM, no enlargement of the
2 MiB ROM, no changes to gameplay. Header checksum updated. The zero-filled
span remains **reserved** and not available for reuse. The combined
candidate spans (88 card + 359 item + 1,694 spell) total 2,141 bytes;
this is not a claim that the space has been reclaimed.

## Reference review

See the [Test32 audit](../spell-learning/README.md) for all six source
instruction references and their dispositions, including the newly
migrated native learning reader. The exact guards in the new builder
verify the two battle-list event redirections, field loader jump,
cast-announcement hook, learning lookup and scratch-writer hooks,
indirect expansion opcodes and explicit line origin.

Scan of both complete exact images for 24-bit values resolving through
LoROM mirrors found 173 raw candidates **inside** the neutralized span.
Five raw values resolve to the original base $85:E340: four obsolete
absolute-long operands in the original battle/field list readers and a
graphics/data coincidence at $97:AF45 (mirrored $45:E340 form).

Review of representative raw candidates, using reference disassembly
commit e9f82636f06fca1aa90efd061892843ab9864b0c and exact hack bytes:
$80:D308 is a branch followed by a direct-page store; $80:D47B and
$87:F653 are immediates followed by opcodes, which load bank $08
separately; $85:F689 is a similar separate bank-$08 message pointer;
$83:E9FB is an adjacent pair of tileset-event word pointers;
$85:8642 comprises an event branch opcode and its 16-bit target;
$81:E385 occurs in a word sequence; $87:ABD3, $87:BBC6 and $87:BDFD
combine SEC and SBC immediate; $87:BE3F combines branch displacement
and an increment; $81:CECE lies in unclassified raw data in the
reference. Not every raw value is classified. This audit is not proof
of absence of computed pointers; live diagnostics remain mandatory.

## Tests

```sh
python build_spell_catalogue_diagnostic.py private-test32.sfc private-test32b.sfc
python test_spell_catalogue_diagnostic.py private-test32.sfc private-test32-fixture.sfc
```

Per exact input variant, all of the following passed with the old
candidate span actually zeroed:

- 1,635 actual learning-loop scenarios (including the 81 configured
  progression events, one–three learned names, invalid ID samples and
  native copy fallback for the four reserved IDs).
- 9,984 field spell rows across four actor slots, eight pages and 78
  rotations, checking pointer, displayed name, palette, conditional
  separator and cast selection for nonempty IDs.
- 32,931 native field description dispatch cases, including arrows,
  invalid rows/pages and invalid IDs.
- 32,768 battle spell page-load cases across all actors, slots and
  byte IDs, plus 128 native selected cast-ID/use-guard pairs.
- 520 actual cast-announcement hook dispatch cases (both entry carry
  states), validating the canonical name/pointer, punctuation and origin
  reset for 1–77 and unchanged native fallback dispatch for 0 or >=78.
  Only valid reserved legacy fallback records are guaranteed preserved;
  arbitrary invalid IDs are not executed through the native copy.
- Strict binary edit allowlist, unchanged canonical/flag/guard regions,
  1,621 actual changed bytes including checksum, identical ROM size,
  corrupted/truncated input rejection. Offline HTML byte-exact against
  both Python outputs and immutable source.

These are bounded CPU and text-script/model checks, not full emulator
execution or validation of all story/party-join events.

| Test32b exact output | SHA-256 |
| --- | --- |
| Normal | 46d033c57ab15d39b3e53d015cc9f1ad6b41ca0a3ee4057d51a8b78ef0c3acca |
| CoffresObjets | 088b593b764cba773483dcfb70b87eb38e03d288002205309dd63c82da6dc9a2 |

## Live test protocol

Continue from a compatible ordinary save using the matching Test32b
variant. Check the names and descriptions of all three already learned
spells, cast a healing spell in the field and the Sylph spell or another
spell in combat. If a pre-level-up save exists, repeat the short
learning display test; otherwise observe the next natural acquisition
without restarting unnecessarily. Keep the unmodified Test32 baseline
for immediate comparison if any name is blank or truncated.
Do not allocate the zero-filled bytes until subsequent review.

## Live validation — 2026-12-27 (CoffresObjets)

User-supplied 5m44s emulator recording, reviewed at four-second intervals
and one-second intervals around spell transitions. Times below are
approximate recording offsets. The party progresses naturally from level 1
in Balnia Temple 1F, so native learning is exercised, not merely a prelearned
spell list.

| Time | Observed result |
| --- | --- |
| 1:45–1:49 | Rooks reaches level 2; Sylph learns `Barrière protectrice du vent`, full name in yellow on two lines. |
| 1:55–2:05 | Sylph's combat spell list and completed cast announcement show the full name; MP 31 -> 27; Rooks and Teefa receive the Wind attribute. |
| 3:36–3:39 | Teefa reaches level 2 and learns `Soin de lumière bienfaisante`, full name in yellow on two lines. |
| 3:42–3:49 | Teefa's field spell name and description (`Recovers some HP.`, MP16) appear; cast on Sylph succeeds, Teefa MP 35 -> 19, Sylph HP 97 -> 111. |
| 5:09–5:13 | Rooks reaches level 3 and learns `Soin de lumière régénératrice`, full name in yellow on two lines. |
| 5:15–5:24 | Rooks' field name and description (`Significantly recovers your HP.`, MP24) appear; self-cast succeeds, MP 30 -> 6, HP 136 -> 177. |
| 5:34–5:44 | Rooks' combat list shows the full name; repeated selection with 6 MP is refused (`Not enough MP!`), MP unchanged, command menu accessible afterward. |

No blank/truncated spell names or lockup observed in these scenarios.
The heal announcements display 81 and 181 HP respectively, whereas the
visible HP increases are 14 and 41. This may be the nominal heal amount
before the cap; the recording alone does not establish baseline behavior.
No change to the healing routines was made by Test32b. Sylph's field
description, the other spell IDs, later party members/story paths, and
Normal-variant emulator behavior were not independently observed in
this recording. Test32b is accepted for the exercised paths; the
2,141-byte combined candidate total remains reserved, pending review
before reuse. No ROM or recording is published here.
