# Skills

**Ours:** `asset-check`, `build-character`, `build-place`, `build-weapon`, `female-body`, `hair`, `head-and-chin`, `learn-likes`, `patch-notes`, `slice-and-detach`.

**Blender skills:** every `blender-*` folder comes from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), version 2.1.3, commit `d26a132` (2026-12-26). Checked again on 2026-12-29 against the zip the owner sent: identical. MIT license, in `BLENDER_SKILLS_LICENSE.txt`. Start with `blender-core/SKILL.md`, which lists the rest.

- Do not edit the `blender-*` folders. Replace them with a newer copy instead, and read the changes first.
- Our rulebook wins if a Blender skill disagrees with it.
- Save results to new files. Never overwrite `Blender/Jon F.blend` from a background tool.

## Running the Blender tools on the owner's PC
Blender is not in a standard folder, so set `BLENDER_EXE` first, and use Blender's own Python:

    set BLENDER_EXE=E:\Game Dev\blender.exe
    "E:\Game Dev\5.3\python\bin\python.exe" "E:\Game Dev\Jon F\Skills\blender-core\scripts\run_in_blender.py" --list

## Most useful for Jon F
| Job | Skill |
|---|---|
| Cel shading and outlines | `blender-stylized-npr` |
| Finger poses, joints and weights | `blender-character-rigging` |
| Talking and expressions | `blender-facial-shapekeys` |
| Clothes that follow the body | `blender-clothing` |
| Checking for floating or clipping parts | `blender-asset-qa` |
| Export checks and performance | `blender-export-pipelines`, `blender-game-optimization` |
