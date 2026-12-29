"""Jon F: guild adventurer sculpt. Builds SK_Girl.glb: every layer is its own closed, labeled, skinned mesh.
Coordinates: meters, Y up, facing +Z, her left side is +X. Rest pose is an A-pose on a standard humanoid skeleton."""
import numpy as np, json, struct, io, sys, math
from skimage.measure import marching_cubes
import fast_simplification
from PIL import Image
V = lambda *a: np.array(a, np.float32)

# ---------------------------------------------------------------- joints (left side; right side is mirrored)
J = {"Hips": V(0,1.005,0), "Spine": V(0,1.10,-.012), "Spine1": V(0,1.20,-.018), "Spine2": V(0,1.32,-.020), "Neck": V(0,1.478,-.015), "Head": V(0,1.567,.010),
     "UpLeg": V(.088,.955,.005), "Leg": V(.116,.530,.010), "Foot": V(.142,.108,-.030), "ToeBase": V(.166,.022,.082),
     "Shoulder": V(.042,1.440,-.018), "Arm": V(.158,1.424,-.030)}
d1 = V(.136,-.211,.007); d1 /= np.linalg.norm(d1); d2 = V(.159,-.190,.021); d2 /= np.linalg.norm(d2)
J["ForeArm"] = J["Arm"] + d1*.252; J["Hand"] = J["ForeArm"] + d2*.236
hx = d2; hz = V(0,0,1); hz = hz - hx*hx.dot(hz); hz /= np.linalg.norm(hz); hn = np.cross(hx, hz)   # hand axes: along, thumb side, palm normal
H = lambda a, b, c: J["Hand"] + hx*a + hz*b + hn*c
FING = {"Index": (.026, 1.0), "Middle": (.007, 1.08), "Ring": (-.012, 1.0), "Pinky": (-.030, .80)}
for n, (b, L) in FING.items():
    J[f"Hand{n}1"] = H(.082 - abs(b-.007)*.18, b, 0); J[f"Hand{n}2"] = H(.082+.036*L - abs(b-.007)*.18, b*1.08, -.003*0); J[f"Hand{n}3"] = H(.082+.062*L - abs(b-.007)*.18, b*1.12, 0)
J["HandThumb1"] = H(.022,.026,-.006); J["HandThumb2"] = H(.045,.044,-.012); J["HandThumb3"] = H(.066,.054,-.015)

# ---------------------------------------------------------------- distance functions; P = (|x|, y, z)
def ell(P, c, r, R=None):
    q = P - c
    if R is not None: q = q @ R
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r*r), axis=-1)
    return k0*(k0-1)/np.maximum(k1, 1e-6)
def cone(P, a, b, ra, rb):
    ab = b-a; t = np.clip((P-a) @ ab / ab.dot(ab), 0, 1)
    return np.linalg.norm(P - a - t[..., None]*ab, axis=-1) - (ra + (rb-ra)*t)
def sm(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b) - h*h*k*.25
def smx(a, b, k): return -sm(-a, -b, k)
def path(P, pts, k=.012):
    d = None
    for (a, ra), (b, rb) in zip(pts, pts[1:]):
        e = cone(P, a, b, ra, rb); d = e if d is None else sm(d, e, k)
    return d
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]], np.float32)
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]], np.float32)

