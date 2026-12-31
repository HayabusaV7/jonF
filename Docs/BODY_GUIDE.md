# Female body guide

Every woman starts from one base body, measured from the owner's reference sheets (ART-10). The sheets are other artists' work, so they are not in this repo. The owner's copies are in `Blender/References/` on the PC. We use proportions only.

**Who she is:** a petite grown woman. 1.57 m tall (about 5 ft 2) and 6.5 heads tall, like the adult figure on the owner's balance sheet.

## Which sheet gives what
| Sheet | Use |
|---|---|
| Weight and balance | Head count, leg shape, standing poses |
| Torso from nine angles | Shoulders, ribs, waist, hips |
| Three bust sheets | Bust sizes, shapes and spacing only. No character design is copied |
| Front, side and 3/4 view | General tips only: full legs, no super-skinny waist, small hands and feet. **Do not copy its build.** It is drawn younger than our characters |

## Key numbers, as fractions of standing height
| Height | Half-width | What it is |
|---|---|---|
| .85 | | Chin |
| .80 | .073 | Shoulder joint |
| .72 | | Fullest part of the bust |
| .67 | .056 | Waist, the narrowest point |
| .61 | .074 | Navel |
| .52 | .103 | Hips, the widest point |
| .48 | | Top of the legs |
| .29 | .079 | Knee |
| .21 | .096 | Calf |
| .05 | .087 | Ankle |

The legs start under the hips, come in at the knees, then curve out at the calves. From the side, the ribs lean back, the lower back curves in and the backside curves out.

## Bust
Three sheets gave the shapes. The method, in our own words:

- Start the slope at the collarbone, not at a ball stuck on the chest. The top runs nearly straight, the lower half is round.
- The fullest point sits below the middle of the shape and turns about 15 degrees outward.
- At "full", each side is about half as wide as the rib cage. Keep a clear line between the two sides at every size.
- The underside meets the ribs in a clean crease. The top and the armpit blend in softly.
- Bigger sizes also hang lower and sit wider. They do not only grow forward.

| Dial | Range | Does |
|---|---|---|
| `bust` | .62 to 1.40 | .65 small, .80 medium, 1.0 full, 1.2 large, 1.4 extra large |
| `bust_drop` | 0 to 1 | High to low |
| `bust_top` | 0 to 1 | Sloped to rounded on top |
| `bust_spread` | 0 to 1 | Close together to set wide |
| `bust_out` | .85 to 1.18 | How far it reaches forward |

A small bust only goes on a woman at least 1.62 m and 6.8 heads tall, so she still reads as grown. The tool enforces this. Every top must reach below `BUST_LOW`. Always show the chest covered, also in gray checks (SAFE-2).

## Backside and legs
Four hip and leg sheets gave the construction. The method, in our own words:

- Each side is a full round volume with a flatter one above it. It starts as a slope from the lower back and blends into the side of the hip.
- The fullest point sits a little below the middle.
- Below, it ends in a clean fold above the thigh. The fold fades out toward the outer thigh.
- The line between the two sides is soft, with only a small rounding. No detail goes inside it.
- Hips turn into legs over a hand's width. A hard join there makes a ledge at the top of the thigh.
- Bigger sizes also get wider, sit a little lower and fill out the back of the thigh. They do not only grow backward.

| Dial | Range | Does |
|---|---|---|
| `glutes` | .66 to 1.45 | .70 small, .85 medium, 1.0 full, 1.2 large, 1.4 extra large |
| `glute_drop` | 0 to 1 | High to low |
| `glute_width` | 0 to 1 | Narrow to wide around the hip |
| `glute_out` | .82 to 1.22 | How far it stands back |
| `glute_top` | 0 to 1 | Sloped to a round shelf on top |

**Legs:** the thigh is a full tapering cylinder with a gentle outer curve and a steeper inside. A small gap stays between the thighs, and thicker thighs make it smaller. The knee is soft, with the thigh muscles ending just above it. The calf sits higher on the outside than on the inside. The inner ankle bone is higher than the outer one. `thighs` and `calves` set the thickness.

Trousers are cut with `trousers()` in `Tools/brawler/kit.py`: the legs join at `seam_y()`, 3.6 cm below the lowest point of the underwear on any body, and the cloth bridges the seat. Check every outfit with `Tools/shared/check_cover.py`.

Everything worn must reach below `FOLD_Y`, the height of the fold. `brief_low` gives the lower edge of underwear and already follows it. Keep skin covered in every picture, and show the figure from at least the waist to the knees (SAFE-2).

Sheets: `Tools/slicing/pose_sheet.py hips` shows the five sizes and `shapes` shows the shape dials.

## Soft body
`Tools/shared/jelly.py` has two feels:

