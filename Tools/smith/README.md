# Guild smith (SK_Smith)

The guild's blacksmith: an adult woman of 34, tall and strong, with small ram horns and choppy teal hair with orange tips. Calm, dry, short with words. Original design. Body, face and hair were each fitted to their own drawing of her. Where the drawings disagree, `references/design.webp` wins.

| File | What it does |
|---|---|
| `smith.json` | Her body dials and `fit`, the corrections measured from her drawings |
| `body.py` | Loads that body and adds the muscles of her arms and the bones for her hair |
| `smith.py` | Outfit, horns, colors. Run it to write `smith.npz` (about 6 minutes) |
| `face_lines.json` | Her painted face as traced lines: eyes, brows, nose, lips, ears and moods. `wake()` in `smith.py` makes the eyes as large as on the design sheet |
| `hair_lines.json` | The outline of the hair and the middle line of every lock. Written by `trace_hair.py` |
| `trace_hair.py`, `smith_hair.py` | Trace the locks from the hair sheet and lock map, and build each as one closed leaf |
| `check_hair.py`, `check_locks.py` | Measure the outline against the hair sheet, and find locks that poke through each other. `check_hair.py` wants a folder with `hair_sheet.png`: save `references/hair.webp` as PNG under that name |
| `temper.json` | How fast and how strongly she shows her moods, and in `lines` the short sentences she says |
| `references/` | The approved design and the sheets made from it: body in a plain suit, face, features, hair and lock map |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/smith out.png` |

## Worth knowing
- Her head has its own outline, `OUTLINES["smith"]` in `Tools/shared/anime_head.py`. `check_chin.py` measures her against that.
- The head is a little larger than on the body sheet, because the design sheet draws it larger: hair top to chin is 14.6 % of her height there, 14.7 % on the model.
- A lock of hair is one line in `trace_hair.py`: its path, its half width `hw`, how deep it lies (`up`, like roof tiles), and where its tip stands. Never edit the mesh.
- The orange on a lock starts at its own tip, never at a fixed height. See `orange` in `hair_p()`.
- The apron moves with the shirt above the belt and with both thighs below it (`apron_w()`).
- The hammer is part of the outfit, not a weapon that can be used.
- `python smith.py x.npz --nocover` skips the outfit checks, `--bare` builds body, underwear and hair only. Use them only for tests.
- **Triangles:** `kit.TRIS` in `smith.py` is her budget.
- **Damage states:** the build ends with `Tools/shared/damage.py`. The shoulder plate gets dents, cracks and a broken edge, the apron gets burns and cuts. Underwear never gets one.
- **Bones** and **speech** work as for the Scout.

## After every change
1. `python Tools/smith/smith.py smith.npz` in this folder. The build stops if a part is missing or underwear shows.
2. `python Tools/shared/check_parts.py`, `check_cover.py` and `Tools/slicing/test_cut.py`, each with `Tools/smith/smith.npz`.
3. `python Tools/shared/check_chin.py`.
4. `python Tools/shared/damage.py Tools/smith/smith.npz --wear 2 torn.npz`, then the checks of step 2 with `torn.npz`.
5. `python Tools/unreal/export_fbx.py Tools/smith/smith.npz <folder>`, then `python Tools/unreal/check_export.py <folder> Smith`.
