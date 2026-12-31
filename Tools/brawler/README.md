# Brawler (SK_Mouse_Brawler)

The tavern brawler: an adult mouse woman of 27, sturdy and cocky, with a golden ponytail that fades to red. Original design. Body, face, hair and outfit were each fitted to their own drawing of her. In Unreal she is `SK_Brawler`.

| File | What it does |
|---|---|
| `brawler.json` | Her body dials and `fit`, the corrections measured from her body sheet |
| `body.py` | Loads that body and adds ear, hair and tail bones. Same 75 bones as before, so her clips still fit |
| `brawler.py` | Outfit, ears, tail, colors and moods. Run it to write `brawler.npz` (about 4 minutes) |
| `locks.py` | How a lock of hair and the ponytail are built |
| `trace_hair.py`, `hair_lines.json` | Every lock as pixels read from her hair sheet and lock map. Change a lock in the first, run it, and it writes the second |
| `check_hair.py` | Measures the outline of the finished hair against the sheet |
| `face_lines.json` | Her painted face as traced lines: eyes, brows, nose, mouths, closed eyes |
| `temper.json` | How she shows her moods, and in `lines` the short sentences she says |
| `references/` | The design sheet and the sheets made from it: body, face, features, hair and lock map |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/brawler out.png` |
| `kit.py`, `paint.py` | Shared builders and painters. Scout and Smith use them too, so only add to them |
| `brawler_motion.py` | Poses, hops and springs of all characters |
| `brawler_render.py` | Builds `Blender/Brawler.blend`, stills and the physics clip |

## Worth knowing
- Her head has its own outline, `OUTLINES["brawler"]` in `Tools/shared/anime_head.py`. `check_chin.py` measures her against that.
- Dark lines along hems, straps and ribs are painted. The first number of their texture is the distance to the edge, see `along()` and `edged()`. The ink shell is taken away there, so there is no double line.
- The underwear follows her top: `kit.STRAP` puts its straps under the slanted ones, `kit.BAND` lifts its lower edge at her sides.
- The top may only tear at the hem on her sides. That is set with `"damage"` in the npz meta, in `save()`.
- `untangle()` removes needle triangles from the jacket. They show as ticks of ink.
- Budget: under 120,000 triangles drawn, about 155,000 with torn states and bones.
- `python brawler.py x.npz --nocover` skips the outfit checks. Use it only for tests.

## After every change
1. `python Tools/brawler/brawler.py brawler.npz` in this folder. The build stops if a part is missing or underwear shows.
2. `python Tools/shared/check_parts.py`, `check_cover.py` and `Tools/slicing/test_cut.py`, each with `Tools/brawler/brawler.npz`.
3. `python Tools/shared/check_chin.py`.
4. `python Tools/shared/damage.py Tools/brawler/brawler.npz --wear 2 torn.npz`, then the checks of step 2 with `torn.npz`. The same with `--wear 1`.
5. `python Tools/unreal/export_fbx.py Tools/brawler/brawler.npz <folder>`, then `python Tools/unreal/check_export.py <folder> Brawler`.