- **`HUMAN`, for people.** Only the chest and backside are soft. They dent, ripple once or twice and settle in about half a second. The rest of the body moves a few millimeters at most. A blade presses the skin in first, then the skin gives way. Test scene: `Tools/slicing/soft_show.py`, plain and textured side by side. New scripts should pass `size=body_size(...)`, or every part counts as medium.
- **`SLIME`, for slime enemies.** The whole body is jello. Test scene: `Tools/slicing/jelly_show.py`. Never use it on people.

The soft areas come from the weights of the `Jiggle_Bust` and `Jiggle_Glute` bones, so check those weights after any change to the chest or hips. The backside weight is .55 over the whole round part and 0 on the front, the lower back and the leg. `check_shapes.py` tests it at every size.

These extras are off until a script calls them:

- **Droop without a bra.** `UNSUPPORTED` in `body_shape.py` adds .45 to `bust_drop` and takes .30 off `bust_top`, times the bust size (capped at 1.3). Set `JONF_SUPPORT=none` to use it. Normal bodies do not change.
- **Gravity.** The body is sculpted standing, so only the change from standing counts. Leaning makes the chest longer and slimmer. Lying down makes it low and wide with a slope from the collarbone. The amounts are in `HANG`.
- **Arms.** Arms up lift and flatten the chest, arms back open it, arms across pull it in. This follows the upper arm in `suit_figure.py`, function `tug`.
- **Squeeze.** Her own arms, walls and floors push soft skin in, and it comes out at the sides. Left and right press into one line and never pass through each other. Firm skin does not give way, so the pose must keep arms out of the ribs.
- **Movement preset.** `LOOSE` is for a chest with no bra: a bit slower and allowed to move further. It still settles in under a second.

### How soft parts should move
The same rules hold in films (`jelly.py`, every skin point) and in the game (`Unreal/Source/JonF/JfSoft`, one spring per side):

- **Size decides the speed.** A medium chest wobbles about 4 times per second and settles in half a second. Full: 3 times, .7 seconds. Extra large: 2 times, one second or a little more. The backside is a bit faster. Muscles make both firmer. The size comes from the `bust`, `glutes`, `height` and `muscle` dials by itself.
- **Volume stays the same.** Moving down makes a part longer and slimmer, pressing in makes it flatter and wider. `soft_spring.py check` measures this on the real skin. Under 1% in normal play, under 2% at the very limit.
- **No wobble under a touch.** A hand, ball or wall moves the skin, and it only rings after letting go. Pressed-in flesh comes up as a low rim close around the touch.
- **Her own movement drives it:** landings, steps, turns, shoves and leaning. Standing still means standing still.
- **It never passes its limit** and slows down smoothly before it, also after many hits in a row.
- **Never bake chest or backside movement by hand.** The game ignores what a clip does to those four `Jiggle` bones.

All numbers for the game sit in `FJfSoftTune` in `JfSoft.h`, with the same list in `Tools/shared/soft_spring.py`. Change both, then run `python Tools/shared/soft_spring.py`. The ideas come from OpenOPPAI, see `Docs/CREDITS.md`.

Test body: `Tools/slicing/suit_body.py`, a plain, opaque leotard cut from the skin itself. Always use it for these tests (SAFE-2).

## Shoulders
A raised arm lifts its shoulder. `Tools/shared/shoulder.py` does this for every woman, from the direction of the upper arm:

- **Bones.** Past about 30 degrees the collarbone and shoulder blade carry a third of the lift, up to 40 degrees. The joint goes up and slightly in, so there is no notch beside the neck.
- **Skin.** The chest muscle runs into the arm in front, the back muscle behind, with a shallow hollow between them. Arms out give a smooth curve from ribs to arm. Arms up open the hollow long and narrow. The arm keeps its thickness, and a twist spreads along the upper arm.
- **Clothes** ride on the skin below them. Sleeves follow the arm and vests follow the ribs. Hard gear moves in one piece. When the arm goes up, the armhole of a vest comes out of the armpit so its real hem shows, and skin that belongs under cloth or armor is pressed back below it.
- **Arms down change nothing.** Under 36 degrees of raise the correction is off. It is fully on at 72.

New scripts: turn the `Shoulder` bone with `collar()`, make one `Shoulders` per woman, then each frame call `pose()`, `skin()` for the body, `dress()` for each piece of clothing and `tuck()` last. `HipFigure` and `Dressed` already do all of this. Test sheet: `Tools/slicing/shoulder_sheet.py`. Volume of the shoulder and upper arm must stay within about 10% of rest.

## Arms and hands
Every arm and hand goes through `Tools/shared/hands.py`, so none can come out backwards or broken.

