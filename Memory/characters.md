# Characters memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-28: Signature look is smooth rounded body against faceted hair, hands and armor.
- 2026-12-28: Strong pixels = 5 mm per painted pixel on the body and about 4 mm on the face. At 5 mm the eyes get hard to read.
- 2026-12-28: Dither brightness only. Dithering each color channel puts pink and green speckles on skin.
- 2026-12-28: Clothing generated as an offset of the body surface stays clear of it. Shorts needed extra room at the hips.
- 2026-12-29: Sculpt bodies as blended shapes (`Tools/girl/sculpt.py`), then cut clothing from the same surface. Nothing pokes through.
- 2026-12-29: Ease face normals toward a ball shape, or cel shading makes ugly nose and cheek shadows.
- 2026-12-29: A resting A-pose on standard joint directions lets her play any OpenGame clip directly.
- 2026-12-29: Not done on SK_Girl: finger poses, face shapes for speech, D1 and D2 damage states, slicing.
- 2026-12-29: Anime face that still reads adult: tight V chin, eyes wider than tall with lifted outer corners, heavy lashes, visible brows, real lips. Round eyes, full cheeks and a tiny mouth read too young.
- 2026-12-29: Check the face from the side. Fill nose to chin with one straight shape or the mouth sinks in.
- 2026-12-29: Judge skin match in the game, not in Blender. The face material needs its own tint in `toon.ts`.
- 2026-12-29: `qa_check` found tiny bad triangles on SK_Girl's vest (221) and head (2), and hands made of separate triangles. Fix these before finger poses and damage states.
- 2026-12-29: What fixed the look: about five heads tall instead of seven, one big readable shape (ears), chunky boots and cuffs, few large hair locks, warm hair shadows, and a different attitude per pose.
- 2026-12-29: Decide arm or torso weights by comparing distance to each shape, not by position. Position rules stretch cloth at the armpits.
- 2026-12-29: Always test hair, armpits and knees in a jump. Problems hidden in a still show at once.
- 2026-12-29: The mouse-eared reference resembles Nazrin from Touhou. Take the energy and proportions only, never her colors, pendant or outfit.
- 2026-12-29: Feminine chin: run the cheeks straight into one small point. A separate chin shape makes a knob. Check front, three-quarter and side in plain gray.
- 2026-12-29: Always render the plain gray body before dressing it. It showed rippled legs, a hip shelf and stub feet that clothes had hidden. Underwear stays on in every check.
- 2026-12-29: When the owner sends a drawing to follow, measure its outline and build from the numbers. Guessing took four tries on the chin.
- 2026-12-29: Approved chin is now on all four women. Hair caps need a smooth scalp shape; offsetting the measured head makes a flat hat.
- 2026-12-29: Build limbs and torso as stacked measured cross-sections. Fade one part out where the next takes over, or joins get ledges.
- 2026-12-29: The mouse women are about 5 heads tall and the orange-haired adventurer about 7. Move them onto the new base once the owner approves it.
- 2026-12-29: The Brawler is on the new base (`Tools/brawler`). Thief, Ranger and the orange-haired adventurer are not yet.
- 2026-12-29: When cloth shows skin or underwear in a crouch, give every layer the same bone weights there. Changing only the cloth moves the hole.
- 2026-12-29: Front-projected skin paint also lands on the back. Give back-facing triangles their own half of the texture.
- 2026-12-29: Check where straps, tails and boots end. Close-ups found straps that stopped mid-chest and toes through the soles.
- 2026-12-29: New bodies come from dials and seeds in `Tools/female/body_shape.py`. Save the seed, not the mesh.
- 2026-12-29: Random dials need one shared "build" value, or the parts look like they belong to different people.
- 2026-12-29: Never use fixed sizes in an outfit. Fixed sleeve and choker sizes were the only things that broke on the strong body.
- 2026-12-29: Slicing: treat all skin cut from one body as one surface, or the pieces tear along part borders.
- 2026-12-29: Blender's box collision ignores where the mesh sits. Use a convex hull for the floor, and measure that pieces touch it.
- 2026-12-29: Hair reads best as groups in order: cap, nape, back, sides, crown, bangs, then a few loose strands. More than ten loose strands looks like straw.
- 2026-12-29: The orange-haired adventurer's top, underwear and vest trim have small holes of their own. Fix them when she moves to the new base.
- 2026-12-29: Test slicing with random cuts, not chosen ones. Chosen cuts passed while flat-sided props still had hairline cracks.
