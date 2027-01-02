# Star-born seer (SK_Seer)

Fortune teller and smuggler: an adult alien woman of 31 with night indigo skin full of tiny stars, four ivory horns, long hair from white to fire and a slim tail. Teasing and clever. Original design. Body, head and hair were each fitted to their own drawing of her. Where the drawings disagree, `reference.webp` wins.

| File | What it does |
|---|---|
| `seer.json` | Her body dials and `fit`, measured from the front, side and back view of the design sheet. `heel` holds the height of her ankles and the line of her tail |
| `body.py` | Loads that body, puts her feet into heels and adds the bones for hair and tail |
| `seer.py` | Outfit, horns, ears, tail, colors. Run it to write `seer.npz` (about 10 minutes) |
| `face_lines.json` | Her painted face as traced lines: eyes, brows, nose, lips and moods |
| `hair_lines.json` | The outline of the hair and the path of every lock. Written by `trace_hair.py` |
| `trace_hair.py`, `seer_hair.py` | The list of locks, and how each becomes one closed leaf |
| `check_hair.py` | Measures the outline of the hair against the hair sheet. Wants a folder with `hair.png`: save `references/hair.webp` as PNG under that name |
| `temper.json` | How she shows her moods, and in `lines` the short sentences she says. Her recorded lines are in `voice.json` |
| `reference.webp`, `references/` | The approved design sheet and the sheets made from it: face, features, hair and lock map |

## Worth knowing
- **Heels:** her feet are sculpted standing on their toes, so she never wears flat shoes. `Tools/anim/rig.py` sees the high ankle and keeps her soles on the floor (`step`).
- Her head has its own outline, `OUTLINES["seer"]` in `Tools/shared/anime_head.py`.
- **Hair below the chin** is longer on the design sheet than on the hair sheet. `LONG` in `trace_hair.py` stretches it. A lock is one line there: degrees round her head, height, and how far it lies over the outline. `fire` says at which heights the color turns magenta and orange.
- **Underwear and leggings use the very same bone weights** (`noarm`). Anything else lets the briefs through in a hop or a lunge.
- Her underwear top has no straps, because the crossed straps of the wrap top would not hide them in every pose. The inner wall of the wrap top reaches 3 mm into the skin, so no gap opens when she bends and nobody looks down behind it.
- **Skin** has a tight picture of its own (`skin_uv`), so the stars stay small and sharp. Both arms share theirs, and both legs.
- `lazy()` works a shape out exactly only near its surface. Use it for cloth over the whole trunk.
- `JONF_ONLY=Jacket,Top_ python seer.py seer.npz` sculpts only those parts again and takes the rest from `.cache/seer`.
- `python seer.py x.npz --nocover` skips the outfit checks. Use it only for tests.
- **Triangles:** `kit.TRIS` in `seer.py` is her budget. About 110,000 are drawn.

## After every change
1. `python Tools/seer/seer.py seer.npz` in this folder. The build stops if a part is missing or underwear shows.
2. `python Tools/shared/check_parts.py`, `check_cover.py` and `Tools/slicing/test_cut.py`, each with `Tools/seer/seer.npz`.
3. `python Tools/shared/check_chin.py`.
4. `python Tools/shared/damage.py Tools/seer/seer.npz --wear 2 torn.npz`, then the checks of step 2 with `torn.npz`.
5. `python Tools/unreal/export_fbx.py Tools/seer/seer.npz <folder>`, then `python Tools/unreal/check_export.py <folder> Seer`.
