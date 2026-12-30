# Director memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-28: Project set up. Unreal 5.8, Blender 5.3 and ElevenLabs all connect to Claude.
- 2026-12-28: The repo is https://github.com/HayabusaV7/jonF. The owner's PC copy is not a git clone yet, so changes made there must be committed from a clone.

## In progress on 2026-12-29, evening (hand-off notes)
Update or delete this part when it is done.

| Job | State | Where |
|---|---|---|
| Sword test in Unreal | Works. Both characters, plain and textured, cut anywhere | `Unreal/README.md` |
| Armpit fix in Unreal | Done. 72 shape keys per character, driven in C++, key G shows it | `Tools/unreal/arm_keys.py`, `AJfFighter::DriveArms` |
| Live jiggle | Being built from the MIT code the owner sent (OpenOPPAI) | `JfSoft`, `Tools/shared/jelly.py` |
| Clothes and armor as separate layers when cut | Being built. Owner chose: light hits cut only gear and clothes, heavy hits go through everything. Loose parts stay on the ground until you leave. Blood on or off in settings | `JfLayers`, `JfDrape` |
| Character sheets for every character | Being built from two sheets the owner sent | `Docs/CHARACTER_SHEET.md`, `Tools/shared/model_sheet.py` |
| Nedo cloth simulator | Installed and tested on the owner's PC, `E:\Game Dev\Tools\Nedo`. For baking, not live play. Exporter from our characters not built yet | `Skills/bake-cloth-nedo` |
| Next | Slime enemy, tavern with the Smith and the Brawler, male base body | `Docs/ROADMAP.md` |
