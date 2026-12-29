from sculpt import *
import sys
# ================================================================ rig
def q_from_m(m):
    w = math.sqrt(max(0, 1+m[0,0]+m[1,1]+m[2,2]))/2; x = math.sqrt(max(0, 1+m[0,0]-m[1,1]-m[2,2]))/2
    y = math.sqrt(max(0, 1-m[0,0]+m[1,1]-m[2,2]))/2; z = math.sqrt(max(0, 1-m[0,0]-m[1,1]+m[2,2]))/2
    return [math.copysign(x, m[2,1]-m[1,2]), math.copysign(y, m[0,2]-m[2,0]), math.copysign(z, m[1,0]-m[0,1]), w]
def m_from_q(q):
    x,y,z,w = q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
REST = json.load(open('rest_axes.json'))            # joint axes of the standard humanoid layout
SC = 1.0140002
B = []                                              # name, parent, world position, world rotation
def mir(p): return V(-p[0], p[1], p[2])
def bone(n, par, pos, rot): B.append([n, par, np.array(pos, float), np.array(rot, float)])
P_ = "mixamorig:"
def std(n, par, pos): bone(P_+n, P_+par if par else None, pos, REST[n])
std("Hips", None, J["Hips"]); std("Spine","Hips",J["Spine"]); std("Spine1","Spine",J["Spine1"]); std("Spine2","Spine1",J["Spine2"]); std("Neck","Spine2",J["Neck"]); std("Head","Neck",J["Head"])
for S, f in (("Left", lambda p: p), ("Right", mir)):
    std(S+"UpLeg","Hips",f(J["UpLeg"])); std(S+"Leg",S+"UpLeg",f(J["Leg"])); std(S+"Foot",S+"Leg",f(J["Foot"])); std(S+"ToeBase",S+"Foot",f(J["ToeBase"]))
    std(S+"Shoulder","Spine2",f(J["Shoulder"])); std(S+"Arm",S+"Shoulder",f(J["Arm"])); std(S+"ForeArm",S+"Arm",f(J["ForeArm"])); std(S+"Hand",S+"ForeArm",f(J["Hand"]))
    for F in ("Thumb","Index","Middle","Ring","Pinky"):
        for i in (1,2,3): std(f"{S}Hand{F}{i}", S+"Hand" if i == 1 else f"{S}Hand{F}{i-1}", f(J[f"Hand{F}{i}"]))
I3 = np.eye(3)
hp = lambda p: (V(*p) - HC)*HS + HC
bone("Jiggle_Bust_L", P_+"Spine2", V(.066,1.335,.020), I3); bone("Jiggle_Bust_L_Tip", "Jiggle_Bust_L", V(.071,1.290,.120), I3)
bone("Jiggle_Bust_R", P_+"Spine2", V(-.066,1.335,.020), I3); bone("Jiggle_Bust_R_Tip", "Jiggle_Bust_R", V(-.071,1.290,.120), I3)
PONY = [hp(p) for p in ((0,1.800,-.075),(.020,1.815,-.135),(.050,1.740,-.180),(.070,1.620,-.190),(.080,1.490,-.180))]
for i, p in enumerate(PONY): bone(f"Jiggle_Ponytail_{i+1}", P_+"Head" if i == 0 else f"Jiggle_Ponytail_{i}", p, I3)
BI = {b[0]: i for i, b in enumerate(B)}; b_ = lambda n: BI[P_+n] if P_+n in BI else BI[n]

