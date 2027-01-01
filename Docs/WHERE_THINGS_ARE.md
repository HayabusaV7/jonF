# Where things are on the owner's PC, and what is being worked on

For every AI model (Claude, Astra, Superbot) that works on the owner's Windows PC. Only things this game needs are listed. This repo is public, so never add user names, keys, emails or private folders here.

**PC:** RTX 4060 Ti (8 GB), 32 GB RAM, Windows. C: is nearly full, so new data goes to `E:\Game Dev`. E: is a slower USB drive. D: is fast, but it is the owner's own space: ask before putting anything there.

## Programs
| Program | Where | Notes |
|---|---|---|
| Unreal Engine 5.8.4 | `D:\UE_5.8` | Editor: `Engine\Binaries\Win64\UnrealEditor.exe` |
| Blender 5.3.1 | `E:\Game Dev\blender.exe` | Its Python: `E:\Game Dev\5.3\python\bin\python.exe`. Blender 4.3 is also installed. Do not use it for this game |
| Visual Studio 2022 Community | `C:\Program Files\Microsoft Visual Studio\2022\Community` | Compiles the game's C++ |
| Git | `D:\Git\cmd\git.exe` | |
| Node.js | `C:\Program Files\nodejs` | |
| Nedo cloth simulator | `E:\Game Dev\Tools\Nedo` | See `Skills/bake-cloth-nedo` |
| Superbot | `E:\Game Dev\superbot` (its workspace) | Private. Claude never enters it (TEAM-7) |
| Also installed | Audacity, Premiere Pro, After Effects, OBS Studio, Epic Games Launcher, Steam | Find them in the Start menu |

Connected to Claude: Unreal, Blender, ElevenLabs, Venice AI, ForgeGUI and Roblox Studio. Keys are set up in those tools. Never ask for them or write them down.

## Project folders
| What | Where |
|---|---|
| This repo's files | `E:\Game Dev\Jon F` (GitHub: https://github.com/HayabusaV7/jonF) |
| The game, Unreal project | `E:\Game Dev\JonF\JonF.uproject` |
| Claude's own test copy of it | `D:\JonF_Claude\JonF.uproject`. Built and overwritten from this repo, so do not keep work in it |
| Play the sword test | `E:\Game Dev\JonF\Play_Slash_Test.bat` |
| Game code | `Unreal/Source` here, copied to `E:\Game Dev\JonF\Source` |
| Characters in Blender | `E:\Game Dev\Jon F\Blender`: `Brawler.blend`, `Smith.blend`, `Female_Base.blend`, `Yard_And_Test_Sword.blend` |
| Older Blender files, kept | `Jon F.blend`, `Mouse_Concepts.blend`, `Mouse_Brawler.blend`, `Slice_Test.blend` in the same folder |
| The owner's own animations | `Animations/Drop` in this repo's folder. Actor 1 is the NPC, Actor 2 the player. See [Animations/README.md](../Animations/README.md). The files themselves are not on GitHub |
| Test videos and pictures | `E:\Game Dev\Jon F\Exports` |
| Build helper files | `E:\Game Dev\Jon F\Exports\Unreal_Build` (can be rebuilt) |
| Retired test room | `E:\Game Dev\Jon F\Clay` |

## Current projects
**One game: Jon F** (placeholder name), a first-person action game for Steam, made in Unreal with models from Blender. What is in progress right now is in the hand-off notes of [Memory/director.md](../Memory/director.md). The build order is in [ROADMAP.md](ROADMAP.md). Finished work is in [CHANGELOG.md](../CHANGELOG.md).

## Working at the same time as others
- Before you change an asset, check and set `locked_by` in `Data/assets.csv`.
- Only one Unreal window can have the project open while something is imported. Files it holds cannot be saved.
- Close Unreal only if the owner is not playing.
- When you finish or stop, update the hand-off notes, so the next model knows where you were.
