# Test38 — full guarded trial of retired item catalogue

Test37 passed the full 88-byte card-catalogue trial: all three positive controls, 6,508 canonical reads, zero retired/pilot/extension accesses or mapping errors, and explicit tester confirmation of the card shop, inventory and battle checks without anomaly. This adds an original nonzero 359-byte diagnostic marker to the retired item-name catalogue, preserving the existing 88 card-marker bytes verbatim. It does not declare production free space or introduce a game-data consumer.

## Ownership and bounds (inclusive SNES LoROM bus)

| Region | Bytes | Disposition |
|---|---:|---|
| $85:F038–F08F | 88 | Previous Test36/37 markers, unchanged |
| $85:F090 | 1 | Reserved card terminator, unchanged |
| $85:EE9A–F000 | 359 | Test38 original diagnostic marker (physical $02EE9A–02F000) |
| $85:F001 | 1 | Reserved item terminator, unchanged |
| $85:E356–E9F3 | 1694 | Unallocated guarded trial eligibility |

Total reviewed region 2,141 bytes; 447 experimentally occupied, 1,694 unallocated guarded-trial-eligible, 0 production-reclaimed. No expansion, code hook, gameplay change, extra WRAM use, name or asset data changes. Only 359 diagnostic bytes and the 4 checksum/complement bytes at physical $007FDC–007FDF differ from Test37. All protected records, flags, terminators and credits terminator remain unchanged. Prior residual uncertainties remain; no exhaustive consumer proof.

## Reproduction

Use the offline HTML against the exact unheadered 2 MiB Test37 normal or item-chests ROM. It checks the existing card marker and all 359 zero bytes, verifies exact input/output SHA-256, and writes a new file without changing the source or using a network. Keep Test37 and a backup save. Python allows byte-exact rollback to Test37 (not automatic save rollback), refusing an existing destination.

```sh
python build_item_trial.py PRIVATE_TEST37.sfc PRIVATE_TEST38.sfc
python build_item_trial.py --rollback PRIVATE_TEST38.sfc PRIVATE_TEST37_RESTORED.sfc
python test_item_trial.py PRIVATE_TEST37_NORMAL.sfc PRIVATE_TEST37_ITEMS.sfc
node test_html.mjs delivery/Creer_Test38_Arcana.html PRIVATE_TEST37.sfc PRIVATE_TEST38.sfc
texlua test_audit_test38_mock.lua delivery/audit_test38_mesen.lua
texlua test_preparer_mock.lua delivery/preparer_test38_mesen.lua ../spell-residual-review/boost/expected_map.lua
```

Both exact private variants pass. 363 differing bytes per variant; both rollback outputs precisely match their original source. Twelve malformed/wrong-input cases per variant rejected by Python, plus two each by the HTML contract test. Source unchanged. Lua runtime mock verifies both hashes, 19 callback registrations, physical LoROM mirrors, inclusive bounds, status and detail cap, read-only returns, first card/extension/item hit markers, reserved F001 and F090 exclusion, no double count, fail-closed hash/mapping. Optional preparer mock unchanged apart from accepted hashes (22 cases, 2 fail-closed, 178-word allowlist, one-shot, rollback, no unrelated writes). These are local byte/model tests and Lua mocks, not a live SNES/Mesen run.

| Variant | Test38 SHA-256 | SHA-1 |
|---|---|---|
| Normal | `c18a8984a2422ff66a3b0a2e3b7707308a913f9057f803f6423eaee3201303ef` | `24ca094de4207a8b62ff8966e78c5764339a157f` |
| Item-chests | `4996c56dc58041019500088dbde973824bdb0b026bb5be23c45a12dd60f7a80b` | `d5c4e7cdd23b12d5e78a0ac5da6b6cedb6fc4495` |

## Live test (French)

1. Ouvre le HTML, choisis la Test37 exacte normale ou CoffresObjets, crée Test38. Charge une copie de ta sauvegarde ordinaire compatible hors d'un menu ou combat actif. Ne remplace pas Test37.
2. Charge `audit_test38_mesen.lua` avant de jouer ; vérifie `CAD_INIT version=1.6-card-item-trial`, `item_pilot=85EE9A-85F000`. Ne redémarre pas le script entre le village et le combat. `pilot_items=0/0`, `pilot_cards=0/0`, `card_extension=0/0` doivent rester nuls. Ces compteurs ne sont pas ajoutés une deuxième fois au compteur `hits`.
3. Priorité aux objets: parcours les listes, fais un achat et une vente, et un échange Trade si disponible. Vérifie noms, quantité, prix et curseur. Consulte l'inventaire et utilise un objet hors combat puis un autre en combat, si disponible. Si un coffre non ouvert est accessible, vérifier la découverte et l'ajout d'un objet (ne pas recommencer toute la partie seulement pour ce test). Ouvre brièvement les menus cartes et magie pour activer les autres contrôles. Il n'est pas nécessaire de refaire tout le parcours Test37.
4. Le préparateur est facultatif, si équipe initiale et départ de Galia vers le premier donjon. Il modifie volontairement statistiques, équipement et sorts de la copie de sauvegarde, pas GP/cartes/consommables. Après `BOOST_DONE`, arrête-le puis lance l'audit en lecture seule. Inutile si l'équipe est déjà préparée.
5. En cas de `CAD_ITEM_PILOT_HIT`, `CAD_PILOT_HIT`, `CAD_EXTENSION_HIT`, `CAD_HIT`, `CAD_MAPPING_ERROR` ou anomalie, arrête le test et transmets le journal et l'action. Le moniteur ne suspend pas l'émulateur ni ne modifie les données. Recharge Test37 et la sauvegarde de secours si nécessaire. Même sans anomalie, transmets un dernier `CAD_SUMMARY` après la dernière action et confirme le rendu, ainsi que les actions effectivement testées. `active=3/3` est un contrôle des trois nouvelles tables, pas une preuve totale. Aucun hit n'est attendu dans les régions retraitées.

No ROM, save, game assets or copyrighted text distributed. Runtime confirmation pending. A successful pilot will not by itself prove all old catalogue locations safe for unrestricted production reuse.