# ================================================================ skinning
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def skin(v, only=None):
    n = len(v); W = np.zeros((n, len(B)), np.float32)
    if only: W[:, b_(only)] = 1; return W
    x, y, z = np.abs(v[:,0]), v[:,1], v[:,2]; L = v[:,0] >= 0
    left = ss(-.022, .022, v[:,0])
    # trunk by height
    ks = [("Hips",1.03),("Spine",1.13),("Spine1",1.245),("Spine2",1.45),("Neck",1.545),("Head",9)]
    rem = np.ones(n, np.float32)
    for (k, yy), hw in zip(ks[:-1], (.05,.05,.05,.035,.028)):
        up = ss(yy-hw, yy+hw, y); W[:, b_(k)] += rem*(1-up); rem = rem*up
    W[:, b_("Head")] += rem
    def push(names, f):              # take fraction f from what is there and give it to left/right bones
        nonlocal W
        W *= (1-f)[:, None]; W[:, b_("Left"+names)] += f*left; W[:, b_("Right"+names)] += f*(1-left)
    A, Fo, Ha, U, K, An, To = (J[k] for k in ("Arm","ForeArm","Hand","UpLeg","Leg","Foot","ToeBase"))
    push("UpLeg", ss(1.005, .895, y + .35*np.maximum(0, x-.06)*0) * ss(.0, .03, np.maximum(x, ss(.93,.88,y)*.03)))
    push("Leg", ss(K[1]+.050, K[1]-.045, y)); push("Foot", ss(An[1]+.030, An[1]-.020, y))
    push("ToeBase", ss(To[2]-.030, To[2]+.015, z) * ss(.12, .09, y))
    # arms: distance along the limb from the shoulder joint
    ad = d1; s = (np.stack([x, y, z], 1) - A) @ ad; sh = ss(.040, .115, x) * ss(1.36, 1.405, y)
    arm_side = ss(.118, .172, x + .30*(y-1.40)*(y < 1.40)) * (y > .80) * (x > .118 + np.clip((1.36-y)*.55, 0, 1))
    push("Shoulder", sh*.75*(arm_side < .99)); push("Arm", arm_side)
    f = ss(-.040, .040, (np.stack([x,y,z],1)-Fo) @ d2) * (arm_side > 0); push("ForeArm", f)
    push("Hand", ss(-.030, .020, (np.stack([x,y,z],1)-Ha) @ d2) * (arm_side > 0))
    # bust
    d = np.linalg.norm((np.stack([x,y,z],1) - V(.071,1.300,.080)) / V(.088,.095,.075), axis=1)
    bw = .9*ss(1.12, .35, d) * ss(.030, .070, z); W *= (1-bw)[:, None]; W[:, BI["Jiggle_Bust_L"]] += bw*left; W[:, BI["Jiggle_Bust_R"]] += bw*(1-left)
    return W
def skin_hand(v):
    n = len(v); W = np.zeros((n, len(B)), np.float32); p = np.abs(v[:, :1]); p = np.concatenate([p, v[:, 1:]], 1) - J["Hand"]
    a, b = p @ hx, p @ hz; S = np.where(v[:,0] >= 0, 0, 1); rem = np.ones(n)
    cand = np.stack([np.abs(b - FING[f][0]*(1+.10*ss(.08,.15,a))) for f in FING], 1); idx = cand.argmin(1)
    th = (b > .036 + .12*np.maximum(0, .02-a)) & (a < .092) & (a > -.005) | ((a < .075) & (b > .034))
    for k, s in enumerate(("Left","Right")):
        m = S == k; w = ss(-.045, .005, a[m]); W[np.where(m)[0], b_(s+"ForeArm")] += 1-w; W[np.where(m)[0], b_(s+"Hand")] += w
        for fi, f in enumerate(FING):
            q = np.where(m & (idx == fi) & ~th)[0]
            for i in (1,2,3):
                j = (J[f"Hand{f}{i}"] - J["Hand"]) @ hx; t = ss(j-.008, j+.008, a[q]); W[q] *= (1-t)[:, None]; W[q, b_(f"{s}Hand{f}{i}")] += t
        q = np.where(m & th)[0]
        for i in (1,2,3):
            jp = J[f"HandThumb{i}"]; dr = J["HandThumb3"]-J["HandThumb1"]; dr = dr/np.linalg.norm(dr)
            t = ss(-.012, .010, (np.concatenate([np.abs(v[q,:1]), v[q,1:]],1) - jp) @ dr); W[q] *= (1-t)[:, None]; W[q, b_(f"{s}HandThumb{i}")] += t
    return W

