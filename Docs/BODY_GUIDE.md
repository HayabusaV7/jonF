# Female body guide

Every woman starts from one base body, measured from the owner's reference sheets (ART-10). The sheets are other artists' work, so they are not in this repo. The owner's copies are in `Blender/References/` on the PC. We use proportions only.

**Who she is:** a petite grown woman. 1.57 m tall (about 5 ft 2) and 6.5 heads tall, like the adult figure on the owner's balance sheet.

## Which sheet gives what
| Sheet | Use |
|---|---|
| Weight and balance | Head count, leg shape, standing poses |
| Torso from nine angles | Shoulders, ribs, waist, hips |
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

## Making different women
- Turn the dials in `Tools/female/body_shape.py`: six body types, 16 dials and a seeded randomizer. The `female-body` skill explains how.
- Then change skin, face, hair and outfit.
- **Never go under 6 heads tall,** and always keep an adult waist, hips, bust and face. About 5 heads tall reads as a teenager, and that is not allowed in this game (SAFE-1).
- Build the head from `Docs/HEAD_GUIDE.md`.
- Underwear is always the last layer, also in plain gray checks.

## Files
| File | Use |
|---|---|
| `Tools/female/female_base.py` | Shape, skeleton and weights |
| `Tools/female/export_base.py` | Writes the separate labeled parts |
| `Tools/female/female_blender.py` | Builds her in Blender and holds the five balance stances |
| `Tools/female/body_shape.py` | Body types, dials, randomizer and extra layers |
| `Tools/female/check_shapes.py` | Rolls random women of every type and checks them |
| `Tools/female/lineup.py` | Renders a plain gray line-up |
| `Tools/female/check_body.py` | Compares her outline with the sheets. Must average under 0.5% of height |
| `Blender/Female_Base.blend` | Finished base and stances, on the owner's PC |

## Balance
The hip over the standing leg rises, the shoulders tilt the other way, and the head tilts back to level. Start every idle pose from one of the five stances.