def d_body(P):
    A, F, Hd, U, K, An = (J[k] for k in ("Arm","ForeArm","Hand","UpLeg","Leg","Foot"))
    # trunk
    d = ell(P, V(0,.985,-.004), V(.128,.100,.094))
    d = sm(d, ell(P, V(.074,.950,.000), V(.088,.105,.094)), .06)
    d = sm(d, ell(P, V(.074,.925,-.058), V(.084,.088,.080)), .045)                 # glutes
    d = sm(d, ell(P, V(0,1.120,-.004), V(.104,.150,.074)), .07)
    d = sm(d, ell(P, V(0,1.270,-.012), V(.122,.130,.090)), .06)                    # ribs
    d = sm(d, ell(P, V(0,1.375,-.016), V(.122,.070,.072)), .05)
    d = sm(d, cone(P, V(.020,1.430,-.012), V(.140,1.424,-.026), .034, .038), .045) # shoulder line
    d = sm(d, cone(P, V(.0,1.500,-.022), V(.095,1.436,-.030), .030, .024), .05)    # traps
    d = sm(d, ell(P, V(.066,1.340,-.075), V(.050,.075,.026), rz(.25)), .035)       # shoulder blades
    b = ell(P, V(.071,1.292,.070), V(.069,.067,.064), rx(-.10))                    # bust: full below, long slope above
    b = sm(b, cone(P, V(.074,1.392,.030), V(.073,1.310,.074), .026, .052), .045)
    d = sm(d, b, .022)
    d = sm(d, cone(P, V(0,1.455,-.018), V(0,1.600,-.002), .0395, .0365), .035)     # neck
    d = sm(d, cone(P, V(.010,1.432,.040), V(.030,1.545,-.010), .008, .010), .020)  # neck muscle
    d = sm(d, cone(P, V(.014,1.427,.041), V(.075,1.438,.034), .0068, .0070), .014) # collarbone
    d = sm(d, cone(P, V(.075,1.438,.034), V(.142,1.446,-.004), .0070, .0075), .014)
    # sculpted muscle lines
    d = smx(d, -cone(P, V(0,1.245,.098), V(0,1.075,.083), .0105, .0105), .022)     # center line
    d = smx(d, -cone(P, V(.050,1.190,.094), V(.058,1.040,.092), .0095, .012), .030) # side of abs
    d = smx(d, -cone(P, V(.030,1.158,.1005), V(-.030,1.158,.1005), .0125, .0125), .012)
    d = smx(d, -cone(P, V(.030,1.112,.0955), V(-.030,1.112,.0955), .0120, .0120), .012)
    d = smx(d, -ell(P, V(0,1.066,.080), V(.0062,.0115,.013)), .008)                # navel
    d = smx(d, -cone(P, V(.105,1.050,.082), V(.040,.950,.108), .012, .012), .026)  # hip line
    d = smx(d, -cone(P, V(0,1.400,-.104), V(0,1.040,-.096), .0135, .0125), .035)   # spine
    d = smx(d, -cone(P, V(0,.965,-.160), V(0,.880,-.150), .010, .010), .020)
    d = smx(d, -ell(P, V(.034,1.012,-.108), V(.010,.012,.012)), .016)              # back dimples
    # legs
    M = (U+K)/2
    l = path(P, [(U+V(.000,-.01,0), .088), (U*.62+K*.38+V(.000,0,.004), .072), (U*.25+K*.75, .0545), (K+V(0,.02,0), .0470)], .04)
    l = sm(l, ell(P, V(.118,.810,.004), V(.054,.150,.074), rz(.06)), .04)          # outer thigh
    l = sm(l, ell(P, V(.078,.800,.012), V(.052,.115,.072)), .04)                   # inner thigh
    l = sm(l, ell(P, V(.108,.710,.030), V(.043,.110,.046), rz(.05)), .04)          # front thigh
    l = sm(l, ell(P, K+V(0,.004,.020), V(.031,.040,.031)), .035)                   # kneecap
    l = sm(l, cone(P, K+V(0,-.02,.0), An+V(0,.02,.004), .0465, .0310), .045)
    l = sm(l, ell(P, V(.118,.415,-.024), V(.046,.105,.049), rz(.06)), .03)         # calf
    l = sm(l, ell(P, V(.140,.405,-.010), V(.028,.080,.036), rz(.06)), .03)
    l = smx(l, -cone(P, K+V(.018,-.034,.053), K+V(-.018,-.034,.053), .006, .006), .022)
    l = sm(l, path(P, [(An+V(0,.0,-.012), .032), (V(.156,.045,.035), .030), (V(.170,.030,.120), .024)], .02), .03)
    d = sm(d, l, .030)
    # arms
    a = path(P, [(A+V(-.006,.000,0), .0400), (A*.7+F*.3, .0345), (A*.25+F*.75, .0300), (F, .0285)], .03)
    a = sm(a, ell(P, A+V(.006,-.014,.002), V(.038,.050,.041)), .030)               # deltoid
    a = sm(a, ell(P, A*.55+F*.45+V(.004,.004,.012), V(.025,.056,.0255), rz(.57)), .025)
    a = sm(a, ell(P, F*.72+Hd*.28+V(.004,.003,0), V(.0275,.062,.028), rz(.70)), .025)
    a = sm(a, cone(P, F, Hd, .0300, .0205), .025)
    d = sm(d, a, .034)
    d = sm(d, cone(P, V(.118,1.405,.030), V(.075,1.345,.066), .020, .020), .035)   # chest to arm
    return d

