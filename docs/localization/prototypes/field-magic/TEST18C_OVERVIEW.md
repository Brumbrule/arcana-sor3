# Test18c — field spell description guard

This experimental build corrects an out-of-range description dispatch on the field spell menu's navigation controls. The original handler applied a spell-slot calculation even when the selection was a page arrow. The correct behavior is to dispatch navigation controls separately before any spell-slot lookup.

The new field-only guard routes arrows to the existing native navigation descriptions. Real spell rows use the original description and cost calculation only after validating selection, page and spell ID. Invalid or empty entries use the existing clear-description script. The rejected Test18b speculative event rewrite is reverted; this build does not change the Test18 pagination, cast/reorder paths, layout or names.

The local generator produces identical output from Test18 and Test18b. Automated regression checks cover the full byte-sized ID range, all pages, actors, navigation controls and invalid position/page inputs. The fix is pending live emulator verification.

Test sequence: move onto each arrow without confirming; verify navigation descriptions and absence of a stall; confirm forward/back and inspect spell descriptions on subsequent pages. No private save-state data or memory captures are included in this note.