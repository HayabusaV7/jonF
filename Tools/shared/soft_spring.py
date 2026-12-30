"""One spring per soft part: chest left and right, backside left and right. The same sums as Unreal/Source/JonF/JfSoft.cpp. Change both or neither.
The rules come from OpenOPPAI by NyxYujin (MIT, see Docs/CREDITS.md): a damped spring in small steps, constant volume, bigger is slower, no wobble under a touch, smooth limits. The code is our own.
jelly.py moves every skin point and is for films. This moves four bones and is for the game.
  python soft_spring.py                                       measures landing, ball, held touch and 50 hits at every size and frame rate
  python soft_spring.py plot <out.png>                        the same as curves (needs matplotlib)
  python soft_spring.py clip <character.npz>                  her real hop, with live springs next to the movement baked in the clip (needs bpy)
  python soft_spring.py check <character.npz>                 pushes every part to its limit and measures the volume of her skin
  python soft_spring.py parts <character.npz> <_Parts.json>   writes her sizes into a parts list, without exporting her again"""
import json, math, os, sys
import numpy as np

# Keep these the same as FJfSoftTune in JfSoft.h. Lengths in cm, times in seconds
TUNE = dict(chest_speed=4.0, seat_speed=5.0, settle=.17, shake=.75, gravity=.50, side_soft=.64, out_stiff=1.7, chest_limit=3.2, seat_limit=1.9,
            stretch_limit=.16, sag=.35, slide=.35, give=.60, hold=.055, touch_speed=45., pair=.13, outward=.075, kick_limit=1.25, blur=.022, shake_limit=5000.)
MEDIUM = dict(bust=.80, glutes=.85)  # the dials of body_shape.py that count as size 1
BONES = ("Jiggle_Bust_L", "Jiggle_Bust_R", "Jiggle_Glute_L", "Jiggle_Glute_R")
UP = np.array([0, 0, 1.])


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def limit(v, most):
    """Shortens a vector smoothly, so it comes close to a limit and never passes it."""
    l = np.linalg.norm(v)
    return v if l < 1e-6 else v * (most * math.tanh(l / most) / l)


def turn_between(a, b):
    c, d = np.cross(a, b), a @ b
    k = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + k + k @ k / (1 + d)


def skin(D, M):
    """All skin as one closed surface: points in cm, triangles, weights per bone."""
    import jelly
    fl = [i for i, p in enumerate(M["parts"]) if p["name"].endswith("_Flesh")]
    at = np.cumsum([0] + [len(D[f"{i}_v"]) for i in fl])
    first, _, tri = jelly.weld(np.concatenate([D[f"{i}_v"] for i in fl]).astype(float), np.concatenate([D[f"{i}_t"] + a for i, a in zip(fl, at)]))
    ix, w = (np.concatenate([D[f"{i}_{k}"] for i in fl])[first] for k in ("wi", "ww"))
    W = np.zeros((len(first), len(M["bones"])))
    np.add.at(W, (np.arange(len(first))[:, None], ix), w.astype(float))
    return np.concatenate([D[f"{i}_v"] for i in fl])[first].astype(float) * 100, tri, W / W.sum(1, keepdims=True)


def volume(p, tri):
    return float(np.einsum("ij,ij->i", p[tri[:, 0]], np.cross(p[tri[:, 1]], p[tri[:, 2]])).sum() / 6)


def bend(V, w, head, s, offset, long, wide):
    """What the game does to the skin: shift, swing around the base, longer and slimmer."""
    across = offset - s.out * (offset @ s.out)
    R = turn_between(s.out, unit(s.out * s.reach + across * (1 - s.k["slide"])))
    S = wide * np.eye(3) + (long - wide) * np.outer(s.out, s.out)
    return V + w[:, None] * ((V - head) @ (R @ S).T + head + across * s.k["slide"] - V)


