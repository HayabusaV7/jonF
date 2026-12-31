"""Shared adult female body for Jon F. Outline measured from the owner's body references (the adult figures only).
Every number is a fraction of standing height: 0 = sole, 1 = top of the skull. Six and a half heads tall, like the adult figure on the owner's sheet: a petite grown woman.
Other body types and random bodies come from body_shape.py. With its default dials this file gives the approved base exactly."""
import numpy as np, math
from scipy.interpolate import PchipInterpolator as Pc
import sys, pathlib; sys.path += [str(pathlib.Path(__file__).resolve().parent.parent/d) for d in ("shared","mouse")]
import base_sculpt as S
from base_sculpt import V, ell, cone, sm, smx, path, rx, rz, surface, grad, orient, d1, d2, FING
from anime_head import Head
import body_shape; SH = body_shape.current()
T = 1.72; HEADS = SH["heads"]                            # modeling height of the base, head count (6.5 measured from the adult figure)
LEG_TOP = .500; LK = SH["legs"]-1                        # leg length: everything above the hip joint moves up or down with it
y = lambda f: (f+LK*np.minimum(f,LEG_TOP))*T             # height fraction to meters
U = lambda v: np.where(v/T < LEG_TOP*(1+LK),v/T/(1+LK),v/T-LEG_TOP*LK) # and back
#         height  half-width (arms and bust left out)
TORSO_W = [(.440,.0960),(.485,.1015),(.505,.1032),(.528,.1033),(.5625,.0971),(.588,.0877),(.614,.0738),(.640,.0612),(.668,.0558),(.6925,.0580),(.726,.0680),(.757,.0715),(.780,.0725),(.800,.0700),(.812,.0580),(.822,.0370),(.832,.0215),(.845,.0180),(.880,.0180)]
#         height  front     back     (side view, bust and backside left out)
TORSO_D = [(.440,.0415,-.0560),(.485,.0410,-.0600),(.505,.0408,-.0630),(.528,.0410,-.0650),(.5625,.0425,-.0600),(.588,.0440,-.0520),(.614,.0440,-.0435),(.640,.0420,-.0380),(.668,.0415,-.0395),(.6925,.0445,-.0460),(.726,.0450,-.0540),(.757,.0420,-.0560),(.780,.0360,-.0530),(.800,.0270,-.0470),(.812,.0205,-.0420),(.822,.0160,-.0370),(.832,.0120,-.0330),(.845,.0095,-.0300),(.880,.0095,-.0280)]
#         height  outer edge  inner edge  front    back
LEG = [(.560,.0960,.0060,.0400,-.0560),(.500,.1026,.0050,.0425,-.0610),(.470,.1021,.0055,.0445,-.0580),(.442,.0985,.0075,.0455,-.0565),(.407,.0926,.0110,.0450,-.0520),(.370,.0866,.0155,.0418,-.0445),(.335,.0815,.0200,.0368,-.0370),(.300,.0785,.0262,.0318,-.0284),(.280,.0792,.0305,.0285,-.0272),(.255,.0850,.0350,.0238,-.0306),(.2055,.0955,.0380,.0190,-.0395),(.155,.0940,.0425,.0145,-.0375),(.097,.0885,.0500,.0080,-.0305),(.060,.0868,.0540,.0040,-.0290),(.040,.0868,.0540,.0040,-.0290)]
def ss(a, b, x): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def col(t, i): a = sorted(t); return Pc([r[0] for r in a],[r[i] for r in a])
def dial(*pts): p = Pc([a for a, _ in pts],[b for _, b in pts]); return lambda u: p(np.clip(u,pts[0][0],pts[-1][0]))
_w = dial((.44,SH["hips"]),(.545,SH["hips"]),(.64,SH["waist"]),(.675,SH["waist"]),(.735,SH["ribs"]),(.757,(SH["ribs"]+SH["shoulders"])/2),(.800,SH["shoulders"]),(.822,(1+SH["shoulders"])/2),(.845,1))
_d = dial((.44,1),(.545,1),(.64,SH["waist"]),(.675,SH["waist"]),(.735,SH["ribs"]),(.790,SH["ribs"]),(.832,1))
_b = lambda u: SH["belly"]*(.0170*np.exp(-((u-.592)/.036)**2)+.0060*np.exp(-((u-.655)/.030)**2))    # soft stomach, fullest just under the navel
_g = lambda u: 1+(SH["glutes"]-1)*.18*np.exp(-((u-.530)/.045)**2)
TORSO_W = [(u,a*float(_w(u))) for u, a in TORSO_W]; TORSO_D = [(u,a*float(_d(u))+float(_b(u)),b*float(_d(u))*float(_g(u))) for u, a, b in TORSO_D]
_t = dial((.05,1),(.10,(1+SH["calves"])/2),(.18,SH["calves"]),(.24,SH["calves"]),(.29,(2+SH["calves"]+SH["thighs"])/4),(.385,SH["thighs"]),(.42,SH["thighs"]*.6+SH["hips"]*.4),(.485,SH["hips"]),(.56,SH["hips"])); _c = dial((.05,1+(SH["hips"]-1)*.5),(.29,1+(SH["hips"]-1)*.7),(.50,SH["hips"]),(.56,SH["hips"]))
def _leg(u, o, i, f, b):                                 # thicker legs grow outward, so the thighs never merge
    r = (o-i)/2*float(_t(u)); c = max((o+i)/2*float(_c(u)),r+min(i,.0050)); z, q = (f+b)/2, (f-b)/2*float(_t(u)); return (u,c+r,c-r,z+q,z-q-(SH["glutes"]-1)*.0140*math.exp(-((u-.455)/.040)**2))     # a bigger backside needs a fuller back of the thigh under it
