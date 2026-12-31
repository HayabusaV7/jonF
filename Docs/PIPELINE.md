# Pipeline: labels, layers and files

## Labels (PRP-1)
`Type_Name_Part_Variant`, in English, with no spaces. Example: `SK_Jon_Torso_Flesh`, `SM_GuildHall_Window_01`.

| Prefix | Use | Prefix | Use |
|---|---|---|---|
| `SK_` | Skeletal mesh | `BP_` | Blueprint |
| `SM_` | Static mesh | `AN_` | Animation |
| `M_` / `MI_` | Material / instance | `AM_` | Montage |
| `T_` | Texture | `LS_` | Cutscene sequence |
| `NS_` | Niagara effect | `S_` | Sound |
| `PA_` | Physics asset | `L_` | Level |

Left and right end in `_L` and `_R`. Damage states end in `_D0` (intact), `_D1` (damaged), `_D2` (broken). `Tools/shared/damage.py` makes them for clothes. Bones inside a body start with `Bone_` and come from `Tools/shared/skeleton_parts.py`.
Every labeled asset also gets a row in `Data/assets.csv`.

## Character layers (CHR-1, CHR-2)
| Layer | Contents | Breaks to reveal |
|---|---|---|
| 0 Bones | Simple skeleton pieces, seen only in cuts | |
| 1 Flesh | Body, split at neck, shoulders, elbows, wrists, waist, hips, knees and ankles | Bones |
| 2 Underwear | Always present | |
| 3 Clothing | Shirt, trousers | Underwear |
| 4 Armor | Chest, shoulders, arms, legs, helmet | Clothing |
| 5 Hair and accessories | Swappable | |

### How each garment is worn (CHR-10)
Every clothing part in `<Name>_Parts` has `garment`, `role` and `on`. Every garment has a row in `layers`. `Tools/unreal/layer_data.py` fills them in from the part names.

| Field | Values |
|---|---|
| `garment` | The piece of clothing the part belongs to, such as `Top`. Empty for skin, hair and ears |
| `role` | `cloth`, `strap` (holds it up) or `ride` (small hard bit such as a buckle) |
| `on` | For a ride: number of the part it is fixed to |
| `stuff` | `cloth`, `leather` or `plate` (stays stiff) |
| `layer` | 0 underwear, 1 shirt, top, trousers, 2 apron, boots, gloves, 3 jacket, belt, 4 armor |
| `under` | The belt that presses it on |
| `clips` | Where a plate is fixed: `front`, `back`, `left`, `right` |

- All layers share one skeleton, so any outfit fits any body of that type.
- Meshes are closed (watertight), or slicing leaves holes.
- Seams between body parts share the same edge vertices and normals, so they do not show.
- Hide flesh fully covered by armor, to stop clipping and save performance.

## Weapon parts (WPN-6)
Separate meshes with their own pivots: `Body`, `Magazine`, `Slide` or `Bolt`, `Trigger`, `Hammer`, `Barrel`, `Sight`. Put sockets at `Muzzle`, `ShellEject`, `Magazine`, `Grip_R` and `Grip_L`. The magazine sits on the gun's socket, moves to the hand during a reload, then snaps back.

## Buildings (WLD-3, WLD-4)
- Work on a 100 cm grid with 10 cm steps for detail. Pivots go at the base corner, or at the hinge for doors.
- Walls, floors, roofs, stairs, doors, frames, windows, lights and furniture are separate meshes, grouped in a Blueprint or Level Instance.
- Each prop states what holds it up: `floor`, `wall`, `ceiling` or `prop:<label>`, in the `support` column.

## Blender to Unreal
1. Model in Blender in meters with scale applied. Collections match the layers above.
2. Save the source with modifiers live in `Blender/`.
3. Export a copy as FBX to `Exports/`, with modifiers applied on the copy only.
4. Import under `/Game/JonF/<Sector>/<Name>`. Check scale, normals, materials and collision.
5. Screenshot it beside the approved reference from the same angle.

## Bringing in outside scenes (CIN-3)
| Source | What to do |
|---|---|
| FBX, glTF, USD | Import directly, then retarget to our skeleton |
| Unity package or scene | Unpack it, take the FBX, textures and object positions, then rebuild materials and logic by hand. Unity scripts and shaders do not carry over |
| PNG or concept image | Use as reference or texture. The 3D is rebuilt, not extracted |
| `.blend` | Open in Blender and export through the steps above |

## Free characters and animations
The [OpenGame Game Character Database](https://github.com/opengamehq/game-character-database) has rigged characters and 168 animations, free to use in our game. Search it at `https://characters.opengame.io/v1/characters?q=<word>&style=anime`. Pick clearly adult characters. Never commit or share the files. Their clothing is fused on, so use them for townsfolk and as animation sources, not for characters that need damage states.

## What goes on GitHub
Rules, notes, databases, scripts, game code and small reference images. Blender files, exports, audio and the Unreal project stay on the owner's PC for now, because they are large and the repo is public. `.gitignore` enforces this.
