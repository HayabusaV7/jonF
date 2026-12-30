"""Paints the extra faces of a character: same head, new eyelid, eye and mouth pictures. Her normal face is never touched.
python Tools/shared/expressions.py Tools/brawler        writes Tools/brawler/faces/<Name>_Face.png, _Lids.png and _Iris.png

To show one, swap the three pictures on the Face, Lids and Iris materials. No new shapes or bones are needed.
What an expression can set (all optional):
  brow   (height, extra height of her left brow, tilt). Tilt above 0 lifts the outer end (angry), below 0 drops it (sad)
  droop  how far the upper lid hangs, 0 to 1        low    how far the lower lid comes up, 0 to 1
  tilt   slants the upper lid: above 0 drops the inner corner (angry), below 0 drops the outer one (sad)
  wide   opens the eye, 1 is normal                 iris   size of the iris, 1 is normal
  shut   (kind, side): kind "blink" or "happy", side "both", "right" (her right eye) or "left"
  mouth  laugh, oh, grit, soft, frown, flat. Leave it out to keep her own mouth"""
import importlib, sys
from pathlib import Path
import numpy as np

FACES = {
    "Blink":     dict(shut=("blink", "both")),
    "Happy":     dict(shut=("happy", "both"), brow=(.006, 0, .000), mouth="laugh"),
    "Surprised": dict(droop=0, wide=1.20, iris=.76, brow=(.0095, 0, .002), mouth="oh"),
    "Angry":     dict(droop=.34, tilt=.34, low=.22, iris=.94, brow=(-.0110, 0, .0210), mouth="grit"),
    "Sad":       dict(droop=.30, tilt=-.36, low=.12, brow=(.0085, 0, -.0170), mouth="frown"),
    "Wink":      dict(shut=("happy", "right"), brow=(.002, .004, .004), mouth="soft"),
    "Deadpan":   dict(droop=.52, low=.10, brow=(-.0035, 0, .002), mouth="flat"),
}


def main(folder):
    folder = Path(folder).resolve()
    name = folder.name
    sys.path.insert(0, str(folder))
    who = importlib.import_module(name)                    # brawler.py or smith.py: loads her colors, nothing is built
    paint = importlib.import_module("paint")

    def pictures(look):
        return {k: np.asarray(paint.image((f, paint.FR, .0020))) for k, f in zip(("Face", "Lids", "Iris"), paint.make_face(look))}

    model = np.load(folder / f"{name}.npz")
    for k, a in pictures(dict(who.LOOK)).items():          # proof that the normal face did not change
        if not np.array_equal(a, model["T_" + k]):
            raise SystemExit(f"STOP: her normal {k} picture no longer matches {name}.npz")
    out = folder / "faces"
    out.mkdir(exist_ok=True)
    from PIL import Image
    for n, e in FACES.items():
        for k, a in pictures(dict(who.LOOK, expr=e)).items():
            Image.fromarray(a).save(out / f"{n}_{k}.png", optimize=True)
    print(f"{who.LOOK['name']}: normal face unchanged, {len(FACES)} extra faces in {out}")


if __name__ == "__main__":
    main(sys.argv[1])
