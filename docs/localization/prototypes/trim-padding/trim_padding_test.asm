; Seal of Rimsala 3.1b9 — experimental standalone padding correction.
; Not included by the game build or the translation template.
; This alternative Asar source has not been assembled in the research environment.
arch 65816
lorom

; Fail before editing if either original instruction differs.
assert read1($87A9C1) == $C9 && read1($87A9C2) == $20
assert read1($87BE48) == $C9 && read1($87BE49) == $20

; 8-bit immediate BIT sets Z for $00 (NUL) or $20 (space) only.
; Preserve the legacy double-space delimiter as well as removing the last pad.
org $87A9C1
  BIT.B #$DF
org $87BE48
  BIT.B #$DF
