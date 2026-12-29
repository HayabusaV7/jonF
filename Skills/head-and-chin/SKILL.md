---
name: head-and-chin
description: Build or fix a Jon F character's head, face shape, jaw or chin so it matches the owner's anime reference sheet. Use for every new character and any chin complaint.
---

# Head and chin

The owner approved this chin on 2026-12-29 and wants it on every character. All women should look related: soft full cheeks and a small sharp chin.

## Never
- Sculpt a chin by eye, or add it as its own ball, knob or cone.
- Let the cheeks cut straight from the eyes to the chin.
- Shrink the space between eyes and chin. It makes an adult look like a child.
- Put the reference drawing on GitHub or in the game. It is by @bktb_trs. Use its proportions only.

## Steps
1. Open the owner's sheet: `E:\Game Dev\Jon F\Blender\References\chin_reference.png`.
2. Build the head with `Head(chin_y, H, z0, point, full)` from `Tools/shared/anime_head.py`. If that file is missing, use the numbers below.
3. Set the character's two dials:

   | Who | `point` (sharpness) | `full` (cheeks) |
   |---|---|---|
   | Women | 1.0 to 1.15 | 0.97 to 1.04 |
   | Men | 0.75 to 0.95 | 1.04 to 1.12 |
   | Aliens | Start from 1 and 1 | Start from 1 and 1 |

4. Carve only shallow eye planes and add a small nose. Keep the jaw untouched.
5. Place the features by height above the chin: mouth .18, nose tip .26, eyes .37 (big anime eyes) to .45.
6. Make the neck at least a third of the head's width.
7. Sit hair on a smooth scalp shape, not on an offset of the head, or it turns into a flat hat.
8. Make people different with eyes, brows, lips, freckles, hair and expression. Not with a new chin.

## The numbers
Fractions of head height, measured from the chin tip up. Half-width is seen from the front.

| Height | 0 | .02 | .05 | .09 | .13 | .16 | .20 | .27 | .35 | .42 | .49 | .56 | .67 | .82 | .93 | 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Half-width | 0 | .055 | .13 | .19 | .23 | .27 | .28 | .31 | .32 | .34 | .36 | .37 | .37 | .33 | .24 | 0 |

- The corner of the jaw is at about .16, level with the mouth.
- From the side, the chin sits about .09 behind the forehead, slightly behind the lips. The jaw underside runs back almost flat, then turns up to the ear.
- The head is about .83 deep, front to back.

## Check before showing the owner
1. Add the character to `HEADS` in `Tools/shared/check_chin.py` and run it. Women must average under 1% off the sheet.
2. Look at the plain gray head from the front, three-quarter, side, above and below. A side view catches knobs that the front hides.
3. Put her next to the other women. Same chin, different person.
4. Test her in the game and take a screenshot.
