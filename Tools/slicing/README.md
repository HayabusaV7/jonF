# Slicing and removable parts

| File | What it does |
|---|---|
| `slicer.py` | The cutter. Plain numpy, no Blender, so the steps can be ported to the game |
| `character.py` | Loads a character `.npz` and poses it |
| `test_cut.py` | Six cuts on any character. Fails if a piece is left open |
| `slice_show.py` | Builds `Blender/Slice_Test.blend`: layers off, joints apart, three slices with physics |

How to use it: `Skills/slice-and-detach/SKILL.md`.
