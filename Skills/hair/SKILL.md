---
name: hair
description: Build, change or fix a Jon F character's hair in layered anime clumps. Use for every new character, new hairstyle, bangs, ponytail, bun or braid, and any complaint that hair looks flat, stiff or like a helmet.
---

# Hair

Read `Docs/HAIR_GUIDE.md` first. The builder is `Tools/shared/hair.py`.

## Never
- Copy a hairstyle together with its colors and accessories from a known character. Change the cut, the color and the extras.
- Build hair as one solid piece. Every clump is its own closed, labeled mesh, so it can move, be swapped and be sliced.
- Skip the dark cap. Gaps will show skin.
- Give two characters the same style, seed and colors.

## Steps
1. Pick a style and a seed. The same seed always gives the same hair.

   | Style | Look |
   |---|---|
   | `shag` | Messy layers to the shoulders, side-swept bangs |
   | `crop` | Short and rough, ears half covered |
   | `bob` | Neat, straight bangs, tips tucked in |
   | `long` | Long and straight, bangs parted like a curtain |

2. Tune it: `HR.build("shag", 11, part=-22, length=.092, side=.070, volume=1.2)`. `part` moves the part line, `length` the back, `side` the side locks, `fringe` the bangs, `mess` how uneven it is.
3. Add extras if they fit her: `bun()`, `tail()` once for a ponytail or twice for twin tails, `braid()`.
4. Look at it in plain gray: `python hair_sheet.py out.png '[("shag",11,None,0),("shag",11,None,1)]'`. The last number colors the groups.
5. Give each group its bones: sides to `Jiggle_Side`, back and nape to `Jiggle_Back`, everything else to `Head`. `Tools/smith/smith.py` shows how.
6. Paint with `HR.paint((base, shine, dark, tip), ...)`.

## New style
Add a line to `STYLES`. For a new kind of bangs, add a list to `build()`. For horns or animal ears, place them with `HR.at(around, up)` and let the hair fall around them.

## Check before showing the owner
1. Front, three-quarter, side, back and from above. Look for holes at the crown and a bald line at the part.
2. Bangs may cross an eye, but both eyes must still read.
3. Make her jump and spin. Hair must not pass through the neck, shoulders or chest.
4. The build stops by itself if a clump cannot be sliced.
