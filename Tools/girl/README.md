# Guild adventurer (SK_Girl)

`python paint_export.py` writes `SK_Girl.glb`. Copy it to `Clay/assets/characters/`.
Needs `numpy`, `scikit-image`, `fast-simplification` and `Pillow`.

| File | Edit it to change |
|---|---|
| `sculpt.py` | Body, head and hand shapes, joint positions |
| `build.py` | Rig weights, clothing layers, armor, hair, accessories |
| `paint_export.py` | Painted pixel textures, pixel size, export |

Clothing is cut from the body surface, so changing the body refits every layer.
`rest_axes.json` holds the joint directions of the standard humanoid rig. It is read from a downloaded character and stays on the owner's PC, next to these scripts.
