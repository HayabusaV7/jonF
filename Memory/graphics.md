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
- 2027-01-01: Characters that work out their own light look pasted into a room. Default Lit plus about 30 percent painted light as glow keeps the cartoon look and takes the room's fire, moon and shadows. Replaces the 2026-12-29 line about unlit materials.
- 2027-01-01: Faces get too dark that way. Light them as one smooth shape and keep about twice as much painted light on them.
- 2027-01-01: Tavern at 1600x900 on the RTX 4060 Ti: 8.2 to 9.6 ms on the graphics card, 10.0 to 11.2 ms with ray tracing. Ray tracing mostly softens the shadows here.
- 2027-01-01: Tavern with cellar and upstairs, 1600x900, RTX 4060 Ti: new rooms 7.5 to 12.0 ms on the graphics card, the hall 9.1 to 12.4 ms (was 8.2 to 9.6) because lamps near the wing now throw shadows and the rooms behind the doors are lit too.