LEG = [_leg(*a) for a in LEG]
FIT = SH.get("fit") or {}                                 # corrections for a woman matched to her own drawing, see body_shape.py. Without them nothing changes
def _curve(rows, i):                                     # one smooth bend through a few measured points, without waves between them
    from scipy.interpolate import CubicSpline; a = sorted(rows); return CubicSpline([r[0] for r in a],[r[i] for r in a],bc_type="natural")
W, F, K = col(TORSO_W,1), col(TORSO_D,1), col(TORSO_D,2); LO, LI, LF, LB = (col(LEG,i) for i in (1,2,3,4))
if "trunk" in FIT:                                       # below the bust her own curves, above it the shared ones with her neck
    def _own(i, base, n0, top=0): c = _curve(FIT["trunk"],i); ch = FIT.get("chest",1) if i == 1 else 1; return lambda u: (lambda t: c(np.clip(u,.40,.78))*(1-t)+base(u)*(1+(ch-1)*ss(.835,.795,u))*(1+(n0-1)*ss(.772,.840,u))*(1-top*ss(.850,.884,u))*t)(ss(.725,.765,u))
    W, F, K = _own(1,W,FIT.get("neck_wide",1)), _own(2,F,FIT.get("neck_deep",1)), _own(3,K,FIT.get("neck_deep",1),.42)
if "leg" in FIT:
    _c, _r, _z, _q = (_curve(FIT["leg"],i) for i in (1,2,3,4)); _in = lambda f: (lambda u: f(np.clip(u,.036,.565))); LO, LI, LF, LB = _in(lambda u: _c(u)+_r(u)), _in(lambda u: _c(u)-_r(u)), _in(lambda u: _z(u)+_q(u)), _in(lambda u: _z(u)-_q(u))
def loft(P, lo, hi, cx, hw, zf, zb, e=2.2, h=.0012, fade=None):
    """Stack of rounded cross-sections. cx, hw, zf, zb give center, half-width, front and back in meters at each height."""
    P = P.astype(np.float64); Y = np.clip(P[...,1],lo,hi)
    def raw(x, y, z): y = np.clip(y,lo,hi); u = U(y); c, w, f, b = cx(u)*T, hw(u)*T, zf(u)*T, zb(u)*T; zc = (f+b)/2; r = (f-b)/2; return ((np.abs(x-c)/w)**e+(np.abs(z-zc)/r)**e+1e-9)**(1/e)-1
    x, y, z = P[...,0], P[...,1], P[...,2]; g = raw(x,y,z); G = 0
    for a, b, c in ((h,0,0),(0,h,0),(0,0,h)): G = G+((raw(x+a,y+b,z+c)-raw(x-a,y-b,z-c))/(2*h))**2
    d = g/np.maximum(np.sqrt(G),3.5)
    if fade: d = d+fade(U(P[...,1]))                      # shrink one part away where another takes over, so joins stay smooth
    o = np.maximum(lo-y,y-hi); return np.where(o > 0,np.sqrt(np.maximum(d,0)**2+o**2),np.maximum(d,o)).astype(np.float32)
Zero = lambda u: 0*u
# ---------------------------------------------------------------- skeleton
J = S.J; legc = lambda f: float((LO(f)+LI(f))/2*T); legz = lambda f: float((LF(f)+LB(f))/2*T)
CHIN_Y = y(1-1/6.5); HH = CHIN_Y/(HEADS-1); TOP = CHIN_Y+HH; PETITE = SH["height"]/TOP; HS = HH/.235; HC0 = V(0,1.572,-.004); HC = V(0,CHIN_Y+(1.572-1.580)*HS,-.012+FIT.get("head_forward",0))
hp = lambda p: (V(*p)-HC0)*HS+HC
uh = lambda q: (np.asarray(q)-HC)/HS+HC0
J.update({"Hips":V(0,y(.545),-.018),"Spine":V(0,y(.590),-.014),"Spine1":V(0,y(.650),.000),"Spine2":V(0,y(.712),-.006),"Neck":V(0,y(.822),-.020),"Head":V(0,y(.860),-.014),
 "UpLeg":V(.0560*T*SH["hips"],y(.512),-.010),"Leg":V(legc(.288),y(.288),legz(.288)+.004),"Foot":V(legc(.050),y(.050),legz(.050)),"ToeBase":V(legc(.050)+.010,.020,.070),"Shoulder":V(.018,y(.806),-.018),"Arm":V(.0730*T*SH["shoulders"],y(.8005),-.020)})
