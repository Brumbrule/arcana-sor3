# Test32b dynamic catalogue read audit

**Status: two coverage-limited real-emulator traces show zero candidate hits.** See [Session 01 results](session-01-results.md) (3/3 positive controls) and [Session 02 results](../late-spell-fixture/session-02-results.md) (separate diagnostic ROM, focused late-game spell and equipment dispatch coverage). Static reference disposition and release gates remain open.
No ROM changes, allocation or free-space release. This follows the [static catalogue audit](../combined-catalogue-audit/README.md). The three candidate ranges remain reserved (2,141 bytes total, zero reclaimed).

## Démarrage rapide (pour Arnaud)

1. Ouvrir [Mesen 2.1.1](https://github.com/SourMesen/Mesen2/releases/tag/2.1.1) (version Windows si applicable), puis charger **la même ROM Test32b** (normale ou CoffresObjets) déjà utilisée. Ce n'est pas une nouvelle ROM. Ne pas écraser les sauvegardes RASnes9X : les états instantanés ne sont pas garantis compatibles. Si besoin, faire une copie d'une sauvegarde en jeu (.srm) avant transfert.
2. Télécharger [audit_test32b_mesen.lua](audit_test32b_mesen.lua) (fichier Lua, pas HTML). Dans Mesen, **Debug > Script Window** (Débogage > fenêtre de scripts), ouvrir ce fichier avec l'action Open Script et lancer Run Script si nécessaire.
3. Vérifier la présence de `CAD_INIT` et du premier `CAD_SUMMARY`. Si `CAD_REFUSED` ou une erreur apparaît, arrêter le test et transmettre le message. Aucun accès aux fichiers/OS n'est nécessaire pour cette instrumentation.
4. Laisser le script tourner, puis réaliser le parcours court ci-dessous. Le script ne modifie ni la ROM, ni la RAM, ni la sauvegarde. Le débogueur peut néanmoins ralentir l'émulation.
5. Au terme du dernier test, laisser tourner au moins jusqu'au prochain `CAD_SUMMARY reason=periodic` (toutes les 300 images émulées, environ 5 secondes à vitesse normale NTSC). Avant de fermer la fenêtre, copier **l'intégralité du journal** de la fenêtre Script Window dans un fichier texte et transmettre ce fichier. Si une ligne `CAD_HIT` apparaît, conserver le journal et indiquer l'action en jeu à ce moment-là. Ne pas relancer le script sans conserver le journal précédent.

### Parcours de première validation

| Ordre | Action | Contrôle attendu au fil du test |
|---|---|---|
| 1 | Menu inventaire / objets, utiliser un objet si disponible ; boutique achat/revente si accessible | `new_items` devient non nul |
| 2 | Inventaire cartes, puis en combat lancer une carte élémentaire (si possible une combinaison) | `new_cards` devient non nul |
| 3 | Magie de Rooks et Teefa hors combat + lancement d'un sort de Rooks/Teefa/Sylph en combat | `new_spells` devient non nul |
| 4 | Arme à effet magique si disponible (sans forcer le déblocage de matériels non possédés), retour aux menus | Observations additionnelles, pas de hit attendu dans les trois régions candidates |

Les valeurs d'accès aux nouveaux catalogues doivent être positives avant d'interpréter un résultat sans hit ; un contrôle positif ne valide pas tous les chemins possibles. Les sauvegardes compatibles et équipements/sorts de fin de jeu seront traités dans une deuxième session si nécessaire. Une capture vidéo n'est pas nécessaire pour ce test : le journal est prioritaire.

## Technical details

### ROM identity and physical watchpoints

Both exact images were independently recovered using the previous validated patch chain. Every patch checked its expected input and output hashes. The instrument rejects any other SHA-1 exposed by the emulator before registering callbacks:

| Variant | SHA-1 | SHA-256 |
|---|---|---|
| normal | `b809f9c22b4b784637f90460c7cd6f73c7d13dfb` | `46d033c57ab15d39b3e53d015cc9f1ad6b41ca0a3ee4057d51a8b78ef0c3acca` |
| item-chests | `8d205e21f9adfcf0fd795c791e3447d7f0e7242f` | `088b593b764cba773483dcfb70b87eb38e03d288002205309dd63c82da6dc9a2` |

| Group | CPU LoROM inclusive | Physical PRG-ROM offset inclusive | Policy |
|---|---|---|---|
| old_cards | $85:F038–F08F | $02F038–02F08F | Read + opcode execution alert |
| old_items | $85:EE9A–F000 | $02EE9A–02F000 | Read + opcode execution alert |
| old_spells | $85:E356–E9F3 | $02E356–02E9F3 | Read + opcode execution alert |
| new_cards | $85:FC20–FC9D | $02FC20–02FC9D | Read positive control |
| new_items | $88:C600–C7DB | $044600–0447DB | Read positive control |
| new_spells | $89:F2D4–F8A1 | $04F2D4–04F8A1 | Read positive control |
| spell_record_0 | $85:E340–E355 | $02E340–02E355 | Protected observation |
| spell_records_78_81 | $85:E9F4–EA4B | $02E9F4–02EA4B | Protected observation |
| spell_flags | $85:EA4C–EA9D | $02EA4C–02EA9D | Protected observation |

The pointer tables and actual terminated payload extents for the three new catalogues are included in the positive controls. No candidate watchpoint overlaps protected data. The script checks actual emulator conversion of both ends of all ranges and their $00-bank-region mirrors before recording.

There are nine read callbacks and three candidate opcode callbacks. Registrations use `emu.memType.snesPrgRom` (absolute/physical memory), **not** a single CPU address bank: Mesen resolves aliases through its mapped-address mechanism. CPU data read, dummy read and DMA read events use the same read callback type, so the log does not assert which kind of bus operation caused a given hit. Opcode execution is captured; instruction-operand fetch is not separately covered by the Lua opcode callback. Independently reviewing instruction boundaries, DMA context, and all unresolved indirect paths remains necessary.

API behavior verified against Mesen 2.1.1 source:

- [Lua registration signature and SHA-1 API](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/Debugger/LuaApi.cpp)
- [Physical-address matching and callback argument / return semantics](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/Debugger/ScriptingContext.cpp)
- [Read/DMA/dummy event dispatch](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/Debugger/ScriptManager.h)
- [SNES DMA read source callback](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/SNES/SnesMemoryManager.cpp)
- [ROM SHA-1 implementation](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/SNES/BaseCartridge.cpp)
- [CPU register serialization](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/SNES/SnesCpu.Shared.h)
- [Opcode callback dispatch](https://github.com/SourMesen/Mesen2/blob/2.1.1/Core/Debugger/Debugger.cpp)

### Journal semantics

- `CAD_INIT`: exact ROM variant and the script version. The script has no filesystem or OS dependency.
- `CAD_HIT`: candidate read or opcode execution, including CPU bus address, resolved physical offset, CPU context and register values. Values read from ROM are not logged. The CPU context PC can be advanced (or unrelated during DMA); a hit must be investigated in the debugger before attributing it to a caller. IDs are not inferred from arbitrary register values.
- `CAD_CONTROL`: first observed read of an active current catalogue.
- `CAD_PROTECTED`: first read of a retained spell record/flags; informational, not failure.
- `CAD_SUMMARY`: cumulative counts as read/opcode, completed emulated frames since script start, loads/resets, hit count and positive controls. Only twelve distinct candidate address/event details per region are emitted to limit flooding; total event counts continue to accumulate. Ordinary reads are not overridden (callbacks return no result).
- `CONTROLS_INCOMPLETE`: zero hits does not validate instrumentation on the expected paths yet.
- `NO_HIT_SO_FAR`: all three positive control pools have been read with no observed candidate hit. **Coverage-limited result, not a reclamation decision.**
- `HIT_REQUIRES_REVIEW`: at least one candidate read/opcode; keep every region reserved pending analysis.
- `INVALID_MAPPING`: do not interpret counts.

If a power cycle or a ROM reload restarts the script, take a new complete journal and do not combine totals across the restart without checking each session's initializer. Do not combine data across different ROM hashes. A failed or truncated trace does not count. Disable cheats, run-ahead and rewind during the audit. Do not rely on RetroAchievements/other emulator state compatibility.

### Locally executed validation

```sh
texlua test_audit_mesen_mock.lua audit_test32b_mesen.lua
# or: lua test_audit_mesen_mock.lua audit_test32b_mesen.lua
```

Passed both exact hash identities, wrong-hash and incorrect-mapping rejection, 12 callback registrations, inclusive-endpoint and mirror behavior in the simulated dispatcher, no write/return-value mutation, protected/current range separation, bounded details, accumulated totals, controls, and reset/load event logs. This is a mock of the Mesen callback contract using a real Lua runtime, not execution of SNES game code. The workspace has no installed SNES emulator; the two live traces were supplied by the user and are documented separately.

### Release gate after logs

- Check active catalogues and trace completeness for user-tested paths. Any candidate hit gets debugger review (actual opcode/caller, bank/register context, ID and control path) before changing any code.
- Extend coverage to battle/nonbattle casts, late-game spells, special records 0 and 78–81, spell effects used via equipment, card combinations, inventory/shops/chests and retained flags. Use copied compatible saves or separately scoped fixtures only when necessary.
- Reconcile with the static reference inventory and unclassified data, including computed addressing and possible instruction-operand fetches. A clean first session does not close these paths.
- Keep the 2,141 bytes reserved until per-range release evidence is approved. No Test33 ROM is issued by this commit.

## Follow-up — Test33

Arnaud reported no visual issue with the Session 02 tests. A [residual reference review](../release-review/README.md) found an unobserved out-of-range Trade branch bypassing the canonical lookup; Test33 corrects it, without allocating from the old pools. A focused new Mesen script accepts the exact Test33 hashes and records the corrected Trade path. Live check remains pending.