- **A hanging arm:** thumb in front, palm to the thigh, elbow a little bent and pointing back. Fingers close a bit, more toward the little finger.
- **Fingers bend toward the palm.** The palm has a pad below the thumb, one below the little finger, and a hollow between them. The thumb closes across the palm, not beside it.
- **Limits:** the forearm turns 80 to 85 degrees each way, the wrist bends 62 toward the palm and 55 back, and 20 to 28 sideways. `aim()` never goes past them.
- **The forearm turns with the hand.** `ForeArmTwist1` and `ForeArmTwist2` carry half and all of the turn, so a wrist never wrings. `hands.py` adds them as the last step of a build.
- **A hand on something rests on it.** `rest_hand.py` finds a pose that touches the clothes without going in.
- **Check:** `python Tools/shared/hands.py check` after any change to an arm, and `quick_look.py` for a picture in seconds.

## Making different women
- Turn the dials in `Tools/female/body_shape.py`: 11 body types, 24 dials and a seeded randomizer. The `female-body` skill explains how.
- Then change skin, face, hair and outfit.
- **To match a drawing of one woman,** give her body file a `fit` block. Without it nothing changes, so other women keep their shape. `Tools/scout/scout.json` is the example:

| Key in `fit` | What it sets |
|---|---|
| `trunk` | Rows of height, half-width, front and back, from hips to bust |
| `leg` | Rows of height, middle line, radius, front and back |
| `arm` | Radius from shoulder (0) over elbow (1) to wrist (2) |
| `neck`, `neck_wide`, `neck_deep`, `slope`, `arm_down`, `shoulder_round` | Neck and shoulder line |
| `arm_len` | Length of upper arm and forearm |
| `hand`, `hand_soft`, `ankle`, `knee`, `calf_blend` | Size and softness of hands and joints |
| `chest`, `groove`, `seat`, `fold` | Depth of chest and backside, and how soft their folds are |
| `bust_up`, `crotch_up` | How much higher the bust sits, in meters, and where the legs begin, as a share of the height. Underwear and trousers follow |
| `head`, `head_forward`, `face` | Name of her own head outline, how far the head sits forward, and her ears |

  Measure the widths every 1% of the height from a plain body sheet, then compare the outlines in 8 views. Goal: 0.5 cm on average.
- Slim means a slender grown woman: 1.62 m or taller when the bust is small, about 7 heads tall, with a clear adult waist and hips.
- **Never go under 6 heads tall,** and always keep an adult waist, hips, bust and face. About 5 heads tall reads as a teenager, and that is not allowed in this game (SAFE-1).
- Build the head from `Docs/HEAD_GUIDE.md`.
- Underwear is always the last layer, also in plain gray checks.

| Type | Height | Heads | Shape |
|---|---|---|---|
| `petite` | 1.57 m | 6.5 | The approved base |
| `athletic` | 1.70 m | 7.0 | Broad shoulders, full muscle, high round backside |
| `curvy` | 1.64 m | 6.6 | Full all over, soft stomach |
| `tall` | 1.85 m | 7.7 | Long and straight |
| `strong` | 1.86 m | 7.4 | Big, wide and muscular |
| `soft` | 1.62 m | 6.4 | Heavy, round stomach, low wide backside |
| `slim` | 1.68 m | 7.2 | Slender, lean limbs, smaller bust and backside |
| `leggy` | 1.78 m | 7.6 | Longest legs, slim waist, full bust |
| `hourglass` | 1.68 m | 6.8 | Extra large low bust, narrow waist, wide hips, thick thighs |
| `pear` | 1.65 m | 6.9 | Small bust and shoulders, widest hips, thighs and backside |
| `lean` | 1.74 m | 7.3 | Narrow hips, square shoulders, light muscle, small high backside |

## Files
| File | Use |
|---|---|
| `Tools/female/female_base.py` | Shape, skeleton and weights |
| `Tools/female/export_base.py` | Writes the separate labeled parts |
| `Tools/female/female_blender.py` | Builds her in Blender and holds the five balance stances |
| `Tools/female/body_shape.py` | Body types, dials, randomizer and extra layers |
| `Tools/female/check_shapes.py` | Rolls random women of every type and checks them |
| `Tools/female/lineup.py` | Renders a plain gray line-up. `--sheet` makes the labeled picture of every type |
| `Tools/shared/shoulder.py` | Shoulders and armpits when the arms go up |
| `Tools/female/check_body.py` | Compares her outline with the sheets. Must average under 0.5% of height |
| `Blender/Female_Base.blend` | Finished base and stances, on the owner's PC |

## Balance
The hip over the standing leg rises, the shoulders tilt the other way, and the head tilts back to level. Start every idle pose from one of the five stances.