J["Arm"][1] -= FIT.get("arm_down",0); J["Shoulder"][1] -= FIT.get("arm_down",0)*.6; _AL = FIT.get("arm_len",(.262,.232)); J["ForeArm"] = J["Arm"]+d1*_AL[0]; J["Hand"] = J["ForeArm"]+d2*_AL[1]          # arm_len: upper arm and forearm
HK = .94*FIT.get("hand",1)                                # small hands, as the sheets ask
H = lambda a, b, c: J["Hand"]+(S.hx*a+S.hz*b-S.hn*c)*HK          # along the hand, to the thumb side, to the BACK of the hand. S.hn points to the thigh, and that is where a palm faces
S.H = H; S.HS, S.HC = HS, HC
for n, (b, L) in FING.items():
    k = abs(b-.007)*.18; J[f"Hand{n}1"] = H(.080-k,b*.96,.001); J[f"Hand{n}2"] = H(.080+.038*L-k,b*1.05,-.0015); J[f"Hand{n}3"] = H(.080+.063*L-k,b*1.10,-.0055)
J["HandThumb1"] = H(.020,.024,-.010); J["HandThumb2"] = H(.048,.043,-.020); J["HandThumb3"] = H(.074,.053,-.025)
def fit(lo, hi):                                         # a sampling box made for the base, widened to hold this body
    if SH == dict(SH,**{k:v[0] for k, v in body_shape.DIALS.items() if k not in ("height","point","full")}): return lo, hi
    g = max(SH[k] for k in ("shoulders","ribs","waist","hips","thighs","bust","arms","glutes"))-1; up = max(0,TOP-T); m = .012+g*.10+abs(SH["shoulders"]-1)*.11
    a, b = float(y(lo[1]/T)), float(y(hi[1]/T)); hb = hi[1] > 1.55; return (lo[0]-m if lo[0] < 0 else max(lo[0]-m,0),a-.030*(lo[1] > .02),lo[2]-m-.02*SH["belly"]), (hi[0]+m,b+.030+(up if hb else 0),hi[2]+m+.03*SH["belly"])
def solid(fn, lo, hi, res, tris):                         # surface without stray crumbs
    lo, hi = fit(lo,hi)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v, t = surface(fn, lo, hi, res, tris); n = len(v); e = np.concatenate([t[:,:2],t[:,1:]]); k, c = connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)),False); keep = np.bincount(c) > 60
    t = t[keep[c[t[:,0]]]]; u, i = np.unique(t,return_inverse=True); return v[u], i.reshape(-1,3)
# ---------------------------------------------------------------- shapes
def ryaw(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]],np.float32)
SW = SH["shoulders"]; MU = SH["muscle"]
#   Bust, measured from the owner's three sheets (docs: Docs/BODY_GUIDE.md). Each side is an egg that leans outward: narrow and high near the armpit, full and low at the front.
#   size: 1.0 = half the rib cage wide. drop: 0 high and round, 1 hangs low. spread: 0 close together, 1 set wide. top: fullness above. out: how far it stands forward.
_bs = SH["bust"]; BUST = dict(size=.92*_bs, drop=SH["bust_drop"], spread=SH["bust_spread"], top=SH["bust_top"], out=SH["bust_out"])
BUST.update(x=.0390*T*(1+max(_bs-1,0)*.50+min(_bs-1,0)*.18+(SH["ribs"]-1)*.5)+(BUST["spread"]-.35)*.020, y=y(.7200)-(BUST["drop"]-.35)*.030*_bs-(_bs-1)*.012, z=.0430*T+(SH["ribs"]-1)*.045+(_bs-1)*.020)
BUST["y"] += FIT.get("bust_up",0)
BUST["x"] = max(BUST["x"],.0735*BUST["size"]*.93)                                                                  # always a line between them, as on the sheets
BUST_LOW = min(y(.6730),BUST["y"]-(.0800+.0080*BUST["drop"])*BUST["size"]-.012)                                      # tops and underwear must reach below this
_yaw = .20+.16*BUST["spread"]
def d_bust(P, k=None):
    k = k or BUST; s, c, D = k["size"], V(k["x"],k["y"],k["z"]), k["drop"]; R_ = ryaw(_yaw)@rx(-.10+.16*D)@rz(.16)                  # turned out, tipped down, and leaning so the low end is the outer end
    b = ell(P, c+V(.000,-.004-.006*D,.002)*s, V(.0735,.0700+.0060*D,.0740*k["out"])*s, R_)                          # the full, round lower part
    hi = c+V(-.004,.030-.004*D,-.010)*s; b = sm(b, ell(P, hi, V(.0560,.0560,.0480)*s*(.86+.30*k["top"]), R_), .040*s)       # the upper part, flatter
    b = sm(b, cone(P, V(.058*SW,y(.792),.024), hi+V(.002,.004,.006), .018+.006*k["top"], (.036+.018*k["top"])*s), .052)       # long slope from the collarbone
    return sm(b, cone(P, V(.100*SW,y(.772),-.004), c+V(.022,.010,-.026)*s, .022, .042*s), .046)                    # runs back into the armpit
