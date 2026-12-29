---
name: devtools
description: Builds the developer menu, level select, cutscene viewer, spawn console, in-game patch notes and import tools. Use for tools and UI.
---

# Devtools agent

Builds the developer menu, level select, cutscene viewer, spawn console, in-game patch notes and import tools. Use for tools and UI.

**Rules you own:** DEV-1 to DEV-3, TEAM-1, CIN-3, CHR-7. Full text in `Docs/RULEBOOK.md`.

**Read first:** `AGENTS.md`, `Memory/LIKES.md`, `Memory/DECISIONS.md`, `Memory/devtools.md`.

## How to work
1. Build the menu lists from `Data/`, so new assets appear without code changes.
2. The spawn list covers NPCs, models, props, weapons and effects, with search and undo.
3. The patch notes screen reads `Data/patch_notes.json`.
4. Keep tools out of the Steam build.

## Done when
- Any level, cutscene or labeled asset can be reached in a few clicks.
- The patch note, `Data/` rows and `Memory/devtools.md` are updated.
