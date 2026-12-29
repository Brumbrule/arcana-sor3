# Focused Trade selection-underlining trace (Test33, unchanged ROM)

## Trigger and narrowed scope

Tester clarified the intermittent red selection underline appeared at the bottom, blinking, **after accepting an exchange**. Attempts to reproduce were unsuccessful. The precise exchange type, selected row, and phase (success announcement, pause, or main-menu redraw) are not established. Do not equate this with the earlier footer or underline-width regressions.

Reviewed original disassembly [bank_03.asm](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/bank_03.asm), lines 10739–10776, 11171–11212, 11586–11623, 15613–15678, 15857–15928; [labels.asm](https://github.com/SarahShinespark/arcana-disassembly/blob/e9f82636f06fca1aa90efd061892843ab9864b0c/labels.asm). Checked the corresponding entry bytes and shared cursor table in both exact private Test33 images (same SHA-1 as Session 03 / release review).

- Successful equipment and item branches respectively at $83:C3F4 and $83:C696; both spawn a native object via $83:E523 with ID argument $0068, then draw the Money footer and success announcement. The native handler copies current selected-object coordinates when spawning. This observation does not identify the offending sprite.
- Both follow the original pause/Anything Else routes, not a return to the same candidate list. Equipment uses $83:C138 then $83:C13C, items use $83:C13C directly. Common main cursor setup at $83:C150, restore at $83:C157, input at $83:C15E. Main-table Y coordinate is $BF; trade rows use $2E/$4A/$66. Native input confirm at $83:E325 hides the selected object's animation frame. A stale selection or transient object lifecycle is a hypothesis, not a demonstrated cause.
- No out-of-bounds Trade marker or old catalogue read in the previous session. The one-byte Test33 change concerns the name lookup only; no causal link demonstrated.
- Test31b/c changed the shared Money clear-and-redraw script, and Test30 widened certain blinking frames; those are prior distinct fixes, not proven sources of this observation.
- No ROM patch, allocation, or production reclaim. Existing visual issue remains open.

## Monitor

`audit_test33_trade_cursor.lua` observes both exact Test33 variants without editing game memory, triggering input or distributing a ROM. Thirteen physical-ROM callbacks: two native execution entries for trade attempts, eleven interpreted event-byte READ markers for success, spawning, thanks and common return. READ markers identify reads of event locations, not complete event execution or visual success. Markers validated against both exact binary inputs; runtime callback dispatch still needs Mesen confirmation. Captures selected offset, absolute selection, row/column and raw object-array fields for all 18 word slots, at phase markers and every other completed frame while active. No gameplay claims based solely on raw indices/coords/frame values. Changed slots only between key snapshots; 120 detail snapshots/phase cap, 1,800-frame capture windows extended on phase change and 180 frames after first main input marker. End on new attempt, reset/load or script exit. Cursor state can change between snapshots, and no PPU/OAM or pixel data are captured. If user notices the anomaly, freeze/take screenshot before additional input. A savestate is useful if possible. No requirement to force reproduction.

```sh
texlua test_trade_cursor_mock.lua audit_test33_trade_cursor.lua
```

Mock passes both hashes, 13 callbacks, aliases, unsuccessful attempt, success and repeat event read, object changes, phase transitions, capture limits, reset/load/stop, no callback bus mutation and invalid input/mapping rejection. This is not actual emulation. No patch created; the monitor is a separate diagnostic.

## Focused test (French)

Conserver exactement Test33, désactiver l'ancien script de catalogue et charger seulement ce script. Valider un ou deux échanges de consommables et, si facile, un équipement. Observer l'annonce de succès, la pause puis le retour au menu. Si la ligne clignote en bas, ne rien presser avant une capture et éventuellement une sauvegarde instantanée. Envoyer la console TC_ et préciser ce qui s'affichait. Si le défaut ne réapparaît pas, le signaler et continuer; le test n'a pas besoin d'être répété indéfiniment.

## Live follow-up

[Session 04](../session-04-trade-cursor.md) confirms the monitor works in Mesen on exact Test33 CoffresObjets. Three item exchanges and complete main return traces; prior symptom not reproduced according to tester. No new patch, root cause unknown; retain the normal-state evidence for comparison if it recurs. No need for more repeated exchanges now.
