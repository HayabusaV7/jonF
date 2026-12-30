---
name: female-body
description: Build, change or randomize a Jon F woman's body from the approved base. Use for every new woman, crowd or body style, and for changes to height, build, muscle, softness or glowing marks.
---

# Female body

The owner approved this base on 2026-12-29: a petite grown woman, 1.57 m tall and 6.5 heads tall. Every other body is this one with its dials turned, so all women share one skeleton, one set of part names and one clothing system.

## Never
- Sculpt a body from scratch, or stretch a finished mesh. Turn a dial and rebuild.
- Go under 6 heads tall or 1.50 m, or lose the adult waist, hips and bust. The tool blocks this (SAFE-1). Do not widen those limits.
- Show a body without underwear, even in gray (SAFE-2).
- Change the base numbers to suit one character. Use that character's own dials.

## Pick a body
All commands run in `Tools/female`.

| You want | Set `JONF_BODY` to |
|---|---|
| The approved base | nothing |
| A body type as designed | `petite`, `athletic`, `curvy`, `tall`, `strong`, `soft`, `slim`, `leggy`, `hourglass`, `pear` or `lean` |
| A random woman of one type | `curvy:12` |
| A random woman of any type | `any:12` |
| One exact woman | `her.json`, such as `{"type":"tall","seed":3,"bust":1.05,"muscle":0.4}` |

The number after the colon is the seed. The same seed always gives the same woman, so save the seed instead of the mesh. In a JSON file, `spread` sets how wild the roll is: 0 none, 1 normal, 2 wild. Dials you write by hand always win.

`python body_shape.py any:12` prints her dials.

## Dials
`height` `heads` `legs` `shoulders` `ribs` `waist` `hips` `glutes` `glute_drop` `glute_width` `glute_out` `glute_top` `bust` `bust_drop` `bust_spread` `bust_top` `bust_out` `thighs` `calves` `arms` `belly` `muscle` `point` (chin) `full` (cheeks)

1.0 means the same as the base. `belly`, `muscle`, `bust_drop`, `bust_spread`, `bust_top`, `glute_drop`, `glute_width` and `glute_top` run from 0 to 1. `Docs/BODY_GUIDE.md` lists the named bust and backside sizes and shapes. Limits and random spread are in `DIALS` in `body_shape.py`.

## Steps
1. Choose a type or seed that fits who she is and what she does. A smith is `strong`, a scout is `athletic`.
2. `JONF_BODY=... python export_base.py` writes her body as separate labeled parts with a skeleton.
3. `python lineup.py out.png petite curvy:3 any:7` renders a plain gray line-up. Look at front, three-quarter and back. `python lineup.py --sheet out.png` makes the labeled sheet of every type.
4. Build her head with the `head-and-chin` skill. Give her a different face, hair and outfit, not a different chin.
5. Dress her. Cut clothes from the body functions (`d_trunk`, `d_arm`, `d_leg`), never from fixed sizes, and they follow every body. `Tools/brawler` shows how.
6. Record her type, seed and dials in `Data/assets.csv`.

## Crowds
Use `any:1`, `any:2` and so on, one seed per person. Save the type and seed that `body_shape.py` prints. Mix hair, skin and outfits too. For a guild or tribe, use one type with `spread` 1 to 1.5.

## Room to grow
- **New body type:** add a line to `TYPES`. List only what differs from the base. This changes who `any:12` is, so record people as `type:seed`. Those never change.
- **New dial:** add it at the end of `DIALS` with a default that changes nothing, so saved seeds keep the rest of their body, then use it in `female_base.py`.
- **Glowing marks, enchantments, tattoos, scales:** add a function to `LAYERS`, then set `JONF_LAYERS=Enchant_Arms,Enchant_Collar`. Each layer is its own mesh, so the game can light it, hide it or slice it. The two built in are examples, not final art.
- **Horns, tails, extra ears:** separate parts with their own bones. See `Tools/brawler/body.py`.
- **Men:** they need their own base. Do not turn this one into a man.

## Check before showing the owner
1. `python check_body.py`: the base still matches the reference sheets.
2. `python check_shapes.py`: random bodies of every type pass. It also tries every backside size, the ends of its shape dials and the soft weights. Run it after any change to `DIALS`, `TYPES` or `female_base.py`.
3. `python ../shared/check_chin.py`: chins still match.
4. Look at her in a crouch and a jump. Nothing pokes through.
5. For hips and legs, run `python ../slicing/pose_sheet.py hips out.png` and look at the back, three-quarter back and side.
