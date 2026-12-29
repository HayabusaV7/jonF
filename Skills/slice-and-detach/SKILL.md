---
name: slice-and-detach
description: Test or build slicing, limb removal and removable clothing on a Jon F character. Use when adding a character to combat, changing body parts or outfits, or porting the cutter to the game.
---

# Slice and detach

Any character can be cut wherever the blade passes (CHR-3), lose a limb, or lose clothing layer by layer (CHR-2). The tools are in `Tools/slicing`.

## Never
- Merge clothes or gear into the body. A merged part cannot come off or cut cleanly.
- Remove underwear. It is the last layer (SAFE-2).
- Add realistic gore. Cut faces are flat cartoon rings: skin, flesh, bone.

## A character is ready when
- Every part has a name ending that says what it is. Skin parts end in `_Flesh`.
- Every part is a closed shape with thickness. Open sheets leave holes.
- Skin parts cut from one body share exact border points.

## Steps
1. Build her `.npz`, for example with `Tools/brawler/brawler.py`.
2. `python test_cut.py her.npz` makes six cuts. Every piece must show 0 open edges.
3. `python slice_show.py her.npz out.blend` builds the full test: layers off, joints apart, three slices with physics. Render it and watch it.
4. Check that every fallen piece touches the floor. Measure it, do not judge by eye.

## Using the cutter
- `cut(parts, point, direction, ...)` cuts everything the plane touches.
- `cut(..., only=bones)` cuts just one limb.
- `detach(parts, head, tail, ...)` takes off a limb and moves the cut a little if the first height is messy.
- A piece can be cut again.

## How it works
1. Freeze the pose.
2. Split every triangle the plane crosses.
3. Find which chunks came loose. Clothes and gear go with the skin they sit on. A cut tail tip becomes its own piece.
4. Close each hole and paint skin, flesh and bone rings.
5. Give each chunk a simple hull and hand it to physics.

## Known limits
- Tested in Blender only. It is not in the game yet.
- The full cut takes about half a second to a second and a half in Python. Splitting is about 10 to 20 ms of that. Finding chunks and closing holes must be made faster, or prepared ahead, before it runs mid-fight.
- Cut pieces are stiff. Hair, tail and loose limbs do not go limp yet.
- Bones are painted on the cut face. There are no separate bone meshes yet (CHR-1).
- Damage states D1 and D2 are not modeled yet. Clothes come off whole.
