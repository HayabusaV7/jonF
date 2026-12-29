# Slicing and removable parts

| File | What it does |
|---|---|
| `slicer.py` | The cutter. Plain numpy, no Blender, so the steps can be ported to the game |
| `models.py`, `people.py`, `character.py` | Load level pieces, `.glb` files and our own characters |
| `test_anywhere.py` | Random cuts, any place and any angle, through every model |
| `test_cut.py` | Six set cuts on one character, including single limbs |
| `cut_sheet.py` | One picture of many models cut at random |
| `slice_show.py` | Builds `Blender/Slice_Test.blend`: layers off, joints apart, slices with physics |
| `fall.py` | Drops cut pieces with physics |
| `test_body.py` | Writes the plain test body in a sports top and shorts |
| `suit_body.py` | Writes the test body in a plain, opaque leotard with no chest support |
| `suit_figure.py` | Poses that body and applies gravity, arms, walls and floor to the soft parts. Holds the pose table |
| `suit_stage.py` | Plain gray stage for it |
| `pose_sheet.py` | Two picture sheets: five sizes, seven poses |
| `squeeze_show.py` | Video test: arms up, leaning, arms pressing in, a flat wall |
| `soft_show.py` | Soft-body test on a finished character, plain and textured: hops, foam ball, knife, cut |
| `jelly_show.py` | The full jello body, kept for slime enemies |
| `cut_look.py` | What cut faces look like: flesh, wood, metal, glass, stone, cloth |

`Tools/shared/slice_ready.py` runs inside every character build and stops it if a part has a hole.
Level pieces and weapons are built in the game's code. Print them with `clay test tests/export_meshes.ts > meshes.txt`, then pass that file to `test_anywhere.py`.