# ================================================================ parts
PARTS = []   # name, v, t, n, uv, W, texture key, outline width
def add(name, v, t, n, uv, W, tex, ol=.0026): PARTS.append((name, v.astype(np.float32), t, n.astype(np.float32), uv.astype(np.float32), W, tex, ol))
def front_uv(v): return np.stack([v[:,0], v[:,1]], 1)
def flat(v, t):  # hard facets
    vv = v[t].reshape(-1, 3); n = np.cross(vv[1::3]-vv[::3], vv[2::3]-vv[::3]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return vv, np.arange(len(vv)).reshape(-1, 3), np.repeat(n, 3, 0)
def sm_part(name, fn, lo, hi, res, tris, tex, W=None, sided=False, ol=.0026, uv=None, nfix=None):
    v, t = surface(fn, lo, hi, res, tris, sided); n = grad(fn, v, sided); t = orient(v, t, n)
    if nfix is not None: n = nfix(v, n)
    add(name, v, t, n, (uv or front_uv)(v), skin(v) if W is None else W(v), tex, ol)
absx = lambda P: np.abs(P[..., 0])
X_, Y_, Z_ = (lambda P: P[..., 0]), (lambda P: P[..., 1]), (lambda P: P[..., 2])

# --- body, cut into removable pieces that share their edge vertices
v, t = surface(d_body, (0,.0,-.2), (.47,1.60,.2), .0055, 46000); n = grad(d_body, v); t = orient(v, t, n); W = skin(v)
c = v[t].mean(1); ax, ay = np.abs(c[:,0]), c[:,1]
arm = (ax > .150 + np.clip((1.40-ay)*.62, 0, 1)) & (ay > .85) & (ay > 1.0-(ax-.2)*.0) & ((c[:,1] < 1.40+.1) )
arm &= ((np.stack([ax, ay, c[:,2]],1) - J["Arm"]) @ d1 > .012)
fore = arm & ((np.stack([ax, ay, c[:,2]],1) - J["ForeArm"]) @ d2 > 0)
leg = ay < .872; shin = ay < J["Leg"][1]; neck = (ay > 1.478) & (ax < .08)
sd = c[:,0] >= 0
reg = {"Torso": ~arm & ~leg & ~neck, "Neck": neck}
for s, m in (("L", sd), ("R", ~sd)):
    reg["Arm_Upper_"+s] = arm & ~fore & m; reg["Arm_Fore_"+s] = fore & m; reg["Leg_Thigh_"+s] = leg & ~shin & m; reg["Leg_Shin_"+s] = shin & m
for k, m in reg.items():
    tt = t[m]; u, inv = np.unique(tt, return_inverse=True); add("SK_Girl_"+k+"_Flesh", v[u], inv.reshape(-1,3), n[u], front_uv(v[u]), W[u], "Skin")
# --- hands, low poly on purpose
v, t = surface(d_hand, (0,.84,-.09), (.62,1.10,.10), .0032, 2600); n = grad(d_hand, v); t = orient(v, t, n)
for s, m in (("L", 1), ("R", -1)):
    q = (v[t].mean(1)[:,0]*m > 0); tt = t[q]; u, inv = np.unique(tt, return_inverse=True); vv, nn, tt = v[u], n[u], inv.reshape(-1,3)
    fv, ft, fn_ = flat(vv, tt); mixn = fn_*.75 + nn[tt.reshape(-1)]*.25; mixn /= np.linalg.norm(mixn, axis=1, keepdims=True)
    add("SK_Girl_Hand_"+s+"_Flesh", fv, ft, mixn, front_uv(fv), skin_hand(fv), "Skin", .0018)
# --- head: shading normals eased toward a simple ball so cel shadows stay clean, as in anime
def face_n(v, n):
    b = v - hp((0,1.690,-.03)); b[:,1] *= .55; b /= np.linalg.norm(b, axis=1, keepdims=True); w = (ss(-.02,.04,v[:,2]) * .93)[:,None]; m = n*(1-w) + b*w; return m/np.linalg.norm(m, axis=1, keepdims=True)
sm_part("SK_Girl_Head_Flesh", d_head, (0,1.52,-.17), (.13,1.88,.15), .0030, 15000, "Face", W=lambda v: skin(v, "Head"), nfix=face_n)

def face_z(x, y):   # find the face surface under a point, looking from the front
    p = np.stack([np.abs(x), y, np.full_like(x, .16)], -1).astype(np.float32)
    for _ in range(60): p[..., 2] -= np.clip(d_head(p), -.004, .01)*.8
    return p
def patch(name, cx, cy, w, h, lift, tex, nx=14, ny=12):
    gx, gy = np.meshgrid(np.linspace(cx-w/2, cx+w/2, nx+1), np.linspace(cy-h/2, cy+h/2, ny+1)); p = face_z(gx.ravel().astype(np.float32), gy.ravel().astype(np.float32))
    p[:,0] = gx.ravel(); n = grad(d_head, p); v = p + n*lift; i = np.arange((nx+1)*(ny+1)).reshape(ny+1, nx+1)
    a, b, c_, d = i[:-1,:-1].ravel(), i[:-1,1:].ravel(), i[1:,1:].ravel(), i[1:,:-1].ravel(); t = np.concatenate([np.stack([a,b,c_],1), np.stack([a,c_,d],1)])
    add(name, v, t, face_n(v, n), front_uv(v), skin(v, "Head"), tex, 0)
EX, EY = .0425, float(hp((0,1.6690,0))[1])
for s, m in (("L",1),("R",-1)): patch("SK_Girl_Eye_"+s+"_Iris", EX*m, EY, .052, .066, .0007, "Iris")
patch("SK_Girl_Eyelids", 0, EY+.008, .186, .108, .0014, "Lids", 40, 22)

# --- clothing: offset copies of the body surface
def Rg(f): return lambda P: f(absx(P), Y_(P), Z_(P))
top = lambda x,y,z: np.maximum(np.maximum(1.198-y, y - np.minimum(1.372 + 2.2*np.maximum(x-.058,0), 1.475)), np.maximum(x-.137-.10*np.maximum(1.33-y,0), np.where(z > 0, y-(1.352+np.maximum(0,(x-.050))*4.0), y-(1.400+np.maximum(0,(x-.050))*3.0))))
sm_part("SK_Girl_Top_D0", shell(d_body, .0042, .006, Rg(top)), (0,1.17,-.16), (.22,1.50,.20), .0036, 15000, "Top")
under = lambda x,y,z: np.maximum(np.maximum(.878-y, y-(.966+x*.20)), .890+np.maximum(0,x-.035)*1.05-y)
sm_part("SK_Girl_Underwear", shell(d_body, .0022, .006, Rg(under)), (0,.85,-.18), (.20,1.04,.16), .0036, 6000, "Under", ol=.0016)
shorts = lambda x,y,z: np.maximum(y-1.012, (.846-.10*np.maximum(x-.10,0))-y)
sm_part("SK_Girl_Shorts_D0", shell(d_body, .0082, .006, Rg(shorts)), (0,.80,-.19), (.24,1.04,.17), .0040, 13000, "Shorts")
hem = lambda x,y,z: np.maximum(y-(.862-.10*np.maximum(x-.10,0)), (.836-.10*np.maximum(x-.10,0))-y)
sm_part("SK_Girl_Shorts_Hem", shell(d_body, .0118, .004, Rg(hem)), (0,.80,-.19), (.24,.90,.17), .0036, 5000, "Strap")
corset = lambda x,y,z: np.maximum(1.020-y-.10*np.maximum(.05-x,0)*(z>0), y-(1.178-.55*np.maximum(.05-x,0)*(z>0)))
vest_o = lambda x,y,z: np.where(z > -.02, (.082+.030*ss(1.40,1.20,y))-x, -1)
vest = lambda x,y,z: np.maximum(np.maximum(1.150-y, y-1.470), np.maximum(vest_o(x,y,z), x-(.150+.11*np.maximum(1.36-y,0))))
sm_part("SK_Girl_Vest_D0", shell(d_body, .0145, -.0010, Rg(vest)), (0,1.12,-.18), (.25,1.50,.20), .0040, 15000, "Vest")
trim = lambda x,y,z: np.maximum(np.maximum(1.143-y, y-1.470), np.maximum(np.maximum(vest_o(x,y,z)-.004, x-(.153+.11*np.maximum(1.36-y,0))), np.minimum(y-1.172, np.where(z > -.02, x-(.103+.030*ss(1.40,1.20,y)), 1))))
sm_part("SK_Girl_Vest_Trim", shell(d_body, .0185, .0000, Rg(trim)), (0,1.12,-.18), (.25,1.50,.20), .0036, 11000, "Trim")
belt = lambda x,y,z: np.abs(y-(1.000-.05*x)) - .0165
sm_part("SK_Girl_Belt", shell(d_body, .0150, -.0040, Rg(belt)), (0,.96,-.18), (.20,1.04,.16), .0034, 5000, "Leather")
J_K, J_A = J["Leg"], J["Foot"]
boot_b = lambda P: sm(d_body(P), path(P, [(J_A+V(0,.01,-.018), .043), (V(.150,.050,.020), .043), (V(.168,.040,.108), .036)], .03), .03)
boot = lambda P: np.maximum(sm(boot_b(P) - .0105, 1e3, .001), Y_(P)-.470)
boot2 = lambda P: np.maximum(boot(P), .012-Y_(P))
sm_part("SK_Girl_Boots_D0", boot2, (0,0,-.14), (.26,.50,.20), .0045, 12000, "Leather")
cuff = lambda P: np.maximum(np.maximum(d_body(P)-.0205, np.abs(Y_(P)-.450)-.026), -(d_body(P)-.004))
sm_part("SK_Girl_Boots_Cuff", cuff, (0,.40,-.14), (.24,.50,.14), .0036, 5000, "Trim")
sole = lambda P: np.maximum(boot_b(P)-.0165, np.abs(Y_(P)-.012)-.013)
sm_part("SK_Girl_Boots_Sole", sole, (0,-.01,-.14), (.26,.05,.20), .0040, 3000, "Strap")
def glove_w(v):
    q = np.concatenate([np.abs(v[:,:1]), v[:,1:]], 1); w = ss(-.060, -.040, (q - J['Hand']) @ d2)[:, None]; return skin(v)*(1-w) + skin_hand(v)*w
al = lambda P: (np.stack([absx(P), Y_(P), Z_(P)], -1) - J["Hand"]) @ d2
glove_b = lambda P: sm(d_body(P), d_hand(P), .010)
sm_part("SK_Girl_Gloves_D0", lambda P: np.maximum(np.maximum(glove_b(P)-.0050, -(glove_b(P)+.004)), np.maximum(al(P)-.066, -.150-al(P))), (0,.90,-.10), (.58,1.22,.10), .0034, 9000, "Leather", W=glove_w)
sm_part("SK_Girl_Gloves_Cuff", lambda P: np.maximum(np.maximum(glove_b(P)-.0100, -glove_b(P)), np.abs(al(P)+.150)-.013), (0,1.05,-.10), (.45,1.25,.10), .0032, 3000, "Trim")
# ================================================================ hard-surface helpers
def cr(pts, n):
    P = np.array([pts[0]]+list(pts)+[pts[-1]], float); m = len(pts)-1; o = []
    for i in range(n+1):
        t = i/n*m; k = min(int(t), m-1); f = t-k; a,b,c,d = P[k:k+4]
        o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return np.array(o)
def tube(pts, segs, rings=None, side=(1,0,0), twist=0.0, lens=1.0):
    P = cr(pts, rings) if rings else np.array(pts, float); side = np.array(side, float); rows = []
    for i, p in enumerate(P):
        t = P[min(i+1,len(P)-1),:3]-P[max(i-1,0),:3]; t /= np.linalg.norm(t); s = side - t*side.dot(t); s /= np.linalg.norm(s); f = np.cross(t, s)
        a = twist + 2*np.pi*np.arange(segs)/segs; rows.append(p[:3] + np.outer(np.cos(a)*p[3], s) + np.outer(np.sign(np.sin(a))*np.abs(np.sin(a))**lens*p[4], f))
    v = np.concatenate(rows); T = []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]); uv = []
    for i in range(len(P)-1):
        for k in range(segs):
            a,b,c,d = i*segs+k, i*segs+(k+1)%segs, (i+1)*segs+(k+1)%segs, (i+1)*segs+k; T += [(a,b,c),(a,c,d)]
            u0,u1 = k*.02, (k+1)*.02; uv += [(u0,L[i]),(u1,L[i]),(u1,L[i+1]),(u0,L[i]),(u1,L[i+1]),(u0,L[i+1])]
    for e, base in ((0,0),(1,(len(P)-1)*segs)):
        for k in range(1,segs-1): T.append((base,base+k+1,base+k) if e == 0 else (base,base+k,base+k+1)); uv += [(0,L[-1]*e),(.01,L[-1]*e),(.02,L[-1]*e)]
    return v, np.array(T), np.array(uv)
