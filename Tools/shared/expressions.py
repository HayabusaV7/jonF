"""Paints the faces of a character: same head, new eyelid, eye and mouth pictures. Her normal face is never touched.

python Tools/shared/expressions.py Tools/brawler
    writes Tools/brawler/faces/<Name>_Face.png, _Lids.png and _Iris.png, for the character sheet
python Tools/shared/expressions.py Tools/brawler --game out
    writes T_<Name>_Faces.png and <Name>_Face.json, for Unreal. export_fbx.py puts the .json into her parts list

No new shapes or bones are needed, only pictures. In the game the eyes and the mouth are picked separately, so she can blink while she is angry.
Every open pair of eyes also gets a half closed and a closed picture with the same brows, for blinking.

What a pair of eyes can set (all optional):
  brow   (height, extra height of her left brow, tilt). Tilt above 0 lifts the outer end (angry), below 0 drops it (sad)
  droop  how far the upper lid hangs, 0 to 1        low    how far the lower lid comes up, 0 to 1
  tilt   slants the upper lid: above 0 drops the inner corner (angry), below 0 drops the outer one (sad)
  wide   opens the eye, 1 is normal                 iris   size of the iris, 1 is normal
  shut   (kind, side): kind "blink" or "happy", side "both", "right" (her right eye) or "left"
Mouths: laugh, oh, grit, soft, frown, flat, or Own for her usual one.
Speech: with speech=True in her LOOK she gets the nine mouths of speech.py as well, and short sentences from "lines" in temper.json.

To add a mood: add its eyes to EYES if they are new, and a line to MOODS. No game code changes.
How she reacts is in ACTS. Tools/<name>/temper.json changes that for one character."""
import argparse, importlib, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import speech

EYES = {
    "Normal":     {},
    "Surprised":  dict(droop=0, wide=1.20, iris=.76, brow=(.0095, 0, .002)),
    "Angry":      dict(droop=.34, tilt=.34, low=.22, iris=.94, brow=(-.0110, 0, .0210)),
    "Sad":        dict(droop=.30, tilt=-.36, low=.12, brow=(.0085, 0, -.0170)),
    "Bored":      dict(droop=.52, low=.10, brow=(-.0035, 0, .002)),
    "Worried":    dict(droop=.04, tilt=-.16, iris=.88, brow=(.0100, 0, -.0130)),
    "Wary":       dict(droop=.40, tilt=.16, low=.34, brow=(-.0080, .0120, .0090)),
    "Happy":      dict(shut=("happy", "both"), brow=(.006, 0, .000)),
    "Wink":       dict(shut=("happy", "right"), brow=(.002, .004, .004)),
    "Pain":       dict(shut=("happy", "both"), brow=(-.0120, 0, .0190)),
    "Closed":     dict(shut=("blink", "both")),
}
MOUTHS = ("Own", "laugh", "oh", "grit", "soft", "frown", "flat")
MOODS = {                                                  # name: (eyes, mouth)
    "Calm": ("Normal", "Own"), "Smile": ("Normal", "soft"), "Happy": ("Happy", "laugh"), "Wink": ("Wink", "soft"), "Surprised": ("Surprised", "oh"),
    "Angry": ("Angry", "grit"), "Shout": ("Angry", "oh"), "Wary": ("Wary", "flat"), "Bored": ("Bored", "flat"), "Worried": ("Worried", "frown"),
    "Sad": ("Sad", "frown"), "Pain": ("Pain", "grit"), "Out": ("Closed", "flat"),
    "Yawn": ("Closed", "oh"), "Relaxed": ("Closed", "soft")}
ACTS = {                                                   # what happens: the moods that follow, each with its seconds
    "notice": [("Smile", 1.6)], "close": [("Wary", 1.6)], "swing": [("Surprised", .9)], "clothes": [("Surprised", .6), ("Angry", 3.2)],
    "touch": [("Surprised", .5), ("Wary", 1.8)], "ball": [("Surprised", .6), ("Wary", 1.6)], "ball_face": [("Pain", .7), ("Angry", 2.4)],
    "friend": [("Surprised", 1.2), ("Worried", 3.0)], "hop": [("Happy", 6.0)], "stretch": [("Out", 2.0), ("Smile", 2.4)], "bored": [("Bored", 3.5)],
    "back": [("Surprised", .7), ("Smile", 1.6)], "cut": [("Out", 0)]}
SHEET = {"Blink": ("Closed", None), "Happy": ("Happy", "laugh"), "Surprised": ("Surprised", "oh"), "Angry": ("Angry", "grit"), "Sad": ("Sad", "frown"),
         "Wink": ("Wink", "soft"), "Deadpan": ("Bored", "flat")}                                      # the names on the character sheet
SHEETS = ((2048, 1024), (2048, 2048), (4096, 2048), (4096, 4096))


def look(eyes, mouth=None, lid=0):
    """lid: 0 as it is, 1 half closed, 2 closed."""
    e = dict(EYES[eyes])
    if lid and "shut" not in e:
        if lid == 2:
            e["shut"] = ("blink", "both")
        else:
            e["droop"], e["low"] = .66, max(e.get("low", 0), .26)
            e["tilt"] = e.get("tilt", 0) * .4
            e["wide"] = 1
    if mouth and mouth != "Own":
        e["mouth"] = mouth
    return e


