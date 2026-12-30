---
name: slice-and-detach
description: Make and test any Jon F model so a blade can cut it anywhere - people, clothing, weapons, furniture, buildings. Use for every new model, when changing body parts or outfits, or when porting the cutter to the game.
---

# Slice and detach

Every model we make can be cut wherever the blade passes, not only at joints (CHR-3). A character can also lose a limb, or lose clothing layer by layer (CHR-2). The tools are in `Tools/slicing`.

## Never
- Merge clothes or gear into the body. A merged part cannot come off or cut cleanly.
- Remove underwear. It is the last layer (SAFE-2).
- Add realistic gore. Cut faces are flat cartoon rings: skin, flesh, bone.

## A model is ready when
- Every part has a name ending that says what it is. Skin parts end in `_Flesh`.
- Every part is a closed shape with thickness. Open sheets leave holes.
- Skin parts cut from one body share exact border points.

## Steps
1. Build her `.npz`, for example with `Tools/brawler/brawler.py`.
2. The build calls `slice_ready.stamp()`. It stops if a part has a hole and notes what each part looks like inside. Add that call to every new build script.
3. `python test_anywhere.py 40 meshes.txt her.npz` makes random cuts. It must say `ok`. Use `/dev/null` for `meshes.txt` to test only the character.
4. `python test_cut.py her.npz` checks single limbs.
5. `python slice_show.py her.npz out.blend` builds the full test: layers off, joints apart, three slices with physics. Render it and watch it.
6. For soft areas, run `python soft_show.py her.npz frames all cycles`. It shows hops, a foam ball, a knife and a cut, plain and textured. `squeeze_show.py` tests arms and walls. `jelly_show.py` is only for slimes.
7. Check that every fallen piece touches the floor. Measure it, do not judge by eye.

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

## Clothes come apart layer by layer (CHR-10)
A light slash cuts only armor and clothes. A heavy one goes through everything. After either, each garment is judged by itself.

| It is still held if | Example |
|---|---|
| it goes round the body or a limb as a closed loop | a top, trousers, a sleeve, a glove |
| an uncut strap still joins two of its ends | a top on one strap, an apron |
| a belt presses it on, and the belt still goes round | the lower half of the apron |
| it is a plate with a whole clip | a shoulder plate. With one clip left it swings on that one |

- **Held:** only the part near the cut comes alive. It folds and droops, and fades to fixed where the garment is still tight.
- **Loose:** the whole garment becomes soft cloth, or a solid piece if it is a plate, and falls by itself with a slight push. It stays on the floor, asleep, until the level is left.
- Buckles, pockets, rivets and tools ride along. Each half stays only if it still holds the spot where it was fixed.
- Underwear never comes loose. It is only cut together with the body under it. Skin that underwear covers is never drawn.

### Add a new character
1. Use the part names in `Tools/unreal/layer_data.py`, such as `Top_D0`, `Top_Straps`, `Belt_Buckle`. Then nothing else is needed.
2. For other names, put `garment`, `role` (cloth, strap or ride) and `on` (the part it is fixed to) into the part's entry, and extra garments into `layers` in the npz `meta`.
3. `export_fbx.py` writes the table into the parts list. For a list that already exists: `python Tools/unreal/layer_data.py her.npz Her_Parts.json`. Read what it prints and check every row.
4. `python Tools/slicing/layer_sheet.py <folder> out.png` draws the test cuts. Look at every row: no spikes, nothing floats, underwear covers.

### Where it is
| Python | Unreal | What |
|---|---|---|
| `layers.py` | `JfLayers`, `JfCutter` | What was cut, what still holds, what comes alive |
| `drape.py` | `JfDrape` | The cloth |
| `layer_show.py` | `JfGarment`, `JfWear.cpp` | Hanging it up, letting it fall, drawing it |

The sums and numbers are the same in both. Change both or neither.

## Known limits
- Loose cloth does not touch other loose cloth, and does not push bodies.
- A garment moves on at most 520 points, so folds are never smaller than about 2 to 4 cm.
- The full cut takes about half a second to a second and a half in Python. Splitting is about 10 to 20 ms of that. Finding chunks and closing holes must be made faster, or prepared ahead, before it runs mid-fight.
- Cut torso pieces wobble in the jelly test. Limbs, hair and tails still do not go limp.
- Bones are painted on the cut face. There are no separate bone meshes yet (CHR-1).
- Damage states D1 and D2 are not modeled yet.