def fix_out(v, t):
    vol = np.einsum('ij,ij->i', v[t[:,0]], np.cross(v[t[:,1]], v[t[:,2]])).sum(); return vol > 0
def hard(name, v, t, uv, W, tex, ol=.0026):
    if not fix_out(v - v.mean(0), t): t = t[:, ::-1]; uv = uv.reshape(-1,3,2)[:, ::-1].reshape(-1,2)
    fv, ft, fn_ = flat(np.asarray(v), t); add(name, fv, ft, fn_, uv, W(fv) if callable(W) else W, tex, ol)
def boxm(c, s, ax=np.eye(3), taper=1.0):
    v = np.array([np.array(c) + ax @ (np.array([a*s[0]/2*(taper if b < 0 else 1), b*s[1]/2, d*s[2]/2*(taper if b < 0 else 1)])) for a in (-1,1) for b in (-1,1) for d in (-1,1)])
    q = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; T = []; uv = []
    for a,b,c_,d in q: T += [(a,b,c_),(a,c_,d)]; uv += [(0,0),(.03,0),(.03,.03),(0,0),(.03,.03),(0,.03)]
    return v, np.array(T), np.array(uv)
def on(P0, off=0.0, base=None):   # nearest point on the body and its axes
    base = base or (lambda q: d_body(np.concatenate([np.abs(q[..., :1]), q[..., 1:]], -1)))
    p = np.array([P0], np.float32)
    for _ in range(40):
        g = np.stack([base(p+o)-base(p-o) for o in np.eye(3,dtype=np.float32)*.002], -1); g /= np.linalg.norm(g); p = p - g*base(p)[..., None]*.9
    n = g[0]; up = np.array([0,1,0.]) - n*n[1]; up /= np.linalg.norm(up); return p[0]+n*off, np.stack([np.cross(up, n), up, n], 1)
