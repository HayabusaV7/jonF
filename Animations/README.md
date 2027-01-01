# Drop your animations here

**Actor 1 is always the NPC. Actor 2 is always the player.**

| Folder | What goes in |
|---|---|
| `Drop/Actor1_NPC` | Animations for other people in the game. Every character gets her own version |
| `Drop/Actor2_Player` | Animations for the player |
| `Drop` itself | One file that holds both people. The first skeleton by name is the NPC, the second the player |

## For the owner
1. Drag your files in. `.fbx`, `.bvh`, `.glb` and `.gltf` work. Mixamo, Unreal, VRoid and motion capture files are fine as they are.
2. Double-click `1_Convert.bat`. It opens a report when it is done.
3. Look at the picture strips in `Ready/Check`. *(Only made where the Python module numba is installed.)*
4. Close Unreal, then double-click `2_Put_In_Unreal.bat`. The characters then use the clips by themselves.

**File names matter a little:**

| Name | What happens |
|---|---|
| `Kick High.fbx` | Plays once. Becomes `AN_Brawler_Kick_High` and so on |
| `Smith_Hammer.fbx` | Only for the Smith. The same works with `Brawler_` and `Scout_` |
| `Walk.fbx`, or any name with walk, run or idle | Goes round and round, and stays on the spot while the game moves her |
| `Dance@loop.fbx` | Goes round |
| `Walk In@once@travel.fbx` | Plays once and really moves through the room |
| The same name in both actor folders | One scene for two people. The game gets told where the player stands |
| A clip called `Walk`, `Yawn`, `Wave` … | Replaces ours |

Only drop files you may use in a game that is sold. Nothing you drop is uploaded to GitHub.

## Handoff note for any other model
Read `AGENTS.md` first. Then:
- **Converter:** `Tools/anim/drop.py`, run by Blender in the background, or with `python` where the `bpy` module is installed. `-- Kick again` redoes files with "Kick" in the name. It needs the characters' `.npz` files in `Tools/<name>/` or `Animations/Models/`. They are not on GitHub.
- **On the owner's PC** this folder has its own copy of the tools in `Converter`, which the .bat files use first. Update it from `Tools` after changing the converter.
- **How it works:** for every bone it takes the turn since the rest pose of that file, in the room, and turns ours by the same. T-pose and hanging arms are brought together limb by limb. Hips are scaled by leg length. Feet are put on the floor, arms open where a hand would be inside her clothes, and hair, ears and tail move on springs. Nothing depends on bone length or bone axes.
- **Unknown bone names:** the report lists them. Add them to `NAMES` at the top of `drop.py`.
- **What comes out:** `Ready/Actor1_NPC/AN_<Who>_<Clip>.fbx`, `Ready/Actor2_Player/AN_Player_<Clip>.fbx`, and `Ready/Ready.json` with length, loop, walking speed, where each person started, and `pair` for scenes with two people. `pair.player` is the player's x and y in cm and turn in degrees, seen from the NPC, in Blender axes: she looks along -y, and x counts to her left.
- **Into Unreal:** `Tools/unreal/import_clips.py` puts them in `/Game/JonF/Characters/<Who>/Drop` and writes `Content/JonF/Data/<Who>_Drop.txt`. `JfMind` reads that list, so an NPC clip is used by itself, without new code.
- **The player has no body yet.** His clips are made on the Brawler's skeleton as a stand-in. Once he has one, change `PLAYER` in `drop.py` and run it with `again`. Scenes for two people are converted and listed, but no game code plays them yet.
- **Our own clips** are key poses in `Tools/anim/acts.py`. `bake.py` works them out, `check.py` measures them, `sheet.py` and `film.py` draw them, `Tools/unreal/export_clips.py` writes the FBX files.
- Never commit anything from `Drop`, `Ready` or `Models`.
