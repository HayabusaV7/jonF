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
| Live jiggle | Done, tested in Unreal. `Press` for hands and walls is ready but nothing calls it yet | `JfSoft`, `Tools/shared/soft_spring.py` |
| Clothes and armor as separate layers when cut | Done, the owner approved how the clothes fall. Owner chose: light hits cut only gear and clothes, heavy hits go through everything. Loose parts stay on the ground until you leave. Blood on or off in settings | `JfLayers`, `JfDrape` |
| Character sheets for every character | Done for the Brawler and the Smith. New faces are not in Unreal yet | `Docs/CHARACTER_SHEET.md`, `Tools/shared/model_sheet.py` |
| Nedo cloth simulator | Installed and tested on the owner's PC, `E:\Game Dev\Tools\Nedo`. For baking, not live play. Exporter from our characters not built yet | `Skills/bake-cloth-nedo` |
| Smith trousers from behind | Done, the Brawler has the same cut. `Tools/shared/check_cover.py` looks for underwear that shows | `Tools/brawler/kit.py` |
| No hitch when a cut lands | Done. Cut, clothes and finished shapes are made in the background from the start of the swing. The game stops for 5 to 23 ms | `AJfFighter::Ready`, `JfShape` |
| Two sessions, two projects | Claude's cloud session builds and tests in its own project, so nobody overwrites anybody | `E:\Game Dev\JonF_Claude` |
| Walks, habits, and the folder for the owner's animations (0.1.29) | Made and checked as clips, preview shown to the owner. **The Unreal part is written but not compiled or played yet**, because the PC was off. To do: compile, run `export_clips.py` and `import_clips.py` for all three, run `import_tavern.py` with `JONF_ONLY=level`, play level 0, then copy `Animations` and the characters' `.npz` files to the PC | `Animations/README.md`, `Tools/anim`, `JfMind` |
| Next | Slime enemy, tavern with the Smith and the Brawler, male base body | `Docs/ROADMAP.md` |
