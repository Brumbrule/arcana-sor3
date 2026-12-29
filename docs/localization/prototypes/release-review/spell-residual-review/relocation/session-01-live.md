# Test35 — targeted runtime session 01 (30 December 2026)

## Identity and evidence

- Exact item-chests variant, SHA-1 `be38ef5434e6e0ec68a66f815f4a6dca4c46b360`; monitor v1.3-directory-shift; physical_snesPrgRom read/exec counters.
- User-supplied log SHA-256 `f4c87a0c0b99c20f1e9b7e3d71ed796f80ba2c4434a7cbf71194e30076332e6b`. Raw log not published.
- 29 summaries (start + 28 periodic at exact 300-frame intervals), through frame 8400. No load or reset.

| Counter | Final value |
|---|---:|
| Canonical spell region reads | 3158 |
| Protected spell flags reads | 130 |
| Cast entries / canonical paths | 5 / 5 |
| Native fallback / invalid paths | 0 / 0 |
| Old catalogue read/exec hits (all 3) | 0 |
| Mapping errors | 0 |
| Protected record 0 / records 78–81 reads | 0 / 0 |
| Credits terminator reads | 0 |

First positive control at frame 1782, bus $89:F315, physical offset $04F315, CPU context $87:FEB5; correct shifted directory access. Four detail-capped cast identifiers were observed (hex $17, $25, $19, $3D); final counters record five canonical cast paths, not necessarily five distinct spell IDs. Each reported cumulative cast entry matches canonical count. No obsolete region read or execution was observed in the session.

CONTROLS_INCOMPLETE (1/3) is expected for this focused spell test: cards and items were not exercised in this session. This is not a full three-catalogue regression, proof of all spell IDs, a field/battle attribution, special-record fallback coverage, or visual verification of the credits. The credits terminator repair remains byte-exact and structurally verified by the earlier static audit, not newly rendered here. The log cannot establish visual or gameplay semantics. User confirmation of Test35 visual/behavioral results is requested separately.

## Disposition

Targeted live shifted canonical path observed successfully. Until visual confirmation and residual-risk signoff, keep 447 bytes eligible for separately guarded supervised trials, 1694 spell bytes held, 0 allocated, 0 production-reclaimed. Nine historical catalogue contexts remain label-only; no exhaustive indirect-entry proof or production release is claimed. No ROM changes in this session.
