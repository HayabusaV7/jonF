# Mouse woman concepts

One adult, original character with one shared body, in three looks: Thief, Brawler, Ranger. Blender file on the owner's PC: `Blender/Mouse_Concepts.blend`.

1. `python variants.py` sculpts and paints all three into `mouse_1.npz` to `mouse_3.npz`. Needs numpy, scikit-image, fast-simplification and Pillow.
2. Blender builds, animates and renders them:
   `blender -b --factory-startup -P mouse_render.py -- <this folder> <blend to write> <output folder> still`
   Run it again with `video` for the physics clip.

| Change this | In |
|---|---|
| Body proportions, bones, weights | `body.py` |
| Ears, tail, hair | `kit.py` |
| Face, eyes, patterns | `paint.py` |
| Outfits and colors | `variants.py` |
| Bounce, stiffness, poses, hair blockers | `mouse_motion.py` (`SPRING`, `POSE`, `BLOCK`) |

Known problems: the Ranger's braid dips into her chest during jumps. Outfits have no damage states yet. Not in Clay yet.
