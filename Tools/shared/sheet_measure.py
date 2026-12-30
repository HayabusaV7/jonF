"""Numbers and outlines for character sheets. No Blender needed.
measure(npz)              triangles, parts, bones, height, heads tall, how far the jaw is from the chin guide
outline(npz, view, out)   her head over the guide: gray = both, red = only the guide, blue = only her. Returns the overlap
compare(a, b, out)        the same for any two pictures: a is the drawing, b is the model"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
RED, BLUE, BOTH, PAPER = (222, 58, 48), (42, 110, 214), (176, 184, 188), (255, 255, 255)


def load(npz):
    d = np.load(npz)
    meta = json.loads(bytes(d["meta"]).decode())
    return d, meta, {p["name"]: i for i, p in enumerate(meta["parts"])}


def lines(meta):
    """The head outline she is measured against: the shared guide, or her own when anime_head.OUTLINES has one with her name."""
    import anime_head as ah
    return {**dict(FRONT=ah.FRONT, FACE=ah.FACE, BACK=ah.BACK), **{k: a for k, a in ah.OUTLINES.get(meta["name"].lower(), {}).items() if k in ("FRONT", "FACE", "BACK")}}


def _slice(v, t, z):
    """Every point where the surface crosses height z."""
    a, out = v[t], []
    for p, q in ((0, 1), (1, 2), (2, 0)):
        A, B = a[:, p], a[:, q]
        k = (A[:, 2] - z) * (B[:, 2] - z) < 0
        out.append(A[k] + (B[k] - A[k]) * ((z - A[k, 2]) / (B[k, 2] - A[k, 2]))[:, None])
    return np.concatenate(out)


def head(npz):
    """Points, triangles, chin height, head height and the front of the forehead. The chin is where the face line jumps back to the neck."""
    d, _, ix = load(npz)
    v, t = d[f"{ix['Head_Flesh']}_v"].astype(float), d[f"{ix['Head_Flesh']}_t"]
    top = v[:, 2].max()

    def face_line(z):
        p = _slice(v, t, z)
        p = p[np.abs(p[:, 0]) < .012]
        return p[:, 1].min() if len(p) else 1.
    zs = np.arange(v[:, 2].min() + .003, top - .10, .001)
    line = np.array([face_line(z) for z in zs])
    chin = zs[np.argmax(line[:-4] - line[4:]) + 1]
    H = top - chin
    return v, t, chin, H, min(face_line(chin + u * H) for u in np.linspace(.50, .62, 13))


def measure(npz):
    import anime_head as ah
    d, meta, ix = load(npz)
    FRONT = lines(meta)["FRONT"]
    v, t, chin, H, _ = head(npz)
    miss = []
    for u in np.linspace(.03, .45, 40):                    # the same heights as check_chin.py
        p = _slice(v, t, chin + u * H)
        if u < .10:                                        # leave the neck out
            p = p[~((p[:, 1] > -.05 * H) & (np.abs(p[:, 0]) < (.13 if FRONT is ah.FRONT else .21) * H))]
        miss.append(abs(np.abs(p[:, 0]).max() / H - np.interp(u, *zip(*FRONT))) * 100 if len(p) else 0)
    n = len(meta["parts"])
    return dict(triangles=int(sum(len(d[f"{i}_t"]) for i in range(n))), parts=n, bones=len(meta["bones"]), height=round(float(v[:, 2].max()), 2),
                heads=round(float(v[:, 2].max() / H), 1), jaw_miss=round(float(np.mean(miss)), 2))


def soft_weight(npz, bone="Jiggle_Bust"):
    """How strongly the skin follows the soft bones at the softest point, 0 to 1."""
    d, meta, ix = load(npz)
    ids = [i for i, b in enumerate(meta["bones"]) if b[0].startswith(bone)]
    i = ix["Torso_Flesh"]
    return round(float(np.where(np.isin(d[f"{i}_wi"], ids), d[f"{i}_ww"], 0).sum(1).max()), 2)


def guide(view, n=200, own=None):
    """The guide outline as points (across, up) in head heights. Front: middle is 0. Side: 0 is the forehead, the back is positive."""
    import anime_head as ah
    ang = ah.ang
    FRONT, FACE, BACK = (own[k] for k in ("FRONT", "FACE", "BACK")) if own else (ah.FRONT, ah.FACE, ah.BACK)
    from scipy.interpolate import PchipInterpolator as Pc
    u = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    line = lambda T: Pc(ang(np.array([a for a, _ in T], float)), np.array([b for _, b in T], float))(ang(u))
    if view == "front":
        w = line(FRONT)
        return np.concatenate([np.stack([w, u], 1), np.stack([-w, u], 1)[::-1]])
    return np.concatenate([np.stack([line(FACE), u], 1), np.stack([line(BACK), u], 1)[::-1]])


def _overlay(a, b, path=None):
    both, one = (a & b).sum(), (a | b).sum()
    pic = np.full(a.shape + (3,), 255, np.uint8)
    pic[a & b], pic[a & ~b], pic[b & ~a] = BOTH, RED, BLUE
    if path:
        Image.fromarray(pic).save(path, optimize=True)
    return float(both / max(one, 1)), Image.fromarray(pic)


def outline(npz, view, path=None, px=360):
    """Front: from just above the chin tip to the top. Side: the face half only, because the neck hides the rest. The nose is not in the side guide."""
    v, t, chin, H, brow = head(npz)
    P = np.stack([v[:, 0] if view == "front" else v[:, 1] - brow, v[:, 2] - chin], 1) / H
    lo, hi = ((-.44, -.04), (.44, 1.04)) if view == "front" else ((-.09, -.04), (.30, 1.04))
    k, S = px / (hi[1] - lo[1]), 3
    size = (int((hi[0] - lo[0]) * k * S), px * S)
    flat = lambda p: [((x - lo[0]) * k * S, size[1] - (y - lo[1]) * k * S) for x, y in p]
    A, B = Image.new("1", size), Image.new("1", size)
    ImageDraw.Draw(A).polygon(flat(guide(view, own=lines(load(npz)[1]))), fill=1)
    d = ImageDraw.Draw(B)
    for f in P[t]:
        d.polygon(flat(f), fill=1)
    rows = size[1] - (np.array([.055, 1.0]) - lo[1]) * k * S
    a, b = np.array(A), np.array(B)
    a[int(rows[0]):] = b[int(rows[0]):] = False           # below this the neck covers the chin
    score, pic = _overlay(a, b)
    pic = pic.resize((size[0] // S, size[1] // S), Image.LANCZOS)
    if path:
        pic.save(path, optimize=True)
    return round(score, 3)


def shape_of(path):
    """The figure in a picture as a filled shape: from the see-through part, or from a plain background."""
    from scipy import ndimage as nd
    im = Image.open(path).convert("RGBA")
    if max(im.size) > 1600:
        im.thumbnail((1600, 1600))
    a = np.asarray(im).astype(int)
    if (a[..., 3] < 128).mean() > .02:
        m = a[..., 3] >= 128
    else:
        edge = np.concatenate([a[0, :, :3], a[-1, :, :3], a[:, 0, :3], a[:, -1, :3]])
        m = np.abs(a[..., :3] - np.median(edge, 0)).max(-1) > 28
    lab, n = nd.label(nd.binary_opening(m, iterations=1))
    if not n:
        raise SystemExit(f"{path}: no figure found. Use a plain or see-through background.")
    size = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
    m = np.isin(lab, 1 + np.where(size > size.max() * .02)[0])
    return nd.binary_fill_holes(m)


def compare(a, b, out=None, fit=True):
    """Overlap of two figures, 0 to 1 (shared area divided by total area). fit: same height, then the best small shift. Turn it off if both pictures come from one camera."""
    A, B = shape_of(a), shape_of(b)
    if fit:
        def crop(m):
            y, x = np.where(m)
            return m[y.min():y.max() + 1, x.min():x.max() + 1]
        A, B = crop(A), crop(B)
        h = 600
        size = lambda m: np.array(Image.fromarray(m).resize((max(1, round(m.shape[1] * h / m.shape[0])), h)))
        A, B = size(A), size(B)
        W = max(A.shape[1], B.shape[1]) + 160
        put = lambda m, dx, dy: np.pad(m, ((60 + dy, 60 - dy), ((W - m.shape[1]) // 2 + dx, W - m.shape[1] - (W - m.shape[1]) // 2 - dx)))
        A0 = put(A, 0, 0)
        best, step = (0, 0), 16
        while step:
            tries = [(best[0] + i * step, best[1] + j * step) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            tries = [(x, y) for x, y in tries if abs(x) <= 56 and abs(y) <= 56 and abs(x) <= (W - B.shape[1]) // 2]
            new = max(tries, key=lambda s: _overlay(A0, put(B, *s))[0])
            step = step if new != best else step // 2
            best = new
        A, B = A0, put(B, *best)
    elif A.shape != B.shape:
        raise SystemExit("The two pictures differ in size. Leave --same-camera out, or render them at one size.")
    score, _ = _overlay(A, B, out)
    return round(score, 3)
