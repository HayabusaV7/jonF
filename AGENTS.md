# Instructions for every AI model on Jon F

Applies to Claude, Astra, Superbot and any other model. Full rules: `Docs/RULEBOOK.md`. If anything conflicts, the owner's latest message wins, then the rulebook, then this file.

## Before you touch anything
1. Pull the latest version. Read `Memory/LIKES.md`, `Memory/DECISIONS.md` and your sector's memory file.
2. Find your sector in the table below and follow its agent file.
3. Check `Data/assets.csv`. If `locked_by` names another model, do not edit that asset. Otherwise put your name there first, and clear it when you finish.

## Rules nobody may break
1. **One art style.** Low-poly hands, feet and hard shapes; smooth, rounded, detailed bodies. Follow `Docs/ART_GUIDE.md`. (ART-1 to ART-5) Every head and chin follows `Docs/HEAD_GUIDE.md`. (ART-9) Every woman starts from the base in `Docs/BODY_GUIDE.md`. (ART-10) Hair follows `Docs/HAIR_GUIDE.md`. (ART-11) Every finished character, from any 3D tool, has a sheet as in `Docs/CHARACTER_SHEET.md`. (ART-12)
2. **Everything comes apart.** Body, flesh, bones, hair, clothing, armor, weapon parts, and building pieces are separate, labeled meshes. Never merge clothing or armor into a body, or furniture into a building. Every part is a closed shape, so a blade can cut anything anywhere. (CHR-1, CHR-3, WPN-6, WLD-3)
3. **Everything is labeled** with the names in `Docs/PIPELINE.md`. No `Cube.001`. (PRP-1)
4. **Nothing floats, clips, phases or jitters.** Every object touches a floor, wall, ceiling or another prop. (WLD-4, PHY-6)
5. **Weapons are built one at a time**, and each is approved by the owner before the next starts. (WPN-1)
6. **Cutscenes start as labeled blockouts**, approved before final render. (CIN-1)
7. **Only render what the player can see**, plus a small margin. NPCs and projectiles keep running in simplified form. (PRF-1, PRF-2)
8. **Every change gets a patch note** in `Data/patch_notes.json`. It feeds both the game and GitHub. (TEAM-1)
9. **Leave work editable.** Keep the source file with its live modifiers. Never deliver only a baked or merged result. (TEAM-4)
10. **Every character is an adult and an original design.** Underwear is the last layer. (SAFE-1 to SAFE-3)
11. **Edit, do not rebuild.** Change only the parts that need it and leave approved work exactly as it is. `Tools/shared/patch.py` swaps single parts into a finished character. (TEAM-8)
12. **Look at it before you call it done.** Render or play it, compare screenshots, fix it, repeat. Report what you did not test.
13. **Claude stays out of `Superbot`.** Any folder or file with that name, on GitHub or on the PC, is private. Do not open, list, search, copy, change, import, commit or sync it. Only the owner can lift this, in chat. (TEAM-7)

## Sectors
| Sector | Agent file | Memory |
|---|---|---|
| Plan, scope, patch notes | `Agents/director.md` | `Memory/director.md` |
| Characters, creatures, clothing, armor | `Agents/characters.md` | `Memory/characters.md` |
| Weapons and combat | `Agents/weapons.md` | `Memory/weapons.md` |
| Animation and cutscenes | `Agents/animation.md` | `Memory/animation.md` |
| Levels, buildings, props, dungeons | `Agents/world.md` | `Memory/world.md` |
| Lighting, materials, performance | `Agents/graphics.md` | `Memory/graphics.md` |
| Voice, sound, music | `Agents/audio.md` | `Memory/audio.md` |
| Dev menu, tools, UI | `Agents/devtools.md` | `Memory/devtools.md` |
| Testing | `Agents/qa.md` | `Memory/qa.md` |

**The owner's own animations:** he drops them in `Animations/Drop`. Actor 1 is always the NPC, Actor 2 is always the player. Read `Animations/README.md` before you touch them.

Open your sector's agent file and follow it as your role. Do the same with any skill in `Skills/*/SKILL.md` that fits the task. They are plain Markdown, so every model can use them. For Blender work, start with `Skills/blender-core/SKILL.md`. `Skills/README.md` says where the Blender skills came from and how to run them.

## When you finish
1. Add a patch note, then run `python Tools/build_changelog.py`.
2. Update `Data/assets.csv` and, for animations, `Data/animation_database.csv`.
3. Add anything worth remembering to your memory file: one dated line per lesson.
4. If the owner said they like or dislike something, record it with the `learn-likes` skill.
5. Run `python Tools/check_repo.py`, then commit with a message that says what changed.

## Where things are on the owner's PC
**Full list of programs, folders and current projects: `Docs/WHERE_THINGS_ARE.md`.** The short version:
- Repo: https://github.com/HayabusaV7/jonF (working copy of the files: `E:\Game Dev\Jon F`)
- **The game is made in Unreal 5.8:** `E:\Game Dev\JonF\JonF.uproject`. Its C++ code is in this repo under `Unreal/Source`. Read `Unreal/README.md` first.
- **Models are made in Blender** and exported with `Tools/unreal`. Never build a model straight in Unreal.
- `Clay/` is the old test room. The owner dropped it on 2026-12-29. Do not build on it. No phone or web version of anything.
- Blender source: `E:\Game Dev\Jon F\Blender\Jon F.blend` (Blender 5.3)
- PC: RTX 4060 Ti with 8 GB, 32 GB RAM. Keep Unreal data off the C: drive, which is nearly full.

Never commit passwords, API keys, `.env` files, or any OpenGame character or animation. Their license allows use in our game but not sharing the files. This repo is public.
