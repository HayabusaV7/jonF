"""Jon F style test: one original adult character, two pixel strengths.
Run in Blender 5.3. Builds scene 'StyleTest_Girl' with every part a separate, labeled mesh."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix

SCENE = "StyleTest_Girl"
OUTLINE = 0.0032
PX = {"strong": 5.0, "subtle": 1.45}   # size of one painted pixel in millimeters

# ---------- scene ----------
def fresh_scene():
    old = bpy.data.scenes.get(SCENE)
    if old:
        for o in list(old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        for c in list(old.collection.children):
            bpy.data.collections.remove(c)
        sc = old
    else:
        sc = bpy.data.scenes.new(SCENE)
    cols = {}
    for n in ("Body", "Hair", "Clothing", "Armor_Accessories", "Set"):
        c = bpy.data.collections.new("Girl_" + n)
        sc.collection.children.link(c)
        cols[n] = c
    return sc, cols

# ---------- mesh helpers ----------
def mesh_obj(name, verts, faces, uvs, col, smooth):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    layer = me.uv_layers.new(name="UVMap")
    i = 0
    for f in uvs:
        for uv in f:
            layer.data[i].uv = uv
            i += 1
    for p in me.polygons:
        p.use_smooth = smooth
    me.validate(); me.update()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o

def grid(rows, closed, smooth, name, col, cap=(True, True), front_uv=False):
    """rows: list of rings (lists of Vector). UVs are in meters."""
    n = len(rows[0]); verts = [v for r in rows for v in r]; faces = []; uvs = []
    vl = [0.0]
    for a, b in zip(rows, rows[1:]):
        vl.append(vl[-1] + sum((q - p).length for p, q in zip(a, b)) / n)
    rad = max(sum((r[(k + 1) % n] - r[k]).length for k in range(n if closed else n - 1)) for r in rows)
    seg = n if closed else n - 1
    for i in range(len(rows) - 1):
        for k in range(seg):
            k2 = (k + 1) % n
            f = (i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k)
            faces.append(f)
            if front_uv:
                uvs.append([(verts[j][0], verts[j][2]) for j in f])
            else:
                u0, u1 = rad * k / seg, rad * (k + 1) / seg
                uvs.append([(u0, vl[i]), (u1, vl[i]), (u1, vl[i + 1]), (u0, vl[i + 1])])
    if closed:
        for end, on in ((0, cap[0]), (len(rows) - 1, cap[1])):
            if on:
                f = [end * n + k for k in range(n)]
                if end == 0: f = f[::-1]
                faces.append(tuple(f))
                uvs.append([(verts[j][0], verts[j][2] if front_uv else verts[j][1]) for j in f])
    return mesh_obj(name, verts, faces, uvs, col, smooth)

def curve_pts(pts, n):
    """Catmull-Rom through tuples of any length."""
    P = np.array([pts[0]] + list(pts) + [pts[-1]], float); out = []
    m = len(pts) - 1
    for i in range(n + 1):
        t = i / n * m; k = min(int(t), m - 1); f = t - k
        a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * (2*b + (c - a)*f + (2*a - 5*b + 4*c - d)*f*f + (3*b - a - 3*c + d)*f**3))
    return out

def tube(name, pts, col, segs=12, rings=None, smooth=True, side=(1, 0, 0), front_uv=False, twist=0.0, cap=(True, True)):
    """pts: (x, y, z, half_width, half_depth)."""
    P = curve_pts(pts, rings) if rings else [np.array(p, float) for p in pts]
    rows = []; side = Vector(side).normalized()
    for i, p in enumerate(P):
        a = Vector(P[max(i - 1, 0)][:3]); b = Vector(P[min(i + 1, len(P) - 1)][:3])
        t = (b - a).normalized()
        s = (side - t * side.dot(t)).normalized(); f = t.cross(s)
        rows.append([Vector(p[:3]) + s * (math.cos(w) * p[3]) + f * (math.sin(w) * p[4])
                     for w in [twist + 2 * math.pi * k / segs for k in range(segs)]])
    return grid(rows, True, smooth, name, col, cap, front_uv)

def box(name, c, s, col, rot=(0, 0, 0), taper=1.0):
    from mathutils import Euler
    R = Euler(rot).to_matrix(); c = Vector(c); x, y, z = [q / 2 for q in s]
    v = [c + R @ Vector((sx * x * (taper if sz < 0 else 1), sy * y * (taper if sz < 0 else 1), sz * z))
         for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    dims = [(s[0], s[1]), (s[0], s[1]), (s[0], s[2]), (s[1], s[2]), (s[0], s[2]), (s[1], s[2])]
    return mesh_obj(name, v, f, [[(0, 0), (a, 0), (a, b), (0, b)] for a, b in dims], col, False)

# ---------- torso surface shared by skin and every clothing layer ----------
TORSO = [  # z, half width, half depth, y center
    (0.800, .150, .095, .012), (0.860, .190, .122, .014), (0.915, .197, .126, .014), (0.970, .178, .110, .008),
    (1.030, .140, .092, .000), (1.085, .124, .083, -.003), (1.140, .128, .086, -.004), (1.200, .140, .094, -.002),
    (1.270, .150, .098, .002), (1.340, .160, .090, .006), (1.395, .150, .072, .010), (1.435, .095, .058, .010),
    (1.465, .058, .052, .008), (1.520, .046, .046, .000), (1.580, .045, .046, -.004)]
_z = [t[0] for t in TORSO]
def torso(z, th, off=0.0):
    """th = 0 faces forward (-Y)."""
    z = min(max(z, _z[0]), _z[-1])
    k = max(0, min(len(_z) - 2, int(np.searchsorted(_z, z)) - 1)); f = (z - _z[k]) / (_z[k+1] - _z[k])
    P = [TORSO[max(k-1, 0)], TORSO[k], TORSO[k+1], TORSO[min(k+2, len(TORSO)-1)]]
    v = [0.5 * (2*P[1][i] + (P[2][i]-P[0][i])*f + (2*P[0][i]-5*P[1][i]+4*P[2][i]-P[3][i])*f*f
                + (3*P[1][i]-P[0][i]-3*P[2][i]+P[3][i])*f**3) for i in (1, 2, 3)]
    a = (th + math.pi) % (2 * math.pi) - math.pi
    dz = z - 1.262
    bust = .078 * math.exp(-((abs(a) - .60) / .40) ** 2) * math.exp(-(dz / (.075 if dz > 0 else .052)) ** 2)
    glute = .040 * math.exp(-((abs(a) - 2.60) / .42) ** 2) * math.exp(-((z - .885) / .065) ** 2)
    x, y = math.sin(a) * (v[0] + off), -math.cos(a) * (v[1] + off)
    d = Vector((math.sin(a) * .8, -math.cos(a), 0)).normalized()
    return Vector((x, y + v[2], z)) + d * (bust + glute)

def wrap(name, col, z0, z1, off, n=40, m=10, t0=-math.pi, t1=math.pi, smooth=True, front_uv=False):
    closed = t1 - t0 > 6.28
    zf = lambda z, a: z(a) if callable(z) else z
    rows = []
    for i in range(m + 1):
        r = []
        for k in range(n if closed else n + 1):
            a = t0 + (t1 - t0) * k / n
            r.append(torso(zf(z0, a) + (zf(z1, a) - zf(z0, a)) * i / m, a, off))
        rows.append(r)
    return grid(rows, closed, smooth, name, col, (False, False), front_uv)

# ---------- painting ----------
def rgb(h): return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)])
def noise(x, y, seed=0):
    return np.modf(np.abs(np.sin(np.floor(x) * 127.1 + np.floor(y) * 311.7 + seed * 17.3) * 43758.5453))[0]

def paint(name, fn, size, mode, origin=(0, 0)):
    """Paint fn(x, y in meters) into an image covering size meters."""
    px = PX[mode] / 1000 * (.82 if name.endswith('Face') and mode == 'strong' else 1); w, h = [max(4, int(round(s / px))) for s in size]
    ss = 1 if mode == "strong" else 3
    x = (np.arange(w * ss) + .5) / (w * ss) * size[0] + origin[0]
    y = (np.arange(h * ss) + .5) / (h * ss) * size[1] + origin[1]
    X, Y = np.meshgrid(x, y)
    c = np.clip(fn(X, Y, px), 0, 1)
    if ss > 1:
        c = c.reshape(h, ss, w, ss, 3).mean(axis=(1, 3))
    else:  # limited palette with ordered dithering, like early console textures
        b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
        d = np.tile(b, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
        lum = np.maximum(c @ np.array([.30, .59, .11]), .02)[..., None]   # dither brightness only, so skin gets no color speckle
        c = np.clip(c * np.round(lum * 15 + d * .80) / 15 / lum, 0, 1)
    nm = f"T_{name}_{mode}"
    if nm in bpy.data.images: bpy.data.images.remove(bpy.data.images[nm])
    im = bpy.data.images.new(nm, w, h)
    im.pixels.foreach_set(np.dstack([c, np.ones((h, w))]).astype(np.float32).ravel())
    im.update(); im.pack()
    return im, size, origin

def mix(c, col, m): return c * (1 - m[..., None]) + col * m[..., None]
def soft(d, w): return np.clip(.5 - d / w, 0, 1)
def flat(col, X): return np.ones(X.shape + (3,)) * col

def face_fn(X, Z, px):
    skin, sh = rgb("f3c3a0"), rgb("d98d72")
    c = flat(skin, X); A = np.abs(X); S = np.sign(X)
    c = mix(c, sh, .55 * soft(.012 - (A - .072), .03) * 0 + .5 * np.clip((A - .066) / .035, 0, 1))
    c = mix(c, sh, .6 * np.clip((1.575 - Z) / .022, 0, 1))
    c = mix(c, rgb("ee8f7c"), .55 * np.exp(-((A - .060) / .017) ** 2 - ((Z - 1.632) / .010) ** 2))
    # eyes: narrow, tilted, adult
    ex, ez = A - .043, Z - 1.668 - .16 * (A - .043)
    w, up, lo = .0275, .0138, .0112
    q = np.clip(1 - (ex / w) ** 2, 0, 1)
    top, bot = up * q ** .6, -lo * q ** .8
    ins = (np.abs(ex) < w) & (ez < top) & (ez > bot)
    c = mix(c, rgb("7a3b4d"), .55 * ((np.abs(ex) < w * 1.05) & (ez >= top) & (ez < top + .0095)))
    c[ins] = rgb("f6f1ea")
    c = mix(c, rgb("b9b6c8"), (ins & (ez > top - .006)).astype(float) * .8)
    ix, iz = X - S * .043 + .002, Z - 1.6695; r = np.hypot(ix, iz * .92)
    c[ins & (r < .0148)] = rgb("12372f"); 
    ring = ins & (r < .0126); g = np.clip((iz + .0126) / .025, 0, 1)
    c = np.where(ring[..., None], rgb("8df06a") * (1 - g[..., None]) + rgb("14795c") * g[..., None], c)
    spoke = ring & (np.sin(np.arctan2(iz, ix) * 14) > .55) & (r > .006)
    c = mix(c, rgb("d8ff8e"), spoke * .55)
    c[ins & (r < .0058)] = rgb("0b1512")
    c[ins & (np.abs(ix + .0055) < .0036) & (np.abs(iz - .0060) < .0036)] = 1
    c[ins & (np.abs(ix - .0060) < .0021) & (np.abs(iz + .0060) < .0021)] = rgb("e9ffd6")
    ink = rgb("1a1018")
    lash = (np.abs(ex) < w * 1.12) & (ez >= top - .001) & (ez < top + .0056)
    flick = (ex > w * .72) & (ex < w * 1.62) & (np.abs(ez - (.30 * (ex - w * .72) + .0035)) < .0046 * (1.75 - ex / w))
    c[lash | flick] = ink
    c[(np.abs(ex) < w * .9) & (ez <= bot) & (ez > bot - .0024)] = rgb("5a2c36")
    # brows: one raised
    bz = Z - 1.7030 - np.where(X > 0, .0060, -.0045) - np.where(ex < .006, .46 * (ex - .006), -.30 * (ex - .006))
    c[(ex > -.027) & (ex < .031) & (np.abs(bz) < .0040 * (1.25 - np.abs(ex) / .05))] = rgb("6b2a14")
    # nose, lips with a smirk, beauty mark, plaster
    c = mix(c, sh, .8 * ((np.abs(X - .002) < .0045) & (np.abs(Z - 1.6235) < .0026)))
    c = mix(c, rgb("ffe3cc"), .7 * ((np.abs(X) < .0026) & (np.abs(Z - 1.637) < .008)))
    mx = X - .004; ml = Z - 1.5895 - np.where(mx > 0, 20 * mx ** 2, 1.0 * mx ** 2)
    c[(np.abs(mx) < .0215) & (ml > 0) & (ml < .0058 * np.sqrt(np.clip(1 - (mx / .0215) ** 2, 0, 1)) + .0004)] = rgb("b5433f")
    c[(np.abs(mx) < .0185) & (ml < 0) & (ml > -.0078 * np.sqrt(np.clip(1 - (mx / .0185) ** 2, 0, 1)))] = rgb("d9635a")
    c[(np.abs(mx) < .0255) & (np.abs(ml) < .0016)] = rgb("4a1720")
    c[(np.abs(mx + .003) < .005) & (np.abs(ml + .0040) < .0014)] = rgb("f3a698")
    c[np.hypot(X + .029, Z - 1.606) < .0026] = rgb("4a2320")
    p = (np.abs((X - .066) * .94 + (Z - 1.628) * .34) < .0135) & (np.abs((Z - 1.628) * .94 - (X - .066) * .34) < .0056)
    c[p] = rgb("e8d9b8"); c[p & (np.abs(X - .066) < .0042)] = rgb("cdb98f")
    return c

def skin_fn(X, Z, px):
    c = flat(rgb("f0bd9a"), X); sh, bl = rgb("d3876c"), rgb("e88f78"); A = np.abs(X)
    g = lambda dx, dz, sx, sz: np.exp(-(dx / sx) ** 2 - (dz / sz) ** 2)
    c = mix(c, sh, .55 * g(A - .0, Z - 1.215, .13, .012))
    c = mix(c, sh, .60 * g(X, Z - 1.33, .006, .045))
    c = mix(c, sh, .55 * soft(np.abs(Z - 1.415 + .10 * A) - .003, .006) * (A > .018) * (A < .115))
    c = mix(c, rgb("ffe0c6"), .5 * soft(np.abs(Z - 1.424 + .10 * A) - .002, .006) * (A > .018) * (A < .115))
    c = mix(c, sh, .45 * g(X, Z - 1.11, .004, .05))
    c = mix(c, sh, .40 * g(A - .050, Z - 1.09, .010, .05))
    c = mix(c, rgb("a8553f"), g(X, Z - 1.052, .005, .009))
    c = mix(c, bl, .5 * g(A - .092, Z - .50, .035, .035))
    c = mix(c, bl, .35 * g(A - .17, Z - 1.40, .035, .03))
    c = mix(c, rgb("ffe0c6"), .45 * g(A - .100, Z - .68, .018, .09))
    c = mix(c, rgb("ffe0c6"), .55 * g(A - .068, Z - 1.325, .020, .016))
    c = mix(c, sh, .5 * soft(np.abs(Z - 1.51) - .012, .03) * (A < .06))
    return c * (1 + .035 * (noise(X / px, Z / px)[..., None] - .5))

def top_fn(X, Z, px):
    c = flat(rgb("23222b"), X); A = np.abs(X)
    c = mix(c, rgb("3a3947"), .8 * np.exp(-((A - .07) / .045) ** 2 - ((Z - 1.30) / .035) ** 2))
    c = mix(c, rgb("121118"), .8 * np.exp(-((Z - 1.205) / .014) ** 2))
    # invented graphic: a cracked eight-point star
    x, z = X, Z - 1.268; r, a = np.hypot(x, z * 1.0), np.arctan2(z, x)
    star = r < .022 + .026 * np.abs(np.cos(2 * a)) ** 5 + .012 * np.abs(np.sin(2 * a)) ** 7
    c[star] = rgb("e9e2cf"); c[star & (np.abs(x - .010 * np.sign(np.sin(z * 260))) < .0036)] = rgb("23222b")
    c[star & (r < .0095)] = rgb("e2462f")
    c[np.abs(Z - 1.142) < .006] = rgb("e2462f")
    return c * (1 + .16 * (noise(X / px, Z / px, 2)[..., None] - .5))

def cloth(base, light, dark, seam=None, weave=.14, seed=1):
    B, L, D = rgb(base), rgb(light), rgb(dark)
    def fn(X, Y, px):
        c = flat(B, X)
        f = .5 + .5 * np.sin(X * 39.3 + 1.7 * np.sin(Y * 39.3 + seed))
        c = mix(c, L, .45 * f ** 3); c = mix(c, D, .45 * (1 - f) ** 3)
        if seam:
            s = np.abs((Y % .08) - .04) < .0026
            c[s] = rgb(seam); 
        wear = noise(X / (px * 3), Y / (px * 3), seed) > .93
        c = mix(c, L, wear * .5)
        return c * (1 + weave * (noise(X / px, Y / px, seed)[..., None] - .5))
    return fn

def hair_fn(X, Y, px):
    """Y runs from root to tip."""
    c = flat(rgb("d9571f"), X)
    c = mix(c, rgb("8e2a12"), .85 * np.clip(1 - Y / .06, 0, 1))
    c = mix(c, rgb("ffb04a"), .85 * np.exp(-((Y - .095 - .012 * np.sign(np.sin(X * 420))) / .016) ** 2))
    c = mix(c, rgb("3a1420"), np.clip((Y - .20) / .05, 0, 1) * .9)
    st = noise(X / (px * 1.0), 0 * Y, 5)
    return c * (1 + .20 * (st[..., None] - .5))

def metal_fn(base):
    B = rgb(base)
    def fn(X, Y, px):
        c = flat(B, X); c = mix(c, B * .55, (noise(X / (px * 2), Y / (px * 2), 9) > .86) * .7)
        c = mix(c, np.minimum(B * 1.7, 1), (noise(X / px, Y / px, 4) > .93) * .7)
        return c
    return fn

def lens_fn(X, Y, px):
    c = flat(rgb("0f4a4a"), X); c = mix(c, rgb("36d6b0"), np.clip(np.sin((X + Y) * 90), 0, 1) ** 2 * .8)
    return c

def wall_fn(X, Y, px):
    c = flat(rgb("4b524c"), X)
    big = np.sin(X * 7.85) * np.sin(Y * 7.85 + 1.3 * np.sin(X * 7.85))
    c = mix(c, rgb("2f3634"), .6 * np.clip(big, 0, 1)); c = mix(c, rgb("6b6f5e"), .4 * np.clip(-big, 0, 1))
    c[(np.abs(Y % .4) < .008) | (np.abs((X + .2 * (np.floor(Y / .4) % 2)) % .8) < .008)] = rgb("1d2322")
    c = mix(c, rgb("6d3b22"), (noise(X / .02, Y / .06, 3) > .965) * .35)
    return c * (1 + .22 * (noise(X / px, Y / px, 6)[..., None] - .5))

# ---------- materials ----------
def outline_mat():
    m = bpy.data.materials.get("M_Outline") or bpy.data.materials.new("M_Outline")
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new
    out, mx, tr, em, geo, lp = (N("ShaderNodeOutputMaterial"), N("ShaderNodeMixShader"), N("ShaderNodeBsdfTransparent"),
                                N("ShaderNodeEmission"), N("ShaderNodeNewGeometry"), N("ShaderNodeLightPath"))
    em.inputs[0].default_value = (.006, .004, .008, 1); em.inputs[1].default_value = 1
    a, b = N("ShaderNodeMath"), N("ShaderNodeMath")
    a.operation, b.operation = "SUBTRACT", "MULTIPLY"
    a.inputs[0].default_value = 1; t.links.new(geo.outputs["Backfacing"], a.inputs[1])
    t.links.new(a.outputs[0], b.inputs[0]); t.links.new(lp.outputs["Is Camera Ray"], b.inputs[1])
    t.links.new(b.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(em.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], out.inputs[0])
    return m

def tex_mat(name, tex, mode, rough=.7, metal=0.0, sss=0.0, bump=.0):
    im, size, org = tex
    nm = f"M_{name}_{mode}"
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new
    out, p, i, uv, mp = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeTexImage"), N("ShaderNodeUVMap"), N("ShaderNodeMapping")
    i.image = im; i.interpolation = "Closest" if mode == "strong" else "Linear"
    mp.inputs["Location"].default_value = (-org[0] / size[0], -org[1] / size[1], 0)
    mp.inputs["Scale"].default_value = (1 / size[0], 1 / size[1], 1)
    t.links.new(uv.outputs[0], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0])
    t.links.new(i.outputs[0], p.inputs["Base Color"]); t.links.new(p.outputs[0], out.inputs[0])
    p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (.02, .008, .005); p.inputs["Subsurface Scale"].default_value = .5
    return m

T = .32
SPEC = {  # key: (paint function, size, origin, roughness, metallic, subsurface)
    "Face": (face_fn, (.26, .32), (-.13, 1.53), .52, 0, .12), "Skin": (skin_fn, (.96, 1.92), (-.48, 0), .48, 0, .12),
    "Top": (top_fn, (.64, .48), (-.32, 1.02), .8, 0, 0), "Hair": (hair_fn, (T, .40), (0, 0), .42, 0, 0),
    "Vest": (cloth("5c6236", "7d8449", "363a22", "2b2e1b"), (T, T), (0, 0), .78, 0, 0),
    "Lining": (cloth("c65a1e", "e47b30", "8c3a12"), (T, T), (0, 0), .7, 0, 0),
    "Shorts": (cloth("3b3f52", "565c75", "252838", "8d8fa0", .2, 3), (T, T), (0, 0), .85, 0, 0),
    "Leather": (cloth("3a2620", "5b3d30", "1f1411", None, .16, 4), (T, T), (0, 0), .5, 0, 0),
    "Strap": (cloth("1f1d24", "36333f", "111015", None, .14, 5), (T, T), (0, 0), .55, 0, 0),
    "Sole": (cloth("4a4438", "655d4d", "2e2a22", None, .16, 6), (T, T), (0, 0), .9, 0, 0),
    "Metal": (metal_fn("8a8d92"), (T, T), (0, 0), .35, .9, 0), "Brass": (metal_fn("b98a3a"), (T, T), (0, 0), .32, .9, 0),
    "Lens": (lens_fn, (T, T), (0, 0), .12, 0, 0), "Wall": (wall_fn, (3.2, 3.2), (0, 0), .95, 0, 0)}

# ---------- character ----------
def build(cols):
    B, H, C, A, S = cols["Body"], cols["Hair"], cols["Clothing"], cols["Armor_Accessories"], cols["Set"]
    parts = []
    def add(o, mat, outline=True): parts.append((o, mat, outline)); return o
    pi = math.pi
    # skin: smooth and rounded, joined into one surface for this style test
    rows = [[torso(z, -pi + 2*pi*k/48) for k in range(48)] for z in np.linspace(.80, 1.58, 60)]
    skin = [grid(rows, True, True, "tmp_torso", B)]
    leg = lambda s: [(s*.092, .012, .92, .098, .112), (s*.102, .008, .80, .106, .116), (s*.106, .002, .67, .094, .100),
                     (s*.100, -.004, .54, .066, .070), (s*.098, -.004, .47, .056, .060), (s*.100, .014, .36, .055, .062), (s*.100, .016, .24, .042, .046), (s*.100, .012, .12, .036, .042)]
    ARM = {"L": [(.115, .010, 1.392, .046, .046), (.160, .012, 1.376, .047, .047), (.215, .022, 1.290, .038, .040), (.292, .050, 1.170, .034, .036),
                 (.284, .020, 1.110, .034, .035), (.232, -.040, 1.035, .029, .031), (.196, -.072, .992, .023, .024)],
           "R": [(-.115, .010, 1.392, .046, .046), (-.160, .012, 1.376, .047, .047), (-.203, .012, 1.290, .038, .040), (-.254, .014, 1.150, .034, .036),
                 (-.268, -.004, 1.070, .035, .036), (-.284, -.040, .960, .028, .030), (-.290, -.058, .905, .023, .024)]}
    for s, n in ((1, "L"), (-1, "R")):
        skin.append(tube("tmp_leg", leg(s), B, 20, 40)); skin.append(tube("tmp_arm", ARM[n], B, 16, 36))
    dg = bpy.context.evaluated_depsgraph_get
    import bmesh
    bm = bmesh.new()
    for o in skin:
        bm.from_mesh(o.data); bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new("SK_Girl_Body_Flesh"); bm.to_mesh(me); bm.free()
    body = bpy.data.objects.new("SK_Girl_Body_Flesh", me); B.objects.link(body)
    r = body.modifiers.new("Remesh", "REMESH"); r.mode = "VOXEL"; r.voxel_size = .008; r.use_smooth_shade = True
    sm = body.modifiers.new("Smooth", "SMOOTH"); sm.factor = .5; sm.iterations = 9
    bpy.context.view_layer.update()
    ev = bpy.data.meshes.new_from_object(body.evaluated_get(dg()))
    body.modifiers.clear(); body.data = ev; ev.name = "SK_Girl_Body_Flesh"
    uv = ev.uv_layers.new(name="UVMap") if not ev.uv_layers else ev.uv_layers[0]
    uv.name = "UVMap"; co = [v.co for v in ev.vertices]
    for l in ev.loops: uv.data[l.index].uv = (co[l.vertex_index][0], co[l.vertex_index][2])
    for p in ev.polygons: p.use_smooth = True
    add(body, "Skin")
    # head
    HD = [(1.537, .022, .022, -.062), (1.548, .038, .040, -.048), (1.572, .062, .070, -.024), (1.604, .083, .090, -.006), (1.650, .092, .102, .002),
          (1.695, .096, .108, .006), (1.745, .094, .108, .008), (1.785, .080, .092, .010), (1.812, .050, .060, .010), (1.822, .018, .022, .010)]
    def head(z, th, off=0):
        p = np.array([np.interp(z, [h[0] for h in HD], [h[i] for h in HD]) for i in (1, 2, 3)])
        a = (th + pi) % (2*pi) - pi
        n = .015 * math.exp(-(a / .13) ** 2) * math.exp(-((z - 1.628) / (.022 if z > 1.628 else .007)) ** 2)
        k = 1 - .10 * math.exp(-((abs(a) - .42) / .22) ** 2) * math.exp(-((z - 1.668) / .02) ** 2)
        return Vector((math.sin(a) * (p[0] + off), -math.cos(a) * (p[1] * (k if off == 0 else 1) + off + n) + p[2], z))
    zs = list(np.linspace(1.537, 1.60, 7)) + list(np.linspace(1.608, 1.70, 16)) + list(np.linspace(1.715, 1.822, 9))
    add(grid([[head(z, -pi + 2*pi*k/40) for k in range(40)] for z in zs], True, True, "SK_Girl_Head_Flesh", B, front_uv=True), "Face")
    for s, n in ((1, "L"), (-1, "R")):
        add(tube(f"SK_Girl_Ear_{n}", [(s*.092, .012, 1.632, .006, .008), (s*.103, .014, 1.655, .009, .017), (s*.106, .020, 1.682, .006, .015)], B, 6, smooth=False), "Skin")
    # hands: blocky on purpose
    def hand(n, wrist, d, palm_side, curl):
        w, d, sd = Vector(wrist), Vector(d).normalized(), Vector(palm_side).normalized()
        nr = d.cross(sd).normalized(); P = lambda a, b, c: w + d*a + sd*b + nr*c
        q = lambda v, x, y: (*v, x * 1.12, y * 1.12)
        add(tube(f"SK_Girl_Hand_{n}_Palm", [q(P(-.012, 0, 0), .024, .017), q(P(.03, 0, 0), .036, .016), q(P(.075, 0, .002), .038, .014)], B, 6, smooth=False, side=sd), "Skin")
        for i in range(4):
            b = (i - 1.5) * .0185; L = (.058, .068, .064, .050)[i]
            add(tube(f"SK_Girl_Hand_{n}_Finger_{i+1:02d}", [q(P(.066, b, .002), .0088, .0095), q(P(.075 + L*.5, b, .002 + curl*.35), .0084, .0088), q(P(.075 + L*.92, b*.9, .002 + curl), .0062, .0065)], B, 5, smooth=False, side=sd), "Skin")
        t = -1
        add(tube(f"SK_Girl_Hand_{n}_Thumb", [q(P(.014, t*.024, 0), .011, .011), q(P(.040, t*.050, .008), .0095, .0095), q(P(.070, t*.058, .014), .0065, .007)], B, 5, smooth=False, side=nr), "Skin")
        add(tube(f"SK_Girl_Glove_{n}", [q(P(-.075, 0, 0), .034, .034), q(P(-.04, 0, 0), .031, .031), q(P(0, 0, 0), .030, .024), q(P(.03, 0, 0), .041, .021), q(P(.068, 0, .002), .043, .019)], C, 8, smooth=False, side=sd), "Leather")
        add(tube(f"SK_Girl_Glove_{n}_Cuff", [q(P(-.082, 0, 0), .039, .039), q(P(-.055, 0, 0), .038, .038)], C, 8, smooth=False, side=sd), "Strap")
    hand("R", (-.290, -.058, .905), (-.05, -.16, -1), (.10, -1, .15), -.022)
    hand("L", (.196, -.072, .992), (-.62, -.10, -.62), (-.55, -.35, .75), .010)
    # hair: big faceted chunks
    cap = lambda z0: [[head(z, -pi + 2*pi*k/11, .020 + .004 * (k % 2)) for k in range(11)] for z in z0]
    fr = []
    for i in range(6):
        r = []
        for k in range(12):
            a = -pi + 2*pi*k/12; f = max(0, math.cos(a))
            lo = 1.60 + .155 * f ** .5
            z = 1.815 + (lo - 1.815) * (i / 5) ** .8
            r.append(head(z, a, .021 if i else .012))
        fr.append(r)
    add(grid(fr, True, False, "SK_Girl_Hair_Cap", H, (True, False)), "Hair")
    def lock(n, p, side=(1, 0, 0)): add(tube(f"SK_Girl_Hair_{n}", p, H, 4, smooth=False, side=side, twist=pi/4*0), "Hair")
    crown = (.012, -.075, 1.826)
    B_ = [(-.088, 1.655, -.088, .026), (-.060, 1.690, -.122, .028), (-.024, 1.700, -.134, .027), (.012, 1.672, -.138, .024), (.052, 1.712, -.128, .028), (.086, 1.668, -.094, .026)]
    for i, (x, z, y, w) in enumerate(B_):
        lock(f"Bang_{i+1:02d}", [(crown[0] + x*.25, crown[1], crown[2] - .006, w*.8, .012), (x*.80, y*.98 + .004, 1.785, w*1.15, .017), (x, y, (1.785 + z)/2 + .012, w, .014), (x*1.05 - .008, y + .006, z, .001, .001)])
    for s, n in ((1, "L"), (-1, "R")):
        lock(f"Side_{n}_01", [(s*.080, -.052, 1.790, .024, .016), (s*.117, -.052, 1.720, .030, .020), (s*.119, -.056, 1.640, .027, .018), (s*.106, -.076, 1.555, .017, .012), (s*.090, -.090, 1.490, .001, .001)], (.25, 1, 0))
        lock(f"Side_{n}_02", [(s*.090, .010, 1.790, .034, .018), (s*.127, .012, 1.700, .042, .022), (s*.130, .016, 1.610, .036, .020), (s*.150, .022, 1.520, .001, .001)], (.0, 1, 0))
        lock(f"Side_{n}_03", [(s*.070, .075, 1.780, .036, .020), (s*.105, .086, 1.690, .042, .024), (s*.105, .100, 1.590, .034, .020), (s*.135, .125, 1.500, .001, .001)], (.7, .7, 0))
    # high ponytail, the big silhouette shape
    add(tube("SK_Girl_Hair_Tie", [(.0, .070, 1.830, .040, .036), (.004, .098, 1.858, .040, .036)], A, 7, smooth=False), "Strap")
    pony = [[(0, .095, 1.855, .034, .030), (.030, .170, 1.905, .062, .046), (.100, .215, 1.860, .070, .050), (.175, .225, 1.740, .058, .040), (.235, .215, 1.600, .001, .001)],
            [(0, .095, 1.855, .030, .028), (.010, .180, 1.900, .054, .044), (.040, .245, 1.830, .062, .046), (.095, .262, 1.680, .050, .036), (.120, .250, 1.520, .001, .001)],
            [(0, .095, 1.855, .028, .026), (-.040, .165, 1.905, .050, .040), (-.110, .200, 1.870, .056, .040), (-.175, .205, 1.770, .042, .030), (-.225, .190, 1.660, .001, .001)],
            [(.010, .090, 1.860, .022, .020), (.060, .135, 1.935, .040, .030), (.150, .160, 1.930, .042, .030), (.245, .165, 1.850, .001, .001)]]
    for i, p in enumerate(pony): lock(f"Ponytail_{i+1:02d}", p)
    # clothing
    strap = lambda a: 1.322 + .098 * math.exp(-((abs(a) - .82) / .20) ** 2) + (.10 * math.exp(-((abs(a) - 2.35) / .22) ** 2))
    add(wrap("SK_Girl_Top_D0", C, 1.135, strap, .007, 64, 20, front_uv=True), "Top")
    vz1 = lambda a: 1.440
    add(wrap("SK_Girl_Vest_D0", C, lambda a: 1.115 + .02 * math.cos(a * 5), vz1, .020, 16, 9, .66, 2*pi - .66, False), "Vest")
    add(wrap("SK_Girl_Vest_Hem", C, 1.095, 1.132, .027, 16, 1, .65, 2*pi - .65, False), "Lining")
    for s, n in ((1, "L"), (-1, "R")):
        L = [torso(z, s*.66, .021) for z in np.linspace(1.098, 1.440, 10)]
        add(tube(f"SK_Girl_Vest_Trim_{n}", [(*p, .011, .009) for p in L], C, 4, smooth=False), "Lining")
        ck = [(s*.060, -.066, 1.418), (s*.088, -.036, 1.446), (s*.090, .025, 1.468), (s*.052, .076, 1.480), (0, .086, 1.484)]
        add(tube(f"SK_Girl_Vest_Collar_{n}", [(*p, .030, .012) for p in ck], C, 5, smooth=False, side=(0, .2, 1)), "Vest")
        add(box(f"SK_Girl_Vest_Patch_{n}", torso(1.372, s*.92, .026), (.034, .010, .028), C, (.35, 0, s*.8)), "Brass" if s > 0 else "Lining")
    add(wrap("SK_Girl_Shorts_D0", C, .800, 1.000, .014, 48, 12), "Shorts")
    for s, n in ((1, "L"), (-1, "R")):
        add(tube(f"SK_Girl_Shorts_Leg_{n}", [(s*.088, .013, .960, .098, .118), (s*.0955, .013, .905, .115, .134), (s*.103, .010, .830, .119, .131), (s*.105, .008, .765, .115, .124)], C, 24, 8), "Shorts")
        add(tube(f"SK_Girl_Shorts_Cuff_{n}", [(s*.1050, .007, .778, .119, .129), (s*.1055, .006, .750, .119, .128)], C, 11, smooth=False), "Strap")
        # boots
        bt = [(s*.100, .010, .030, .052, .060), (s*.100, .012, .110, .050, .058), (s*.100, .016, .200, .054, .060), (s*.100, .016, .300, .066, .072), (s*.100, .010, .350, .069, .075)]
        add(tube(f"SK_Girl_Boot_{n}_Shaft", bt, C, 8, smooth=False), "Leather")
        add(tube(f"SK_Girl_Boot_{n}_Foot", [(s*.100, .070, .058, .044, .040), (s*.100, .0, .066, .056, .050), (s*.104, -.090, .056, .060, .040), (s*.106, -.150, .046, .046, .028)], C, 8, smooth=False), "Leather")
        add(box(f"SK_Girl_Boot_{n}_Sole", (s*.103, -.040, .012), (.118, .245, .024), C), "Sole")
        for i, z in enumerate((.150, .230, .310)):
            r = .060 + .010 * i
            add(tube(f"SK_Girl_Boot_{n}_Strap_{i+1:02d}", [(s*.100, .014, z, r, r + .007), (s*.100, .014, z + .022, r + .001, r + .008)], A, 8, smooth=False), "Strap")
            add(box(f"SK_Girl_Boot_{n}_Buckle_{i+1:02d}", (s*.100, .014 - r - .010, z + .011), (.022, .010, .026), A), "Brass")
        kp = [(s*.098, -.066, .545, .030, .010), (s*.098, -.080, .505, .046, .018), (s*.098, -.076, .455, .040, .014), (s*.098, -.060, .425, .022, .008)]
        add(tube(f"SK_Girl_KneePad_{n}", kp, A, 7, smooth=False), "Metal")
        add(tube(f"SK_Girl_KneePad_{n}_Strap", [(s*.098, -.004, .478, .061, .065), (s*.098, -.004, .500, .062, .066)], A, 12, smooth=False), "Strap")
    # belt, pouches, thigh holster
    add(wrap("SK_Girl_Belt", A, .968, 1.004, .019, 18, 1, smooth=False), "Leather")
    add(box("SK_Girl_Belt_Buckle", torso(.986, 0, .026), (.062, .012, .046), A), "Brass")
    add(box("SK_Girl_Belt_Buckle_Inset", torso(.986, 0, .033), (.034, .006, .022), A), "Strap")
    for i, a in enumerate((-1.10, -.62)):
        add(box(f"SK_Girl_Pouch_{i+1:02d}", torso(.962, a, .040), (.062, .040, .070), A, (0, 0, a*.9), .92), "Vest")
        add(box(f"SK_Girl_Pouch_{i+1:02d}_Flap", torso(.990, a, .043), (.067, .047, .022), A, (0, 0, a*.9)), "Leather")
    add(tube("SK_Girl_Holster_Strap_01", [(-.1055, .003, .680, .100, .107), (-.1055, .002, .705, .102, .109)], A, 14, smooth=False), "Strap")
    add(tube("SK_Girl_Holster_Strap_02", [(-.1060, .001, .610, .090, .097), (-.1060, .001, .632, .093, .100)], A, 14, smooth=False), "Strap")
    add(box("SK_Girl_Holster", (-.222, -.012, .665), (.036, .085, .150), A, (.06, -.06, 0), .74), "Leather")
    add(box("SM_Pistol_Slide_Holstered", (-.227, -.020, .748), (.026, .070, .034), A, (.06, -.06, 0)), "Metal")
    add(box("SM_Pistol_Grip_Holstered", (-.229, .026, .776), (.024, .036, .074), A, (-.50, -.06, 0)), "Strap")
    # choker, goggles, earring
    add(tube("SK_Girl_Choker", [(0, .002, 1.494, .0535, .0545), (0, .000, 1.514, .0510, .0520)], A, 14, smooth=False), "Strap")
    add(box("SK_Girl_Choker_Tag", (.0, -.056, 1.486), (.017, .006, .024), A, (.1, 0, .0)), "Brass")
    G = [[head(z, -pi + 2*pi*k/14, .034) + Vector((0, 0, .030 - .030*math.cos(2*pi*k/14 - pi))) for k in range(14)] for z in (1.722, 1.746)]
    add(grid(G, True, False, "SK_Girl_Goggles_Strap", A, (False, False)), "Strap")
    for s, n in ((1, "L"), (-1, "R")):
        d = Vector((s*.30, -1, .42)).normalized(); c = Vector((s*.048, -.128, 1.786))
        q = lambda a, r: (*(c + d*a), r, r)
        add(tube(f"SK_Girl_Goggles_{n}_Rim", [q(-.030, .036), q(.0, .043), q(.020, .041)], A, 8, smooth=False), "Brass")
        add(tube(f"SK_Girl_Goggles_{n}_Lens", [q(.012, .032), q(.024, .030)], A, 8, smooth=False), "Lens")
    add(box("SK_Girl_Goggles_Bridge", (0, -.146, 1.790), (.030, .016, .014), A, (-.4, 0, 0)), "Metal")
    add(box("SK_Girl_Earring_L", (.108, -.004, 1.608), (.010, .010, .034), A, (0, 0, .7)), "Brass")
    # set
    w = grid([[Vector((-3, 1.3, z)), Vector((3, 1.3, z))] for z in (0, 3.6)], False, False, "SM_Backdrop_Wall", S); add(w, "Wall", False)
    f = grid([[Vector((-3, y, 0)), Vector((3, y, 0))] for y in (-3, 1.3)], False, False, "SM_Backdrop_Floor", S); add(f, "Wall", False)
    om = outline_mat()
    for o, mat, ol in parts:
        o["paint"] = mat; o.data.materials.clear(); o.data.materials.append(None)
        if ol:
            o.data.materials.append(om)
            m = o.modifiers.new("Outline", "SOLIDIFY"); m.thickness = OUTLINE; m.offset = 1
            m.use_flip_normals = True; m.use_rim = False; m.material_offset = 1
    # consistent outward normals
    for o, _, _ in parts:
        if o.name.startswith("SM_Backdrop"): continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        if all(e.is_manifold for e in bm.edges): bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        else:
            c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts); ax = Vector((0, 0, 1))
            s = sum((f.calc_center_median() - c - ax*((f.calc_center_median()-c).z)).dot(f.normal)*f.calc_area() for f in bm.faces)
            if s < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(o.data); bm.free()
    return [p[0] for p in parts]

def apply_style(objs, mode):
    M = {}
    for k, (fn, size, org, ro, me, ss) in SPEC.items():
        M[k] = tex_mat("Girl_" + k, paint("Girl_" + k, fn, size, mode, org), mode, ro, me, ss)
    for o in objs: o.data.materials[0] = M[o["paint"]]

def light_and_camera(sc, S):
    def area(n, loc, target, size, power, color):
        l = bpy.data.lights.new(n, "AREA"); l.size = size; l.energy = power; l.color = color
        o = bpy.data.objects.new(n, l); o.location = loc; S.objects.link(o)
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area("Light_Key", (-1.5, -2.2, 2.5), (0, 0, 1.3), 1.0, 100, (1, .93, .84))
    area("Light_Fill", (2.2, -2.0, 1.3), (0, 0, 1.2), 2.0, 28, (.72, .84, 1))
    area("Light_Rim_L", (1.4, 1.1, 2.3), (0, 0, 1.4), .8, 13, (.45, 1, .78))
    area("Light_Rim_R", (-1.5, 1.1, 1.8), (0, 0, 1.2), .8, 26, (1, .55, .30))
    cam = bpy.data.cameras.new("Cam_StyleTest"); cam.lens = 70
    o = bpy.data.objects.new("Cam_StyleTest", cam); S.objects.link(o); sc.camera = o
    w = bpy.data.worlds.get("World_StyleTest") or bpy.data.worlds.new("World_StyleTest")
    w.use_nodes = True; bg = w.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (.10, .13, .15, 1); bg.inputs[1].default_value = .8
    sc.world = w
    return o

def aim(cam, loc, target, lens):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

SHOTS = {"full": ((.42, -3.15, 1.22), (.0, 0, .955), 50), "main": ((.40, -2.35, 1.42), (.0, 0, 1.33), 62), "face": ((.24, -1.15, 1.70), (.01, 0, 1.70), 85)}

def setup():
    sc, cols = fresh_scene()
    try: bpy.context.window.scene = sc
    except Exception: pass
    objs = build(cols); cam = light_and_camera(sc, cols["Set"])
    sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = False
    sc.cycles.transparent_max_bounces = 24; sc.view_settings.view_transform = "Standard"; sc.render.filter_size = 1.0
    return sc, objs, cam
