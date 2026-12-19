# Compact equipment marquee — Test09 research milestone

This prototype replaces Test07's eight-phase 2bpp raster strips with a
single 1bpp raster per distinct long equipment label. It is not a production
patch. No ROM, original font, generated raster, or proprietary data is
committed. The builder derives them from the user's exact private inputs.

## Build and verification

Dependencies: the sibling `equipment-name-generator` and earlier prototype
directories on this branch. Python 3, standard library only.

    python build_compact_marquee.py PRIVATE_B9.sfc PRIVATE_TEST07.sfc --demo --debug-full --out PRIVATE_TEST09.sfc
    python test_compact_marquee.py PRIVATE_B9.sfc PRIVATE_TEST07.sfc

Use `--names names.json` for JSON decimal ID to label overrides; omit
`--out` for an allocation report. The output is deliberately never allowed
to overwrite either input. With no debug flag, the builder uses the
independently restored clean Test08 scaffold. With `--debug-full`, the
private diagnostic version initializes the high-level party and all 32
equipment slots, exactly as Test08. Start a fresh game with separate saves;
disable RetroAchievements. The demo has the same six long labels as Test07.
It does NOT translate every item. The original main branch is untouched.

Input SHA-256s:
- Private b9: `fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc`
- Test07: `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`
- Test09 demo/debug output: `461847d75a0b5befde5128832b977b79d9b31ffb15da48f2807ddf56bc1f335a`

## Format / allocation

For a width W > 96, travel = W - 96, stride = floor(travel/8) + 14.
Generate a 12-row 1bpp raster: include the four pixel left gutter, zero-pad
to stride*8 and store the bytes of each row in reverse column order. Keep
bit order within each byte. This permits 16-bit overlapping reads, with the
current byte in the high half and the adjacent byte in the low half.
Deduplicate identical names. At $84E800 the original count / 16-bit pointer
pair remains. The pointer now resolves to a four-byte descriptor:
24-bit raster base plus one-byte row stride, in bank $84. Reuse unused
parts of the initial-frame and pixel-table pools and the three already
reserved strip regions, checking the b9 fill bytes and bank boundaries.
No unreviewed ROM range, no ROM expansion, no persistent WRAM or VRAM.

| Case | Old raster bytes (not pointer tables) | New raster bytes | New descriptor table | New raster capacity |
|---|---:|---:|---:|---:|
| Six long demo labels | 19392 | 1284 | 508 | 29878 |
| 120 unique synthetic long names | 437760 | 28800 | 964 | 29991 |

The 120 unique names (synthetic, 145-pixel-class names) all fit together
**graphically**, in a single model-only image. The test deliberately does
not export that image as an executable ROM: the text/script pool would
need 12392 bytes and has only 6143 available. The builder still rejects
that complete catalog, rather than truncating names. The verified draft
six-name catalog uses 4873 text bytes. The two-line 90-pixel inventory
layout and fixed legacy consumers (shops, fourth-slot name, etc.) remain
separate limitations. Do not equate the synthetic scenario with every
possible future catalog or claim that all 120 full names already work.

## Runtime

- Preserve the exact Test07 delay state machine prefix (STEP=2, WAIT=120,
  eligible polls) at $87F840, the original initialization $87F680 and the
  native lower-panel script/stat calculation. Only the frame lookup
  changes; s = 8q + phase.
- At $87F780, the idle wrapper retains the native B poll, window identity,
  parser/dirty guards and publishes the same dirty span via the original
  scheduler. Do not write PPU registers or trigger a separate DMA.
- For each row, begin at raster base + stride - 14 - q. Draw 13 columns
  right-to-left. Each little-endian 16-bit word is shifted left phase
  times, then XOR $FFFF / OR $00FF to produce the original palette's
  native 2bpp word. Mask the outer four pixels at either edge. Destination
  offsets for all 36 rows are the exact native tile offsets. Phase loops
  are shared by all three slots. Native text statistics remain untouched.
- The b9 FastROM NMI vector points to $80:FFB8 -> $80:8335; handler saves D
  and sets D=0, and joypad polling at $80:839F uses $00 as scratch.
  Builder asserts the exact relevant bytes. Longer draw code must not
  leave source pointers in global direct page. After the input/idle guards
  and a stack floor check (S >= $0080 after saving P/A/X/Y), reserve a
  transient 12-byte stack frame, set D to S+1, and restore S/D at exit.
  The phase table contains entry addresses minus one; PEI (04); RTS
  dispatches without a fixed bank-0 global indirect pointer. Only this
  local frame is accessed via DP during rendering. NMI pushes below S.
  Short stack guard skips work instead of risking overwrite. Its hit
  frequency on actual hardware requires validation.
- Code regions remain within the prior Test07 reserved $87F780..$87FBDE.
  No changes to the previously reviewed chest/item logic or debug rules.

## Automated tests, limits, and next emulator test

Clean and debug builds independently: verify every one of 657 demo
pixel frames across three slots, 363 initializations, 121 chest scripts,
992 inventory records, 128 separator occupancy masks, 420 mixed polls,
50 dirty uploads, independent timers, exact write bounds, stack guard
boundary, input and window busy guards, character changes, checksum.
The model uses a native bank-0 stack and relocatable DP; inject global
$00 clobbers and a representative interrupt stack footprint during
drawing. This is a focused opcode and pixel model, **not an SNES emulator
or full NMI/PPU simulation**. The all-120 model checks 3960 frames plus
360 wrap checks, including all 8 phases and all 3 slots, with all graphic
data simultaneously present. A full oversized text catalog is rejected.
The approximate peak instruction-cycle sum of the mixed-poll model is
~28422 native cycles in the worst observed triple redraw; this is not
master clock timing. Actual poll frequency, DMA scheduling, emulator and
hardware speed/stability cannot be inferred. No hardware verification.

Test in the user's emulator: fresh game, open Status on Rooks and let
all three long labels scroll through several complete cycles. Compare
fluidity with Test07, verify margins, stats, and exit/reopen/switch.
Do not bless timing or merge until this check. Full-inventory pagination,
full chest response and discard compaction remain pending too. If
performance is unacceptable, keep Test07 and explore a more efficient
drawing/encoding approach. The next separate research task is text data
storage, not a bulk translation yet.
