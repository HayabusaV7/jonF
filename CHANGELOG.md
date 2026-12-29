# Jon F patch notes

Built from `Data/patch_notes.json`. Do not edit by hand.

## 0.1.0: Welcome to the tavern
_2026-12-29_

**Added**

- First playable room: a guild tavern on an alien planet, with a bar, a notice board and practice targets.
- Your first weapon: a sleek sci-fi pistol you can fire, aim and reload.
- Red reticle aim help and slow motion.
- Meet the locals: an alien innkeeper, an alien patron and a guild warrior.

**Changed**

- The guild adventurer has a new, far more detailed anime look, and her hair and body now move.
- The game now has a cel-shaded anime style with ink outlines.

**Notes for AI models**

- Clay/src/world/tavern.ts. Every piece is a separate, labeled mesh.
- Clay/src/weapons. Slide, magazine, trigger, hammer, barrel and hands are separate groups. Awaiting owner approval before the next weapon (WPN-1).
- Numbers in Clay/src/settings.ts.
- OpenGame characters, local files only. Run Tools/get_characters.py. Never commit them.
- Tools/girl. 81 separate parts, 61 bones. Damage states, face shapes and slicing are not done.
- Clay/src/core/toon.ts and view.ts. ART-0.

## 0.0.2: First look at the style
_2026-12-28_

**Added**

- Built the first style-test character, shown with strong and subtle pixels.

**Changed**

- Jon F is now a first-person game, and the first weapon will be a pistol.

**Notes for AI models**

- Scene StyleTest_Girl in Blender/Jon F.blend, rebuilt by Tools/build_style_test.py. Style test only: unrigged, no damage states, body flesh is one mesh, no back view check. Not a final character.
- CHR-0, CHR-9, WPN-1 and Memory/DECISIONS.md.

## 0.0.1: The groundwork
_2026-12-28_

**Added**

- Set up the Jon F project and its rulebook.
- Set the art direction: early-2000s console anime with modern lighting and physics.
- Started the animation database, asset list and development tools plan.

**Notes for AI models**

- Read AGENTS.md first. Rules are numbered in Docs/RULEBOOK.md.
- Docs/ART_GUIDE.md. Pixel strength and outline scope are undecided.
- Animation rows are all status=planned. Nothing is built in Unreal yet; the project is a blank template.
