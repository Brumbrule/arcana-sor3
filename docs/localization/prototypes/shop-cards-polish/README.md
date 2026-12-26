# Test27c — healer separator polish and real direct-page regression

Private isolated delta requiring exact Test27b:
`ff56cec77c775f655f10c89885168cc722ebf8b8e3b9b3985b797c091159635b`.

## Live Test27b observation, 26 Dec 2026

The emulator recording (21.7 s) shows full wrapped names, native
descriptions, correct page navigation and a working purchase. The
balance decreases from 50,000 GP to 49,900 after buying Blood, then
to 49,880 after further purchases. Three display defects remain:
the divider is yellow, shorter than the black column, and persists
on the final page. At about 8 s, the final page shows Blood (100 GP)
and a spurious 49,066 GP second price. This is not a debit.

## Root cause and correction

The game initializes the 65C816 D register to $1E00 (bank 00,
$8112–8115). Test27b wrote the stock pointer with direct-page STA $00,
then reloaded it from *absolute* address $0000 (LDA $0000). The
instruction-level harness had assumed D=0 and thereby masked the
fault. On real D=$1E00 the last-page test fails and an invalid eighth
stock word is read, producing the exact ghost price 49,066 GP.

Change three bytes at $83:F930 from AD 00 00 to A5 00 EA (LDA dp $00,
NOP), preserving following branch offsets. Test27c selects ROOT3
only on the final page, reads exactly one record and leaves the
second name/price scratch untouched. The parser already has separate
flat one- and two-record roots; no new rendering engine is needed.
Extend the previous CPU test model to optionally relocate direct page
and test **both D=0 and D=$1E00**, including actual page transitions and
parser handoff. Reproduce the original ghost price before running the
new build; also test unrelated absolute RAM $0000 containing the final
page marker while the actual page is 1.

## Visual polish

- Replace the old 11 dash glyphs at X=3 with twelve at X=0, measured
  72 pixels across the original 9-tile column. The Y=47 position,
  text/price baselines, red underline and portrait are unchanged.
- Text color opcode 06 0E selects a palette entry, not a hard-coded
  gray color. Reuse the native gray palette event already used for
  equipment / consumable lists: source $0D:9590 = $4631, destination
  $0424. White is restored in the text script after the separator.
- Scope the gray palette to the card purchase list: apply on entry
  $83:C040; restore the native yellow ($0D:958E = $03FF) for the exit
  $83:C097 and before both failure dialogs $83:C0EC/$83:C10E. Use
  existing palette loader $00:A140 and same-bank native event jumps,
  executing all displaced commands/operands before continuing.
  Successful purchases remain in the card list, so no reset there.
- No changes to the common palette data, other shops, purchase or
  description routines, catalogue, stock, price, cursor or encounter
  rules. 79 additional ROM bytes for four event wrappers in verified
  FF space starting $83:F9F0; separator growth fits within its
  original root range. 2 MiB image, no new persistent WRAM or VRAM.

## Reproduce / verification

```sh
python docs/localization/prototypes/shop-cards-polish/build_shop_cards_polish.py PRIVATE_TEST27b.sfc PRIVATE_TEST27c.sfc
python docs/localization/prototypes/shop-cards-polish/test_shop_cards_polish.py PRIVATE_TEST27b.sfc
```

Output SHA-256:
`6de68ee09bbfabe01297bd2f51489f4ba2e1d31a3a88bd77479e1e2873d50c2d`.

PASS 7,136 focused checks: 640 loader/transition runs (both DP bases,
both bank aliases, 16 native cursor offsets), 56 directional checks,
48 parser root handoffs, eight palette event paths, 14 native
descriptions and 6,370 native purchase checks (3,402 success, 2,548
insufficient funds, 420 full). Also independently reproduced the old
ghost price and tested the false last-page marker in absolute RAM.
Check canonical names, exact read/write trace, no invisible row read,
cursor/selection, script shape, palette source/destination, and exact
ROM diff/checksum. The HTML patcher produces the same output byte for
byte, rejects modified/truncated input, never changes the source.
These are bounded models, not full-system timing or VRAM verification.

