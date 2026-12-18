# Known issues and hypotheses

**Research only — not a patch.** Baseline: Seal of Rimsala 3.1b9, `0201d9be52201fba3535e429dc4696cf88d9732a`. Reference disassembly: `e9f82636f06fca1aa90efd061892843ab9864b0c` (original Arcana, not the hack). Addresses below use the FastROM alias ($80–$9F) for SoR where appropriate; original disassembly addresses use $00–$1F. IPS comparison is static, not an emulator trace.

**Follow-up:** [COMMON_STRING_ROUTINES.md](COMMON_STRING_ROUTINES.md) contains the targeted two-instruction review proposal, caller inventory and passing static model. No ROM code has been changed.

Status terminology: **Static confirmed** = observable in source/IPS or deterministic model; **runtime unverified** = not yet reproduced on an actual SoR ROM. Do not call a suspected symptom a confirmed game bug.

## TE-01 — one trailing padding space survives trimming

Static confirmed; runtime unverified for equipment. [Code/names_sor_v3.asm L216-L218](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm#L216-L218) defines equipment as 16 payload bytes plus terminator. [bank_07.asm L5804-L5827](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L5804-L5827) stops at NUL or replaces the first of two consecutive spaces with NUL. For a 15-character ASCII name there is exactly one padding space. A simple byte-level reproduction:

```python
def legacy_trim(record):
    data = bytearray(record)
    for i, b in enumerate(data):
        if b == 0:
            break
        if b == 0x20 and i+1 < len(data) and data[i+1] == 0x20:
            data[i] = 0
            break
    return bytes(data).split(b"\0", 1)[0]

for n, expected in [(14,14), (15,16), (16,16)]:
    record = b"A" * n + b" " * (16-n) + b"\0"
    assert len(legacy_trim(record)) == expected
assert legacy_trim(b"A"*15+b" \0").endswith(b" ")
```

The above outcomes were also checked using an equivalent independent JS model. This explains a possible off-by-one display width, but not every reported 15-byte failure. For spells the maintainer explicitly documents a similar 20-letter issue in a 21-byte field ([Code/names_sor_v3.asm L342-L344](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/names_sor_v3.asm#L342-L344)). Text_to_RAM ($87BE1A) has its own double-space handling and modifies the destination pointer/returns Y used by suffix logic; inspect its complete contract before changes. Meaningful interior double spaces may also be interpreted as terminators. Isolate padding removal from script semantics; preserve intentional spacing.

## TE-02 — changing only name table record widths breaks readers

Static confirmed. Multiple hardcoded strides use ID × 17 for equipment/enemies, ×22 for spells, ×20 for items, ×11 for cards. Shop routines independently reference original tables in bank $83. The b9 and 3.0 IPS files were checked at direct reference instructions: the common original bases remain at the inspected locations (or are FastROM-bank aliases); legacy condition references are an exception (SoR race labels). See audit index. Changing only data cannot work safely. Actual runtime coverage pending.

## TE-03 — adjacent equipment RAM cells overwritten by longer copies

Static confirmed risk, not an observed crash. $87A349 builds four 17-byte RAM fields; $87A3C9 copies until NUL with no independent length bound. $16DB immediately follows the last field; SoR detail screen also uses $16E1/$16E3. A 17-glyph payload plus NUL no longer fits a 17-byte cell. Both visible and hidden ring slot paths must be checked. [bank_07.asm L4968-L5041](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_07.asm#L4968-L5041); [Code/detail_expand_v10.asm L249-L283](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Code/detail_expand_v10.asm#L249-L283).

## TE-04 — width and label/layout collisions

Source-confirmed fixed positions, runtime unverified for arbitrary French text. VWF widths differ and the weapon window uses fixed cursor positions. Enemy list has 17-byte RAM strides and combat may append suffixes. Other screens use separate timing, labels, position controls, and text scripts. A storage fix does not fix display clipping. Do not assume a 32-byte fixed cap resolves this.

## TE-05 — template/version drift

Static confirmed. Template bundled patch and ROM header/version text identify b8, while audit base is b9. The source and localization bodies differ in names, story and hotkey code. Rebase the template and preserve b9 gameplay/input changes instead of overlaying b8 blindly. No runtime regression reproduced yet.

## TE-06 — French glyph coverage

Common French accents map to one byte in [Translation Template/unicode_map.asm](https://github.com/SarahShinespark/arcana-sor3/blob/0201d9be52201fba3535e429dc4696cf88d9732a/Translation%20Template/unicode_map.asm); the map has no explicit Œ/œ, Ÿ or typographic apostrophe entry. Font glyph bitmaps and reserved token slots have not been tested; add approved mappings only after checking widths and collision with custom icons/race glyphs. Verify every required character; do not silently substitute.
