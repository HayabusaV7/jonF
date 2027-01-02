# Tavern singer (SK_Singer)

The voice of the tavern: an adult woman of 30 from a deep-sea people, 1.74 m and 7.5 heads tall. Sly and warm. Periwinkle skin that turns teal at forearms and shins, glowing freckles, fin ears, amber eyes with slit pupils, and a bundle of jelly tendrils for hair. Original design. Where the drawings disagree, `reference.webp` wins.

| File | What it does |
|---|---|
| `singer.json` | Her body dials and `fit`, the corrections measured from her drawings |
| `body.py` | Loads that body and adds bones for the two front tendrils, the bundle and the ears |
| `singer.py` | Skin, outfit and colors. Run it to write `singer.npz` (5 to 8 minutes) |
| `singer_hair.py` | Builds tendrils, scalp lobes, band and fin ears, each closed |
| `trace_hair.py`, `hair_lines.json` | One middle line per tendril, measured on the design sheet. The first writes the second |
| `trace_face.py`, `face_lines.json` | Her painted face as traced lines: eyes, brows, nose, lips and moods. The first writes the second |
| `temper.json` | How fast and how strongly she shows her moods, and in `lines` the short sentences she says |
| `voice.json` | Her voice |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/singer out.png` |
| `reference.webp`, `references/` | The approved design and the sheets made from it |

## Worth knowing
- Her bust has about 1.6 times the volume of the Smith's, as the owner asked. Waist, arms and legs stay slim. The body sheet draws heavier hips and thighs than the design sheet. The design sheet was followed.
- Her head has its own outline, `OUTLINES["singer"]` in `Tools/shared/anime_head.py`. `check_chin.py` measures her against that.
- `wake()` in `singer.py` makes the eyes as large as on the design sheet.
- A tendril is one line in `trace_hair.py`: its path, how thick it is (`r`), its slow twist (`wave`) and where the pink begins (`tip`). Never edit the mesh.
- The underwear is cut by `bra()` in `singer.py`: full cups with two straps to the neck, so the halter top hides it. If underwear shows, move the top or its bone weights. Do not make the cups smaller.
- The skirt is a garment of its own over the shorts. Sash, rope and floats belong to the garment Belt.
- Skin with freckles has three sharper pictures (`CLOSE`). All their names start with `Skin`, which is how `export_fbx.py` knows they are skin.
- **Triangles:** `kit.TRIS` in `singer.py` is her budget. About 113,000 are drawn.
- **Damage states, bones and speech** work as for the Scout.
- To rebuild only some parts: `JONF_ONLY=Skirt,Belt python singer.py singer.npz`.

## After every change
1. `python Tools/singer/singer.py singer.npz` in this folder. The build stops if a part is missing or underwear shows.
2. `python Tools/shared/check_parts.py`, `check_cover.py` and `Tools/slicing/test_cut.py`, each with `Tools/singer/singer.npz`.
3. `python Tools/shared/check_chin.py`.
4. `python Tools/shared/damage.py Tools/singer/singer.npz --wear 2 torn.npz`, then the checks of step 2 with `torn.npz`.
5. `python Tools/unreal/export_fbx.py Tools/singer/singer.npz <folder>`, then `python Tools/unreal/check_export.py <folder> Singer`.
