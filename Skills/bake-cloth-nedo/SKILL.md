---
name: bake-cloth-nedo
description: Simulate layered cloth, or soft flesh under clothes, with the Nedo neural solver on the owner's graphics card, and bake the result into a clip. Use for cutscenes, capes, skirts, dresses and for checking how our live cloth should look. Not for live play.
---

# Bake cloth with Nedo

[Nedo](https://zhoujingyu.com/nedo/) (Neural Deformable Optimizer, Apache 2.0) works out cloth and soft solids far more exactly than a game can live. The owner asked for it on 2026-12-29.

| Good for | Not for |
|---|---|
| Cutscenes, capes, skirts, layered dresses | Cloth during play. That is `JfDrape` in the game |
| Soft flesh pressed by clothes (`deformable_body`) | Cutting. That is `JfCutter` |
| A trusted reference to tune our live cloth and jiggle against | Computers without an NVIDIA card |

## Where it is
`E:\Game Dev\Tools\Nedo` on the owner's PC: `nedo-main` (the code), `env` (its own Python), `cache`. It touches nothing else.

## Run it
From `nedo-main`, with `WARP_CACHE_PATH=E:\Game Dev\Tools\Nedo\cache` and `PYTHONNOUSERSITE=1`:

    ..\env\Scripts\python.exe -m examples.two_blocks --cycles 24 --iterations 15
    ..\env\Scripts\python.exe infer.py --config <scene.yaml> --weights checkpoints\2026-12-05.pt --output outputs\<name>
    "E:\Game Dev\blender.exe" -b -P render_blender.py -- outputs\<name>

The last line makes a `.blend` with the motion in it. Close Unreal first: both want the 8 GB of graphics memory.

## A scene of our own
`infer.py` reads a folder with two files:
- `garment.npz`: `rest`, `cloth_positions`, the triangles, `component_id` (one number per layer), and optional stitches and attachments
- `body.npz`: the body's points for every frame, its triangles, and the times

Look at `Scene.from_dir` in `nedo/scene.py` for the exact names. Units are meters and seconds. Use the outer shell of a garment as one sheet, not our closed thick mesh.

## Known limits
- Triton, a library it uses for speed, has no official Windows version. A small stand-in folder `triton` makes it use its own plain PyTorch path. The result is the same, only slower. `nedo/nn/fused.py` has one changed line, marked with a comment.
- The example scenes in its README need a separate download that is not installed.
- **Not built yet:** the exporter from our characters to `garment.npz` and `body.npz`, and the way back into an Unreal clip.
