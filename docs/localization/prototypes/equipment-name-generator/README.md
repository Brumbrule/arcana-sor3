# Equipment name generator — Test08 research milestone

Test07 is the accepted emulator reference. This data-only generator takes a
JSON mapping of decimal IDs ("1" through "120") to names. ID 0 is an empty
sentinel, and some nonzero records may be unused placeholders. All 121 entries
are generated regardless of whether a translation is supplied. Names omitted
from the mapping retain the input b9 English names. IDs, stats, native font,
event logic, and the Test07 pixel renderer and timing stay unchanged.

Input files must be the exact private b9 and Test07 ROMs:

- b9 SHA-256 `fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc`
- Test07 SHA-256 `819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e`

No ROM, proprietary font, game text table or pre-rendered strips are committed.
The scripts use the sibling prototypes from this branch to derive their data
locally, with previously verified build-time addresses. Main/upstream untouched.

## Use

    python generate_equipment.py PRIVATE_B9.sfc --template names.json --report baseline.json
    python generate_equipment.py PRIVATE_B9.sfc --names names.json --report budget.json
    python generate_equipment.py PRIVATE_B9.sfc --names names.json --test07 PRIVATE_TEST07.sfc --out PRIVATE_RESEARCH.sfc
    python generate_equipment.py PRIVATE_B9.sfc --demo --debug-full --test07 PRIVATE_TEST07.sfc --out PRIVATE_TEST08.sfc
    python test_generator.py PRIVATE_B9.sfc PRIVATE_TEST07.sfc

No `--out` means dry run; over-budget data reports error(s) and exits nonzero.
The output is deliberately prevented from overwriting either input. The six
`--demo` labels are previous diagnostics, not proposed final translations.
`--debug-full` retains the private fixture and fills its 32 inventory slots,
with the starting max-stat setup and low encounter cadence. Default mode
restores *all* debug-only Test03 differences using byte comparison of exact
independently rebuilt clean/debug predecessors; no debug-only legacy names,
chest contents, dungeon entry setup or encounter changes remain. It is still
an experimental image, not a production patch. Test08 requires its own saves,
a fresh game to initialize the full-inventory fixture, and RA disabled.

## Data layout and budget

- Bank $88 fixed canonical, chest and inventory pointer tables; deduplicate
  identical strings; regenerate per-ID scripts and relocated root/separators.
  The full name remains separately stored. Explicit chest line wrapping
  follows Test01; inventory layout uses at most two lines, each <=90 VWF
  pixels, word breaks only. Unsupported/overflowing strings are rejected,
  never silently abbreviated. There is no new fixed character count.
- $84E000..$84E7FF initial native frame table: only the first substring is
  needed by Test07. Deduplicate identical frames/lists; no unused character
  scroll frame sequences. $84E800..$84FFFE pixel count/pointer list pool.
- Eight-phase strips in the three previously used verified FF ranges only;
  deduplicated literal names, descending best-fit placement, one-byte guard.
  No unreviewed FF space or ROM expansion. Pixel width >96 triggers scrolling.
  Byte-identical $87F680..$87FBDE runtime, poll guards, native stats and speed.
  The loader and separator helper change only their relocated data addresses.
- Other name consumers still use original fixed-width legacy records. Exact
  b9 pointer references include shop bank $83 at $83D67F/$83DCD1 and the
  remaining bank-$87 references $87A30F/$87A318 (old list copy),
  $87A3D0/$87A3D9 (fourth slot copy), and $87A996 (legacy name load).
  The former list copy is bypassed by the Test02 hook. Do not claim that
  shops, fourth-slot displays or other contexts have been localized.

Capacity measurements in bytes:

| Data | Current reserved capacity | Original labels | Six demo labels | 120 unique synthetic long labels |
|---|---:|---:|---:|---:|
| Text/scripts | 6143 | 4531 | 4873 | 12392 |
| Initial native frame table | 2048 | 985 | 1096 | 527 |
| Pixel pointer table | 6143 | 484 | 1360 | 24484 |
| Pixel strips | 23293 | 0 | 19392 | 437760 |

Stress names are synthetic `Objet céleste numéro 001` ... `120`, not
translations. They all fit the two-line layout (~145 pixels) yet exceed the
current ROM budget. Reject this build, not the translations. The stress result
is a conservative synthetic scenario, not an estimate of final French names.
Initial frame deduplication explains the unusually small stress-table size.
Within the current 2 MiB ROM, a compact renderer/data architecture and a
review of additional safe ROM ranges are necessary if the final catalog has
many long names. An expanded ROM is an alternative requiring separate review;
no such expansion is made now. A single unshifted 1bpp raster would need only
~240 bytes for a 145-pixel name, versus ~3648 bytes for its 8-phase 2bpp strip,
but runtime reconstruction and timing would need a new implementation and
emulator/console validation. Do not infer native performance from this estimate.

## Tests

For each clean and full-inventory build: 121 chest pointer dispatches, 992
inventory-record checks, all 128 page/occupancy masks, 363 initialization
checks, 657 individual pixel-frame comparisons for the six demo strings.
Check native write boundaries, input/dirty guards, timer immediates, stats
code unchanged, checksum, and fixture guard and all 32 inventory words. Test
all 120 nonzero IDs at start/middle/end and wrap in all three display slots
(1080 comparisons) in 30 independent four-name stress batches. The oversized
all-120-long catalog is rejected explicitly; malformed/unsupported names are
rejected. These are narrow script/opcode models, not a full SNES emulator.

Test08 private full-inventory build SHA-256:
`dca812ba734668486d0a93cb48be71560bc4a0ad39b4274f9772e5d07acb4961`.
Next emulator regression: visit all eight pages in both directions, especially
page 8 wrap, switch character, discard a non-equipped item and check page 8
compaction, and test the full-inventory chest response. Sort and shops remain
separate audits. Do not merge before review.