def d_hand(P):
    d = path(P, [(H(-.030,0,0), .0205), (H(.008,-.001,0), .0215)], .01)
    for n, (b, L) in FING.items():
        k = J[f"Hand{n}1"]; d = sm(d, cone(P, H(.012, b*.62, 0), k, .0150, .0122), .012)
    for n in FING:
        a, b, c = (J[f"Hand{n}{i}"] for i in (1,2,3)); t = c + (c-b)*.85
        d = sm(d, path(P, [(a, .0100), (b, .0088), (c, .0080), (t, .0060)], .004), .0055)
    a, b, c = (J[f"HandThumb{i}"] for i in (1,2,3))
    return sm(d, path(P, [(H(.004,.010,-.004), .0165), (a, .0140), (b, .0108), (c, .0095), (c+(c-b)*.8, .0066)], .008), .010)

HS, HC = 1.17, V(0,1.572,-.004)
def d_head(P): return _head((P - HC)/HS + HC) * HS
def _head(P):
    d = ell(P, V(0,1.722,-.012), V(.0815,.0930,.0960))
    d = sm(d, ell(P, V(0,1.676,.020), V(.0705,.0640,.0610)), .03)
    d = sm(d, ell(P, V(.034,1.649,.034), V(.0280,.0250,.0290)), .028)              # full cheeks
    j = path(P, [(V(.049,1.655,.004), .0215), (V(.0265,1.6190,.0330), .0125), (V(.0040,1.5920,.0560), .0062), (V(0,1.5905,.0572), .0058)], .012)  # jaw curves into a small chin
    d = sm(d, j, .020)
    d = smx(d, -ell(P, V(.0350,1.654,.1085), V(.034,.030,.0230)), .024)            # broad, shallow eye planes
    d = sm(d, cone(P, V(0,1.650,.0755), V(0,1.6345,.0850), .0030, .0024), .016)    # just a hint of a nose
    d = sm(d, cone(P, V(0,1.634,.0560), V(0,1.6020,.0500), .0185, .0120), .014)   # muzzle: straight line from nose to chin
    d = sm(d, cone(P, V(0,1.500,-.012), V(0,1.612,-.010), .0310, .0310), .008)
    e = ell(P, V(.0835,1.655,-.010), V(.0075,.0250,.0155), rz(-.18))
    e = smx(e, -ell(P, V(.0920,1.657,-.006), V(.0055,.0155,.0090)), .004)
    return sm(d, e, .006)

# ---------------------------------------------------------------- meshing
def field(fn, lo, hi, res, signed=False):
    ax = [np.arange(l, h + res, res, dtype=np.float32) for l, h in zip(lo, hi)]
    out = np.empty([len(a) for a in ax], np.float32)
    for i in range(0, len(ax[0]), 16):
        P = np.stack(np.meshgrid(ax[0][i:i+16], ax[1], ax[2], indexing="ij"), -1)
        out[i:i+16] = fn(P)
    return out, ax
def surface(fn, lo, hi, res, tris=None, sided=False):
    """sided=False: symmetric, evaluated for x >= 0 and mirrored. sided=True: fn receives signed x."""
    if not sided: lo = (0, lo[1], lo[2])
    f, ax = field(fn, lo, hi, res)
    if not sided: f = np.concatenate([f[:0:-1], f]); x0 = -ax[0][-1]
    else: x0 = ax[0][0]
    f = np.pad(f, 1, constant_values=1.0)
    v, t, _, _ = marching_cubes(f, 0.0, spacing=(res,)*3, gradient_direction="ascent")
    v = (v + np.array([x0, ax[1][0], ax[2][0]]) - res).astype(np.float32)
    if tris and len(t) > tris:
        v, t = fast_simplification.simplify(v, t.astype(np.int32), target_count=tris, agg=3)
        v = v.astype(np.float32)
    return v, np.asarray(t, np.int64)
def grad(fn, v, sided=False, e=.0015):
    def F(p):
        q = p.copy()
        if not sided: q[:, 0] = np.abs(q[:, 0])
        return fn(q)
    g = np.stack([F(v + o) - F(v - o) for o in np.eye(3, dtype=np.float32)*e], -1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
def orient(v, t, n):
    fn = np.cross(v[t[:,1]]-v[t[:,0]], v[t[:,2]]-v[t[:,0]]); bad = (fn * n[t].mean(1)).sum(1) < 0
    if bad.mean() > .5: t = t[:, ::-1]
    return t

# clothing is cut from the body's own surface, so it can never poke through or float
def shell(base, out, inn, region):
    def f(P):
        d = base(np.concatenate([np.abs(P[..., :1]), P[..., 1:]], -1))
        return np.maximum(np.maximum(d - out, -(d + inn)), region(P))
    return f
def box_r(P, lo, hi): return np.max(np.maximum(np.array(lo, np.float32) - P, P - np.array(hi, np.float32)), axis=-1)
