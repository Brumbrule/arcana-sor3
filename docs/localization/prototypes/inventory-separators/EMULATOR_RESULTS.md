# Test03 emulator observations

User-provided screenshots, December 19, 2026, private debug fixture.

- Page 2: four equipment entries, three gray dashed boundaries. The native
  font and existing gray text color fit the original visual style.
  Both long shield names remain fully readable over two lines.
- Page 3: a single item, Bouclier de mithril argenté, correctly displayed
  over two lines, with accent and without separators or stale page-2 rules.
- Page 2 after equipping Petit bouclier rond: Rooks is shown as owner,
  the red selection underline remains visible immediately above the gray
  rule. The two lines are close but visually distinct; no obvious glyph
  clipping in the screenshot. The bottom panel reads Armageddon II,
  Fanas' Armor, Petit bouclier, attack 250, defense 148, magic defense 0,
  critical 7%. The legacy short label in the lower panel is expected.
- This validates the requested visual checks for these tested pages
  and this equipment selection, not every native equipment-menu path.

Remaining untested in emulator: other page/occupancy patterns,
sorting, discarding, save/reload and other equipment changes. No
production or upstream merge. The fixture is for private research,
with RetroAchievements disabled and separate saves.
