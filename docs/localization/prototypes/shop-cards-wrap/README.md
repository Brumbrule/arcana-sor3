# Test27b — healer shop wrapping and four-page layout

Isolated private delta from exact Test27:
`6e282fadd3dbff32c8d5b5660510c1fa0e11259ed6ef39ddb8a23989987f2cfd`.
The [Test27 live recording report](../shop-cards/README.md) confirms the
shared catalogue and purchase functionality, but the display clipped names
on both pages. Do not recover the old card catalogue until UI sign-off and
the separately documented reference audit.

## Layout and storage

The native healer list transfer at `$83:E760` specifies **9 × 14 tiles**,
i.e. 72 × 112 pixels. Test27's 104-pixel estimate was wrong for this
particular displayed column. Preserve the healer art/background, money
footer, graphics transfer, native description pane and all transaction
events. Two products per page (2 + 2 + 2 + 1):
Wind/Earth, Water/Fire, Fog/Amulet, Blood. Native up/down changes pages
at the edges; no new pager arrows. Absolute selection and stock remain
unchanged.

The canonical seven names in bank $85 remain byte-identical. Calculate a
word-boundary split at build time using the actual glyph widths, and store
only eight 16-bit offsets, one per ID including empty ID. For each visible
card, the new helper copies its canonical name into one of two existing
32-byte text scratch records (`$15AF/$15CF`), replacing that single space
with the native CR opcode $0D. No duplicate ROM name strings and no new
persistent RAM. A name already fitting one line needs no split. Future
catalogue edits require regenerating and revalidating the split table;
an unbreakable name or name exceeding two lines / scratch capacity is
rejected rather than silently truncated. This prototype is bound to the
exact Test27 input, not a generic translator for arbitrary ROMs.

Name origin X=6, Y=6/60. Native CR line advance 14, price at X=10,
Y=34/88. First/second line widths in pixels (ID order 1..7):
54/29, 48/29, 54/24, 48/35, 48/24, 48/32, 48/37.
Maximum name extent X=60; 4-digit price with GP ends by X=63.
Native 11-dash gray separator at X=3, Y=47; end X=69, restore white
immediately. Last page contains only one name and one price, no
separator or hidden read or ghost price. Native underline width/attributes
retained and Y coordinates $2E/$64 (+14 versus each corresponding
two-line row origin), under the second name line.

## Implementation and safety

- Native previous and next routines at $83:DFAE/DFC6 keep their control
  flow; change page byte step from 8 to 4, previous local row from 3 to 1.
  Existing single-column generic input checker remains unchanged.
  The native total count is 7 and cursor config now has two rows.
- Jump from $83:DFE8 to new loader at $83:F920. Compute number of rows
  from native page byte offset (0/4/8 = two, 12 = one), preserving the
  actual seven ID/price pairs. Use the already shared far lookup
  at $85:FC0F; no writes to inventory or GP. All string writes remain
  within the original text scratch, and the final NUL is copied.
  A changes to 8 bits only during byte copy; X/Y stay 16 bits, A restored
  to 16 bits; preserve native DB and balance the stack.
- The parser has **one return slot**, not a recursive text call stack
  ($80:A858–A87E, $80:A919–A966, $80:A969–A9A5). In particular,
  do not call a row script from inside a parent script if the row itself
  calls a name or number formatter. Reuse the two old root ranges:
  $88:E033 for two rows and $88:E081 for one. Loader stores selected root
  pointer in existing scratch at $15EF; the healer-only event wrapper at
  $83:F9D0 consumes the same four native parser operands (old root and
  text context), then hands the new top-level root to $80:A688.
  The old input, purchase result, return/exit scripts are untouched.
- Native cursor table $83:E729 now has two rows, total 7, previous
  positions/format adjusted only for two-name-line display.
- Purchase/GP/stack capacity, native descriptions, all other shops,
  field/battle inventory, encounters, acquisition and old catalogue
  remain unchanged.

**Allocation:** 161 additional ROM bytes in verified FF ranges
(117 loader, 16 split table, 28 event wrapper); existing roots and
cursor are replaced within their old slots. No new persistent WRAM or
VRAM, 2 MiB image unchanged. Obsolete loader/root tails are not reclaimed
or counted as free. No claim of measured speedup.

## Reproduction and bounded checks

```sh
python docs/localization/prototypes/shop-cards-wrap/build_shop_cards_wrap.py PRIVATE_TEST27.sfc PRIVATE_TEST27b.sfc
python docs/localization/prototypes/shop-cards-wrap/test_shop_cards_wrap.py PRIVATE_TEST27.sfc
```

Output SHA-256:
`ff56cec77c775f655f10c89885168cc722ebf8b8e3b9b3985b797c091159635b`.

6,756 focused execution checks pass: 320 loader/transition runs
(both ROM aliases, 16 native cursor offsets), 28 real generic directional
input checks, 24 event root selections, 14 native description runs and
6,370 native purchase executions (3,402 success, 2,548 insufficient funds,
420 full). Check actual name read traces, split bytes, price, absence of
invisible entries, exact bounded RAM writes, stack/DB/register width,
selection, event operand consumption, unchanged code and exact checksum.
Event reader and parser setup handoff, hardware multiply/divide and SFX
are modeled, not full-system emulation. The HTML generator is separately
verified byte-for-byte against the Python build, rejects altered and
truncated sources, and leaves inputs unchanged.

## Live test (pending)

Start a fresh test game / compatible disposable in-game save. Enter the
healer shop, choose Cards, navigate down through all four pages and back.
Check full names, prices, descriptions, underline, gray divider, portrait,
money footer, no ghost row on last page. Buy on page 1 and 4; check GP
and field inventory. Full-stock refusal and refill remain pending live
unless a suitably stocked test save is available. Do not use prior ROM
save states or RetroAchievements for this prototype. English descriptions
are deliberately unchanged.

References: native bank 03 shop events/routines and transfer, [bank 03
source](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm);
parser single return slot, newline and pointer controls, [bank 00
source](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_00.asm).

No original ROMs, saves, videos or graphical assets are committed.

## Live result and follow-up (26 Dec 2026)

Test27b live: names wrap correctly, descriptions and page navigation
work, and purchases debit the expected amount. The separator is yellow
and too short; the final page displays it and an extra 49,066 GP price.
Reproduced the exact ghost price by using the actual D=$1E00 rather than
D=0 assumed in this prototype's original test model. See
[Test27c correction and regression tests](../shop-cards-polish/README.md).
Test27b is superseded, not signed off. The test harness has gained an
optional relocated direct page for the new regression checks.