#   Backside, built like the bust from the owner's hip sheets: a slope from the lower back, a full round part a little below the middle, a wrap to the side of the hip and a clean fold above the thigh.
#   size: 1.0 = full. drop: 0 high, 1 low. width: how far it wraps to the side. out: how far back it stands. top: 0 sloped, 1 a round shelf.
_gs = SH["glutes"]-1; GLUTE = dict(size=SH["glutes"],drop=SH["glute_drop"],width=SH["glute_width"],out=SH["glute_out"],top=SH["glute_top"])
GC = V(.0450*T*(1+(SH["hips"]-1)*.8)*(1+.36*_gs)+(GLUTE["width"]-.4)*.018,y(.5125)-(GLUTE["drop"]-.35)*.044-_gs*.014,-.0490*T-_gs*.040)
GC[2] += FIT.get("seat",0)
GR = V(.0765*(1+.80*_gs)+(GLUTE["width"]-.4)*.010,.0725*(1+.62*_gs)+(GLUTE["drop"]-.35)*.006,.0650*(1+1.10*_gs)*GLUTE["out"]); GM = ryaw(-.26)@rx(.10-.22*GLUTE["drop"])
GH = GC+V(.003,.042+.010*(1-GLUTE["drop"])+_gs*.020,.018-.014*GLUTE["top"]); GHR = V(.0640,.0520,.0440)*(1+.60*_gs)*(.82+.42*GLUTE["top"])
FOLD_Y = float(GC[1]-GR[1])                                                                                       # height of the fold under the backside
def d_glute(P):
    Q = np.concatenate([np.sqrt(P[...,:1]**2+.0085**2),P[...,1:]],-1)                                              # a small rounding, so the line between the two sides is soft
    b = ell(Q, GC, GR, GM); b = sm(b, ell(Q, GH, GHR, GM), .046)                                                   # the full lower part and the flatter upper part
    b = sm(b, cone(Q, V(.030,y(.592),-.0330*T+FIT.get("seat",0)*1.4), GH+V(0,.006,.006), .022, .030+.016*GLUTE["top"]), .060)             # long slope from the lower back
    return sm(b, cone(Q, GC+V(.018,.006,.022), V((.0600+.0140*GLUTE["width"])*T*SH["hips"],y(.530),-.030), .044, .026), .060)   # wraps to the side of the hip
def under(P, a, b):
    """Joins hips, thigh and backside: soft above and at the side, a clean fold below that fades out toward the outer thigh."""
    k = FIT.get("fold",.007)+.041*ss(FOLD_Y,GC[1]+.075,P[...,1]); k = k+np.maximum(.050-k,0)*.75*ss(.085,.165,P[...,0]); h = np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def fold(P, a, b):
    """Joins bust and ribs: soft above, a clean crease below."""
    k = np.interp(P[...,1],[BUST["y"]-.075*BUST["size"],BUST["y"]-.020,BUST["y"]+.040],[.010+.010*(1-min(BUST["size"],1)),.022,.040]); h = np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def lz(f, front=True): return float((LF if front else LB)(f))*T
_th, _ca = SH["thighs"], SH["calves"]; _kn = np.float32(FIT.get("knee",1)); _cb = FIT.get("calf_blend",.022)
def d_leg(P):
    l = loft(P, y(.040), y(.558), lambda u: (LO(u)+LI(u))/2, lambda u: (LO(u)-LI(u))/2, LF, LB, 2.15)
    k, r = legc(.290), J["Leg"]
    if _kn >= .2: l = sm(l, ell(P, V(k-.020,y(.332),lz(.332)-.031), V(.0190,.0420,.0270)*_kn, rz(.12)), .040)                               # inner knee: the thigh muscle that ends just above it
    if _kn >= .2: l = sm(l, ell(P, V(k+.023,y(.352),lz(.352)-.036), V(.0170,.0480,.0270)*_kn, rz(-.06)), .040)                              # outer one, ends higher
    _kc, _kb = (.0040,.050) if _kn < .2 else (0,.030)          # a very smooth knee: the bones lie deeper and blend wider
    l = sm(l, ell(P, V(k-.001,y(.2920),lz(.290)-.0095-_kc), V(.0190,.0290,.0135)), _kb)                                     # kneecap
    l = sm(l, ell(P, V(legc(.262),y(.2620),lz(.262)-.0105-_kc), V(.0110,.0190,.0105)), _kb)                                 # shin just below it
    l = sm(l, ell(P, V(legc(.222)+.0165*_ca,y(.2220),lz(.215,False)+.0300*_ca), V(.0260*_ca,.0820,.0330*_ca), rz(.05)), _cb)   # calf: the outer half sits higher
    l = sm(l, ell(P, V(legc(.196)-.0135*_ca,y(.1960),lz(.200,False)+.0275*_ca), V(.0250*_ca,.0760,.0330*_ca), rz(.03)), _cb)   # and the inner half lower and rounder
    a = J["Foot"]; f = path(P, [(a+V(0,.004,.000),.0265*FIT.get("ankle",1)),(a+V(.003,-.030,.034),.0255*FIT.get("ankle",1)**.5),(a+V(.006,-.052,.074),.0220),(a+V(.008,-.064,.104),.0170)], .020)
    f = sm(f, ell(P, a+V(-.001,-.050,-.012), V(.0225,.034,.027)), .034); f = sm(f, ell(P, a+V(.006,-.066,.092), V(.0330,.0170,.0320)), .018)
    for e, h in ((-.0215,.0040),(.0225,-.0060)): f = sm(f, ell(P, a+V(e,h,-.004), V(.0085,.0120,.0115)*np.float32(FIT.get("ankle",1))), .016)          # ankle bones, the inner one higher
    f = sm(f, cone(P, a+V(.006,-.058,-.008), a+V(.010,-.064,.075), .0180, .0160), .026)                                   # outer edge of the sole
    for dx, z, r in ((-.017,.140,.0118),(-.001,.142,.0092),(.0105,.137,.0085),(.0205,.130,.0079),(.0295,.121,.0074)): f = sm(f, cone(P, a+V(.006+dx*.8,-.070,.098), V(a[0]+.006+dx,.0135,a[2]+z), r*1.05, r), .0055)
    return np.maximum(sm(l, f, .024), .0012-P[...,1])
