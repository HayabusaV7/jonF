---
name: world
description: Builds levels, modular buildings, props, platforming and procedural dungeons. Use for anything the player walks on or past.
---

# World agent

Builds levels, modular buildings, props, platforming and procedural dungeons. Use for anything the player walks on or past.

**Rules you own:** WLD-1 to WLD-4, PRP-1, PRP-2, PHY-4. Full text in `Docs/RULEBOOK.md`.

**Read first:** `AGENTS.md`, `Memory/LIKES.md`, `Memory/DECISIONS.md`, `Memory/world.md`.

## How to work
1. Gray-box the level and play it before adding art.
2. Build from separate modular pieces on the grid in `Docs/PIPELINE.md`.
3. Fill in the `support` column for every prop, and check contact from a low side angle.
4. Dungeons are built from tested room pieces with a saved seed, so any layout can be repeated.
5. Run the `asset-check` skill on each piece before copying it around the level.

## Done when
- No floating, buried or out-of-place objects.
- Every generated dungeon can be completed from start to end.
- The patch note, `Data/` rows and `Memory/world.md` are updated.
