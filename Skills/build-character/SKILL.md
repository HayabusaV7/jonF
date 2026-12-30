---
name: build-character
description: Build one Jon F character or creature in swappable, breakable, sliceable layers.
---

# Build character

1. Read `Docs/ART_GUIDE.md` and `Docs/HEAD_GUIDE.md`. Build the head with the `head-and-chin` skill and the hair with the `hair` skill. Start women with the `female-body` skill. Confirm the character is an original adult design (SAFE-1, SAFE-3). Gather every reference (front, side, back, pose) before you start.
2. Block out the silhouette and get approval. Save a version now and after every change with the `character-sheet` skill, and measure against the reference.
3. Build layers 0 to 5 from `Docs/PIPELINE.md` on the shared skeleton. Keep the subdivision modifier live.
4. Weight and test extreme poses: arms up, deep crouch, twist, sitting.
5. Add face shapes with the 52 ARKit names, then eye movement.
6. Add the fit shape, hair mask and D0 to D2 states to each outfit piece.
7. Add body physics, then cloth over it. Test idle, run, land and slow motion.
8. Run the `slice-and-detach` skill. Every layer must cut and cap cleanly.
9. Run `asset-check` and show the owner screenshots from Unreal.
10. Make her character sheet with the `character-sheet` skill. Without it she is not finished (ART-12).
