# Slicing and removable parts

| File | What it does |
|---|---|
| `slicer.py` | The cutter. Plain numpy, no Blender, so the steps can be ported to the game |
| `models.py`, `people.py`, `character.py` | Load level pieces, `.glb` files and our own characters |
| `test_anywhere.py` | Random cuts, any place and any angle, through every model |
| `test_cut.py` | Six set cuts on one character, including single limbs, and nine close to a raised arm |
| `cut_sheet.py` | One picture of many models cut at random |
| `slice_show.py` | Builds `Blender/Slice_Test.blend`: layers off, joints apart, slices with physics |
| `fall.py` | Drops cut pieces with physics |
| `test_body.py` | Writes the plain test body in a sports top and shorts |
| `suit_body.py` | Writes the test body in a plain, opaque leotard with no chest support |
| `suit_figure.py` | Poses that body and applies gravity, arms, walls and floor to the soft parts. Holds the pose table |
| `suit_stage.py` | Plain gray stage for it |
| `pose_sheet.py` | Four picture sheets: chest sizes, body poses, and two for the hips |
| `squeeze_show.py` | Video test: arms up, leaning, arms pressing in, a flat wall |
| `soft_show.py` | Soft-body test on a finished character, plain and textured: hops, foam ball, knife, cut |
| `jelly_show.py` | The full jello body, kept for slime enemies |
| `hip_figure.py`, `leg_sheet.py` | Leg and seat poses on the suited body |
| `dressed.py`, `hip_show.py` | Seat and thigh test on a finished character: walk, sit, wall, foam ball, paddle, knife, cuts |
| `shoulder_sheet.py` | Shoulders and armpits from arms down to overhead, before and after |
| `layers.py`, `drape.py` | What still holds after a cut, and soft cloth for what does not. Needs scipy and numba |
| `layer_sheet.py`, `layer_show.py` | Contact sheet of clothes coming apart |
| `cut_look.py` | What cut faces look like: flesh, wood, metal, glass, stone, cloth |

`Tools/shared/slice_ready.py` runs inside every character build and stops it if a part has a hole. `Tools/shared/cover.py` does the same if underwear shows, and `Tools/shared/check_cover.py` looks again in 17 poses.
The same cutter runs in the game: `Unreal/Source/JonF/JfCutter.cpp`. If you change the rules here, change them there too.
`test_anywhere.py` can also take level pieces as a `meshes.txt`. The only one so far came from the retired Clay test room.

Shared parts, in `Tools/shared`: `jelly.py` (soft areas), `soft_spring.py` (the same feel with one spring per side, for the game), `hips.py` (seat and thighs against benches, walls and hands), `shoulder.py` (armpits and shoulders when an arm goes up).