def areas(D, M):
    """The soft parts of a character, from her dials and her skin. This goes into <Name>_Parts.json.
    size: 1 is medium. firm: 1 is normal, muscles make it higher. reach: from the base of the bone to the middle of the part, in cm.
    narrow, lift, aside: how much slimmer it must get per bit of length, per cm upward and per cm sideways, so the volume of the real skin stays the same.
    The ribs behind it do not move, so this is more than the plain rule width x width x length."""
    dials = M.get("shape") or {}
    names = [b[0] for b in M["bones"]]
    tall = dials.get("height", 1.57) / 1.57
    V, tri, W = skin(D, M)
    out = []
    for name in BONES:
        if name not in names:
            continue
        dial, k = ("bust" if "Bust" in name else "glutes"), names.index(name)
        head, tail = (np.array(q, float) * 100 for q in M["bones"][k][2:4])
        w, way = W[:, k], unit(tail - head)
        far = ((V - head) @ way * w ** 2).sum() / (w ** 2).sum()
        a = dict(bone=name, size=round(dials.get(dial, 1.) / MEDIUM[dial] * tall, 3), firm=round(1 + .6 * dials.get("muscle", 0.), 3), reach=round(float(far), 2))
        s, e = Spring(a["size"], a["firm"], "Bust" in name, a["reach"], way), .02
        change = lambda *q: volume(bend(V, w, head, s, *q), tri)
        none = np.zeros(3)
        slim = (change(none, 1, 1 + e) - change(none, 1, 1 - e)) / 2 / e
        a["narrow"] = round(min(max((change(none, 1 + e, 1) - change(none, 1 - e, 1)) / 2 / e / slim, .5), 1.8), 3)
        for key, to in (("lift", s.up), ("aside", s.side)):
            a[key] = round(min(max((change(to, 1, 1) - change(-to, 1, 1)) / 2 / slim, -.06), .06), 4)
        out.append(a)
    return out


class Spring:
    """One soft part. Everything is seen from the bone it hangs on. out: which way it points, up: up while standing."""

    def __init__(s, size=1., firm=1., chest=True, reach=7.5, out=(0, -1, 0), narrow=1.3, lift=.025, aside=0., **tune):
        s.k = dict(TUNE, **tune)
        s.reach, s.out, s.narrow, s.lift, s.aside = reach, unit(np.array(out, float)), narrow, lift, aside
        s.up = unit(UP - s.out * s.out[2])
        s.side = np.cross(s.out, s.up)
        s.w = 2 * math.pi * s.k["chest_speed" if chest else "seat_speed"] * math.sqrt(firm) / min(max(size, .5), 2.5)
        s.lim = s.k["chest_limit" if chest else "seat_limit"] * min(max(size, .6), 1.6)
        s.o, s.v, s.body, s.at, s.to, s.left, s.skip = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3), 0., 2

    def step(s, now, dt, turn=np.eye(3)):
        """now: where her body carries the middle of the part, in cm. turn: how far its bone has turned since standing."""
        k, moved, jolt = s.k, now - s.at, np.zeros(3)
        s.at = np.array(now, float)
        if s.skip > 0 or moved @ moved > 3600:
            s.skip = max(0, s.skip - 1)
        else:
            old = s.body
            s.body = old + (moved / dt - old) * (1 - math.exp(-dt / k["blur"]))
            jolt = limit((s.body - old) / dt, k["shake_limit"])
        pull = (turn.T @ -UP + UP) * 981 * k["gravity"] - turn.T @ jolt * k["shake"]
        n = max(1, math.ceil(dt / .004))
        h, touch = dt / n, max(k["touch_speed"], s.w * 1.5)
        for _ in range(n):
            if s.left > 0:
                a = (s.to - s.o) * touch ** 2 - 2 * touch * s.v
                s.left -= h
            else:
                back = s.o + s.out * (s.o @ s.out) * (k["out_stiff"] - 1) + s.side * (s.o @ s.side) * (k["side_soft"] - 1)
                a = pull - back * s.w ** 2 - 2 * k["settle"] * s.w * s.v
            s.v = s.v + a * h
            s.o = s.o + s.v * h

    def press(s, push, share=1., seconds=None):
        s.to = limit(np.array(push, float) * share * s.k["give"] + (s.to if s.left > 0 else 0), s.lim)
        s.left = max(s.left, s.k["hold"] if seconds is None else seconds)

    def kick(s, v):
        s.v = limit(s.v + v, s.k["kick_limit"] * s.w * s.lim)

    def shown(s):
        return limit(s.o, s.lim)

    def shape(s):
        """Length and width of the part. Longer is slimmer, shorter is wider, so the skin always holds the same volume."""
        d = s.shown()
        away = d @ s.out
        across = d - s.out * away
        q = (away - (d @ s.up) * s.k["sag"]) / s.reach + .3 * (across @ across) / s.reach ** 2
        long = 1 + s.k["stretch_limit"] * math.tanh(q / s.k["stretch_limit"])
        return long, long ** -s.narrow * math.exp(-s.lift * (d @ s.up) - s.aside * (d @ s.side))


