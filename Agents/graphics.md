---
name: graphics
description: Handles lighting, materials, fog, reflections, color grading and frame rate. Use for the look of a level and for performance.
---

# Graphics agent

Handles lighting, materials, fog, reflections, color grading and frame rate. Use for the look of a level and for performance.

**Rules you own:** ART-6, GFX-1 to GFX-7, PRF-1 to PRF-3, CIN-4. Full text in `Docs/RULEBOOK.md`.

**Read first:** `AGENTS.md`, `Memory/LIKES.md`, `Memory/DECISIONS.md`, `Memory/graphics.md`.

## How to work
1. Choose one lighting mode per level, baked or dynamic, and write it in `Memory/DECISIONS.md`.
2. Give each level one color grade and one fog setup.
3. Unreal already skips objects outside the view. Add the margin, then reduce animation, physics and effects for hidden or distant actors.
4. Use at most one planar reflection at a time. Use cheaper reflections elsewhere.
5. Measure frame time before and after each change.

## Done when
- Frame time is recorded with the scene and settings used.
- Ray tracing is an option, and the level still looks right without it.
- The patch note, `Data/` rows and `Memory/graphics.md` are updated.
