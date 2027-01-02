# Animation memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-29: The body is sculpted standing, so only the change in gravity counts. Leaning, lying down and raised arms each need their own shape change.
- 2026-12-29: Longer times width squared does not keep the volume of a skinned chest or backside, because the ribs behind it stay put. It was off by up to 24%. Measure how much slimmer it must get on the real skin.
- 2026-12-29: Neighboring skin points with very different damping start to tremble. Even out the damping first.
- 2026-12-30: Eyes: move the iris picture inside the painted eye opening and cut it off with a mask of the eye white. No bones needed. About 1 cm to the side and 0.6 cm up is the most that looks right.
- 2026-12-30: Eyes jump first, the head follows slower and only for more than 7 degrees. Each eye aims by itself, so they turn in when something is close. A look away now and then stops it from being a stare.
- 2026-12-30: Pick eyes and mouth separately. Every open pair of eyes needs its own half closed and closed picture with the same brows, or the brows jump in a blink.
- 2026-12-30: A bone turned after the clip must be put back first when Unreal reuses the old pose, or the head keeps turning. See `UJfSoftMesh::Nod`.
- 2026-12-31: Floor poses: rest the feet first, then lower the hips until the knees, seat or belly touch. Loose gear on the belt has to be lifted out of the floor by itself. An apron needs real cloth to sit well.
- 2026-12-31: To get someone down to the floor, plan which knee, hand or foot carries her at each moment, and keep separate keys for feet and body. Hands that go from swinging to resting are first turned into places in the room.
- 2026-12-31: Pointing a hand somewhere is not enough. A pose needs the palm direction too, or the wrist ends up anywhere.
- 2026-12-31: A cut body can stay on its skeleton: every point still knows its bones. Bend the bones after the clip, then hand over to the physics with solids made from the last pose.
- 2027-01-01: A walk looks tired when the legs are too short for the step. Search for where the feet land and how she bobs so that the legs are nearly straight, then knees and hips look right by themselves. See `walk()` in `Tools/anim/acts.py`.
- 2027-01-01: Clips can be made and checked in seconds without Blender or Unreal: `acts.py`, `check.py`, `sheet.py`. Look at a sheet of eight pictures after every change.
- 2027-01-01: Thick clothes have an inside. To see whether a hand goes through them, only count the surface that looks away from the bone.
- 2027-01-01: An elbow direction that points the same way as the arm makes the arm flip. Use the bend of the elbow itself.
- 2027-01-01: To bring in animations from other programs, take every bone's turn since the rest pose in the room. Bone lengths, axes and missing bones then do not matter.
- 2027-01-01: The Scout's cape has no bones and sinks into the floor when she sits down, so she kneels instead.
- 2027-01-01: Turning the camera and swinging in the same frame uses the old view direction. Tests must turn first and swing a few frames later.
- 2027-01-01: A film needs `-benchmark -UseFixedTimeStep -FPS=30`. Setting the fixed step from game code alone did not hold.
- 2027-01-01: A walk from a reference video: `Tools/anim/trace_walk.py` reads the joints, `gaits.json` keeps the curves, `walk()` in acts.py plays them. The bend of the knee at touchdown is what makes it look right.
- 2027-01-01: A clip that ends on the floor needs the tail limp, and nothing stiff on the back: the Scout falls on her side because of her map tubes.
- 2027-01-01: Files over 4 MB do not come back from the video tool. Order clips of 3 to 4 seconds.
- 2027-01-01: `go.show("fight")` and `go.show("gaits")`, or -JfTour=fight and -JfTour=gaits in L00_Tavern, film deaths and walks. -JfScene= picks one, -JfNoBlood compares the cost.
- 2027-01-02: For somebody who is hurt, eyes stay open apart from short winces. Long Pain moods look like sleeping.
