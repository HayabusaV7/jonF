---
name: build-weapon
description: Build one Jon F weapon from idea to approved, with moving parts, reload, sound and aim feel.
---

# Build weapon

1. Confirm the previous weapon is approved (WPN-1). Lock the new one in `Data/assets.csv`.
2. Block out the shape and get the owner's approval on the silhouette.
3. Model the parts and sockets from `Docs/PIPELINE.md`. Move each part through its range.
4. Animate idle, fire, reload, empty reload, equip and melee. The magazine is a separate object from release until it seats.
5. Add sound: fire at close, medium and far, plus each reload step and impacts.
6. Tune spread, recoil, friction, magnetism and range in the data table. Test the red reticle on still and moving targets.
7. Test in slow motion, against a wall, and with low frame rate.
8. Show the owner a playable version. Repeat until approved.