# ---------------------------------------------------------------- measuring
SIZES = (("small", .65), ("medium", .80), ("full", 1.0), ("large", 1.2), ("extra large", 1.4))


def read(y, dt):
    """Wobbles per second, seconds until it stays under 10% of the peak, and the peak."""
    y = np.asarray(y)
    top = np.abs(y).max()
    z = [i + y[i] / (y[i] - y[i + 1]) for i in range(len(y) - 1) if (y[i] < 0) != (y[i + 1] < 0) and np.abs(y[i:i + max(2, int(.1 / dt))]).max() > .03 * top]
    return ((len(z) - 1) / 2 / ((z[-1] - z[0]) * dt) if len(z) > 1 else 0.), np.where(np.abs(y) > .1 * top)[0][-1] * dt, top


def fall(t):
    """Height of her body, in cm: a hop of 23 cm that is caught within 90 ms."""
    t -= .5
    if t < 0:
        return 23.
    if t < .2165:
        return 23 - .5 * 981 * t * t
    t = min(t - .2165, .09)
    return -212 * t + .5 * 212 / .09 * t * t


def landing(size, fps=60, seconds=2.5, **tune):
    s, y, dt = Spring(size, **tune), [], 1 / fps
    for i in range(int((.72 + seconds) * fps)):
        s.step(np.array([0, 0, fall(i * dt)]), dt)
        if i * dt > .80:
            y.append(s.shown()[2])
    return np.array(y), dt


def ball(size, fps=60, seconds=2.5, push=(0, 2.9, 0)):
    s, y, dt = Spring(size), [], 1 / fps
    s.press(push)
    for _ in range(int(seconds * fps)):
        s.step(np.zeros(3), dt)
        y.append(s.shown()[1])
    return np.array(y), dt


def table():
    for name, dial in SIZES:
        for fps in (20, 60, 240):
            a, b = read(*landing(dial / .8, fps)), read(*ball(dial / .8, fps))
            print(f"{name:12s} {fps:3d} fps | landing {a[0]:.1f}/s settles {a[1]:.2f} s peak {a[2]:.1f} cm | ball {b[0]:.1f}/s settles {b[1]:.2f} s peak {b[2]:.1f} cm")
    for fps in (20, 60, 240):
        r, s, top, thin = np.random.default_rng(3), Spring(1.75), 0., []
        for i in range(5 * fps):
            if i % (fps // 10) == 0:
                s.press(r.uniform(-5, 5, 3))
                s.kick(r.uniform(-250, 250, 3))
            s.step(np.zeros(3), 1 / fps)
            thin += s.shape()
            top = max(top, np.linalg.norm(s.shown()))
        for _ in range(4 * fps):
            s.step(np.zeros(3), 1 / fps)
        print(f"50 hits in 5 s, {fps:3d} fps: furthest {top:.1f} of {s.lim:.1f} cm, length and width stay between {min(thin):.2f} and {max(thin):.2f}, 4 s later {np.linalg.norm(s.o):.4f} cm")
    s, y = Spring(1.25), []
    for i in range(180):
        if i < 60:
            s.left = 0
            s.press((0, 3, 0), seconds=.07)
        s.step(np.zeros(3), 1 / 60)
        y.append(s.o[1])
    print(f"held touch: overshoot {100 * (max(y[:60]) / y[59] - 1):.1f}% while held, then {read(y[66:], 1 / 60)[0]:.1f}/s")


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True, layout="constrained")
    for (name, dial), c in zip((SIZES[0], SIZES[1], SIZES[4]), ("#2a78d6", "#1baf7a", "#4a3aa7")):
        for a, f, title in zip(ax, (landing, ball), ("Landing from a hop: up and down", "Foam ball: in and out")):
            y, dt = f(dial / .8, 120, 1.6)
            a.plot(np.arange(len(y)) * dt, y, color=c, lw=2, label=f"{name}, {read(y, dt)[0]:.1f} per second")
            a.set_title(title, loc="left")
            a.set_xlabel("seconds")
            a.spines[["top", "right"]].set_visible(False)
            a.grid(alpha=.25)
    ax[0].set_ylabel("cm from rest")
    [a.legend(frameon=False) for a in ax]
    fig.savefig(path, dpi=110)


