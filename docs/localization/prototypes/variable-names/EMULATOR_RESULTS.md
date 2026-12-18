# Emulator observations — variable-length names, Test01

Reported by Brumbrule, 2026-12-19 (local date), using the private Test01 diagnostic fixture built from SoR 3.1b9. Fixture SHA-256: `7e65411a7fab274f277626d02e03b65162edd9c70110c91c6480695a2ed5ea03` (builder output; not independently hashed in the user's emulator). See [design and reproduction](README.md). Screenshots reviewed privately; no game images or ROMs are included here.

| Chest | Equipment ID | Canonical name | Encoded bytes (excluding NUL) | Observed |
|---|---:|---|---:|---|
| 3 | 81 | Petit bouclier rond | 19 | Complete name on its own line after Found; quotes and period intact. |
| 4 | 86 | Bouclier du dragon ancestral | 28 | Complete name, split after dragon as planned; quotes and period intact. |
| 5 | 85 | Bouclier de mithril argenté | 27 | Complete name, split after mithril as planned; é, quotes and period intact. |

All three screenshot checks pass for the displayed chest-success message: no visible truncation, spurious padding, clipping or text corruption. The longer names are read from ROM-backed subroutines, while the legacy 17-byte records remain available to unmigrated consumers. Explicit line breaks are generated offline for this context; this does not demonstrate general runtime word wrapping or pagination. The bottom window stays within its visible bounds for these three examples. Rooks and Teefa show level 60, but sidebar HP/MP initially show ordinary starting values, consistent with the previously documented stale display issue; no new fix for that was attempted.

## Still to verify

- Inventory shows the three correct corresponding short legacy names and equipment IDs; verify the items can be equipped and unequipped with unchanged bonuses.
- Ordinary non-equipment acquisition and full-equipment-inventory failure paths, native save/reload and longer play remain unverified in this fixture.
- Other menus and text consumers (equipment/status/shop, etc.) have not been migrated. These results validate three chest messages only, not unlimited text, global compatibility or all glyphs.
- Next: migrate a suitable equipment inventory/status renderer while preserving the original gameplay data and choosing a deliberate pixel-width layout.
