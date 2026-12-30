"""Makes the character sheet that every finished model must have (Docs/CHARACTER_SHEET.md, rule ART-12).

python Tools/shared/model_sheet.py sheet Tools/brawler out.png
    The poster of one of our characters. Reads her .npz, versions.json, versions/ and faces/.
python Tools/shared/model_sheet.py add Tools/brawler v9 --patch 0.1.14 --note "What changed"
    Saves a new version: the same pictures from the same camera, plus the measurements. Run it after every change.
    --npz other.npz uses an older file. --head-only keeps the body out of the pictures.
python Tools/shared/model_sheet.py foreign model.glb out.png --name "Guard" --line "Bought model" --info sheet.json
    The same poster for a .glb, .gltf, .fbx or .blend from any other builder. --front 180 turns a model that faces away.
    sheet.json may hold the same text as versions.json. What is missing is marked as missing.
python Tools/shared/model_sheet.py compare drawing.png model.png overlay.png
    How well a model fills a drawing: the overlap, 0 to 1. Gray = both, red = only the drawing, blue = only the model.
    Needs a plain or see-through background. Add --same-camera when both pictures come from one camera.

Needs bpy, numpy, scipy and Pillow. Inside Blender: blender -b -P model_sheet.py -- sheet ... Pictures are kept in --work and reused."""
import argparse, json, re, sys, tempfile
from datetime import date
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sheet_measure as sm

