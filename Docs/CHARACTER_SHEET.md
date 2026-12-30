# Character sheet

Every finished character has one poster that shows how she was built, how well she matches her reference and what is still wrong (ART-12). The owner sent two examples on 2026-12-29. They are other people's work, so they are not in this repo. We use the method only.

**This applies to every character, whatever made it:** Blender, our Python sculpts, ForgeGUI, Astra, a bought model or a generated one. A model without a sheet is not finished.

Finished examples: Brawler and Smith. Make one with `Tools/shared/model_sheet.py`. Step by step: `Skills/character-sheet/SKILL.md`.

## Order of work
1. **Gather every reference first:** front, side, back, the pose, and a turning video if there is one. Missing one means redoing work later.
2. **Head first, bare, with the face.** Match it before any hair goes on.
3. **Then hair, then clothes.** Hair is smooth surfaces with curved locks on top, not bumps.
4. **Match the side and back as well as the front.** Matching only the front makes a boxy side.
5. **Measure, do not judge by eye.** Lay the model over the drawing and read the overlap, 0 to 1.
6. **Save a version after every change,** always with the same camera and pose, and one line on what changed.
7. **List what is still different.** Every sheet has that list, also when the model looks good.

## When it does not match
- Check the pose before the shape. A wrong lean looks like a wrong body.
- Put her next to another of our characters at the same angle.
- Do not judge thickness only from the standing pose. Look again when she moves.
- One shape must work from every angle. Never bend the model for one camera.
- Curled or swinging hair in a pose may need its own shapes. Turning bones is not always enough.

## What every sheet shows
| Section | What must be there |
|---|---|
| Header | Name, one line on who she is, and real counts: versions, triangles, bones, parts, expressions |
| Reference | What she is matched to: front, side and body. If the drawings are not ours, show our measurements instead |
| Assembly | Bare head with face, head with hair, all parts on, wireframe, bones |
| Finished | The finished pose, large |
| Versions | Every version from one camera: head, full pose, what changed, measured numbers |
| What was fixed | Reference or old on the left, new on the right, with numbers. Red is only the drawing, blue is only the model |
| Eight angles | The finished model, turned 45 degrees at a time |
| Expressions | Only faces that exist today, plus a line on what is not built |
| What worked, what went wrong | Lessons that help the next character |
| Still different or not done | Known faults, in plain words |

## Checklist
- [ ] References for front, side, back and pose were gathered before building
- [ ] The bare head passes `Tools/shared/check_chin.py`
- [ ] Side and back were checked, not only the front
- [ ] Every number is measured or comes from our files
- [ ] Every version uses the same camera and pose
- [ ] A missing section says it is missing
- [ ] No reference drawing by another artist is on the sheet or in the repo
- [ ] She is an adult, at least 6 heads tall, and clothed or in underwear at the least (SAFE-1, SAFE-2)
- [ ] The text can be read on a phone
- [ ] For a model from another builder: where it came from and its license are written down

## Files
| File | Use |
|---|---|
| `Tools/shared/model_sheet.py` | Makes the poster, saves versions, compares pictures, takes models from other builders |
| `Tools/shared/sheet_measure.py` | Jaw, height in heads, overlaps, soft weights |
| `Tools/shared/sheet_tiles.py` | The pictures and cameras |
| `Tools/shared/expressions.py` | Paints extra faces |
| `Tools/<name>/versions.json` | Text and measured history of one character |
| `Tools/<name>/versions/`, `Tools/<name>/faces/` | Small pictures of each version, and her extra faces |
