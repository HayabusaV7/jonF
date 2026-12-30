---
name: "reference-to-model"
description: "Use to build or fix a Jon F character's body, face or hair so it matches a drawing: make reference sheets and a 360 video first, then fit the 3D model to them and measure how far off it is."
---

# Reference to model

The owner approved this method on 2026-12-30 with the Scout. Her body ended 0.35 cm from the drawing on average, her face 0.03 to 0.10 cm. Pictures first, then polygons, and a number that says when it is done.

## Never
- Start sculpting a part without its reference sheet.
- Say "looks close". Measure it and show the number.
- Ask an image tool for underwear or bare skin. Its filter blurs it, and a plain suit shows the same outline.
- Turn an image tool's safety filter off.
- Use anyone else's character. Every character is an original design and clearly an adult (SAFE-1 to SAFE-3). Other artists' pictures stay out of the repo and the game.
- Spend without the price and the owner's yes.

## 1. Make the references
Start from the **approved design sheet**. Make every other picture as an **edit of that sheet**, so it stays the same person. Text alone gives you a different one.

| Picture | Shows | Decides |
|---|---|---|
| Body sheet | 8 full-body angles, 45 degrees apart, in a plain skin-tight full-length suit, arms 30 degrees out | Outline of torso and limbs |
| Face sheet | 8 heads in a thin cap: 0, 25, 45, 65, 90, 135 degrees, from below, from above | Skull, profile, jaw, ears |
| Features sheet | Close-ups of eye (open, half, closed, side), nose, lips, ear, and 8 expressions | Painted face and moods |
| Hair sheet | 8 heads with hair: 0, 45, 90, 135, 180, 225, 270 degrees and from straight above. No hats, horns or antennae | Hair outline and flow |
| Lock map | An edit of the hair sheet: every lock in its own flat color, the same color in all views | Where each lock starts, runs and ends |
| 360 videos | One full turn: body, head in the cap, head with hair | The angles between the sheets |

**Settings that worked in Venice (December 2026, ask for the price again):**
- Sheets: `gpt-image-2-6-sunburst` for a new picture, `gpt-image-2-6-sunburst-edit` through `venice_image_multi_edit` for edits. 2K, high, 16:9, webp. About $0.15 to $0.17 each.
- Video: `minimax-h3-max-multi-angle`, 6 s, **480P**, $0.36. 768P costs more than the quote says and the file is too big to come back (limit 4 MB).
- Video camera: `camera_trajectory` with time 0, .25, .5, .75, 1 and azimuth 0, 90, 180, 270, 360. Elevation 0, distance 1.
- Pictures for edits and videos need a public link. Push them to a side branch of the repo and use the raw link with the commit id.

**Words that matter in the prompts:**
- "exactly this same adult woman, same face, same drawing style, same line weight"
- "identical scale, nothing overlapping, nothing cropped, no text, no labels, plain light background"
- "camera exactly at eye height, no perspective", then each view with its number and angle
- For 45 degrees: "far eye fully visible with a strip of cheek and temple beyond it"
- For hair: "clearly separate, large, tapered, overlapping locks. Every lock has a clear beginning, one smooth S-curve and one sharp tip"
- For the lock map: "keep every head in exactly the same place, only change the coloring, no shading, no strand lines, the same lock has the same color in all views"
- For video: "completely still like a statue, the hair does not move, the camera makes one steady 360-degree orbit"

Look at each picture before you use it. Check that all views show the same person and the same locks. A video often invents its own back view and blinks. If two references disagree, the sheet wins over the video, and the approved design sheet wins over all.

## 2. Set the finish line
Cut the outline out of the reference, scale it by body height or head height, and compare it with the model's outline at the same angle.

| Part | Average | Worst spot |
|---|---|---|
| Body, armpit to ankle | 0.5 cm | 1.3 cm |
| Head, forehead to chin | 0.3 cm | 0.7 cm |
| Eyes, brows, mouth: place and size | 2% of head height | |
| Hair outline | 0.5 cm | 1.2 cm |
| Middle line of each lock | 0.7 cm | |

## 3. Build in this order
1. **Body.** Fit widths and depths every 1% of the height. Smooth curves only, no corners. Lock it when it is inside the limit.
2. **Head.** Front, 45 degrees and side first. If the far eye falls off the face at 45 degrees, the eye area curves back too early: make it flatter and let the side of the face start at the outer end of the lashes.
3. **One neutral face.** Compare it at 0, 25, 45 and 90 degrees. Only then the other expressions.
4. **Hair.** Number the locks from the lock map. For each one, build a 3D middle line from two views, for example front and top. Give it a lens-shaped section, one S-curve and one tip that lifts off the head. Do **one big bang first**, compare it, then the front, the top, the middle and the nape. A few long locks look right. Many short ones look like a pinecone.
5. **Clothes last.** They are measured from the finished body.

Every lock, piece of clothing and armor stays its own closed, labeled mesh, so it can be cut (CHR-1, CHR-3, PRP-1).

## 4. Check it
- Put the reference row and the model row under each other, same scale, same angles.
- Draw the reference outline over the model and write the average and the worst spot into the picture.
- For hair, also render the model in the lock map colors next to the map.
- Compare 8 to 16 angles with the 360 video. It has no angle marks, so find the best fit and say that you did.
- Then do the no-clothes check (underwear on), the cut test, the bounce test and Unreal.
- Say what is not measured and what is still off.

## 5. Traps in Unreal
- Two sheets closer than 5 mm show ink through each other. Keep them apart, or turn ink off on the inner one.
- The head is painted before it gets its final size. Take eye heights from the finished mesh.
- Smooth characters need `"fine": true` in their parts list. It gives them smooth textures and quieter shadows.
