# Test31c — share the clear-and-Money footer with Sell

## Live evidence

26 December 2026, Test31b CoffresObjets: successful equipment and
consumable trades showed a clean one-line footer; tester confirmed
Trade OK. In Sell, selecting an equipment item produced fragments of
the preceding sale-list text within the enlarged Money strip, visible
through the offer and the subsequent return after sale. The amount
increased correctly from 47,955 to 48,005 GP for a 50 GP offer.
The offer-path pointers are identical to Test31 before Test31b.

## Correction

Reuse the Test31b clear-and-Money script at $88:C53D. No new code/data
allocation. Redirect only the two-byte low pointer at each of five
events (bank alias and parser 1 retained):

| Event | Purpose |
| --- | --- |
| $83:C78D | Equipment sale offer |
| $83:C7E2 | Equipment successful sale |
| $83:C8FE | Consumable sale offer |
| $83:C953 | Consumable successful sale |
| $83:C13F | Common weapon/item merchant main entry, including cancel/return |

Both successful sale paths and the common cancel tail return to
$83:C13C and then execute $83:C13F. The shared main-entry change
also affects other returns and initial entry. This voluntarily clears
only the upper text buffer, not the lower prompt; normal layout, text,
prices, selection, graphics and underlying transaction code are
unchanged. The existing Trade redirects and cleared catalogue remain
intact. Repeated clear operations can incur native redraw work;
no performance claim. The two cash-payment-specific draws stay
unchanged and converge on the cleared common main entry.

14 ROM bytes changed (10 pointer bytes and 4 checksum bytes);
0 bytes newly allocated or reclaimed. No new RAM.

## Verification

    python build_sale_footer.py PRIVATE_TEST31B.sfc PRIVATE_TEST31C.sfc
    python test_sale_footer.py PRIVATE_TEST31B.sfc PRIVATE_TEST31B_ITEMS.sfc

Per variant: 1,280 bounded buffer cases, 264 equipment sale page
checks, 480 equipment sale offer instruction runs, 1,020 consumable
sale/offer checks (960 allowed, 60 prohibited), 1,080 equipment
trade executions (620 / 442 / 18), and 153 item trade executions
(98 / 46 / 9). Equipment sale transaction code is byte-identical.
Both HTML outputs match Python exactly, reject invalid inputs
and do not modify their base ROM.

| Output | SHA-256 |
| --- | --- |
| Test31c | 66bf4e81423f4008385c0f9217b183252621b3a176e73efad2349d36663c8e96 |
| Test31c CoffresObjets | fd4002d34650fb02d7a1208c627323f6f94dde6b128fd0066fbca2941052863e |

Live confirmation needed: equipment and consumable sale offer,
success and refusal; cancel from Sell list; check clear Money strip
and correct balance; return to main and optionally repeat one Trade.
Especially check redraw timing because the common entry now clears
the upper text buffer. Tests are bounded, not full PPU or game
emulation. No ROM distributed.

### Live validation — 26 December 2026, 21:45 CET

Test31c CoffresObjets recording: equipment offer of 50 GP, refusal
(balance unchanged at 49,655 GP), subsequent acceptance (49,705 GP),
consumable offer of 7 GP, return without sale (49,705 GP), and subsequent
acceptance (49,712 GP). The sampled Money footers were clean during
offers and after returns; purchases and exit were also observed.
No visible recurrence of the original residue. Sale correction passes
these live scenarios. Trade was previously validated in Test31b;
no new successful Trade was observed in this recording. Keep Test31c
as the next diagnostic baseline; live coverage is not exhaustive.
