---
name: character-sheet
description: Make or update the character sheet that every finished Jon F character must have, and match a model to a drawing by measuring. Use for every new or changed character from any 3D tool (Blender, ForgeGUI, Astra, bought or generated models), and when the owner asks how a model was built or how close it is to its reference.
---

# Character sheet

Read `Docs/CHARACTER_SHEET.md` first. It has the order of work and the checklist. A model without a sheet is not finished (ART-12).

## Never
- Type a number by hand. Measure it, or quote one of our files.
- Put another artist's drawing on the sheet or in the repo. Show our measurements.
- Change the cameras in `model_sheet.py`. Old and new versions could no longer be compared.
- Show a face, angle or feature that does not exist. Write "Not built yet".
- Show a body under 6 heads tall. Use `--head-only` with the reason.

## While building
1. Gather all references first: front, side, back, pose.
2. Build the bare head and match it. Then hair, then clothes.
3. Compare a render with a drawing at the same angle, both on a plain background:
   `python Tools/shared/model_sheet.py compare drawing.png model.png overlay.png`
   Red is only the drawing, blue is only the model. If it does not match, check the pose before the shape.
4. Save a version after every change:
   `python Tools/shared/model_sheet.py add Tools/brawler v9 --patch 0.1.14 --note "What changed"`

## Making the sheet
1. For a new character, make `Tools/<name>/versions.json`. Copy the text part from `Tools/smith/versions.json` and start with `"versions": []`. `pose` is her name in `POSE` in `Tools/brawler/brawler_motion.py`, and `hip` is the side she leans to, 1 or -1.
2. Paint her faces: `python Tools/shared/expressions.py Tools/<name>`. It stops if her normal face would change.
3. `python Tools/shared/model_sheet.py sheet Tools/<name> out.png`
4. In the text, write `{v2.jaw_miss}` or `{overlay:v7:v8:hips}` where a number belongs. The tool fills it in.
5. In `fixes`, a picture can be a file, `heads:v3` (her head count) or `overlay:v7:v8:hips` (two versions over each other).

## A model from another builder
`python Tools/shared/model_sheet.py foreign model.glb out.png --name "Guard" --info sheet.json`

- Takes `.glb`, `.gltf`, `.fbx` and `.blend`. Add `--front 180` if she faces away.
- `sheet.json` may hold the same text as `versions.json`, plus `source` for where she came from and the license.
- The sheet lists what is missing: bones, faces, separate parts, references. Fix those or tell the owner.

## Check before showing the owner
1. Open the picture at full size and look at every section. No `WARNING` in the output.
2. Look at the back and side views closely. The first Smith sheet showed a fault in her trousers nobody had seen.
3. The list of what is still different is honest and up to date.
4. Send the picture, and say what is missing in one or two lines.

Needs `bpy`, `numpy`, `scipy` and `Pillow`. A full sheet takes a few minutes. Pictures are kept and reused, so a text change is quick.