class Painter:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.name = self.folder.name
        sys.path.insert(0, str(self.folder))
        self.who = importlib.import_module(self.name)      # brawler.py or smith.py: loads her colors, nothing is built
        self.paint = importlib.import_module("paint")
        for mine, shared in (("MOOD_EYES", EYES), ("MOOD_SET", MOODS), ("MOOD_SHEET", SHEET)):       # a character may have moods drawn for her alone. Same names, other settings
            shared.update(getattr(self.who, mine, {}))
        model = np.load(self.folder / f"{self.name}.npz")
        for k, a in self.pictures({}).items():             # proof that the normal face did not change
            if not np.array_equal(a, model["T_" + k]):
                raise SystemExit(f"STOP: her normal {k} picture no longer matches {self.name}.npz")

    def pictures(self, e, white=False, wide=None):
        """wide: paint the same picture this many pixels wide, to fit one more column on the sheet."""
        F = self.paint.make_face(dict(self.who.LOOK, expr=e) if e else dict(self.who.LOOK))
        draw = lambda f: self.paint.image(self.paint.face_spec(f), *([] if wide is None else [wide]))
        P = {k: np.asarray(draw(f)) for k, f in zip(("Face", "Lids", "Iris"), F)}
        if white:                                          # the fourth channel of the skin picture says where the eye is open
            w = np.asarray(draw(lambda X, Y: np.repeat(F[0].white(X, Y)[..., None].astype(float), 3, 2)))[..., :1]
            P["Face"] = np.concatenate([P["Face"], w], 2)
        return P

    def for_sheet(self):
        from PIL import Image
        out = self.folder / "faces"
        out.mkdir(exist_ok=True)
        for n, (eyes, mouth) in SHEET.items():
            for k, a in self.pictures(look(eyes, mouth)).items():
                Image.fromarray(a).save(out / f"{n}_{k}.png", optimize=True)
        print(f"{self.who.LOOK['name']}: normal face unchanged, {len(SHEET)} extra faces in {out}")

    def for_game(self, out):
        """One sheet of equal cells: every skin picture, then the lids, then the irises. Mouths are skin pictures too."""
        from PIL import Image
        says = speech.NAMES if self.who.LOOK.get("speech") else ()
        eyes_ = sum(1 if "shut" in EYES[n] else 3 for n in EYES)
        total, (h, w), wide = 3 * eyes_ + len(MOUTHS) - 1 + len(says), self.pictures({})["Face"].shape[:2], None
        cells_ = lambda W_, H_, q: (W_ // q) * (H_ // h)
        big = SHEETS[-1]
        if cells_(*big, w) < total:                        # a few pixels less in width give one more column. The picture is painted again at that size, so nothing gets blurry
            wide = big[0] // (big[0] // w + 1)
            assert wide > .97 * w and cells_(*big, wide) >= total, "too many faces for one sheet"
        faces, lids, iris, eyes, mouths, says_ = [], [], [], {}, {}, {}
        for n in EYES:
            row = []
            for lid in range(1 if "shut" in EYES[n] else 3):
                P = self.pictures(look(n, None, lid), True, wide)
                row.append(len(faces))
                faces.append(P["Face"]), lids.append(P["Lids"]), iris.append(P["Iris"])
            eyes[n] = (row * 3)[:3] if len(row) == 1 else row
        for m in MOUTHS:
            if m == "Own":
                mouths[m] = 0
                continue
            mouths[m] = len(faces)
            faces.append(self.pictures(look("Normal", m), True, wide)["Face"])
        for m in says:
            says_[m] = len(faces)
            faces.append(self.pictures(look("Normal", "say_" + m), True, wide)["Face"])
        cells = faces + lids + iris
        h, w = cells[0].shape[:2]
        WIDE, HIGH = next((a, b) for a, b in SHEETS if -(-len(cells) // (a // w)) * h <= b)        # the smallest sheet they all fit on. Drawn faces need a bigger one
        cols = WIDE // w
        assert -(-len(cells) // cols) * h <= HIGH, "too many faces for one sheet"
        A = np.zeros((HIGH, WIDE, 4), np.uint8)
        for i, c in enumerate(cells):
            y, x = i // cols * h, i % cols * w
            A[y:y + h, x:x + w] = c
        P, name = self.paint, self.who.LOOK["name"]
        _, tall, _, y0 = P.FR
        up = lambda y: P.HC[1] + (y - P.HC0[1]) * P.HS      # from the head as sculpted to this head
        acts = dict(ACTS)
        f = self.folder / "temper.json"
        if f.exists():
            acts.update(json.loads(f.read_text(encoding="utf-8")))
        lines = acts.pop("lines", [])                       # short sentences she says, not an act
        for k, v in acts.items():
            for mood, _s in v:
                assert mood in MOODS, f"{k}: there is no mood {mood}"
        info = dict(cell=[w, h], columns=cols, sheet=[WIDE, HIGH], lids=len(faces), iris=len(faces) + len(lids), split=round(1 - (up((self.who.LOOK.get("fine") or {}).get("split", 1.6325)) - y0) / tall, 5),
                    size=[round(P.FR[0] * 100, 3), round(tall * 100, 3)], eye=[round(P.EX * 100, 3), round(float(up(P.ey0)) * 100, 3)],
                    reach=[round(1.05 * P.HS, 3), round(.62 * P.HS, 3)], eyes=eyes, mouths=mouths, moods={k: list(v) for k, v in MOODS.items()}, acts=acts)
        if says:
            assert 2 <= len(lines) <= 4 and all(len(s.split()) <= 9 for s in lines), "lines in temper.json: 2 to 4 sentences of at most 9 words"
            info.update(speech=says_, lines=lines)
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        Image.fromarray(A).save(out / f"T_{name}_Faces.png", optimize=True)
        (out / f"{name}_Face.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"{name}: {len(cells)} pictures, {len(MOODS)} moods in T_{name}_Faces.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--game")
    a = ap.parse_args()
    p = Painter(a.folder)
    p.for_game(a.game) if a.game else p.for_sheet()