def check(npz):
    """Pushes each part to its limit in every direction and measures the volume of the real skin."""
    import character as C
    D, M = C.load(npz)
    V, tri, W = skin(D, M)
    names = [b[0] for b in M["bones"]]
    for a in areas(D, M)[::2]:
        k = names.index(a["bone"])
        head, tail = (np.array(q, float) * 100 for q in M["bones"][k][2:4])
        s = Spring(a["size"], a["firm"], "Bust" in a["bone"], a["reach"], tail - head, a["narrow"], a["lift"], a["aside"])
        print(M["name"], a)
        own = W[:, k] > .5 * W[:, k].max()
        size = 2 / 3 * math.pi * (np.ptp(V[own][:, 0]) / 2) ** 3  # half a ball as wide as the part
        for name, way in (("up", s.up), ("down", -s.up), ("in", -s.out), ("out", s.out), ("to one side", s.side), ("to the other", -s.side), ("half as far in", -s.out * .3)):
            s.o = way * s.lim
            d, (long, wide) = s.shown(), s.shape()
            p = bend(V, W[:, k], head, s, d, long, wide)
            off, plain = (volume(q, tri) - volume(V, tri) for q in (p, bend(V, W[:, k], head, s, d, long, long ** -.5)))
            print(f"   {name:12s} skin moves {np.linalg.norm(p - V, axis=1).max():.1f} cm, long {long:.2f} wide {wide:.2f}, volume {off:+.1f} ml of about {size:.0f}: {100 * off / size:+.1f}% (plain rule {100 * plain / size:+.1f}%)")


def clip(npz):
    """Her real hop, 30 poses per second as in the clip, played at 60 frames per second."""
    import bpy, brawler_motion as mm, character as C, mouse_blender as mb
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    rig, _ = mb.build(npz, sc, 0, False)
    D, M = C.load(npz)
    mm.ATT = 1. if M["name"] == "Brawler" else -1.
    bones, out = mm.simulate(rig, M["name"])
    act = mm.apply(rig, M["name"])
    rest = {b[0]: np.array(b[2], float) * 100 for b in M["bones"]}
    tail = {b[0]: np.array(b[3], float) * 100 for b in M["bones"]}
    spec = {a["bone"]: a for a in areas(D, M)}
    for name in ("Jiggle_Bust_L", "Jiggle_Glute_L"):
        a, par = spec[name], ("Spine2" if "Bust" in name else "Hips")
        way = unit(tail[name] - rest[name])
        mid, P, Q, old = rest[name] + way * a["reach"], [], [], []
        for f in range(50, 241):
            sc.frame_set(f)
            bpy.context.view_layer.update()
            A = {n: np.array(rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted()) for n in (par, name)}
            P.append(A[par][:3, :3] @ mid + A[par][:3, 3] * 100)
            Q.append(A[par][:3, :3])
            old.append(Q[-1].T @ (A[name][:3, :3] @ mid + A[name][:3, 3] * 100 - P[-1]))
        s, y = Spring(a["size"], a["firm"], "Bust" in name, a["reach"], way, a["narrow"], a["lift"], a["aside"]), []
        for i in range(2 * 190):
            q, t = i // 2, i % 2 / 2
            s.step(P[q] * (1 - t) + P[q + 1] * t, 1 / 60, Q[q])
            y.append(s.shown())
        y, old = np.array(y), np.array(old)
        t = np.arange(len(y)) / 60
        for label, a0, a1 in (("first landing", 1.36, 1.90), ("second landing", 2.76, 3.40)):
            live, bake = y[(t >= a0) & (t < a1)], old[int(a0 * 30):int(a1 * 30)]
            print(f"{M['name']} {name} size {a['size']:.2f} {label}: live lowest {live[:, 2].min():.1f} highest {live[:, 2].max():.1f} cm, baked {bake[:, 2].min():.1f} to {bake[:, 2].max():.1f} cm")
        print(f"   whole hop: live never past {np.linalg.norm(y, axis=1).max():.1f} cm, baked {np.linalg.norm(old, axis=1).max():.1f} cm")


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("slicing", "mouse", "brawler")]
    if not a:
        table()
    elif a[0] == "plot":
        plot(a[1])
    elif a[0] == "clip":
        clip(a[1])
    elif a[0] == "check":
        check(a[1])
    elif a[0] == "parts":
        D = np.load(a[1])
        M = json.loads(bytes(D["meta"]).decode())
        J = json.load(open(a[2], encoding="utf-8"))
        assert J["name"] == M["name"], "that parts list belongs to someone else"
        J["soft"] = areas(D, M)
        json.dump(J, open(a[2], "w", encoding="utf-8"), indent=1)
        print(M["name"], *J["soft"], sep="\n")
