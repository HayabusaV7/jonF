# Guild scout (SK_Scout)

The guild's pathfinder and mapmaker: an adult woman of 28 with moth antennae, short silver-lilac hair, a hooded cloak and two map cases. Original design. Body, face and hair were each fitted to their own drawing of her.

| File | What it does |
|---|---|
| `scout.json` | Her body dials and `fit`, the corrections measured from her drawings |
| `body.py` | Loads that body and adds bones for hair and antennae |
| `scout.py` | Outfit, antennae, hair and colors. Run it to write `scout.npz` (about 6 minutes) |
| `face_lines.json` | Her painted face as traced lines: eyes, brows, nose, lips, ears and moods |
| `hair_lines.json` | The outline of the hair and two edges for every lock. Written by `trace_hair.py` |
| `trace_hair.py`, `check_hair.py` | Trace the locks from the hair sheet and lock map, and measure the outline of the finished hair against the sheet. Both want a folder with `hair_sheet.png` and `hair_locks.png`: save `references/hair.webp` and `references/hair_locks.webp` as PNG under those names |
| `temper.json` | How fast and how strongly she shows her moods, and in `lines` the short sentences she says |
| `reference.webp` | The approved design sheet |
| `references/` | The sheets made from it: body in a plain suit, face, features, hair and lock map. The turning videos are only on the owner's side |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/scout out.png` |

## Worth knowing
- She is the first character with fine paint and smooth normals (`"fine": true`). Brawler and Smith stay as they were.
- Her head has its own outline, `OUTLINES["scout"]` in `Tools/shared/anime_head.py`, because the owner asked for the chin of her drawing. `check_chin.py` measures her against that.
- A lock of hair is one line in `trace_hair.py`: its edges in a drawn view or on the head, how deep it lies (`up`), and where its tip stands (`end`). `flame` gives it the long tapering shape. Never edit the mesh.
- `python scout.py x.npz --nocover` skips the outfit checks. Use it only for tests, never for a build that ships.

- **Triangles:** `kit.TRIS` in `scout.py` is her budget. 110,000 are drawn, about 150,000 with damage states and bones.
- **Damage states:** the build ends with `Tools/shared/damage.py`. It cuts `_D1` and `_D2` out of ten garments. Underwear never gets one.
- **Bones:** the build then adds twelve bones with `Tools/shared/skeleton_parts.py`. Nobody sees them until a blade opens the body.
- **Speech:** `speech=True` in her `LOOK` gives her the nine mouths of `Tools/shared/speech.py`.

## After every change
1. `python Tools/scout/scout.py scout.npz` in this folder. The build stops if a part is missing or underwear shows.
2. `python Tools/shared/check_parts.py`, `check_cover.py` and `Tools/slicing/test_cut.py`, each with `Tools/scout/scout.npz`.
3. `python Tools/shared/check_chin.py`.
4. `python Tools/shared/damage.py Tools/scout/scout.npz --wear 2 torn.npz`, then the checks of step 2 with `torn.npz`.
5. `python Tools/unreal/export_fbx.py Tools/scout/scout.npz <folder>`, then `python Tools/unreal/check_export.py <folder> Scout`.
