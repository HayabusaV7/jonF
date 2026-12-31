# Head and chin guide

The owner's reference sheet sets the head, jaw and chin for **every** character, new and old (ART-9). The sheet is another artist's work (@bktb_trs), so it is not in this repo. The owner's copy is at `Blender/References/chin_reference.png` on the PC. We use its proportions only.

## Use this, do not eyeball it
`Tools/shared/anime_head.py` holds the measured outline. `Head(chin_y, H, z0, point, full)` returns the head shape for any size.

| Setting | Use |
|---|---|
| `point` | 1 is the sheet. Higher is sharper, lower is softer |
| `full` | 1 is the sheet. Higher is fuller cheeks and a wider jaw |

**Women stay close together:** `point` 1.0 to 1.15 and `full` 0.97 to 1.04, so all female chins match. Men start from the same shape with `point` 0.75 to 0.95 and `full` 1.04 to 1.12. Never invent a new chin. Scout and Brawler are exceptions: they were rebuilt from their own drawings, so each has her own outline (`OUTLINES["scout"]`, `OUTLINES["brawler"]`), and `check_chin.py` measures them against that. Step by step: `Skills/head-and-chin/SKILL.md`.

## The shape, as fractions of head height above the chin tip
| Height | Half-width | What it is |
|---|---|---|
| 0 | 0 | Chin tip, small and slightly rounded |
| .05 | .13 | Chin opens quickly |
| .16 | .27 | **Corner of the jaw, level with the mouth.** Above it the cheeks stay full |
| .31 | .32 | Cheek |
| .45 | .35 | Eye line on the sheet |
| .56 to .67 | .37 | Widest point |

- Mouth at .18, nose tip at .26. Eyes at .45 on the sheet; big-eyed characters may lower them to about .37.
- Side view: the forehead is furthest forward, then a dip at the eyes, a small nose, soft lips, and a chin set slightly behind the lips. The jaw underside runs back almost flat, then turns up to the ear.
- The neck is about a third of the head's width or more. A thinner neck makes a lollipop.

## Common mistakes
- Cheeks that cut in a straight line from the eyes to the chin. They must stay full down to the mouth.
- A chin built as its own ball or knob.
- Too little room between the eyes and the chin. It makes adults look like children.

## Check before showing the owner
1. Render the plain head at the sheet's 25 angles. For the mouse woman, in `Tools/mouse`: `python variants.py 0`, then `python head_angles.py paint` (needs `pip install bpy`).
2. Compare front, three-quarter, side, from below and from above.
3. Run `python Tools/shared/check_chin.py`. Every head must average within 1% of the sheet, or of her own outline if the owner approved one.
