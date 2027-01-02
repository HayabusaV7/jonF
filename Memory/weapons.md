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
- 2027-01-01: An attack is only the path of the blade seen from the eyes. The arms are solved live, so a path can be turned to any angle and still looks right.
- 2027-01-01: Natural grips: let the grip lie 12 to 62 degrees across the palm, bend the wrist at most 42 degrees, and move the elbow instead. The shoulder stays put and the upper arm stretches, nobody sees it.
- 2027-01-01: After a cut the edge must not face the player, or the wrist breaks. Roll the edge down in the follow through.
- 2027-01-01: Turn angles always with UnwindDegrees: -155 minus 180 is a full turn the wrong way.
- 2027-01-01: Cloth tears in a line if a tear runs on at 58 percent of the strength and a second one needs 170 percent.
- 2027-01-01: Test: `go.arena("sword")` and `go.arena("hand")`, or -JfTour=sword and -JfTour=hand in Slash_Test.
- 2027-01-01: World speed can change in the middle of a picture. Never divide the frame time by it. Use DeltaRealTimeSeconds, or a hit stop jumps voices ahead by more than a second.
- 2027-01-01: Thin floors with a room below let cut pieces through. Check the way of the middle of the piece, not only its collision.
- 2027-01-01: Half a body can stand on two flat feet. AJfPiece pushes until it falls.
- 2027-01-01: Floor boards have gaps. Look for the floor in a few places and take the highest.
- 2027-01-02: Measure depth in square centimeters of flesh in the way, per lump (arm, trunk, tail), not in points of the mesh. An arm is about 60 to 100, a thigh 200 to 330, a waist 290 to 350, a cut across chest and belly 900 and more.
