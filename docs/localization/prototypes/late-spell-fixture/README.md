# Test32b LateAudit — second dynamic catalogue-audit fixture

**Scope: private diagnostic only, never a gameplay/RA release.** Builds from either exact Test32b variant. The [first live audit](../dynamic-catalogue-audit/session-01-results.md) saw zero candidate hits and 3,133 new-catalogue reads. This second session targets high spell IDs and equipment-triggered magic, rather than repeating the first session.

## User test protocol (French)

1. Ouvrir `Creer_Test32b_LateAudit.html` dans le navigateur, lui fournir la **Test32b exacte** (normale ou CoffresObjets), puis créer la nouvelle copie. Ne pas remplacer la ROM originale.
2. Dans Mesen, arrêter l'ancien script, charger la ROM **LateAudit**, et démarrer une **nouvelle partie** (pas de reprise d'une save-state précédente ou de ta partie normale). Charger le nouveau script `audit_test32b_late_mesen.lua` AVANT de quitter Galia.
3. Quitter Galia directement vers le premier donjon, sans acheter d'équipements. La première entrée niveau 1 doit équiper et préparer Rooks, Teefa et Sylph pour la session. Le script doit afficher `CAD_PATH kind=fixture_begin` et `CAD_PATH kind=fixture_done` (niveau 60). Ne pas continuer si la préparation n'apparaît pas.
4. Tester les sorts et pouvoirs ci-dessous. Si les ennemis meurent trop vite, faire défendre les autres personnages. Les effets conditionnels (pétrification, résurrection) ne sont pas obligatoires si la situation ne se présente pas. **Ne pas essayer d'injecter les ID 78–81 dans le jeu.**
5. Effectuer un test à la fois, puis attendre la prochaine ligne `CAD_SUMMARY`. Copier le journal entier comme pour le premier audit. Pas besoin de vidéo. Le statut global peut rester `CONTROLS_INCOMPLETE` lorsque les nouveaux catalogues de cartes/objets ne sont pas rouverts : leurs contrôles ont déjà été positifs dans la première session, mais on ne fusionne pas les compteurs de ROM distinctes.

| Priorité | Acteur | Action (nom indicatif / ID hex) |
|---|---|---|
| 1 | Rooks | Hors combat, « Guérison totale des blessures » ($22), sur un allié blessé si possible. |
| 2 | Sylph | En combat, l'un des sorts de niveau supérieur (par exemple « Déferlement de foudre céleste », $03). |
| 3 | Teefa | En combat, le dernier sort de sa liste, Armageddon ($17). |
| 4 | Rooks | Menu **Weapon** en combat, activer son arme (équipement 15, effet natif $1E, soin collectif), puis son bouclier (90, effet $14) si accessible, dans des combats distincts. |
| 5 | Teefa | Menu **Weapon**, activer son arme (29, effet $02) ou son accessoire (96, effet $41). |
| 6, en dernier | Rooks | Hors combat, « Porte des dimensions lointaines » ($4D = 77, dernier ID canonique) si le menu le permet. Cet effet peut quitter le donjon ; garde-le pour la fin. |

Les noms peuvent être longs et sur deux lignes. Vérifier les effets et l'affichage, ne pas forcer de cibles non valides. Une activation de pouvoir peut avoir un effet différent du nom de l'équipement (déjà observé sur Test22/23). Le script identifie les dispatchs, pas leur réussite : signaler une anomalie ou une action refusée.

## Implementation and preservation

The original Test29b cleanup restored normal entry; the previously test-only wrapper at $83:F000 remained reserved. This fixture reuses that wrapper, which guards Galia and the exact initial party [0,1,5,9], preserving A/X/Y/P and replaying the native entry prefix. Re-enable its JSL at $83:E254. Replace only 548 bytes of the earlier reserved setup footprint at $83:F040–F263 (the whole historical setup reservation ends at $83:F3A8 inclusive; remainder is not reclaimed). The new entry additionally tests Rooks' live WRAM level ($7E:137B == 1) before running the body, which sets level 60. No new persistent one-shot flag; this guard is deliberately for fresh diagnostic saves, not arbitrary future story states.

The setup uses the previously reviewed stat values (level 60, attributes 255, HP/MP 999 in the diagnostic actor fields, EXP threshold 65535) and the original conventional test equipment loadout. Equipping the six diagnostic items deliberately replaces gear and the equipment bag on that first entry; do not make equipment purchases before startup. Native current GP, cards, and all consumable inventory are excluded from the write allowlist, including during entry. Later re-entry at level 60 performs no setup writes. The initial party's active spell lists are cleared and populated strictly from the pinned input's three native progression tables (13 Rooks, 7 Sylph, 12 Teefa, including Rooks ID 77); effects, costs, progression tables, targeting, encounters, acquisition code, and chest variant remain unchanged.