def curve(pts, n):
    P = np.array([pts[0]]+list(pts)+[pts[-1]],float); m = len(pts)-1; o = []
    for i in range(n+1): t = i/n*m; k = min(int(t),m-1); f = t-k; a,b,c,d = P[k:k+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return [(V(*p[:3]),float(p[3])) for p in o]
def limb(a, b, rs): return [(*(a+(b-a)*t),r) for t, r in rs]
AR = SH["arms"]; ARM = curve(limb(J["Arm"]+V(-.006,.002,0),J["ForeArm"],[(t,q*(1+(AR-1)*k)*(1+MU*m)) for t, q, k, m in ((0,.0335,.9,.03),(.18,.0345,1,.06),(.45,.0310,1,.09),(.75,.0262,.8,.02))])+limb(J["ForeArm"],J["Hand"],[(t,q*(1+(AR-1)*k)*(1+MU*m)) for t, q, k, m in ((0,.0240,.7,0),(.22,.0250,.8,.07),(.50,.0226,.7,.04),(.80,.0180,.4,0),(1,.0160,.25,0))]),26)
if "arm" in FIT: _ak = _curve(FIT["arm"],1); _al = lambda p: float(np.linalg.norm(p-J["Arm"])/np.linalg.norm(J["ForeArm"]-J["Arm"])) if (p-J["ForeArm"])@d2 < 0 else 1+float((p-J["ForeArm"])@d2/np.linalg.norm(J["Hand"]-J["ForeArm"])); ARM = [(p,float(_ak(np.clip(_al(p),0,2)))) for p, _ in ARM]
_as = FIT.get("shoulder_round",1)
def d_arm(P): return sm(path(P, ARM, .012), ell(P, J["Arm"]+V(.001,-.012,.001), V(.0335,.044,.0355)*(1+(AR-1)*.8)*(1+.07*MU)*_as), .030)
def d_torso(P):
    d = loft(P, y(.452), y(.872), Zero, W, F, K, 2.2)
    d = sm(d, cone(P, V(.012,y(.8205)-FIT.get("slope",0),-.024), J["Arm"]+V(-.012,.014,.002), .0200, .0230), .030)                    # shoulder line
    return d
def muscles(P, d):                                       # shallow grooves: sides of the stomach, two rows of abs, thigh and shoulder blade lines
    w = lambda u: float(W(u))*T; zf = lambda u, k: float(F(u))*T*(1-k); g = .0085*MU
    d = smx(d, -cone(P, V(w(.700)*.52,y(.700),zf(.700,.02)+.0065), V(w(.590)*.46,y(.575),zf(.575,.02)+.0070), g, g*.7), .016)
    for u in (.672,.640): d = smx(d, -cone(P, V(0,y(u),zf(u,0)+.0062), V(w(u)*.42,y(u)+.004,zf(u,.03)+.0062), g*.80, g*.5), .012)
    return smx(d, -cone(P, V(.030,y(.742),-.0560*T*SH["ribs"]-.012), V(.082*SW,y(.728),-.0500*T*SH["ribs"]-.010), g, g*.6), .020)
_CR = FIT.get("crotch_up",0); _SL = FIT.get("slope",0); _gr = FIT.get("groove",1)
def d_trunk(P):
    d = fold(P, d_torso(P), d_bust(P))
    d = sm(d, cone(P, V(.012,y(.8075)-_SL*.5,.030), V(.100*SW,y(.8155)-_SL,.000), .0050, .0056), .013)                            # collarbone
    d = sm(d, cone(P, V(.010,y(.812),.018), V(.026,y(.868),-.020), .0065, .0080), .016)                             # neck muscle
    zf = lambda u: float(F(u))*T
    z0 = (lambda u, a: a) if SH["waist"] == 1 and SH["belly"] == 0 and SH["ribs"] == 1 else (lambda u, a: a+zf(u)-{.690:.0764,.600:.0757,.606:.0757}[u])
    d = smx(d, -cone(P, V(0,y(.690),z0(.690,.0830)), V(0,y(.600),z0(.600,.0830)), .0075*_gr, .0075*_gr), .022)              # center line
    if MU > .02: d = muscles(P, d)
    d = smx(d, -ell(P, V(0,y(.6060),z0(.606,.0790)), V(.0052,.0100,.0110)*np.float32(_gr)), .008)                                            # navel
    d = smx(d, -cone(P, V(0,y(.775),-.1040-(SH["ribs"]-1)*.092), V(0,y(.572),-.1120-(float(_d(.572)*_g(.572))-1)*.110), .0100, .0040), .032)                              # spine
    t = ss(.552,.464+_CR*1.6,U(P[...,1])); d = d*(1-t)+d_leg(P)*t                                                               # hips turn into legs over a hand's width, so there is no ledge
    return under(P, d, d_glute(P))
def d_body(P): return sm(d_trunk(P), d_arm(P), .022)
_wr = lambda a: float(_ak(2+a/_AL[1]))+.0005
def d_hand(P):
    d = path(P, [(H(-.030,0,0),.0172),(H(.008,-.001,0),.0195)], .01) if "arm" not in FIT else path(P, [(J["Hand"]-d2*.052,_wr(-.052)),(J["Hand"]-d2*.022,_wr(-.022)),(H(.012,-.001,0),.0190)], .02)          # with her own arm curve the hand starts at exactly that thickness, so no ring shows at the wrist
    for n, (b, L) in FING.items(): d = sm(d, cone(P, H(.020,b*.58,.001), J[f"Hand{n}1"], .0122, .0098), .013)
    d = sm(d, cone(P, H(.012,.014,-.010), H(.040,.027,-.012), .0128, .0100), .012); d = sm(d, cone(P, H(.012,-.017,-.007), H(.056,-.023,-.007), .0108, .0086), .012)          # the two pads of the palm: below the thumb and below the little finger, with a hollow between them
    f = None
    for n, (b, L) in FING.items():
        a, b_, c = (J[f"Hand{n}{i}"] for i in (1,2,3)); g = .92 if n == "Pinky" else 1.; e = path(P, [(a,.0092*g),(b_,.0080*g),(c,.0072*g),(c+(c-b_)*.86,.0050*g)], .0035); f = e if f is None else sm(f, e, .0016)          # fingers stay apart from each other
    d = sm(d, f, .0065); a, b, c = (J[f"HandThumb{i}"] for i in (1,2,3)); return sm(d, path(P, [(H(.006,.012,-.006),.0130),(a,.0125),(b,.0094),(c,.0086),(c+(c-b)*.72,.0056)], .006), .008)
CHIN = 1.580; HEAD = Head(CHIN,1.815-CHIN,.0835,SH["point"],SH["full"],FIT.get("head")); _FC = FIT.get("face") or {}; _NK = .0275*FIT.get("neck",1)
def _head(P):
    if _FC:                                                # a head fitted to her own drawings: nose, lips and brow are in the outline already. Only the neck joins it here, wider and further back toward the nape
        d = HEAD(P); a, b = _FC["eye"]; k = _FC.get("socket",0); d = smx(d, -ell(P, V(a,b+.002,.1115-.001*(1-k)), V(.034,.024,.0230)), .020) if k else d
        return sm(d, cone(P, V(0,1.542,-.024), V(0,1.626,-.034), _NK, _NK+.0045), .0022)
    d = smx(HEAD(P), -ell(P, V(.0380,1.672,.1115), V(.036,.032,.0230)), .026); d = sm(d, cone(P, V(0,1.6480,.0745), V(0,1.6395,.0855), .0034, .0027), .012)
    return sm(d, cone(P, V(0,1.500,-.024), V(0,1.614,-.020), .0275, .0275), .006)
def d_head(P): return _head((P-HC)/HS+HC0)*HS
def d_ear(P):                                            # separate part, so animal-eared characters can leave it off
    if _FC.get("ear_drawn"):                                # a human ear cut from its drawn outline (z, y): a rounded slab that stands out a little more toward the back and the top
        Q = (P-HC)/HS+HC0; z, h = Q[...,2].astype(np.float64), Q[...,1].astype(np.float64); L = np.asarray(_FC["ear_drawn"],float); d2 = np.full(z.shape,1e9); ins = np.zeros(z.shape,bool)
        for a, b in zip(L,np.roll(L,-1,0)): e = b-a; t = np.clip(((z-a[0])*e[0]+(h-a[1])*e[1])/(e@e),0,1); d2 = np.minimum(d2,np.hypot(z-a[0]-t*e[0],h-a[1]-t*e[1])); ins ^= ((a[1] > h) != (b[1] > h))&(z < (b[0]-a[0])*(h-a[1])/(b[1]-a[1] if b[1] != a[1] else 1)+a[0])
        d2 = np.where(ins,-d2,d2); lobe = np.minimum(h-1.6580,0); n = (Q[...,0]-(.0742+_FC.get("ear_out",.43)*np.maximum(-.014-z,0)+.05*np.maximum(h-1.658,0)+.36*lobe))/1.08; bowl = .0030*ss(.0055,.0100,-d2); r = .0036; u, w = d2+r, np.where(n > 0,n+bowl-.0040-.06*lobe,-n-.0060)+r; return ((np.hypot(np.maximum(u,0),np.maximum(w,0))+np.minimum(np.maximum(u,w),0)-r)*HS).astype(np.float32)
    Q = (P-HC)/HS+HC0+V(_FC.get("ear",0),0,0); e = ell(Q, V(.0800,1.6620,-.0260), V(.0085,.0255,.0160), rz(-.20)); return smx(e, -ell(Q, V(.0885,1.6640,-.0215), V(.0060,.0165,.0100), rz(-.20)), .004)*HS
def d_scalp(P): Q = (P-HC)/HS+HC0; return sm(ell(Q, V(0,1.712,-.0135), V(.0880,.1050,.0985)), ell(Q, V(0,1.690,-.030), V(.0860,.0800,.0830)), .02)*HS

# ---------------------------------------------------------------- skeleton list and weights
B = []; BI = {}
def bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
mir = lambda p: V(-p[0],p[1],p[2])
for n, p, a, b in (("Hips",None,"Hips","Spine"),("Spine","Hips","Spine","Spine1"),("Spine1","Spine","Spine1","Spine2"),("Spine2","Spine1","Spine2","Neck"),("Neck","Spine2","Neck","Head")): bone(n,p,J[a],J[b])
bone("Head","Neck",J["Head"],V(0,TOP,-.014))
for t, f in (("Left",lambda p: p),("Right",mir)):
    g = lambda k: f(J[k])
    bone(t+"UpLeg","Hips",g("UpLeg"),g("Leg")); bone(t+"Leg",t+"UpLeg",g("Leg"),g("Foot")); bone(t+"Foot",t+"Leg",g("Foot"),g("ToeBase")); bone(t+"ToeBase",t+"Foot",g("ToeBase"),f(J["ToeBase"]+V(.006,0,.060)))
    bone(t+"Shoulder","Spine2",g("Shoulder"),g("Arm")); bone(t+"Arm",t+"Shoulder",g("Arm"),g("ForeArm")); bone(t+"ForeArm",t+"Arm",g("ForeArm"),g("Hand")); bone(t+"Hand",t+"ForeArm",g("Hand"),g("HandMiddle1"))
    for F_ in ("Thumb","Index","Middle","Ring","Pinky"):
        q = [J[f"Hand{F_}{i}"] for i in (1,2,3)]; q.append(q[2]+(q[2]-q[1])*.8)
        for i in range(3): bone(f"{t}Hand{F_}{i+1}", t+"Hand" if i == 0 else f"{t}Hand{F_}{i}", f(q[i]), f(q[i+1]))
BC = V(BUST["x"],BUST["y"],BUST["z"])
for s_, n in ((1,"L"),(-1,"R")): bone(f"Jiggle_Bust_{n}","Spine2",V(s_*.062,y(.745),.012),V(s_*(BC[0]+.004),BC[1]-.006,BC[2]+.070)); bone(f"Jiggle_Glute_{n}","Hips",V(s_*GC[0]*.96,GC[1]+.022,-.030),V(s_*(GC[0]+.004),GC[1]-.004,GC[2]-GR[2]))
def only(n, v): w = np.zeros((len(v),len(B)),np.float32); w[:,BI[n]] = 1; return w
_IN = V(d1[1],-d1[0],0)                                    # across the arm, from its axis toward the ribs
def arm_mask(q):
    """1 on the arm, 0 on the trunk. Outside of the shoulder: a short blend. Under the arm: ribs, bust and everything a top covers stay 0 and the inner arm eases in over
    about 5 cm, so no skin is dragged out into a wing. Past the armpit the arm is all arm, also close to a wide hip."""
    p = np.asarray(q,np.float32); a = p-J["Arm"]; s = a@d1; f = d_trunk(p)-d_arm(p); t = ss(-.020,.020,a@_IN)*(1-ss(.150,.215,s))
    out = ss(-.010,.010,f+.026*ss(-.02,.05,s))*(1-ss(.030,.062,q[:,2])*(q[:,0] < .19*SW)); return (out*(1-t)+ss(-.004,.046,f)*t)*ss(-.030,.042,s)*(q[:,1] > y(.4186))
def d_under(P):                                          # what underwear bottoms are cut from: the body with the small gap between the legs bridged, so nothing shows
    return sm(d_trunk(P),ell(P,V(0,y(.4960+_CR),-.008),V(.0360,.0600,.0700)),.024)
def glute_weight(q):
    """.55 over the whole soft volume, easing to 0 at its edges. None in front, on the side of the hip bone or on the leg below the fold."""
    p = np.asarray(q,np.float32); g = sm(ell(p,GC,GR,GM),ell(p,GH,GHR,GM),.046)                                    # meters outside the two round shapes: the skin leaves them where the soft part ends
    e = max(0,.0685*T+GC[2]-GR[2])                                                                                  # on the smallest, flattest sizes the round shape lies just under the skin
    return .55*ss(.038+e,.013+e,g)*ss(-.034,-.082,q[:,2])*ss(FOLD_Y-.012,FOLD_Y+.014,q[:,1])*ss(y(.600),y(.565),q[:,1])
def brief_low(P, dip=.022):
    """Lower edge of underwear bottoms. High at the side in front. At the back it stays under the fold, so every backside size is covered."""
    x = np.abs(P[...,0]); a = y(.474+_CR)-dip*np.exp(-(P[...,0]/.022)**2)+np.maximum(0,x-.034)*.74; b = np.minimum(a,FOLD_Y-.006+np.maximum(0,x-.090)*.55); return a+(b-a)*ss(.010,-.055,P[...,2])
def skin(v, noarm=False):
    v = np.asarray(v,float); n = len(v); w = np.zeros((n,len(B)),np.float32); ax, vy, z = np.abs(v[:,0]), v[:,1], v[:,2]; left = ss(-.018,.018,v[:,0]); q = np.stack([ax,vy,z],1); rem = np.ones(n)
    for (k, f), hw in zip((("Hips",.575),("Spine",.630),("Spine1",.690),("Spine2",.818),("Neck",.858)),(.030,.028,.028,.014,.012)): up = ss(y(f-hw),y(f+hw),vy); w[:,BI[k]] += rem*(1-up); rem = rem*up
    w[:,BI["Head"]] += rem
    def push(k, f):
        nonlocal w
        w = w*(1-f)[:,None]; w[:,BI["Left"+k]] += f*left; w[:,BI["Right"+k]] += f*(1-left)
    am = np.zeros(n) if noarm else arm_mask(q); K_, An, To = J["Leg"], J["Foot"], J["ToeBase"]
    push("UpLeg", ss(y(.545),y(.462),vy-.25*np.clip(ax-.07,0,.1))*ss(0,.026,np.maximum(ax,ss(y(.490),y(.462),vy)*.026))*(1-am)); push("Leg", ss(K_[1]+.048,K_[1]-.044,vy)); push("Foot", ss(An[1]+.028,An[1]-.018,vy)); push("ToeBase", ss(To[2]-.022,To[2]+.014,z)*ss(.085,.055,vy))
    gw = glute_weight(q); w = w*(1-gw)[:,None]; w[:,BI["Jiggle_Glute_L"]] += gw*left; w[:,BI["Jiggle_Glute_R"]] += gw*(1-left)
    if not noarm:
        push("Shoulder", ss(.026,.090,ax)*ss(y(.755),y(.785),vy)*.7*(am < .99)); w = w*(1-am)[:,None]; w[:,BI["LeftArm"]] += am*left; w[:,BI["RightArm"]] += am*(1-left); push("ForeArm", ss(-.034,.034,(q-J["ForeArm"])@d2)*(am > 0)); push("Hand", ss(-.026,.018,(q-J["Hand"])@d2)*(am > 0))
    d = np.linalg.norm((q-BC)/(V(.086,.092,.080)*(.35+.65*SH["bust"])),axis=1); bw = .80*ss(1.22,.86,d)*ss(.016,.060,z)*(1-am); l2 = ss(-.010,.010,v[:,0]); w = w*(1-bw)[:,None]; w[:,BI["Jiggle_Bust_L"]] += bw*l2; w[:,BI["Jiggle_Bust_R"]] += bw*(1-l2); return w
def skin_hand(v):
    v = np.asarray(v,float); n = len(v); w = np.zeros((n,len(B)),np.float32); p = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)-J["Hand"]; a, b = p@S.hx/HK, p@S.hz/HK; side = np.where(v[:,0] >= 0,0,1); p = p+J["Hand"]
    idx = np.stack([np.abs(b-FING[f][0]*np.interp(a,(.08,.143),(.96,1.10))) for f in FING],1).argmin(1)
    def off(f): q = [J[f"Hand{f}{i}"] for i in (1,2,3)]; return np.minimum(np.minimum(cone(p,q[0],q[1],0,0),cone(p,q[1],q[2],0,0)),cone(p,q[2],q[2]+(q[2]-q[1])*.8,0,0))
    dt = off("Thumb"); th = (dt < off("Index"))&(dt < .026)&(a > -.005)
    for k, t in enumerate(("Left","Right")):
        m = side == k; u = ss(-.040,.005,a[m]); r = np.where(m)[0]; w[r,BI[t+"ForeArm"]] += 1-u; w[r,BI[t+"Hand"]] += u
        for fi, f in enumerate(FING):
            q = np.where(m&(idx == fi)&~th)[0]
            for i in (1,2,3): j = (J[f"Hand{f}{i}"]-J["Hand"])@S.hx/HK; c = ss(j-.007,j+.007,a[q]); w[q] *= (1-c)[:,None]; w[q,BI[f"{t}Hand{f}{i}"]] += c
        q = np.where(m&th)[0]; dr = J["HandThumb3"]-J["HandThumb1"]; dr = dr/np.linalg.norm(dr)
        for i in (1,2,3): c = ss(-.012,.012,(np.concatenate([np.abs(v[q,:1]),v[q,1:]],1)-J[f"HandThumb{i}"])@dr)*(ss(.026,.017,dt[q]) if i == 1 else 1); w[q] *= (1-c)[:,None]; w[q,BI[f"{t}HandThumb{i}"]] += c
    return w
