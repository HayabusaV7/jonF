# Skills

**Ours:** `asset-check`, `bake-cloth-nedo`, `build-character`, `build-place`, `build-weapon`, `character-sheet`, `female-body`, `hair`, `head-and-chin`, `learn-likes`, `patch-notes`, `reference-to-model`, `slice-and-detach`, `unreal-character`.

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

## Venice AI skills
Every `venice-*` folder comes from [veniceai/skills](https://github.com/veniceai/skills), added on 2026-12-29 from the zip the owner sent. MIT license, in `VENICE_SKILLS_LICENSE.txt`. Start with `venice-api-overview`, or `venice-create-image`, `venice-create-video` and `venice-create-audio` for finished results. Do not edit these folders, replace them with a newer copy.

House rules for Venice:
- **Keys stay out of this repo and out of chat.** The owner's key is set up in the Venice tools on his PC.
- **It costs credits.** Get a price first for video, music or a batch, and ask the owner before spending.
- **Money and accounts are the owner's.** Never use `venice-x402`, `venice-crypto-rpc` or `venice-api-keys` to pay, sign, move funds or make keys. They are here for reference only.
- **Good for:** concept art, textures, mood pictures, sound effects, music and voice drafts. Pictures from it are references. Characters are still built with our own tools and get a character sheet.
- Every character stays an adult and an original design (SAFE-1 to SAFE-3). Mark anything made with it as AI-made in `Data/assets.csv`, because Steam asks.
- Voices: ElevenLabs stays our main voice tool.
