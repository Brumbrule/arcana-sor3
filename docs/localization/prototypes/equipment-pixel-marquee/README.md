# Test06 — one-pixel equipment marquees (private debug fixture)

An isolated successor to the exact emulator-validated Test05 fixture
(SHA-256 a4cefdc5cfbd9d60438fad0f8f35c1ddc2f7c22a76e5a12d1f3798be3ddfaaed).
Still uses the original equipment/Status panel geometry, native font, native
statistics and item IDs, four upper inventory rows and gray separators.
No changes to the production build or upstream repository.

## Strategy

The previous character-boundary renderer re-ran the whole lower text script
after each step. This prototype instead leaves the initial native rendering
and uses the native tile buffer for a clipped 96-pixel equipment name viewport.
On idle menu polls, one native pixel of offset is advanced independently in
each long name, with 60 eligible-poll pauses at either end. Short names retain
the native renderer and never move. Based on Test05's recording, nominal
speed is around 30 pixels/s and dwell around two seconds; actual cadence
must be measured in the emulator. At the end, the name returns to its start.

Native VWF font records (18 bytes, 12×12 packed 1bpp) and width table are read
from the user's existing ROM. The builder clips each glyph to its native
advance, extracts eight pixel-alignment phases of a whole name, and encodes
the native 2bpp white-on-black tile data. It shares columns across all
offsets, so it avoids storing a separate full screenshot for each pixel.
For shift s=8q+p, a pointer selects column q within phase p. The runtime
copies only the 13 columns × 12 pixel rows of the affected name, applying
a four-pixel blank mask at either edge. No additional font is introduced.

Six current names need scrolling: IDs 15, 58, 81, 85, 86, 90.
Diagnostic fixture names/IDs/stats remain as in Test05. Each of the 121
IDs is covered by the pointer table; newly translated long strings require
regenerating the strips, and the allocated ROM capacity is checked explicitly.

## Memory and native integration

- 1,360-byte count and pointer table at $84E800; 19,392 bytes of compact
  native tile strips split across verified FF regions in banks $98, $8D,
  $8F. About 20.3 KiB of data, within the existing 2 MiB ROM.
- $87F680/$87F780/$87F840: 94/169/87 bytes of replacement initialization,
  polling and update code. $87F900/$87FA20/$87FB40: 159 bytes each for row
  writers. Previous Test05 character frame table kept for initial native
  painting. No new persistent WRAM or VRAM allocation.
- $1697+17*i retains the original Test05 pointer/count/list/index/timer
  layout, plus its existing dirty word. DP $00/$02/$04 are saved/restored
  around the copy. Original input registers/flags preserved.
- Exact lower window configuration is required: (7,19), 18×8 tiles, VWF 1,
  offset 1. Native setup script $818A45; tile zero is reserved by $80A531
  through $80A55D. Native panel script $88E5D0 begins at x0 y6 with one
  4-pixel space, and repeats at 14-pixel row spacing. Stat/icon tab starts
  x104. Only x0..103, y6..17 / 20..31 / 34..45 are written, with actual text
  clipped to x4..99. The glyph palette operation is AND $FF00, EOR $FFFF
  for native color 06 0D; background word $FFFF. All assumptions checked
  against the exact ROM and cross-checked against source bank_00.asm at
  SarahShinespark/arcana-disassembly e9f82636f06fca1aa90efd061892843ab9864b0c.
- Existing $7E4000 text tile buffer; per affected row 312 bytes written,
  at most 936 bytes for three simultaneous updates; unchanged tile words
  outside those rectangles.
- Mark native dirty byte span $0010..$0680 (1,648 bytes) via $111D/$111F.
  Existing native text frame update $80BFB7 performs the transfer; no
  direct PPU register or DMA configuration added. Skip while lower parser
  is busy, previous upload is pending, B is pressed, or window config
  differs. No writes in those cases. Actual native scheduler timing,
  CPU/VBlank headroom, and upload appearance remain emulator/hardware tests.
- No changes to the native root panel, stats script, upper inventory or
  other unrelated ROM ranges. Debug initialization and known sidebar
  stale-HP/MP/LV display remain from Test05, not a pixel-scroll regression.

## Build and verification

Requires sibling prototypes and the user's private headerless b9 ROM,
SHA-256 fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc.

    python build_pixel_marquee.py /path/to/private-base.sfc /path/to/output
    python test_pixel_marquee.py /path/to/private-base.sfc

Result SHA-256:
d0f610ac4840652948510d0d4b9108ec4b32f99bd6ca26750fa92e7297287aac

The limited opcode model executes emitted helper, update, poll and draw
routines, checks 121 IDs in all 3 slots, every pixel frame of all six
long names against an independent bit-level crop, 750 mixed polls (351
dirty uploads; 110/189/169 per-name updates), initial/end dwell and wrap,
short-name stability, reinitialization, B/busy/dirty/config guards, exact
WRAM writes, DP and register restoration, unchanged native panel and stat
logic, and checksum. This is not an SNES emulator; native text processing
and DMA cadence have not been executed. No ROM or font/strip data committed.

## Emulator test

Open Equipment immediately after starting the private fixture. Record
10–15 seconds with no buttons, check smooth clipped movement in all three
names, stable stats/icons and upper menu, pause and restart. Try changing
character (Teefa's short names stationary), equip each test shield
(including the very long dragon/mithril names), leave with B, and repeat
in Status. Record stutter, missing animation, or corrupted pixels and note
whether recording is on. Keep Test05 intact; separate save and RA disabled.
