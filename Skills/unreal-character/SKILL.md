---
name: unreal-character
description: Bring a finished Jon F character from Python and Blender into the Unreal game, so she can be played with, cut and tested. Use after building or changing any character, outfit, material or test level.
---

# Character into Unreal

The game is Unreal 5.8. Models are made with the Python tools and Blender, then exported. Nothing is modeled in Unreal.

## Steps
1. Build her `.npz` (for example `Tools/brawler/brawler.py`) and run its checks.
2. `python Tools/unreal/export_fbx.py her.npz out/` writes the mesh, her clips, one texture sheet and her parts list. It needs `bpy`.
3. `python Tools/unreal/export_props.py out/props` does the same for the yard and the test sword.
4. On the PC, close Unreal, then run the import headless:
   `UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_unreal.py" -RenderOffscreen -unattended`
   with `JONF_SRC` set to the folder from step 2. Read `import_log.txt`. It must end in `ALL DONE`.
   `JONF_ONLY=level` rebuilds only the materials and the level, which is much faster.
5. Self-test: `UnrealEditor.exe JonF.uproject /Game/JonF/Maps/Slash_Test -game -RenderOffscreen -JfTest`. It plays by itself and saves pictures in `Saved/JfTest`. **Look at every picture.**
6. Fix, repeat, then open the editor on the level again for the owner.

## Must stay true
- Slot order and names: Skin, Face, Cloth, Hair, Metal, Glow, Mask, Hidden. `Hidden` is skin under clothes. It is cut but never drawn.
- UV0 is the texture sheet. UV1 holds the part number and the softness. UV2 holds the ink line width. The cutter and the materials read them.
- Every part keeps its label in `<Name>_Parts`. The cutter uses it to know what is flesh, cloth, hair or gear.
- The light direction in the materials is the same as in Blender, so she looks the same in both.

## Lessons
- `new_level` fails quietly if the level exists. Load it and clear it instead.
- A sphere used as a sky needs its collision off, or it throws the player out of the level.
- Set all collision shapes of a piece in one call. One call per shape made the first cut take 0.3 s instead of 0.06 s.
- The project is on a slow USB drive. Shared precompiled headers (2.4 GB) stall the build, so they are off in `JonF.Build.cs`.
- Import only while no other Unreal window has the project open. Files it holds cannot be saved. Look for `NOT SAVED` in the log.