rig1 = lambda bone_: (lambda v: skin(v, bone_))
avg = lambda c: (lambda v: np.repeat(skin(np.array([c], np.float32)), len(v), 0))
# ================================================================ accessories
def strap(name, y0, hh, tex, lim=1, offv=.0062, res=.0032):
    sm_part(name, lambda P: np.maximum(np.maximum(np.maximum(d_body(np.concatenate([absx(P)[...,None],P[...,1:]],-1))-offv, -(d_body(np.concatenate([absx(P)[...,None],P[...,1:]],-1))+.003)), np.abs(Y_(P)-y0)-hh), .01-lim*X_(P)), (-.25 if lim < 0 else 0,y0-.03,-.15), (0 if lim < 0 else .25,y0+.03,.15), res, 2200, tex, sided=True)
strap("SK_Girl_Thigh_Strap_01", .775, .010, "Strap", -1); strap("SK_Girl_Thigh_Strap_02", .715, .010, "Strap", -1); strap("SK_Girl_Thigh_Band", .690, .013, "Trim", 1)
sm_part("SK_Girl_Choker", lambda P: np.maximum(np.maximum(d_body(P)-.0045, -(d_body(P)+.003)), np.abs(Y_(P)-1.512)-.0095), (0,1.49,-.08), (.07,1.535,.06), .0026, 1800, "Strap")
p, ax = on((0,1.500,.05), .006); hard("SK_Girl_Choker_Gem", *tube([(*(p+ax[:,2]*-.004),.010,.013),(*(p+ax[:,2]*.004),.007,.009)],6,side=ax[:,0]), avg(p), "Gem", .0014)
p, ax = on((0,.999,.12), .017); hard("SK_Girl_Belt_Buckle", *boxm(p, (.058,.042,.010), ax), avg(p), "Brass"); hard("SK_Girl_Belt_Buckle_Gem", *boxm(p+ax[:,2]*.006, (.024,.018,.008), ax), avg(p), "Gem", .0012)
for i, (x0, z0) in enumerate(((-.085,.09),(-.140,.02),(.150,-.03))):
    p, ax = on((x0,.975,z0), .030); hard(f"SK_Girl_Pouch_{i+1:02d}", *boxm(p-ax[:,1]*.012, (.052,.060,.030), ax, .88), avg(p), "Vest"); hard(f"SK_Girl_Pouch_{i+1:02d}_Flap", *boxm(p+ax[:,1]*.012, (.057,.022,.036), ax), avg(p), "Trim"); hard(f"SK_Girl_Pouch_{i+1:02d}_Stud", *boxm(p+ax[:,1]*.006+ax[:,2]*.019, (.010,.010,.006), ax), avg(p), "Brass", .001)
