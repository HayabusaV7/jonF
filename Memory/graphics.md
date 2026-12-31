# Graphics memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-28: The project was created with ray tracing on and static (baked) lighting off. GFX-1 needs both supported, so static lighting must be enabled before the first baked level.
- 2026-12-28: The owner's card has 8 GB. Watch texture memory first.
- 2026-12-29: Clay ink lines come from a second depth-and-normal pass. Put glowing or see-through meshes on layer `NO_INK`.
- 2026-12-29: GPU time in the tavern: about 6 ms per frame at 1080p on the owner's PC. Real frame rate in a window was not measured.
- 2026-12-29: Walls that only touch leak light at the seam. Overlap them.
- 2026-12-29: Unreal: the cartoon materials are unlit and work out their own two shadow steps with the same light direction as Blender. Only the floor is lit, so it can catch real shadows.
- 2026-12-29: Unreal: ink lines are a second copy of the mesh, pushed out along the normals, showing only its back faces.
- 2026-12-31: Anything that looks up a place in the world and keeps it for a few frames must be carried along with the body, or a jump tears it. Cloth did this wrong.
- 2026-12-31: To record the game, use FScreenshotRequest with OnScreenshotCaptured. Reading the viewport in Tick gives black pictures.
- 2026-12-31: Thick fog light turns windows white, because it adds up outside. Painted light beams look better and cost almost nothing.
- 2026-12-31: A change sent into an open editor took 35 seconds. Starting Unreal for it took 4 to 5 minutes.
- 2026-12-31: Always check the time of a picture before judging it. A failed run leaves the old ones in place.
