# Test18b rejected in live emulator

2026-12-21: the Test18b recording (239.33 s) shows the first Rooks spell page still present at 233 s and the red portrait frame continuing to blink; the user reports the wait approximately doubled relative to Test18. Test18b's eight-page scan is therefore not a validated remedy and must not be used as the basis for further experiments.

The original Test18 remains the diagnostic baseline; Test17b remains the previously accepted baseline. No upstream merge. No new ROM is distributed.

The native CPU slice tests do not exercise event VM scheduling, the complete text parser, or persistent memory interactions. A live Snes9x save state during the hang has been requested, preferably accompanied by one before pressing A on the next-page arrow. Inspect WRAM page $11B9, menu cursor $09EB indexed by selection offset $103F, script PC slots $0BFB / banks $0C57 / wait timers $0B9F, text parser state $10B1..$10E6, and the scratch pointer records at $15AF. Determine which event/task is still running before changing the implementation.

The description lookup $87:9856 has no explicit arrow-index guard; when the cursor is on either arrow it computes an offset preceding the current page. That is a candidate for investigation, not a confirmed explanation for the freeze.
