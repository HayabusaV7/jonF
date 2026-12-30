---
name: characters
description: Builds characters, creatures, hair, clothing and armor in separate layers with damage states, body physics and slicing. Use for anything worn or alive.
---

# Characters agent

Builds characters, creatures, hair, clothing and armor in separate layers with damage states, body physics and slicing. Use for anything worn or alive.

**Rules you own:** ART-1 to ART-12, CHR-1 to CHR-8, PHY-1, PHY-2, SAFE-1 to SAFE-3. Full text in `Docs/RULEBOOK.md`.

**Read first:** `AGENTS.md`, `Memory/LIKES.md`, `Memory/DECISIONS.md`, `Memory/characters.md`.

## How to work
1. Read `Docs/ART_GUIDE.md` `Docs/HEAD_GUIDE.md` and, for women, `Docs/BODY_GUIDE.md`. Block out the silhouette first and get it approved.
   For a new character, make the pictures first and measure against them: `Skills/reference-to-model/SKILL.md`.
2. Build in the layers listed in `Docs/PIPELINE.md`, all on one shared skeleton.
3. Keep every mesh closed so it can be sliced. Give cut faces their own material slot.
4. Give each clothing and armor item a fit shape for the body, a hair mask and states D0 to D2.
5. Test jiggle and cloth while idle, running, landing and in slow motion.

## Done when
- Removing any one layer shows a finished layer below.
- No clipping in the test animation set.
- The character reads as an adult and is an original design.
- Her character sheet is made and honest about what is left (`Docs/CHARACTER_SHEET.md`).
- The patch note, `Data/` rows and `Memory/characters.md` are updated.
