# Weapons memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-28: The owner's reference for aim and sword lunge is Halo CE, for feel only.
- 2026-12-29: Pistol tuning is in `Clay/src/settings.ts`. Red reticle: 0.45 look speed over a target, shots bend up to 0.04 radians.
- 2026-12-29: Three hits drop a target. Aim help needs a clear line of sight.
- 2026-12-29: Sword test: a slash is a flat fan 240 cm long from the eye. At 330 cm it also cut the woman standing next to the target.
- 2026-12-30: Diagonal cuts through the chest often left the Brawler whole. A sliver of underwear was not split and tied both halves together. Only count spots with the body on both sides of the blade, and test many random cuts, not a few picked ones.
- 2026-12-30: Work a cut out in the background (`AJfFighter::Ready`). Textures and actors must be made on the game thread, everything else is plain data.
- 2026-12-30: The rest of the stop was building shapes, not cutting. `FJfJob` in `JfShape` makes everything as plain data in the background, also for second cuts on pieces and clothes on the floor. The game thread only places it. New heavy sums belong in the job, not in `Slash`.
- 2026-12-30: Test cuts the way people play: 14 quick slashes at one person. Single clean cuts hid a half second stutter. Use -JfStress.