p, ax = on((-.20,.745,0), .016); thigh = lambda v: skin(v, P_+"RightUpLeg")
hard("SK_Girl_Holster", *boxm(p-ax[:,1]*.020, (.070,.120,.026), ax, .72), thigh, "Leather"); hard("SK_Girl_Holster_Trim", *boxm(p+ax[:,1]*.040, (.076,.016,.031), ax), thigh, "Trim")
hard("SM_Dagger_Grip", *tube([(*(p+ax[:,1]*.045),.010,.008),(*(p+ax[:,1]*.115),.009,.008)],6,side=ax[:,0]), thigh, "Strap", .0018); hard("SM_Dagger_Pommel", *tube([(*(p+ax[:,1]*.115),.013,.011),(*(p+ax[:,1]*.130),.008,.007)],6,side=ax[:,0]), thigh, "Brass", .0018)
# pauldron: three overlapping faceted plates on her left shoulder
A = J["Arm"].astype(float); dn = d1.astype(float); outv = np.cross(np.array([0,0,1.]), dn); outv /= np.linalg.norm(outv)
for i, (s0, r, dz) in enumerate(((-.030,.066,.0),(.022,.062,.0),(.062,.055,.0))):
    ang = np.linspace(-1.75, 1.75, 8); rows = []
    for ds, rr in ((-.004,.80),(.020,1.0),(.050,1.04),(.054,.98)):
        c0 = A + dn*(s0+ds); rows.append(np.stack([c0 + outv*math.cos(a)*r*rr + np.array([0,0,1.])*math.sin(a)*r*rr*.98 for a in ang]))
    R0 = np.array(rows); R1 = np.stack([(R0[k]-(A+dn*s0))*.93+(A+dn*s0) for k in range(len(R0))]); m_, k_ = R0.shape[:2]; v = np.concatenate([R0.reshape(-1,3), R1.reshape(-1,3)]); T = []
    q4 = lambda a,b,c,d: T.extend([(a,b,c),(a,c,d)]); I = lambda o,i_,j_: o*m_*k_+i_*k_+j_
    for a in range(m_-1):
        for b in range(k_-1): q4(I(0,a,b),I(0,a,b+1),I(0,a+1,b+1),I(0,a+1,b)); q4(I(1,a,b+1),I(1,a,b),I(1,a+1,b),I(1,a+1,b+1))
        q4(I(0,a,0),I(0,a+1,0),I(1,a+1,0),I(1,a,0)); q4(I(0,a+1,k_-1),I(0,a,k_-1),I(1,a,k_-1),I(1,a+1,k_-1))
    for b in range(k_-1): q4(I(0,0,b+1),I(0,0,b),I(1,0,b),I(1,0,b+1)); q4(I(0,m_-1,b),I(0,m_-1,b+1),I(1,m_-1,b+1),I(1,m_-1,b))
    T = np.array(T); uv = np.stack([v[T.reshape(-1)][:,2], v[T.reshape(-1)][:,1]], 1)
    mid = v[T[0]].mean(0) - (A+dn*s0); nn = np.cross(v[T[0][1]]-v[T[0][0]], v[T[0][2]]-v[T[0][0]])
    if nn @ mid < 0: T = T[:, ::-1]; uv = uv.reshape(-1,3,2)[:, ::-1].reshape(-1,2)
    fv, ft, fn_ = flat(v, T); w = avg(tuple(A+dn*(s0*.5+.03)+outv*.03))(fv); add(f"SK_Girl_Pauldron_{i+1:02d}_D0", fv, ft, fn_, uv, w, "Steel" if i != 1 else "Brass", .0030)
