# Brawler (SK_Mouse_Brawler)

The tavern brawler mouse woman, built on the shared female base in `Tools/female`.

| File | What it does |
|---|---|
| `body.py` | Loads the female base. Adds ear, hair and tail bones, and keeps the trouser front with the hips |
| `kit.py` | Head, hair, ears, tail, underwear and trousers builders, fitted to this body. `trousers()` is the shared cut for every pair |
| `paint.py` | Pixel textures for skin, face, hair and cloth |
| `brawler.py` | Her outfit. Run it to write `brawler.npz` |
| `brawler_motion.py` | Pose, hops, spin and spring physics |
| `brawler_render.py` | Builds `Blender/Brawler.blend`, then renders the stills and the physics clip |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/brawler out.png` |

`Tools/mouse/mouse_blender.py` turns `brawler.npz` into labeled, skinned meshes.

1. `python brawler.py`
2. `blender -b --factory-startup -P brawler_render.py -- <this folder> <blend to write> <output folder>`

The build stops if underwear shows while she stands. `python Tools/shared/check_cover.py Tools/brawler/brawler.npz` checks hops, squat, walk, run, lunge, sitting and raised arms.

Every garment is a separate mesh. To change the outfit, edit `outfit()` in `brawler.py`.
