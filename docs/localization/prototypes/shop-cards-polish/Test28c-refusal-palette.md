# Test28c — card-shop refusal palette

The Test28b gameplay video reproduces the yellow divider at 00:23.45, as
the full-card-stock refusal begins. Test27c used the gray palette on
entry, but explicitly restored the original yellow before both refusal
messages, while the list still existed. Both messages use the regular
white text setup, so this palette switch is unnecessary.

## Changes

- `$83:FA19` and `$83:FA2E`: use the existing gray palette source by
  changing its low byte from `8E` to `90` in the two refusal wrappers.
- `$83:FA01`: reorder the existing two commands to request the full list
  background restore first, then restore the native yellow palette.
- Update the SNES checksum/complement. The native purchase routine,
  cost, stock limits, refusal messages, cursor, list roots, separator
  geometry, last page and Money footer are unchanged.

No allocation, extra persistent RAM, or new event command. 20 actual
byte differences (including checksum) for each input. The reported full-stock failure is now verified in the emulator (see below).

| Input | Output SHA-256 |
| --- | --- |
| Test28 (clean diagnostic foundation) | `27903b254c9262a0fc0945607798ef4b7eacd9986edf8d51fe287be1e291e6b6` |
| Test28b (temporary chest fixture) | `8e57fb2f8941d00f190f89872a4c02114e8d99688975fd74a33488368100f191` |

Both variants pass 8 event paths including mirrored banks, 6,370
native purchase executions each (3,402 success, 2,548 insufficient
funds, 420 full), exact diff, checksum, invalid-input rejection.
The local HTML generator produces both outputs byte-for-byte, preserving
its input and rejecting mismatched or truncated files. The chest fixture
remains diagnostic-only; continue development from the clean branch.

## Live validation

Reproduce the full inventory refusal, verify gray throughout the message
and on return/exit, and verify that the final single-card page has no
divider. If practical, check insufficient GP as well. No ROM distributed.

### Live verification — 2026-12-26

Test28c chest-fixture capture (17.359 s): successful Earth card purchases
reduce GP from 49,520 to 49,280. Full-card-stock refusal then preserves
49,280 GP, displays its white message, and retains the gray divider until
list dismissal. Returning to the shop root and reopening/cancelling the
card list restores the backdrop and Money footer correctly.

A frame-by-frame RGB strip check of the displayed separator (304 × 20
pixels at x=660, y=305 in the recording) detected gray while the list was
visible, with no yellow separator pixels in 1,043 samples at 60 fps.
The same color test on the earlier Test28b refusal detected approximately
250 yellow pixels in a divider row, confirming the positive control.

**Full-stock refusal and return/cancel validated in emulator.** The
insufficient-funds path passed the automated purchase and event checks;
its visual behavior and the final one-card page were not exercised in
this clip. No further code changes are required for the reported defect.