# ================================================================ hair
HW = rig1(P_+"Head"); hq = lambda p: (*hp(p[:3]), p[3]*HS, p[4]*HS)
def hairline(P):
    q = (P - HC)/HS + HC; x, y, z = np.abs(q[...,0]), q[...,1], q[...,2]
    lim = np.where(z > .0, 1.700 + .075*ss(.0,.06,z) - .03*ss(.045,.075,x), 1.700 - .100*ss(.0,-.06,z)); return lim - y
v, t = surface(lambda P: np.maximum(np.maximum(d_scalp(P)-.0125, -(d_scalp(P)+.008)), hairline(P)), (0,1.55,-.18), (.14,1.90,.16), .0050, 520); n = grad(d_scalp, v); t = orient(v, t, n)
u_ = np.stack([np.arctan2(v[:,0], v[:,2]+.02)*.10, (hp((0,1.83,0))[1]-v[:,1])], 1); fv, ft, fn_ = flat(v, t); add("SK_Girl_Hair_Cap", fv, ft, fn_, u_[t.reshape(-1)], HW(fv), "Hair")
def lock(name, pts, W=HW, segs=5, rings=6, side=(1,0,0)): v, t, uv = tube([hq(p) for p in pts], segs, rings, side, np.pi/2, 1.0); hard("SK_Girl_Hair_"+name, v, t, uv, W, "Hair")
bangs = [(-.074,1.612,.046,.016),(-.063,1.668,.074,.015),(-.044,1.700,.094,.019),(-.021,1.690,.104,.018),(-.003,1.668,.109,.012),(.018,1.704,.106,.018),(.043,1.703,.095,.020),(.063,1.672,.074,.016),(.075,1.608,.044,.016)]
for i, (x, y, z, w) in enumerate(bangs):
    y = y+.011
    lock(f"Bang_{i+1:02d}", [(x*.22+.010,1.819,.020,w*.7,.010),(x*.72+.004,1.806,z*.78,w*1.05,.013),(x*1.04,1.762,z*1.02+.004,w*1.12,.013),(x*1.05,(y+1.762)/2-.004,z*1.03+.006,w*.86,.010),(x*.96-.003,y,z+.004,.0008,.0008)])