W, M, GAP = 2400, 70, 28
INK, SOFT, PAGE, CARD, BAND, LINE = "#17262b", "#55676d", "#eaf0ef", "#ffffff", "#d5e2e0", "#b9cac8"
SMALL, TEXT, BIG, HEAD = 34, 37, 46, 66                    # never smaller than SMALL: the sheet is read on a phone
FONTS = {"b": ("/usr/share/fonts/opentype/inter/Inter-Bold.otf", "segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
         "r": ("/usr/share/fonts/opentype/inter/Inter-Medium.otf", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")}
_fonts = {}


def font(size, kind="r"):
    if (size, kind) not in _fonts:
        for f in FONTS[kind]:
            try:
                _fonts[size, kind] = ImageFont.truetype(f, size)
                break
            except OSError:
                pass
        else:
            _fonts[size, kind] = ImageFont.load_default(size)
    return _fonts[size, kind]


def wrap(text, width, size, kind="r"):
    f, out = font(size, kind), []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split():
            if f.getlength(word) > width:
                print(f"WARNING: '{word}' is wider than its box")
            new = f"{line} {word}".strip()
            if line and f.getlength(new) > width:
                out.append(line)
                line = word
            else:
                line = new
        out.append(line)
    return out


def step(size):
    return round(size * 1.28)


class Page:
    def __init__(self, accent):
        self.im = Image.new("RGB", (W, 16000), PAGE)
        self.d = ImageDraw.Draw(self.im)
        self.accent = accent

    def text(self, x, y, text, width, size=TEXT, kind="r", color=INK, align="l"):
        """Wrapped text. Returns the y below it."""
        for line in wrap(text, width, size, kind):
            n = font(size, kind).getlength(line)
            self.d.text((x + (0 if align == "l" else (width - n) / 2 if align == "c" else width - n), y), line, font=font(size, kind), fill=color)
            y += step(size)
        return y

    def title(self, x, y, text, note="", width=W):
        self.d.text((x, y), text, font=font(HEAD, "b"), fill=INK)
        if note:
            n = font(HEAD, "b").getlength(text) + 26
            for i, line in enumerate(wrap(note, width - n, TEXT)):
                if i:
                    raise SystemExit(f"Heading note too long: {note}")
                self.d.text((x + n, y + HEAD * .43), line, font=font(TEXT), fill=SOFT)
        return y + step(HEAD) + 14

    def card(self, x, y, w, h, fill=CARD, r=18):
        self.d.rounded_rectangle((x, y, x + w, y + h), r, fill=fill)

    def picture(self, im, x, y, w, h, fill=CARD, cover=False, r=18):
        """Fits a picture in a box, whole and centered. cover: fills the box and cuts what sticks out."""
        self.card(x, y, w, h, fill, r)
        k = (max if cover else min)(w / im.width, h / im.height)
        if abs(k - 1) > .001:
            im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        im = im.convert("RGBA")
        if im.width > w or im.height > h:
            a, b = max(0, (im.width - w) // 2), max(0, (im.height - h) // 2)
            im = im.crop((a, b, a + min(im.width, w), b + min(im.height, h)))
        px, py = round(x + (w - im.width) / 2), round(y + (h - im.height) / 2)
        box = Image.new("L", self.im.size if False else (w, h), 0)
        ImageDraw.Draw(box).rounded_rectangle((0, 0, w, h), r, fill=255)
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.paste(im, (px - x, py - y))
        alpha = Image.fromarray(np.minimum(np.asarray(layer)[..., 3], np.asarray(box)))
        self.im.paste(layer.convert("RGB"), (x, y), alpha)

    def chip(self, x, y, text, new=False):
        """A small label on the lower left corner of a picture."""
        n = font(SMALL, "b").getlength(text)
        self.d.rounded_rectangle((x, y - 50, x + n + 28, y), 10, fill=self.accent if new else INK)
        self.d.text((x + 14, y - 46), text, font=font(SMALL, "b"), fill="#ffffff")

    def missing(self, x, y, w, h, text):
        self.d.rounded_rectangle((x, y, x + w, y + h), 18, outline=LINE, width=4)
        n = wrap(text, w - 50, TEXT)
        self.text(x + 25, y + (h - len(n) * step(TEXT)) / 2, text, w - 50, TEXT, "r", SOFT, "c")

    def save(self, y, path):
        self.im.crop((0, 0, W, int(y))).save(path, optimize=True)


# ------------------------------------------------------------------ drawings made from numbers
def head_guide(view, w, h, accent, own=None):
    """The chin guide as a drawing, with the heights that matter."""
    from anime_head import FRONT, FACE, BACK, MARKS, OUTLINES
    if own in OUTLINES:                                    # a head that follows her own drawings
        FRONT, FACE, BACK, MARKS = (OUTLINES[own][k] for k in ("FRONT", "FACE", "BACK", "MARKS"))
    S = 3
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = (h - 60) * S
    cx = (w * .50 if view == "front" else w * .06) * S
    at = lambda x, u: (cx + x * k, (h - 30) * S - u * k)
    d.polygon([at(*p) for p in sm.guide(view, own=dict(FRONT=FRONT, FACE=FACE, BACK=BACK))], fill="#dfe9e7", outline=INK, width=3 * S)
    pts = [(s * b, a) for a, b in FRONT for s in (1, -1)] if view == "front" else [(b, a) for T in (FACE, BACK) for a, b in T]
    for p in pts:
        x, y = at(*p)
        d.ellipse((x - 4 * S, y - 4 * S, x + 4 * S, y + 4 * S), fill=accent)
    if view == "front":
        for n, u in (("Eyes", MARKS["eyes"]), ("Nose", MARKS["nose_tip"]), ("Mouth", MARKS["mouth"]), ("Chin", 0)):
            r = np.interp(u, *zip(*FRONT))
            if u:
                d.line((at(-r, u), at(r, u)), fill=INK, width=2 * S)
            up = n != "Mouth"                              # nose and mouth are close together, so the mouth is named below its line
            d.text((cx if u else cx + 78 * S, at(0, u)[1] + (-7 if up else 7) * S * bool(u) + 6 * S * (not u)), f"{n} {u:.2f}".replace("0.", ".") if u else "Chin 0", font=font(30 * S, "b"), fill=INK, anchor="ms" if up else "mt")
    return im.resize((w, h), Image.LANCZOS)


def body_guide(npz, w, h, accent):
    """Her outline as flat shapes in a plain bodysuit, against a ruler of head heights."""
    d_, meta, ix = sm.load(npz)
    _, _, chin, H, _ = sm.head(npz)
    tall, S = chin + H, 3
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = (h - 40) * S / tall
    cx = w * .56 * S
    at = lambda x, z: (cx + x * k, (h - 20) * S - z * k)
    n = 0
    while n * H < tall - .02:                              # one line per head, counted from the top
        y = at(0, tall - n * H)[1]
        d.line((6 * S, y, (w - 6) * S, y), fill=LINE, width=2 * S)
        if (tall - n * H) * k > 40 * S:                    # no number on the last bit if it does not fit
            d.text((8 * S, y + 4 * S), str(n + 1), font=font(30 * S, "b"), fill=SOFT)
        n += 1
    d.line((6 * S, at(0, 0)[1], (w - 6) * S, at(0, 0)[1]), fill=INK, width=3 * S)
    flesh = [p for p in ix if p.endswith("_Flesh")]
    for part in sorted(flesh, key=lambda p: p.startswith(("Torso", "Leg_Thigh"))):
        v, t = d_[f"{ix[part]}_v"], d_[f"{ix[part]}_t"]
        suit = part.startswith(("Torso", "Leg_Thigh"))
        for f in v[t]:
            d.polygon([at(p[0], p[2]) for p in f], fill=accent if suit else "#8fa3a6")
    return im.resize((w, h), Image.LANCZOS)


def skeleton(im, bones, accent):
    """Joints and bones over a faded picture. Extra bones (hair, ears, tail) and soft bones get their own colors."""
    S = 2
    pale = Image.new("RGBA", im.size, (255, 255, 255, 0))
    a = np.asarray(im).astype(float)
    a[..., :3] = a[..., :3] * .22 + 255 * .78
    pale = Image.fromarray(a.astype(np.uint8)).resize((im.width * S, im.height * S), Image.LANCZOS)
    d = ImageDraw.Draw(pale)
    kind = lambda n: "soft" if re.search("Bust|Glute", n) else "extra" if n.startswith("Jiggle") else "body"
    col = {"body": "#17566a", "extra": "#e07a1f", "soft": "#c0267a"}
    for n, p, q in bones:
        c = col[kind(n)]
        thin = bool(re.search("Thumb|Index|Middle|Ring|Pinky", n))
        d.line([p[0] * S, p[1] * S, q[0] * S, q[1] * S], fill=c, width=(3 if thin else 8) * S // 2 + 1)
        r = (2.5 if thin else 7) * S
        d.ellipse((p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r), fill=c)
    return pale.resize(im.size, Image.LANCZOS), {k: sum(kind(n) == k for n, _, _ in bones) for k in col}, col


# ------------------------------------------------------------------ the poster
def poster(D, out):
    """D holds everything on the sheet. The same layout is used for our own and for foreign models."""
    P = Page(D["accent"])
    full = W - 2 * M
    # header
    P.d.rectangle((0, 0, W, 300), fill=D["dark"])
    P.d.rectangle((0, 300, W, 312), fill=D["accent"])
    P.d.text((M, 34), D["name"], font=font(124, "b"), fill="#ffffff")
    x = W - M
    for label, value in reversed(D["stats"]):
        n = max(font(78, "b").getlength(value), font(SMALL).getlength(label))
        x -= n
        P.d.text((x, 52), value, font=font(78, "b"), fill="#ffffff")
        P.d.text((x, 148), label, font=font(SMALL), fill="#c9dcda")
        x -= 54
    if M + font(124, "b").getlength(D["name"]) > x:
        print("WARNING: the name runs into the numbers")
    n = P.text(M, 200, D["line"], full, 40, "r", "#e4efee")
    if n > 300:
        print("WARNING: the line under the name is too long")
    y0 = y = 352
    # left: reference and assembly. right: finished pose
    LW = 1450
    RX, RW = M + LW + 40, full - LW - 40
    y = P.title(M, y, "Reference", D["reference_note"], LW)
    if D["reference"]:
        n = len(D["reference"])
        w = (LW - GAP * (n - 1)) // n
        low = y
        for i, (im, cap) in enumerate(D["reference"]):
            P.picture(im, M + i * (w + GAP), y, w, 480)
            low = max(low, P.text(M + i * (w + GAP), y + 492, cap, w, SMALL, "r", INK, "c"))
        y = low + 30
    else:
        P.missing(M, y, LW, 200, "No reference recorded. Gather front, side, back and pose before changing this model.")
        y += 240
    y = P.title(M, y, "Assembly", D["assembly_note"], LW)
    AH = 740
    head = [a for a in D["assembly"] if a["kind"] == "head"]
    body = [a for a in D["assembly"] if a["kind"] == "body"]
    hw = 400 if head else 0
    hh = (AH - 74) // 2
    for i, a in enumerate(head):
        yy = y + i * (hh + 74)
        P.picture(a["im"], M, yy, hw, hh, cover=True)
        P.text(M, yy + hh + 12, a["cap"], hw, SMALL, "b", INK, "c")
    bx = M + hw + (GAP if head else 0)
    w = (LW - (bx - M) - GAP * (len(body) - 1)) // len(body)
    low = y + AH + 12 + step(SMALL)
    for i, a in enumerate(body):
        P.picture(a["im"], bx + i * (w + GAP), y, w, AH)
        yy = P.text(bx + i * (w + GAP), y + AH + 12, a["cap"], w, SMALL, "b", INK, "c")
        for t, c in a.get("legend", []):
            yy = P.text(bx + i * (w + GAP), yy, t, w, SMALL, "b", c, "c")
        low = max(low, yy)
    yl = P.title(RX, y0, "Finished", D["finished_note"], RW)
    P.picture(D["hero"], RX, yl, RW, int(low - yl), D["tint"], cover=True)
    y = low + 50
    # versions
    V = D["versions"]
    cols = 4
    cw = (full - GAP * (cols - 1)) // cols
    if V:
        def cell(v, x, y, draw):
            if draw:
                P.d.text((x, y), v["id"], font=font(56, "b"), fill=P.accent if v is V[-1] else INK)
                P.d.text((x + font(56, "b").getlength(v["id"]) + 16, y + 20), v["when"], font=font(SMALL), fill=SOFT)
            y += 78
            h = 380
            if draw:
                if v.get("pose") is not None:
                    P.picture(v["head"], x, y, cw - 232, h, cover=True)
                    P.picture(v["pose"], x + cw - 216, y, 216, h)
                else:
                    P.picture(v["head"], x, y, cw, h, cover=True)
            y += h + 14
            for t, kind, c in ((v["change"], "r", INK), (v["numbers"], "b", P.accent if draw else INK)):
                if t:
                    y = P.text(x, y, t, cw, SMALL, kind, c) if draw else y + len(wrap(t, cw, SMALL, kind)) * step(SMALL)
            return y
        rows = [V[i:i + cols] for i in range(0, len(V), cols)]
        hs = [max(cell(v, 0, 0, False) for v in r) + 34 for r in rows]
        P.d.rectangle((0, y, W, y + step(HEAD) + 60 + sum(hs)), fill=BAND)
        y = P.title(M, y + 30, "Versions", D["versions_note"], full)
        for r, h in zip(rows, hs):
            for i, v in enumerate(r):
                cell(v, M + i * (cw + GAP), y, True)
            y += h
        y += 60
    else:
        y = P.title(M, y, "Versions")
        P.missing(M, y, full, 150, "No versions recorded yet. Save one after every change, always from the same camera.")
        y += 200
    # fixes
    y = P.title(M, y, "What was fixed", D["fixes_note"], full)
    F = D["fixes"]
    if F:
        cols = 3
        cw = (full - GAP * (cols - 1)) // cols
        for r in range(0, len(F), cols):
            row = F[r:r + cols]
            pad = 26
            iw = cw - 2 * pad
            top = max(len(wrap(f["title"], iw, BIG, "b")) * step(BIG) + len(wrap(f["line"], iw, SMALL)) * step(SMALL) for f in row) + pad
            nh = max(len(wrap(f["numbers"], iw, 40, "b")) * step(40) for f in row)
            ph = 400
            H = top + 14 + ph + 16 + nh + pad
            for i, f in enumerate(row):
                x = M + i * (cw + GAP)
                P.card(x, y, cw, H)
                yy = P.text(x + pad, y + pad - 6, f["title"], iw, BIG, "b")
                P.text(x + pad, yy, f["line"], iw, SMALL, "r", SOFT)
                n = len(f["pictures"])
                w = (iw - 12 * (n - 1)) // n
                for j, (im, lab) in enumerate(f["pictures"]):
                    px = x + pad + j * (w + 12)
                    P.picture(im, px, y + top + 14, w, ph, "#f3f7f6", cover=f.get("cover", False), r=10)
                    P.chip(px, y + top + 14 + ph, lab, j == n - 1)
                P.text(x + pad, y + top + 14 + ph + 16, f["numbers"], iw, 40, "b", P.accent)
            y += H + GAP
        y += 26
    else:
        P.missing(M, y, full, 150, "Nothing measured yet. Use the compare command on her reference pictures.")
        y += 200
    # angles
    y = P.title(M, y, "Eight angles", "One shape, turned 45 degrees at a time.", full)
    n = len(D["angles"])
    w = (full - 14 * (n - 1)) // n
    for i, (im, cap) in enumerate(D["angles"]):
        P.picture(im, M + i * (w + 14), y, w, 470)
        P.text(M + i * (w + 14), y + 482, cap, w, SMALL, "b", INK, "c")
    y += 482 + step(SMALL) + 44
    # expressions
    y = P.title(M, y, "Expressions", D["faces_note"], full)
    if D["faces"]:
        cols = 4
        w = (full - GAP * (cols - 1)) // cols
        for i, (im, cap) in enumerate(D["faces"]):
            x, yy = M + i % cols * (w + GAP), y + i // cols * (430 + 70)
            P.picture(im, x, yy, w, 430, D["tint"], cover=True)
            P.text(x, yy + 440, cap, w, TEXT, "b", INK, "c")
        y += -(-len(D["faces"]) // cols) * 500 + 6
    if D["faces_missing"]:
        y = P.text(M, y, D["faces_missing"], full, TEXT, "r", SOFT) + 10
    y += 34
    # lessons
    cw = (full - 50) // 2
    low = y
    for i, (t, L, c) in enumerate((("What worked", D["worked"], "#2f8a63"), ("What went wrong", D["wrong"], "#c8452f"))):
        x = M + i * (cw + 50)
        yy = P.title(x, y, t)
        for a, b in L or [("Nothing written down yet.", "")]:
            y1 = P.text(x + 30, yy, a, cw - 30, TEXT, "b")
            y1 = P.text(x + 30, y1, b, cw - 30, SMALL, "r", SOFT) if b else y1
            P.d.rounded_rectangle((x, yy + 4, x + 10, y1 - 2), 5, fill=c)
            yy = y1 + 24
        low = max(low, yy)
    y = low + 20
    left = D["left"] or ["Nobody has checked this yet."]
    rows = [wrap(t, full - 110, TEXT) for t in left]
    H = 40 + step(HEAD) + 14 + sum(len(r) * step(TEXT) + 12 for r in rows) + 20
    P.card(M, y, full, H, D["tint"])
    yy = P.title(M + 34, y + 28, "Still different or not done")
    for t in left:
        P.d.ellipse((M + 38, yy + 14, M + 54, yy + 30), fill=P.accent)
        yy = P.text(M + 74, yy, t, full - 110, TEXT) + 12
    y += H + 30
    y = P.text(M, y, D["foot"], full, SMALL, "r", SOFT) + 34
    P.save(y, out)
    print("DONE", out, (W, int(y)))


# ------------------------------------------------------------------ our own characters
def folder_of(path):
    f = Path(path).resolve()
    info = json.loads((f / "versions.json").read_text(encoding="utf-8")) if (f / "versions.json").exists() else {}
    return f, info


def small(im, path):
    """See-through picture with few colors, so versions stay small enough for the repo."""
    im.quantize(128, method=Image.Quantize.FASTOCTREE).save(path, optimize=True)


def cameras(T):
    """The cameras used for every version. Do not change them, or old and new pictures cannot be compared."""
    b = T.look_body()
    return {"head": (560, 500, T.look_head(1.0, .58), -30), "pose": (380, 670, b, -14), "side": (380, 670, b, -90),
            "chest": (420, 420, ((0, 0, T.tall * .75), 1.60 * T.tall, 85, .02), -50), "hips": (420, 520, ((0, 0, T.tall * .42), 1.95 * T.tall, 85, .02), -125)}


def add(a, work):
    from sheet_tiles import Ours
    f, info = folder_of(a.folder)
    npz = Path(a.npz) if a.npz else f / f"{f.name}.npz"
    T = Ours(npz, info.get("pose", f.name.title()), info.get("hip", 1), work / f.name)
    d = f / "versions"
    d.mkdir(exist_ok=True)
    for n, (w, h, look, turn) in cameras(T).items():
        if n == "head" or not a.head_only:
            small(T.shot(f"{a.id}_{n}", w, h, look, turn), d / f"{a.id}_{n}.png")
    m = sm.measure(npz)
    for v in ("front", "side"):
        m[f"overlap_{v}"] = sm.outline(npz, v, d / f"{a.id}_outline_{v}.png")
    for k in ("Bust", "Glute"):
        m[f"soft_{k.lower()}"] = sm.soft_weight(npz, "Jiggle_" + k)
    new = dict(id=a.id, patch=a.patch, date=a.date or date.today().isoformat(), change=a.note, measured=m)
    if a.head_only:
        new["head_only"] = a.head_only
    info["versions"] = [v for v in info.get("versions", []) if v["id"] != a.id] + [new]
    info["versions"].sort(key=lambda v: [int(n) for n in re.findall(r"\d+", v["id"])])
    (f / "versions.json").write_text(json.dumps(info, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(a.id, m)


def fill(text, info, f=None):
    """{v2.jaw_miss} in a sentence becomes the measured number of that version, and {overlay:v7:v8:hips} the overlap of two versions, so nobody types numbers by hand."""
    M_ = {v["id"]: v["measured"] for v in info.get("versions", [])}
    def number(m):
        x = M_[m[1]][m[2]]
        return f"{x:,}" if isinstance(x, int) else f"{x:.3f}" if m[2].startswith("overlap") else f"{x:.2f}" if m[2].startswith(("soft", "height", "off")) else f"{x:.1f}"
    text = re.sub(r"\{overlay:(v\d+):(v\d+):(\w+)\}", lambda m: f"{sm.compare(f / f'versions/{m[1]}_{m[3]}.png', f / f'versions/{m[2]}_{m[3]}.png', None, False):.3f}", text)
    return re.sub(r"\{(v\d+)\.(\w+)\}", number, text)


def texts(info):
    pair = lambda L: [(x, "") if isinstance(x, str) else (x[0], x[1]) for x in L]
    return dict(worked=pair(info.get("worked", [])), wrong=pair(info.get("wrong", [])), left=info.get("left", []), foot=info.get("foot", ""),
                accent=info.get("accent", "#1f7a78"), dark=info.get("dark", "#12333a"), tint=info.get("tint", "#d5e2e0"))


def heads_drawing(m, tallest, accent, w=330, h=400):
    """How many heads tall a version is: her height as a stack of heads, both drawn to one scale. Made from the numbers only."""
    S, k = 3, (h - 20) * 3 / tallest
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    H, base, left = m["height"] / m["heads"], (h - 10) * S, m["heads"]
    while left > .05:
        part, top = min(1, left), base - left * H * k      # the last one is only part of a head
        pts = [(w * S * .42 + x * H * k, top + (1 - u) * H * k) for x, u in sm.guide("front") if 1 - u <= part + .001]
        d.polygon(pts, fill=accent if left == m["heads"] else "#c9d6d4", outline=INK)
        left -= 1
    d.text((w * S * .68, base - m["height"] * k + 6 * S), f"{m['heads']:.1f}", font=font(52 * S, "b"), fill=INK)
    d.text((w * S * .68, base - m["height"] * k + 62 * S), "heads", font=font(30 * S, "b"), fill=INK)
    return im.resize((w, h), Image.LANCZOS)


def pictures(f, L, info=None):
    """Each is [file, label]. Instead of a file: "heads:v3" draws her head count, "overlay:v7:v8:hips" lays two versions over each other."""
    out = []
    for name, label in L:
        if name.startswith("heads:"):
            M_ = {v["id"]: v["measured"] for v in info["versions"]}
            im = heads_drawing(M_[name[6:]], max(m["height"] for m in M_.values()), info.get("accent", "#1f7a78"))
        elif name.startswith("overlay:"):
            _, a, b, view = name.split(":")
            with tempfile.TemporaryDirectory() as t:
                sm.compare(f / f"versions/{a}_{view}.png", f / f"versions/{b}_{view}.png", Path(t) / "o.png", False)
                im = Image.open(Path(t) / "o.png").convert("RGBA")
        else:
            im = Image.open(f / name).convert("RGBA")
        if "outline" in name or name.startswith("overlay:"):      # drop the white paper around it
            a = np.asarray(im).copy()
            a[(a[..., :3] > 250).all(-1), 3] = 0
            im = Image.fromarray(a)
        out.append((im, label))
    return out


def sheet(a, work):
    from sheet_tiles import Ours, VIEWS
    f, info = folder_of(a.folder)
    npz = f / f"{f.name}.npz"
    now = sm.measure(npz)
    V = info.get("versions", [])
    if not V or V[-1]["measured"]["triangles"] != now["triangles"] or V[-1]["measured"]["parts"] != now["parts"]:
        print("WARNING: the model changed since the last saved version. Run the add command first.")
    T = Ours(npz, info.get("pose", f.name.title()), info.get("hip", 1), work / f.name)
    D = texts(info)
    faces = sorted({p.name[:-9] for p in (f / "faces").glob("*_Face.png")}, key=lambda n: (["Blink", "Happy", "Surprised", "Angry", "Sad", "Wink", "Deadpan"] + [n]).index(n))
    hx, hy, hz = T.look_head(1.0, .58)[0]
    look = T.look_head(1.12, .52)
    shots = [(T.shot("face_Normal", 545, 430, look, -12), info.get("normal_face", "Normal"))]
    for n in faces:
        T.face({k: f / "faces" / f"{n}_{k}.png" for k in ("Face", "Lids", "Iris")})
        tag = "".join(str((f / "faces" / f"{n}_{k}.png").stat().st_mtime_ns) for k in ("Face", "Lids", "Iris"))
        shots.append((T.shot("face_" + n, 545, 430, look, -12, extra=tag), n))
    T.face()
    bare = T.group("Head_Flesh", "Eyelids", "Eye_", "Neck_Flesh", "Ear_L_Flesh", "Ear_R_Flesh")
    haired = bare + [n for n in T.group("Hair_", "Ear_", "Horn_", "Earring") if n not in bare]
    b, near = T.look_body(), T.look_body(1.18)
    BW, BH = 340, 740
    fl = T.look_body(.98)
    ghost = T.shot("full", BW * 2, BH * 2, fl, -28, posed=False)
    bones, count, col = skeleton(ghost, T.bones(BW * 2, BH * 2, fl, -28), D["accent"])
    plural = lambda n, t: f"{n} {t}"
    versions = []
    for v in V:
        pic = lambda n: Image.open(f / "versions" / f"{v['id']}_{n}.png").convert("RGBA")
        m = v["measured"]
        versions.append(dict(id=v["id"], when=f"patch {v['patch']}", change=v["change"] + (" " + v["head_only"] if v.get("head_only") else ""), head=pic("head"), pose=None if v.get("head_only") else pic("pose").crop((25, 45, 355, 625)),
                             numbers=f"Jaw {m['jaw_miss']:.1f}% off, {m['heads']:.1f} heads tall"))
    D.update(name=info["name"], line=info["line"],
             stats=[("Versions", str(len(V))), ("Triangles", f"{now['triangles']:,}"), ("Bones", str(now["bones"])), ("Parts", str(now["parts"])), ("Expressions", str(len(shots)))],
             reference_note=info.get("reference_note", "Our own measured guides."),
             reference=[(head_guide("front", 465, 480, D["accent"], f.name), "Head from the front, in head heights"), (head_guide("side", 465, 480, D["accent"], f.name), "Head from the side" + (", nose left out" if sm.lines(sm.load(npz)[1])["FACE"] is sm.lines({"name": ""})["FACE"] else "")),
                        (body_guide(npz, 465, 480, D["accent"]), f"Her body, one line per head: {now['heads']:.1f} heads, {now['height']:.2f} m")],
             assembly_note="Head first, then hair, then clothes.",
             assembly=[dict(kind="head", im=T.shot("bare", 800, 660, T.look_parts(bare, 800, 660), -30, bare, False), cap="1. Head only"),
                       dict(kind="head", im=T.shot("haired", 800, 660, T.look_parts(haired, 800, 660), -30, haired, False), cap="2. Hair added"),
                       dict(kind="body", im=ghost, cap="3. All parts on"),
                       dict(kind="body", im=T.shot("wire", BW * 2, BH * 2, fl, -28, posed=False, style="wire"), cap="Wireframe"),
                       dict(kind="body", im=bones, cap=f"{now['bones']} bones", legend=[(f"{count['body']} body", col["body"]), (f"{count['extra']} hair" + (", antennae" if any(n.startswith("Antenna") for n in T.names) else ", ears, tail" if any("Tail" in n for n in T.names) else ""), col["extra"]), (f"{count['soft']} soft", col["soft"])])],
             hero=T.shot("hero", 770, 1700, ((.0, 0, T.tall * .54), 2.95 * T.tall, 85, .0), -14, style="soft"), finished_note=V[-1]["id"] if V else "",
             versions=versions, versions_note=info.get("versions_note", "Same camera and same pose every time."),
             fixes=[dict(title=x["title"], line=fill(x["line"], info), numbers=fill(x["numbers"], info, f), pictures=pictures(f, x["pictures"], info), cover=x.get("cover", False)) for x in info.get("fixes", [])],
             fixes_note=info.get("fixes_note", "Old on the left, new on the right."),
             angles=[(T.shot("turn_" + n, 270, 470, near, t), n) for n, t in VIEWS],
             faces=shots, faces_note=info.get("faces_note", ""), faces_missing=info.get("faces_missing", ""))
    D["line"] = fill(D["line"], info)
    D["left"] = [fill(t, info) for t in D["left"]]
    D["worked"], D["wrong"] = ([(fill(x, info), fill(y, info)) for x, y in D[k]] for k in ("worked", "wrong"))
    poster(D, a.out)


# ------------------------------------------------------------------ models from other builders
def foreign(a, work):
    from sheet_tiles import Foreign, VIEWS
    info = json.loads(Path(a.info).read_text(encoding="utf-8")) if a.info else {}
    base = Path(a.info).resolve().parent if a.info else Path(".")
    T = Foreign(a.model, work / Path(a.model).stem)
    T.front = a.front
    c, D = T.count, texts(info)
    b, wide = T.look_body(1.05), T.look_body(1.0)
    faces = [(T.shot("face_Normal", 545, 430, T.look_head(1.05), -12), "Normal")] if T.keys else []
    for n in list(T.keys)[:7]:
        T.key(n)
        faces.append((T.shot("face_" + re.sub(r"\W", "_", n), 545, 430, T.look_head(1.05), -12, extra=n), n[:24]))
    T.key()
    body = [dict(kind="body", im=T.shot("full", 900, 1440, wide, -28), cap="All parts on"), dict(kind="body", im=T.shot("wire", 900, 1440, wide, -28, style="wire"), cap="Wireframe")]
    if T.rig:
        im, count, col = skeleton(body[0]["im"], T.bones(900, 1440, wide, -28, True), D["accent"])
        body.append(dict(kind="body", im=im, cap=f"{c['bones']} bones"))
    left = list(info.get("left", []))
    for ok, t in ((T.rig, "No bones: it cannot be posed yet."), (T.keys, "No expressions in the file."), (c["parts"] > 1, "One fused mesh. Every part must be separate and closed (CHR-1, CHR-3)."),
                  (info.get("versions"), "No version history."), (info.get("reference"), "No reference pictures recorded."), (info.get("source"), "Where it came from and its license are not written down (SUG-1, SUG-2).")):
        if not ok:
            left.append(t)
    D.update(name=a.name or info.get("name") or Path(a.model).stem, line=a.line or info.get("line", f"Model from another builder: {Path(a.model).name}"), left=left,
             stats=[("Versions", str(len(info.get("versions", [])) or "?")), ("Triangles", f"{c['triangles']:,}"), ("Bones", str(c["bones"])), ("Parts", str(c["parts"])), ("Expressions", str(len(T.keys)))],
             reference_note="", reference=pictures(base, info.get("reference", [])), assembly_note="" if T.rig else "No bones in this file.", assembly=body,
             hero=T.shot("hero", 770, 1500, ((0, 0, T.tall * .5), b[1], 85, 0), -14), finished_note="", versions_note="Same camera and same pose every time.",
             versions=[dict(id=v["id"], when=v.get("patch", v.get("date", "")), change=v["change"], head=Image.open(base / v["head"]), pose=Image.open(base / v["pose"]) if v.get("pose") else None, numbers=v.get("numbers", "")) for v in info.get("versions", [])],
             fixes=[dict(title=x["title"], line=x["line"], numbers=x["numbers"], pictures=pictures(base, x["pictures"]), cover=x.get("cover", False)) for x in info.get("fixes", [])],
             fixes_note="Old on the left, new on the right." if info.get("fixes") else "", angles=[(T.shot("turn_" + n, 270, 470, b, t), n) for n, t in VIEWS],
             faces=faces, faces_note="", faces_missing="" if faces else "Not built yet: this file has no face shapes." )
    poster(D, a.out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("sheet"); q.add_argument("folder"); q.add_argument("out")
    q = s.add_parser("add"); q.add_argument("folder"); q.add_argument("id"); q.add_argument("--patch", required=True); q.add_argument("--note", required=True); q.add_argument("--npz"); q.add_argument("--date"); q.add_argument("--head-only", metavar="REASON", default="")
    q = s.add_parser("foreign"); q.add_argument("model"); q.add_argument("out"); q.add_argument("--name"); q.add_argument("--line"); q.add_argument("--info"); q.add_argument("--front", type=float, default=0)
    q = s.add_parser("compare"); q.add_argument("drawing"); q.add_argument("model"); q.add_argument("out"); q.add_argument("--same-camera", action="store_true")
    for q in s.choices.values():
        q.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "jonf_sheets"))
    a = p.parse_args(argv)
    if a.cmd == "compare":
        print(f"overlap {sm.compare(a.drawing, a.model, a.out, not a.same_camera):.3f}   gray = both, red = only the drawing, blue = only the model   {a.out}")
    else:
        {"sheet": sheet, "add": add, "foreign": foreign}[a.cmd](a, Path(a.work))


if __name__ == "__main__":
    main()
