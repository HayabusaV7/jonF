# Art guide

Written from the six references the owner sent on 2026-12-28. The images are other people's work, so they are described here and not uploaded.

**The look in one line:** an early-2000s console anime character, rebuilt with modern lighting, soft bodies and physics.

## What the references share
| Feature | Do this |
|---|---|
| **Hair** | Big faceted chunks with sharp, pointed ends. A few large shapes, not strands. Painted highlight bands |
| **Head and chin** | Follow `Docs/HEAD_GUIDE.md` for every character. No exceptions without the owner |
| **Female body** | Start from the base in `Docs/BODY_GUIDE.md` |
| **Face** | Simple, flat planes with a small nose and mouth. The expression comes from the eyes and brows |
| **Eyes** | Large and high-contrast, with heavy dark lashes and a detailed iris. The strongest detail on the character |
| **Textures** | Hand-painted and low resolution, with visible pixels on eyes, lashes, blush, trim and fabric prints |
| **Outlines** | Dark edges around the figure and main shapes |
| **Hands** | Blocky, with simple mitten-like planes. Fingers only as detailed as the pose needs |
| **Body** | Smooth and rounded where hair and hands are faceted. This contrast is the signature of the style |
| **Clothing** | Chunky and layered: beanies, masks, chokers, belts, straps, cropped tops, arm warmers |
| **Accessories** | One bold shape that reads from far away: animal ears, antennae, a tail, a heavy helmet |
| **Mood** | Grungy and a little strange. Deadpan or mischievous faces, bright accents on dark clothing |
| **Backgrounds** | Darker, grittier and more realistic than the characters, so characters stand out |

## Where the detail goes
| Smooth and rounded | Faceted and simple |
|---|---|
| Chest, bust, waist, hips, backside, thighs, upper arms, stomach | Hands, feet, hair, armor, helmets, accessories |

## How to build it
- Turn off texture smoothing on the pixel-painted maps only. Keep normal and roughness maps smooth.
- Subdivision applies to the body. Hair, hands and armor use hard edges or a very light bevel, or the facets disappear.
- PBR still applies: skin, metal, cloth and leather must react differently to light, even with simple textures.
- Test outlines at gameplay distance. They must not shimmer when the camera moves.
- Every character must be recognizable as a solid black silhouette.

## Limits
- **Every character is an adult**, in age and in how they look: adult proportions, faces and build. The cute, large-eyed style never makes anyone look like a child or teenager. This is not optional in a game with breakable clothing and body physics.
- **Original characters only.** Two references show an existing anime character who is copyrighted and 14 years old. Take nothing from her design, likeness or costume. Only general technique applies, such as how chunky hair is modeled.
- **No real logos.** One reference has band logos on its shirts. Invent our own graphics.

## Still to decide with the owner
- Outlines on everything, or characters only?

## Decided
- **Pixels are strong to start** (owner, 2026-12-28).