| Gear slot | Equipment ID (decimal) | Native activation spell ID (hex) |
|---|---:|---:|
| Rooks weapon | 15 | $1E |
| Rooks shield | 90 | $14 |
| Teefa weapon | 29 | $02 |
| Teefa accessory | 96 | $41 |

All mapped effects are checked against the exact input's EquipSpellcast table at $85:E2C7. No effects are changed. All three candidate spans are still zero; preserved spell record 0, records 78–81 and flags are byte-identical. Nothing has been reclaimed or allocated from the prior free-space candidates. ROM size remains 2,097,152 bytes. The exact diff is limited to the four hook bytes, existing setup region and four checksum bytes.

## Special IDs and coverage limitations

IDs 78–81 are marked field-only (flag 1, category $0D) in the exact ROM but are not part of any of the nine native progression lists and do not occur in the equipment-to-spell table. The current variable-length menus intentionally bound canonical IDs to 0–77. Injecting unsupported IDs into learned lists would test an artificial/invalid path and could invoke travel effects; do not alter effect metadata, menu guards or progression to make them castable. Record 0 is a sentinel; it is not a spell to cast. All reserved special records remain intact. Existing [bounded tests](../spell-catalogue-audit/README.md) already cover native special fallback resolution and the cast-announcement boundary; neither that testing nor the new live session provides exhaustive special-ID gameplay coverage. The new Lua observes real learning-resolver, spell-effect, and cast-announcement IDs (including any natural special-ID route), not artificial reads.

## Live instrumentation

The Lua is an extension of the previously live-validated read-only monitor, with identical candidate and positive-control ranges, plus six physical-ROM opcode markers:

| Marker | CPU entry | Observed data |
|---|---|---|
| fixture_begin | $83:F04D | Rooks' level just before setup body |
| fixture_done | $83:F263 | Rooks' level before setup RTS |
| cast_announcement | $87:C2FB | Selected spell word $7E:1127 |
| spell_effect | $87:BEFA | Selected spell word $7E:1127 at category dispatch |
| gear_announcement | $87:C2B2 | Equipment ID in A low byte |
| learning_resolver | $87:FADA | ID in A at resolver entry |

The actor-offset word $7E:1121 is logged for context; it need not identify the caster during unrelated learning. Mesen 2.1.1 uses physical mapping for callbacks; the script checks the exact LateAudit SHA-1 and physical mappings. WRAM inspection for metadata is debugger read-only, not a game-bus read or mutation. The counts distinguish actual dispatch observations rather than merely reading a name in a menu; they do not prove effect success, caller, or full scene coverage. No script writes, cheats, I/O permission or logging of protected ROM payloads. The same earlier limitations apply to instruction-operand fetches and read/dummy/DMA event type distinction.

### Exact outputs

| Variant | SHA-256 | SHA-1 |
|---|---|---|
| normal | `62cbf601e761438eeae7a053c48d93fc69950ba306d6e03df5e0b53b65b347f4` | `d7ae9aa73f6b7a781589a60b798ad94d3a0b790f` |
| CoffresObjets | `11614797d4f2743e894aa5e6de32bb97e0996000d649d9429fe2bb9c46a598a7` | `16e16515df68eb888692c18eaf169eaa954cf28a` |

### Reproduction and bounded checks

```sh
python build_late_spell_fixture.py PRIVATE_TEST32b.sfc PRIVATE_LATE.sfc
python test_late_spell_fixture.py PRIVATE_TEST32b.sfc PRIVATE_TEST32b_ITEMS.sfc
python build_html.py Creer_Test32b_LateAudit.html PRIVATE_TEST32b.sfc PRIVATE_TEST32b_ITEMS.sfc
texlua test_audit_late_mock.lua audit_test32b_late_mesen.lua
```

Per variant: 900 full randomized WRAM comparisons at six area/party configurations, six levels and 25 consumable occupancies; 25 additional re-entry comparisons after user changes to equipment, MP, consumables, cards and GP. Exactly 178 permitted WRAM words; no changes elsewhere. Wrong size/hashes refused; exact guard, reserved-region checksum, protected records, candidate zero-fill and native effect mappings checked. Actual byte differences: 497, setup 548 bytes. Generator JavaScript independently tested byte-for-byte against both Python outputs and rejects corrupted/truncated inputs without mutating the source. Real Lua runtime mock verifies 18 callback registrations, mirrors/bounds, no mutation, identity rejection, six targeted markers, summary counts and reset/load handling. These are bounded models and contract tests, **not a live SNES run**. The [real Mesen trace (Session 02)](session-02-results.md) subsequently observed all planned dispatch paths, including both Teefa gear activations, with no candidate hit. Its focused spell-only positive control is distinct from the first session.

No original ROM or private save distributed. No release of candidate memory. All 2,141 bytes still reserved.