## Live validation pending

Browse first three pages, check gray divider full column width; visit
page 4, confirm Blood alone at 100 GP and no separator/ghost price.
Return to page 3 to confirm divider returns. Buy, cancel, re-enter;
if convenient also try a failure/refusal. Further legacy-catalogue
recovery remains deferred until the shop is signed off.

No original ROMs, saves, videos or graphical assets are committed.

## Test27c live validation / Test27d alignment (26 Dec 2026)

The 51.3 s recording confirms the gray divider on pages 1–3, the
single Blood card with 100 GP and no ghost price or divider on page
4, return to earlier pages, correct descriptions and successful
purchases (50,000 GP to 49,480 GP). No further pagination or
purchase failure was observed; failure/refusal was not demonstrated.
The remaining issue is horizontal alignment. At 12 s the first
dash is partially clipped on the left and the final dash ends about
four native pixels before the right edge. Comparing the Test27b
frame (X=3) with Test27c (X=0), the first dash is correctly visible
at X=3. So Test27d retains the twelve gray dashes and restores X=3
to shift the marks right by three pixels, matching the native red
underline width. The actual engine's visible origin differs from
the nominal 72-pixel text advance.

Test27d is a single coordinate byte ($88:E03B: 00 -> 03), plus
the header checksum. No new ROM bytes, code, RAM, or other UI
changes. Exact Test27c input and verified Test27d output:

```sh
python docs/localization/prototypes/shop-cards-polish/build_shop_cards_alignment.py PRIVATE_TEST27c.sfc PRIVATE_TEST27d.sfc
```

SHA-256:
`8f5a0db6d858ce4fe0eec682e289381590ce6df5b6575e050b7de723e6015bb9`.

The builder checks the exact two roots, verifies unchanged final
page, validates the ROM checksum, and restricts all changes to that
one coordinate and the checksum field. The local HTML generator
matches the builder byte-for-byte, rejects modified and truncated
input and preserves its source. Real hardware/emulator rendering of
this last adjustment remains to be verified before closing the shop.

## Test27d live validation / Test27e Money footer (26 Dec 2026)

The 25.5 s recording and tester confirm the final divider alignment.
The fourth page still contains only Blood, 100 GP, without a divider.
The tester noticed the currency touches the decorative background.
The shared footer text already has identical y=$78 for Money and
the number; the healer alone among the migrated shops retained the
native 16-pixel black footer. Reuse the Test16g 24-pixel descriptor
($83:F900) at healer menu $83:BEEA. Use a private 13-tile-high card
list descriptor $83:FA40 so that a decorative row remains between
the list and black footer. Both text positions stay unchanged;
the lowest price fits within the shortened list. Use the existing
merchant restore descriptor on return from Mending and Cards.

While checking the restore descriptor, found a latent cross-prototype
regression: Test27b's loader at $83:F920 overwrote the $FF terminator
of the 17-byte Test16g restore transfer descriptor $83:F910.
An FF byte was assumed to be free space when it was actually a
required sentinel. The original eight merchant callers were still
pointing to the damaged descriptor. No user report of a return-path
failure yet, but an unterminated descriptor is invalid. Test27e
restores the terminator and shifts the otherwise byte-identical
117-byte Test27c-corrected loader by one byte to $83:F921, updating
its sole JML reference at $83:DFE8. Relative branches and all external
calls/operands stay unchanged. No catalogue relocation or data
changes. Only seven additional allocated bytes for the private list
rectangle; the ROM remains 2 MiB, no additional persistent memory,
same DMA transfer length (960 bytes).

