# Test36 — first supervised retired-catalogue trial (30 December 2026)

Test35 targeted visual/behavioral confirmation is recorded in the ledger. Test36 is a deliberately reversible diagnostic **allocation**, not production reclamation and not a new text feature. The initial 32 bytes of the retired 88-byte card-name catalogue are occupied by an original, nonzero 32-byte ASCII marker. No code points to the marker intentionally; this trial tests for unintended access under observed gameplay, not the functionality of a future consumer.

## Ownership and bounds (inclusive SNES LoROM bus)

| Region | Bytes | Disposition |
|---|---:|---|
| $85:F038–F057 | 32 | Test36 diagnostic marker only (physical $02F038–02F057) |
| $85:F058–F08F | 56 | Unallocated guarded trial eligibility |
| $85:F090 | 1 | Reserved card terminator; unchanged |
| $85:EE9A–F000 | 359 | Unallocated guarded trial eligibility |
| $85:E356–E9F3 | 1694 | Unallocated guarded trial eligibility |

Total reviewed retired region: 2,141 bytes; 32 experimentally occupied, 2,109 unallocated eligible for guarded trials only, 0 production-reclaimed. No expansion, code hook, gameplay change, extra WRAM use, name or asset data changes. Header checksum/complement at physical $007FDC–007FDF updated. No other edits. Preserve all prior special records, flags, terminators and credits terminator. Existing residual uncertainties (nine historical-only spell contexts, intermittent Trade cursor issue not reproduced, no new visual credits check) remain.

## Reproduction

The HTML generator accepts **only** the exact unheadered 2 MiB Test35 normal or item-chests input, checks the full 88-byte old-card zero interval and verifies the exact output SHA-256. It generates a separate file locally with no network transfer. The Python tool also supports exact rollback and refuses overwriting an existing file. Never discard Test35 or a backup save.

```sh
python build_guarded_trial.py PRIVATE_TEST35.sfc PRIVATE_TEST36.sfc
python build_guarded_trial.py --rollback PRIVATE_TEST36.sfc PRIVATE_TEST35_RESTORED.sfc
python test_guarded_trial.py PRIVATE_TEST35_NORMAL.sfc PRIVATE_TEST35_ITEMS.sfc
node test_html.mjs delivery/Creer_Test36_Arcana.html PRIVATE_TEST35.sfc PRIVATE_TEST36.sfc
texlua test_audit_test36_mock.lua delivery/audit_test36_mesen.lua
texlua test_preparer_mock.lua delivery/preparer_test36_mesen.lua ../spell-residual-review/boost/expected_map.lua
```

Tested both exact private variants. 36 differing bytes per variant (32 data + 4 checksum); everything else byte-exact. Both rollback results reproduce the precise Test35 input. Ten malformed/wrong-input cases per variant rejected by Python, plus two each by the independent HTML harness. Original sources unchanged. The Lua contract mock passed both hashes, 19 callback registrations, physical LoROM mirrors, inclusive bounds, status and detail cap, read-only returns, first pilot hit marker, pilot subset counted once, and fail-closed hash/mapping. Optional preparer mock unchanged apart from accepted hashes: 22 cases, 2 fail-closed, 178-word allowlist, one-shot, rollback, no unrelated writes. These are local byte/model tests and Lua mocks, not a live SNES/Mesen run.

| Variant | Test36 SHA-256 | SHA-1 |
|---|---|---|
| Normal | `10fcc377e23a16adfc5c25c1ab493473ea4c0e8051a22e7621f9453e9e0599fc` | `d6db566dec9c4e78142c39d2d8c563cad2c33575` |
| Item-chests | `157c0676dd13f0385a89afb8fc2538350c63fec166ad6cf844d8b7ecc484f700` | `feb40ac9be281842d3ee2c8fdaef433b100636ad` |

## Live test (French)

1. Ouvre le HTML, choisis ta Test35 exacte normale ou CoffresObjets, crée Test36. Charge une copie de ta sauvegarde ordinaire compatible hors d'un menu ou combat actif. Ne remplace pas la Test35.
2. Charge `audit_test36_mesen.lua` dans Mesen avant de jouer ; vérifie `CAD_INIT version=1.4-guarded-card-trial`. Ne lance pas les anciens moniteurs simultanément. `pilot_cards=0/0` doit rester nul. Ce sous-compteur n'est pas ajouté une deuxième fois au compteur `hits`.
3. Teste les cartes : parcours les noms et pages dans la boutique de cartes et dans l'inventaire, achète une carte si nécessaire, puis utilise au moins une carte en combat via Arcana. Vérifie le texte du lancement et le décompte. Si possible, utilise deux éléments/cartes différents. L'ancienne table était celle des cartes ; les autres tables restent surveillées.
4. Si tu as déjà des sorts et des objets, ouvre simplement leurs menus pour activer les autres contrôles. Pas nécessaire de recommencer toute l'aventure. Le préparateur optionnel (si nécessaire et si tu peux quitter Galia vers le premier donjon avec le groupe initial) agit une fois sur une copie de la sauvegarde, remplace l'équipement et les sorts et augmente les statistiques mais ne touche pas aux GP/cartes/consommables. Arrête-le après `BOOST_DONE`, puis lance le moniteur read-only. Ne l'utilise pas si tu as déjà l'équipe préparée.
5. Si `CAD_PILOT_HIT`, `CAD_HIT`, `CAD_MAPPING_ERROR`, ou anomalie : arrête le test, copie le journal et décris l'action. Le moniteur ne suspend pas l'émulateur ni ne modifie les données. Recharge Test35 et la sauvegarde de secours si nécessaire. Même sans anomalie, laisse passer un résumé périodique après ta dernière action, copie le journal. `active=1/3` est acceptable pour les cartes seules ; `3/3` indique que les trois catalogues canoniques ont été effectivement lus, pas une preuve totale. Aucun hit n'est attendu dans les régions retraitées.

No ROM, save, asset or copyrighted text distributed. Runtime confirmation pending. A successful pilot will not by itself prove all old catalogue locations safe for unrestricted production reuse.


**Village card checkpoint:** [Session 01](session-01-live.md), 3,900 frames, 593 canonical card reads, zero pilot/retired accesses and mapping errors; one active control. Combat/other controls pending; allocation unchanged.


**Test36 targeted live pass:** [Session 02](session-02-live.md): separate monitor run, 13,200 frames, 3/3 positive controls, 3,270 canonical reads (1,741 cards, 32 items, 1,497 spells), one canonical cast, zero legacy/pilot hits or mapping errors. Tester confirmed two card types used in combat and no visual or behavioral anomaly. Guarded trial validated for tested routes, not production release. 32 experimental bytes remain allocated; 2,109 unallocated trial-eligible, zero production-reclaimed. Next proposed trial: remaining 56 old-card bytes.