for s, n in ((1,"L"),(-1,"R")):
    lock(f"Side_{n}_01", [(s*.052,1.806,.020,.018,.012),(s*.086,1.770,.040,.021,.015),(s*.093,1.690,.050,.020,.014),(s*.084,1.600,.060,.017,.012),(s*.068,1.520,.070,.011,.008),(s*.074,1.452,.074,.0008,.0008)], side=(.3,0,1), rings=8)
    lock(f"Side_{n}_02", [(s*.058,1.808,-.005,.022,.012),(s*.096,1.756,.004,.027,.016),(s*.101,1.670,.004,.025,.015),(s*.106,1.590,.000,.016,.011),(s*.120,1.528,-.004,.0008,.0008)], side=(0,0,1), rings=7)
    lock(f"Side_{n}_03", [(s*.052,1.806,-.040,.026,.014),(s*.090,1.744,-.042,.032,.018),(s*.093,1.655,-.050,.029,.017),(s*.094,1.580,-.060,.018,.012),(s*.112,1.516,-.074,.0008,.0008)], side=(.4*-s,0,1), rings=7)
    lock(f"Back_{n}_01", [(s*.026,1.812,-.066,.026,.013),(s*.050,1.748,-.100,.034,.018),(s*.050,1.660,-.106,.031,.017),(s*.050,1.585,-.098,.019,.012),(s*.060,1.525,-.106,.0008,.0008)], side=(1,0,.4*s), rings=7)
lock("Back_C", [(0,1.810,-.074,.024,.013),(0,1.745,-.112,.032,.018),(0,1.650,-.116,.029,.016),(0,1.570,-.106,.017,.012),(.006,1.505,-.112,.0008,.0008)], rings=7)
pd = [np.array(p) for p in PONY]
def pony_w(v):
    W = np.zeros((len(v), len(B)), np.float32); best = np.full(len(v), 1e9); val = np.zeros(len(v))
    for i, (a, b) in enumerate(zip(pd, pd[1:])):
        ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab), 0, 1 if i < 3 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab, axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
    k = np.clip(val-.35, 0, 3.999); i = k.astype(int); f = ss(0,1,k-i); r = np.arange(len(v)); np.add.at(W, (r, [BI[f"Jiggle_Ponytail_{a+1}"] for a in i]), 1-f); np.add.at(W, (r, [BI[f"Jiggle_Ponytail_{min(a+1,4)+1}"] for a in i]), f); return W
uh = lambda q: (np.array(q)-HC)/HS+HC
U = [uh(p) for p in pd]
for i, (ox, oz, w, top, tip) in enumerate(((0,0,.040,0,(.030,-.02,.02)),(-.034,.012,.030,.004,(-.060,.05,.02)),(.040,.010,.032,.006,(.085,.04,.0)),(.004,-.030,.032,.008,(-.01,-.05,-.03)),(-.016,-.012,.028,.018,(-.085,.13,-.01)))):
    f = lambda k, m, w_, d_: (*(U[k]+np.array([ox*m, top*m, oz*m])), w_, d_)
    lock(f"Ponytail_{i+1:02d}", [(*U[0],.014,.012), f(1,.8,w*.85,w*.55), f(2,1.0,w*1.10,w*.62), f(3,1.05,w*.80,w*.46), (*(U[4]+np.array(tip)),.0008,.0008)], W=pony_w, rings=9, side=(1,0,.2))
c0, c1 = U[0], U[1]; ddd = (c1-c0)/np.linalg.norm(c1-c0)
lock("Tie", [(*(c0-ddd*.004),.022,.020),(*(c0+ddd*.020),.022,.020)], segs=8, rings=1); PARTS[-1] = (*PARTS[-1][:6], "Trim", .0022)
# goggles pushed up on the hair
sm_part("SK_Girl_Goggles_Strap", lambda P: np.maximum(np.maximum(d_scalp(P)-.0390, -(d_scalp(P)-.015)), np.abs((Y_(P)-HC[1])/HS+HC[1]-1.764-.16*Z_(P))-.0085), (0,1.72,-.20), (.16,1.90,.18), .0040, 2200, "Strap", W=lambda v: skin(v, P_+"Head"))
for s, n in ((1,"L"),(-1,"R")):
    c = hp((s*.034,1.796,.092)).astype(float); d = np.array([s*.24,.42,1.]); d /= np.linalg.norm(d); q = lambda a, r: (*(c+d*a), r, r)
    hard(f"SK_Girl_Goggles_{n}_Rim", *tube([q(-.020,.028),q(.003,.033),q(.016,.031)], 8, side=(1,0,0)), HW, "Brass"); hard(f"SK_Girl_Goggles_{n}_Lens", *tube([q(.010,.0245),q(.020,.023)], 8, side=(1,0,0)), HW, "Gem", .0014)
hard("SK_Girl_Goggles_Bridge", *boxm(hp((0,1.796,.098)), (.028,.010,.012)), HW, "Steel", .0016)