The new test runs ten geometry cycles (main, Cards, paging/purchase,
cancel, Mending, return), asserts all eight existing merchant restore
callers and the restored sentinel, 640 loader/transition runs,
56 directional inputs, 48 root handoffs, eight palette paths,
14 descriptions and 6,370 native purchase executions
(3,402 success, 2,548 insufficient funds, 420 full). All pass.
The HTML generator is verified against the Python build, rejects
altered/truncated inputs and leaves the source unchanged.

```sh
python docs/localization/prototypes/shop-cards-polish/build_shop_cards_footer.py PRIVATE_TEST27d.sfc PRIVATE_TEST27e.sfc
python docs/localization/prototypes/shop-cards-polish/test_shop_cards_footer.py PRIVATE_TEST27d.sfc
```

Output SHA-256:
`0dbe5f6f50182897b154bd7008041f23100f3110eb8b0247c32e2ce46493d753`.

Live check still required: healer main, all pages, buy/cancel,
Mending/cancel and a normal merchant buy/return path. These tests are
bounded models, not VRAM or full-system emulation. The previous
separator is signed off; the remaining footer/restore is pending.

## Test27e live validation / Test27f footer cleanup (26 Dec 2026)

The 42.25 s video validates the expanded footer, previous divider,
single-card fourth page, purchase debit (50,000 to 49,480 GP), and
return from Cards and Mending. At the final “Thank you” message
(approximately 33–36 s) the text and lower 16 pixels disappear but
the newly blackened row remains as an eight-native-pixel horizontal
stripe across the table. The footer exit, distinct from the main
menu return redraw, still calls the native two-row restore
descriptor $83:E79D (128 bytes from $7F:03C0 to $0620).
It is not a timing fault: the old transfer restores only rows 17–18,
leaving row 16 black until the next complete scene redraw.

Test27f uses a private nine-byte descriptor at $83:FA48 restoring
all three rows (192 bytes from $7F:0380 to $0600); source and
destination follow the existing full backdrop mapping. The old
descriptor is preserved for the eight native two-row users.
Redirect the healer exit $83:BF11, the enlarged regular merchant
exit $83:C17B, and the two regular merchant sell-list entrances
$83:C734 and $83:C8B7 that deliberately remove Money. No changes
to timing, text coordinates, Money footprint, separator, prices,
cursor, prior loader relocation, or purchase logic. Nine additional
ROM bytes, no new persistent WRAM, same 2 MiB size.

The bounded geometry test reproduces exactly 32 residual black
tiles on each of the four legacy cleanup paths, and validates 40
three-row and 80 native two-row cleanup cycles using the actual
event pointer and transfer source-to-destination mapping. All pass.
The HTML generator matches the Python output byte-for-byte, rejects
incorrect/truncated input, and leaves its source unchanged.

```sh
python docs/localization/prototypes/shop-cards-polish/build_shop_footer_cleanup.py PRIVATE_TEST27e.sfc PRIVATE_TEST27f.sfc
python docs/localization/prototypes/shop-cards-polish/test_shop_footer_cleanup.py PRIVATE_TEST27e.sfc
```

Output SHA-256:
`32850090fe24aedf2f13ef5e2e46f530abcb8d7a2507f3f69cc6518d2b5dab63`.

Live check pending: leave healer (including after Mending), confirm
the whole table decor is restored at “Thank you”; if convenient
confirm merchant close and both sell categories. No other merchant
live footage was provided in the Test27e clip.

## Test27f live validation (26 Dec 2026)

The 13.5 s emulator recording shows normal entry, the expanded Money
footer before and during card browsing, pages 1–3, correct separation
and descriptions, return to the menu, and the complete table decor
restored at “Thank you” (about 8.5–10 s). The remaining black stripe
is no longer present; exit to the town completes normally. The balance
stays at 50,000 GP in this clip (no purchase demonstrated on Test27f;
successful purchases were observed on Test27e). This signs off the
reported healer footer cleanup. The Mending path and both categories
of regular merchant sale/exit were not shown in this clip; the bounded
descriptor tests pass but additional live regression footage would
still be useful. No further healer patch required based on this video.
