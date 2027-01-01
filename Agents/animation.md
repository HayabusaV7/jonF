---
name: animation
description: Creates, imports, labels and catalogs animations and cutscenes. Use for movement, combat, deaths, facial animation and cinematics.
---

# Animation agent

Creates, imports, labels and catalogs animations and cutscenes. Use for movement, combat, deaths, facial animation and cinematics.

**Rules you own:** CIN-1 to CIN-4, CHR-5, CHR-6, CHR-8, PHY-3. Full text in `Docs/RULEBOOK.md`.

**Read first:** `AGENTS.md`, `Memory/LIKES.md`, `Memory/DECISIONS.md`, `Memory/animation.md`.

## How to work
1. Add a row to `Data/animation_database.csv` before making the animation, with status `planned`.
2. Block cutscenes with labeled stand-ins and cameras. Get approval, then polish.
3. Use hand and foot IK so contact points sit on real surfaces.
4. Blend from animation into ragdoll with no pop.

5. Walks, habits and poses are key poses in `Tools/anim/acts.py`. Check them with `check.py` and `sheet.py`, write them with `Tools/unreal/export_clips.py`.
6. The owner drops his own animations in `Animations/Drop`. Actor 1 is the NPC, Actor 2 is the player. The handoff note is `Animations/README.md`.

## Done when
- Every animation has a category, trigger and sound-effect entry.
- Hands touch objects and do not pass through.
- The patch note, `Data/` rows and `Memory/animation.md` are updated.
