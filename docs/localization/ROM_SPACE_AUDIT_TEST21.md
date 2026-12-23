# ROM space audit — Test21 (2026-12-23)

Read-only measurements on private headerless images; no ROM expansion or new code edits.
These are research/test images, including the stress-test equipment catalogue and
debug party fixture, not final translation builds. No ROM or proprietary content
is committed.

## Exact binary comparison

| Image | Size (bytes) | Header map / size | Total FF bytes | Bank-contained FF runs >=32 bytes |
|---|---:|---|---:|---:|
| SoR 3.1b9 original private input | 2,097,152 | 30 / 0B | 119,775 | 89,711 (41 runs) |
| Test20b | 2,097,152 | 30 / 0B | 76,408 | 45,672 (63 runs) |
| Test21 | 2,097,152 | 30 / 0B | 75,991 | 45,187 (59 runs) |

SHA-256:
- Original SoR 3.1b9: `fb8af6a107519a9df81136a3c67c926092296e139ddb2a3154161980f27be0dc`
- Test20b: `ddd1866c191428e106b050092e03864b394596b9ff4b02f0fdceb88157918758`
- Test21: `6b443a395f767cbca41f895a5f439733a6ea06d23fc9047d28653268d4f7d42f`

Original -> Test21: 44,354 differing byte positions, including 43,802
FF-to-non-FF, 18 non-FF-to-FF and 534 non-FF-to-different-non-FF.
Net FF count decrease = 43,784 bytes (42.76 KiB, 2.09% of the whole ROM).
This is a byte-value metric, not the precise sum of allocated regions
(some allocated data contains FF). Original vs Test20b: 43,897 differences,
43,381 FF-to-non-FF, 14 non-FF-to-FF, 502 other. Test20b -> Test21:
461 differences, 421 FF-to-non-FF, 4 non-FF-to-FF, 36 other. Test21's
documented new allocation is 422 bytes (386 code + 36 script), compatible
with this separate byte-value metric.

**FF is not synonymous with free space.** Long FF runs are candidate
regions only, not a proof of availability. The 32-byte cutoff is an
arbitrary reporting filter. All allocated ranges still require reference,
bank, overlap and version checks. Never infer unused space from zero bytes.
Runs are split at 32 KiB LoROM boundaries.

## Local pressure

The remaining bank-contained FF runs >=32 bytes in Test21 total
45,187 bytes (44.13 KiB), versus 89,711 bytes (87.61 KiB) in the original.
The largest remaining candidate block is 5,100 bytes, not a contiguous
45 KiB pool. Bank $87 (menu code) now has only five such candidate runs,
totalling 346 bytes: lengths 65, 57, 64, 102, 58. Bank $88
(text/script) has 1,661 candidate bytes across runs >=32. These numbers
do not establish that all candidates can be allocated. Short same-bank
JSR, JMP and 16-bit pointers do not reach arbitrary other banks. If a
new helper exceeds the local space, consider a checked long-call trampoline,
sharing existing code, moving data, or eventually expansion, rather than
assuming all candidate space is interchangeable.

## Savings compared with earlier designs (not our original ROM)

The Test10 stress generator was re-run with the exact base and 120 long
diagnostic equipment names. It reports:

| Allocation | Earlier design | Test10 design | Reduction |
|---|---:|---:|---:|
| Equipment precomputed pixel strips versus compact 1bpp rasters | 446,016 | 29,316 | 416,700 (93.4%) |
| Equipment text and chest/menu scripts | 12,607 | 6,004 | 6,603 (52.4%) |

The earlier 446,016-byte stress estimate was a model that could not fit
the verified pools, not an actual prior executable containing that amount.
The compact design also uses 964 metadata bytes and 812 native first-frame
bytes. Current 120-name test catalogue is not a guarantee of space for
arbitrarily long final translations. Its original Test10 reserved pools
had 390 raster and 139 text bytes of margin. Later stages reuse available
space; a future re-generation must verify all subsequent allocations.
See [Test10](prototypes/equipment-text-storage/README.md).

Shared item and spell catalogues and the shared battle list renderer avoid
repeated strings/scripts. The original fixed-stride tables are retained
for remaining legacy consumers; do not reclaim them until all references
have been audited and regression tests pass. No general speed improvement
is inferred. No additional permanent WRAM/VRAM is intended by these
allocations; the compact renderer uses temporary stack storage.

## Reproduce the metrics (Python 3)

Run on the privately generated images, not the publicly distributed patch.
```python
import re
from pathlib import Path
from hashlib import sha256
def report(a, b):
    a, b = Path(a).read_bytes(), Path(b).read_bytes()
    assert len(a) == len(b) == 0x200000
    for data in (a, b):
        runs = [len(m.group()) for i in range(0, len(data), 0x8000)
                for m in re.finditer(rb'\\xff{32,}', data[i:i+0x8000])]
        print(sha256(data).hexdigest(), len(data),
              data.count(255), len(runs), sum(runs))
    differences = sum(x != y for x,y in zip(a,b))
    filled = sum(x == 255 and y != 255 for x,y in zip(a,b))
    released = sum(x != 255 and y == 255 for x,y in zip(a,b))
    print(differences, filled, released, filled-released)
report("PRIVATE_B9.sfc", "PRIVATE_TEST21.sfc")
```

## Recommendation

Keep the existing 2 MiB FastROM LoROM mapping for now. Audit remaining
consumers and reuse shared routines before allocating new code. Larger
standard LoROM images (up to 4 MiB) can be considered, subject to mapping,
references, headers/checksum, emulator and hardware compatibility; the
current builders intentionally pin a headerless 2 MiB image. No expansion
was attempted in this audit. Verify final localized data and remove debug
fixtures before considering a release.
