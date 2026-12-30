# Test37 — complete guarded trial of retired card catalogue

Test36 passed the village card checkpoint and a separate item-chests session with all three canonical controls, 3,270 reads, zero retired/pilot accesses or mapping errors, and explicit tester confirmation of two card types used in combat without anomaly. This extends that experimental allocation by 56 bytes, preserving the original 32-byte marker verbatim. It does not declare production free space or introduce a game-data consumer.

## Ownership and bounds (inclusive SNES LoROM bus)

| Region | Bytes | Disposition |
|---|---:|---|
| $85:F038–F057 | 32 | Prior Test36 diagnostic marker, unchanged |
| $85:F058–F08F | 56 | Test37 original nonzero diagnostic extension (physical $02F058–02F08F) |
| $85:F090 | 1 | Reserved card terminator, unchanged |
| $85:EE9A–F000 | 359 | Unallocated guarded trial eligibility |
| $85:E356–E9F3 | 1694 | Unallocated guarded trial eligibility |

Total reviewed region 2,141 bytes; 88 experimentally occupied, 2,053 unallocated guarded-trial-eligible, 0 production-reclaimed. No expansion, code hook, gameplay change, extra WRAM use, name or asset data changes. Only 56 diagnostic bytes and the 4 checksum/complement bytes at physical $007FDC–007FDF differ from Test36. All protected records, flags, terminators and credits terminator remain unchanged. Prior residual uncertainties remain; no exhaustive consumer proof.

## Reproduction

Use the offline HTML against the exact unheadered 2 MiB Test36 normal or item-chests ROM. It checks the existing prefix and 56 zero bytes, verifies exact input/output SHA-256, and writes a new file without changing the source or using a network. Keep Test36 and a backup save. Python allows byte-exact rollback to Test36 (not automatic save rollback), refusing an existing destination.

```sh
python build_card_extension.py PRIVATE_TEST36.sfc PRIVATE_TEST37.sfc
python build_card_extension.py --rollback PRIVATE_TEST37.sfc PRIVATE_TEST36_RESTORED.sfc
python test_card_extension.py PRIVATE_TEST36_NORMAL.sfc PRIVATE_TEST36_ITEMS.sfc
node test_html.mjs delivery/Creer_Test37_Arcana.html PRIVATE_TEST36.sfc PRIVATE_TEST37.sfc
texlua test_audit_test37_mock.lua delivery/audit_test37_mesen.lua
texlua test_preparer_mock.lua delivery/preparer_test37_mesen.lua ../spell-residual-review/boost/expected_map.lua
```

Both exact private variants pass. 60 differing bytes per variant; both rollback outputs precisely match their original source. Twelve malformed/wrong-input cases per variant rejected by Python, plus two each by the HTML contract test. Source unchanged. Lua runtime mock verifies both hashes, 19 callback registrations, physical LoROM mirrors, inclusive bounds, status and detail cap, read-only returns, first pilot and extension hit markers, extension counter independent of earlier detail cap, reserved F090 exclusion, no double count, fail-closed hash/mapping. Optional preparer mock unchanged apart from exact accepted hashes (22 cases, 2 fail-closed, 178-word allowlist, one-shot, rollback, no unrelated writes). These are local byte/model tests and Lua mocks, not a live SNES/Mesen run.

| Variant | Test37 SHA-256 | SHA-1 |
|---|---|---|
| Normal | `bff706245ad7bffb899e60e32cbf55e7e8f273e663f06c42e68987c8939c75cc` | `51fb3e2b8f090275380d7e633b31f8fd1e7ad620` |
| Item-chests | `cc40db7903b28f2b562671241d708030530818479e8d6aa4a1a0a40c0ad5b51b` | `73efba11c5423246ebaf3837f162278980f095b7` |

## Live test (French)

1. Ouvre le HTML, choisis la Test36 exacte normale ou CoffresObjets, crée Test37. Charge une copie de ta sauvegarde ordinaire compatible hors d'un menu ou combat actif. Ne remplace pas Test36.
2. Charge `audit_test37_mesen.lua` avant de jouer ; vérifie `CAD_INIT version=1.5-full-card-trial`, `pilot=85F038-85F08F extension=85F058-85F08F`. Ne redémarre pas le script entre le village et le combat. `pilot_cards=0/0` (88 octets) et `card_extension=0/0` (56 octets) doivent rester nuls. Ces compteurs ne sont pas ajoutés une deuxième fois au compteur `hits`.
3. Parcours les cartes en boutique (liste et achat si nécessaire), dans l'inventaire, puis utilise au moins deux types de cartes en combat. Vérifie leur nom, le résultat et décompte. Ouvre brièvement les menus objets et sorts pour activer les autres contrôles si disponibles. Le test vise surtout les cartes ; pas besoin de recommencer toute l'aventure.
4. Le préparateur est facultatif, si équipe initiale et départ de Galia vers le premier donjon. Il modifie volontairement statistiques, équipement et sorts de la copie de sauvegarde, pas GP/cartes/consommables. Après `BOOST_DONE`, arrête-le puis lance l'audit en lecture seule. Inutile si l'équipe est déjà préparée.
5. En cas de `CAD_PILOT_HIT`, `CAD_EXTENSION_HIT`, `CAD_HIT`, `CAD_MAPPING_ERROR` ou anomalie, arrête le test et transmets le journal et l'action. Le moniteur ne suspend pas l'émulateur ni ne modifie les données. Recharge Test36 et la sauvegarde de secours si nécessaire. Même sans anomalie, transmets un dernier `CAD_SUMMARY` après la dernière action et confirme le rendu. `active=3/3` est un contrôle des trois nouvelles tables, pas une preuve totale. Aucun hit n'est attendu dans les régions retraitées.

No ROM, save, game assets or copyrighted text distributed. Runtime confirmation pending. A successful pilot will not by itself prove all old catalogue locations safe for unrestricted production reuse.


**Test37 targeted live pass:** [Session 01](session-01-live.md): 12,000 frames, 3/3 positive controls, 6,508 canonical reads (1,791 cards, 1,686 items, 3,031 spells), one canonical cast, zero legacy/pilot/extension hits or mapping errors. Tester confirmed card shop, inventory and battle checks without visual or behavioral anomaly. Full 88-byte experimental card allocation passed observed routes, not production release. 88 experimentally allocated, 2,053 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: 359 old-item bytes.
