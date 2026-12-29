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
TORSO_W = [(.440,.0960),(.485,.1015),(.505,.1032),(.528,.1033),(.5625,.0958),(.588,.0868),(.614,.0738),(.640,.0612),(.668,.0558),(.6925,.0580),(.726,.0680),(.757,.0715),(.780,.0725),(.800,.0700),(.812,.0580),(.822,.0370),(.832,.0215),(.845,.0180),(.880,.0180)]
#         height  front     back     (side view, bust left out)
TORSO_D = [(.440,.0400,-.0600),(.485,.0375,-.0700),(.505,.0385,-.0765),(.528,.0400,-.0790),(.5625,.0425,-.0690),(.588,.0440,-.0560),(.614,.0440,-.0435),(.640,.0420,-.0380),(.668,.0415,-.0395),(.6925,.0445,-.0460),(.726,.0450,-.0540),(.757,.0420,-.0560),(.780,.0360,-.0530),(.800,.0270,-.0470),(.812,.0205,-.0420),(.822,.0160,-.0370),(.832,.0120,-.0330),(.845,.0095,-.0300),(.880,.0095,-.0280)]
#         height  outer edge  inner edge  front    back
LEG = [(.560,.0960,.0060,.0400,-.0640),(.500,.1026,.0050,.0425,-.0660),(.470,.1014,.0055,.0445,-.0605),(.442,.0974,.0075,.0450,-.0550),(.407,.0918,.0110,.0440,-.0480),(.370,.0862,.0155,.0405,-.0405),(.335,.0815,.0200,.0360,-.0345),(.300,.0785,.0262,.0320,-.0290),(.280,.0792,.0305,.0290,-.0285),(.255,.0850,.0350,.0240,-.0335),(.2055,.0962,.0375,.0195,-.0430),(.155,.0948,.0420,.0150,-.0405),(.097,.0885,.0505,.0080,-.0310),(.060,.0868,.0540,.0040,-.0290),(.040,.0868,.0540,.0040,-.0290)]
def col(t, i): a = sorted(t); return Pc([r[0] for r in a],[r[i] for r in a])
def dial(*pts): p = Pc([a for a, _ in pts],[b for _, b in pts]); return lambda u: p(np.clip(u,pts[0][0],pts[-1][0]))
_w = dial((.44,SH["hips"]),(.545,SH["hips"]),(.64,SH["waist"]),(.675,SH["waist"]),(.735,SH["ribs"]),(.757,(SH["ribs"]+SH["shoulders"])/2),(.800,SH["shoulders"]),(.822,(1+SH["shoulders"])/2),(.845,1))
_d = dial((.44,1),(.545,1),(.64,SH["waist"]),(.675,SH["waist"]),(.735,SH["ribs"]),(.790,SH["ribs"]),(.832,1))
_b = lambda u: SH["belly"]*(.0170*np.exp(-((u-.592)/.036)**2)+.0060*np.exp(-((u-.655)/.030)**2))    # soft stomach, fullest just under the navel
_g = lambda u: 1+(SH["glutes"]-1)*.45*np.exp(-((u-.520)/.035)**2)
TORSO_W = [(u,a*float(_w(u))) for u, a in TORSO_W]; TORSO_D = [(u,a*float(_d(u))+float(_b(u)),b*float(_d(u))*float(_g(u))) for u, a, b in TORSO_D]
_t = dial((.05,1),(.10,(1+SH["calves"])/2),(.18,SH["calves"]),(.24,SH["calves"]),(.29,(2+SH["calves"]+SH["thighs"])/4),(.36,SH["thighs"]),(.42,SH["thighs"]*.6+SH["hips"]*.4),(.485,SH["hips"]),(.56,SH["hips"])); _c = dial((.05,1+(SH["hips"]-1)*.5),(.29,1+(SH["hips"]-1)*.7),(.50,SH["hips"]),(.56,SH["hips"]))
def _leg(u, o, i, f, b):                                 # thicker legs grow outward, so the thighs never merge
    r = (o-i)/2*float(_t(u)); c = max((o+i)/2*float(_c(u)),r+min(i,.0050)); z, q = (f+b)/2, (f-b)/2*float(_t(u)); return (u,c+r,c-r,z+q,z-q)
LEG = [_leg(*a) for a in LEG]
W, F, K = col(TORSO_W,1), col(TORSO_D,1), col(TORSO_D,2); LO, LI, LF, LB = (col(LEG,i) for i in (1,2,3,4))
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
CHIN_Y = y(1-1/6.5); HH = CHIN_Y/(HEADS-1); TOP = CHIN_Y+HH; PETITE = SH["height"]/TOP; HS = HH/.235; HC0 = V(0,1.572,-.004); HC = V(0,CHIN_Y+(1.572-1.580)*HS,-.012)
hp = lambda p: (V(*p)-HC0)*HS+HC
uh = lambda q: (np.asarray(q)-HC)/HS+HC0
J.update({"Hips":V(0,y(.545),-.018),"Spine":V(0,y(.590),-.014),"Spine1":V(0,y(.650),.000),"Spine2":V(0,y(.712),-.006),"Neck":V(0,y(.822),-.020),"Head":V(0,y(.860),-.014),
 "UpLeg":V(.0560*T*SH["hips"],y(.512),-.010),"Leg":V(legc(.288),y(.288),legz(.288)+.004),"Foot":V(legc(.050),y(.050),legz(.050)),"ToeBase":V(legc(.050)+.010,.020,.070),"Shoulder":V(.018,y(.806),-.018),"Arm":V(.0730*T*SH["shoulders"],y(.8005),-.020)})
J["ForeArm"] = J["Arm"]+d1*.262; J["Hand"] = J["ForeArm"]+d2*.232
HK = .94                                                 # small hands, as the sheets ask
H = lambda a, b, c: J["Hand"]+(S.hx*a+S.hz*b+S.hn*c)*HK
S.H = H; S.HS, S.HC = HS, HC
for n, (b, L) in FING.items():
    k = abs(b-.007)*.18; J[f"Hand{n}1"] = H(.082-k,b*.94,0); J[f"Hand{n}2"] = H(.082+.036*L-k,b*1.0,-.002); J[f"Hand{n}3"] = H(.082+.062*L-k,b*1.02,-.007)
J["HandThumb1"] = H(.022,.026,-.006); J["HandThumb2"] = H(.046,.043,-.012); J["HandThumb3"] = H(.068,.053,-.017)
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
SW = SH["shoulders"]; MU = SH["muscle"]
#   Bust, measured from the owner's three sheets (docs: Docs/BODY_GUIDE.md). Each side is an egg that leans outward: narrow and high near the armpit, full and low at the front.
#   size: 1.0 = half the rib cage wide. drop: 0 high and round, 1 hangs low. spread: 0 close together, 1 set wide. top: fullness above. out: how far it stands forward.
_bs = SH["bust"]; BUST = dict(size=.92*_bs, drop=SH["bust_drop"], spread=SH["bust_spread"], top=SH["bust_top"], out=SH["bust_out"])
BUST.update(x=.0390*T*(1+max(_bs-1,0)*.50+min(_bs-1,0)*.18+(SH["ribs"]-1)*.5)+(BUST["spread"]-.35)*.020, y=y(.7200)-(BUST["drop"]-.35)*.030*_bs-(_bs-1)*.012, z=.0430*T+(SH["ribs"]-1)*.045+(_bs-1)*.020)
BUST["x"] = max(BUST["x"],.0735*BUST["size"]*.93)                                                                  # always a line between them, as on the sheets
BUST_LOW = min(y(.6730),BUST["y"]-(.0800+.0080*BUST["drop"])*BUST["size"]-.012)                                      # tops and underwear must reach below this
def ryaw(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]],np.float32)
_yaw = .20+.16*BUST["spread"]
def d_bust(P, k=None):
    k = k or BUST; s, c, D = k["size"], V(k["x"],k["y"],k["z"]), k["drop"]; R_ = ryaw(_yaw)@rx(-.10+.16*D)@rz(.16)                  # turned out, tipped down, and leaning so the low end is the outer end
    b = ell(P, c+V(.000,-.004-.006*D,.002)*s, V(.0735,.0700+.0060*D,.0740*k["out"])*s, R_)                          # the full, round lower part
    hi = c+V(-.004,.030-.004*D,-.010)*s; b = sm(b, ell(P, hi, V(.0560,.0560,.0480)*s*(.86+.30*k["top"]), R_), .040*s)       # the upper part, flatter
    b = sm(b, cone(P, V(.058*SW,y(.792),.024), hi+V(.002,.004,.006), .018+.006*k["top"], (.036+.018*k["top"])*s), .052)       # long slope from the collarbone
    return sm(b, cone(P, V(.100*SW,y(.772),-.004), c+V(.022,.010,-.026)*s, .022, .042*s), .046)                    # runs back into the armpit
def fold(P, a, b):
    """Joins bust and ribs: soft above, a clean crease below."""
    k = np.interp(P[...,1],[BUST["y"]-.075*BUST["size"],BUST["y"]-.020,BUST["y"]+.040],[.010+.010*(1-min(BUST["size"],1)),.022,.040]); h = np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
def d_leg(P):
    l = loft(P, y(.040), y(.558), lambda u: (LO(u)+LI(u))/2, lambda u: (LO(u)-LI(u))/2, LF, LB, 2.15, fade=lambda u: .10*np.clip((u-.500)/.040,0,2)**1.5)
    l = sm(l, ell(P, V(legc(.290),y(.291),float(LF(.290))*T-.010), V(.020,.034,.014)), .030)                       # kneecap
    a = J["Foot"]; f = path(P, [(a+V(0,.004,.000),.0265),(a+V(.003,-.030,.034),.0255),(a+V(.006,-.052,.074),.0220),(a+V(.008,-.064,.104),.0170)], .020)
    f = sm(f, ell(P, a+V(-.001,-.050,-.012), V(.0225,.034,.027)), .034); f = sm(f, ell(P, a+V(.006,-.066,.092), V(.0330,.0170,.0320)), .018)
    for dx, z, r in ((-.017,.140,.0118),(-.001,.142,.0092),(.0105,.137,.0085),(.0205,.130,.0079),(.0295,.121,.0074)): f = sm(f, cone(P, a+V(.006+dx*.8,-.070,.098), V(a[0]+.006+dx,.0135,a[2]+z), r*1.05, r), .0055)
    return np.maximum(sm(l, f, .024), .0012-P[...,1])
def curve(pts, n):
    P = np.array([pts[0]]+list(pts)+[pts[-1]],float); m = len(pts)-1; o = []
    for i in range(n+1): t = i/n*m; k = min(int(t),m-1); f = t-k; a,b,c,d = P[k:k+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return [(V(*p[:3]),float(p[3])) for p in o]
def limb(a, b, rs): return [(*(a+(b-a)*t),r) for t, r in rs]
AR = SH["arms"]; ARM = curve(limb(J["Arm"]+V(-.006,.002,0),J["ForeArm"],[(t,q*(1+(AR-1)*k)*(1+MU*m)) for t, q, k, m in ((0,.0335,.9,.03),(.18,.0345,1,.06),(.45,.0310,1,.09),(.75,.0262,.8,.02))])+limb(J["ForeArm"],J["Hand"],[(t,q*(1+(AR-1)*k)*(1+MU*m)) for t, q, k, m in ((0,.0240,.7,0),(.22,.0250,.8,.07),(.50,.0226,.7,.04),(.80,.0180,.4,0),(1,.0160,.25,0))]),26)
def d_arm(P): return sm(path(P, ARM, .012), ell(P, J["Arm"]+V(.001,-.012,.001), V(.0335,.044,.0355)*(1+(AR-1)*.8)*(1+.07*MU)), .030)
def d_torso(P):
    d = loft(P, y(.452), y(.872), Zero, W, F, K, 2.2, fade=lambda u: .11*np.clip((.512-u)/.040,0,3)**1.5)
    d = sm(d, cone(P, V(.012,y(.8205),-.024), J["Arm"]+V(-.012,.014,.002), .0200, .0230), .030)                    # shoulder line
    d = sm(d, ell(P, V(.0440*T*(1+(SH["hips"]-1)*.8),y(.520),-.0520*T), V(.0470*T,.0480*T,.0330*T)*SH["glutes"]), .040)                               # backside
    return d
def muscles(P, d):                                       # shallow grooves: sides of the stomach, two rows of abs, thigh and shoulder blade lines
    w = lambda u: float(W(u))*T; zf = lambda u, k: float(F(u))*T*(1-k); g = .0085*MU
    d = smx(d, -cone(P, V(w(.700)*.52,y(.700),zf(.700,.02)+.0065), V(w(.590)*.46,y(.575),zf(.575,.02)+.0070), g, g*.7), .016)
    for u in (.672,.640): d = smx(d, -cone(P, V(0,y(u),zf(u,0)+.0062), V(w(u)*.42,y(u)+.004,zf(u,.03)+.0062), g*.80, g*.5), .012)
    return smx(d, -cone(P, V(.030,y(.742),-.0560*T*SH["ribs"]-.012), V(.082*SW,y(.728),-.0500*T*SH["ribs"]-.010), g, g*.6), .020)
def d_trunk(P):
    d = fold(P, d_torso(P), d_bust(P))
    d = sm(d, cone(P, V(.012,y(.8075),.030), V(.100*SW,y(.8155),.000), .0050, .0056), .013)                            # collarbone
    d = sm(d, cone(P, V(.010,y(.812),.018), V(.026,y(.868),-.020), .0065, .0080), .016)                             # neck muscle
    zf = lambda u: float(F(u))*T
    z0 = (lambda u, a: a) if SH["waist"] == 1 and SH["belly"] == 0 and SH["ribs"] == 1 else (lambda u, a: a+zf(u)-{.690:.0764,.600:.0757,.606:.0757}[u])
    d = smx(d, -cone(P, V(0,y(.690),z0(.690,.0830)), V(0,y(.600),z0(.600,.0830)), .0075, .0075), .022)              # center line
    if MU > .02: d = muscles(P, d)
    d = smx(d, -ell(P, V(0,y(.6060),z0(.606,.0790)), V(.0052,.0100,.0110)), .008)                                            # navel
    d = smx(d, -cone(P, V(0,y(.775),-.1040-(SH["ribs"]-1)*.092), V(0,y(.572),-.1120-(float(_d(.572)*_g(.572))-1)*.110), .0100, .0040), .032)                              # spine
    d = smx(d, -cone(P, V(0,y(.545),-.1480-(SH["glutes"]-1)*.050), V(0,y(.480),-.1380-(SH["glutes"]-1)*.050), .0090, .0090), .018)
    return sm(d, d_leg(P), .016)
def d_body(P): return sm(d_trunk(P), d_arm(P), .022)
def d_hand(P):
    d = path(P, [(H(-.030,0,0),.0172),(H(.008,-.001,0),.0195)], .01)
    for n, (b, L) in FING.items(): d = sm(d, cone(P, H(.012,b*.62,0), J[f"Hand{n}1"], .0138, .0112), .011)
    for n in FING: a, b, c = (J[f"Hand{n}{i}"] for i in (1,2,3)); d = sm(d, path(P, [(a,.0092),(b,.0082),(c,.0074),(c+(c-b)*.80,.0054)], .004), .0042)
    a, b, c = (J[f"HandThumb{i}"] for i in (1,2,3)); return sm(d, path(P, [(H(.004,.010,-.004),.0150),(a,.0128),(b,.0100),(c,.0088),(c+(c-b)*.75,.0060)], .008), .009)
CHIN = 1.580; HEAD = Head(CHIN,1.815-CHIN,.0835,SH["point"],SH["full"])
def _head(P):
    d = smx(HEAD(P), -ell(P, V(.0380,1.672,.1115), V(.036,.032,.0230)), .026); d = sm(d, cone(P, V(0,1.6480,.0745), V(0,1.6395,.0855), .0034, .0027), .012)
    return sm(d, cone(P, V(0,1.500,-.024), V(0,1.614,-.020), .0275, .0275), .006)
def d_head(P): return _head((P-HC)/HS+HC0)*HS
def d_ear(P):                                            # separate part, so animal-eared characters can leave it off
    Q = (P-HC)/HS+HC0; e = ell(Q, V(.0800,1.6620,-.0260), V(.0085,.0255,.0160), rz(-.20)); return smx(e, -ell(Q, V(.0885,1.6640,-.0215), V(.0060,.0165,.0100), rz(-.20)), .004)*HS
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
for s_, n in ((1,"L"),(-1,"R")): bone(f"Jiggle_Bust_{n}","Spine2",V(s_*.062,y(.745),.012),V(s_*(BC[0]+.004),BC[1]-.006,BC[2]+.070)); bone(f"Jiggle_Glute_{n}","Hips",V(s_*.076*SH["hips"],y(.525),-.030),V(s_*.080*SH["hips"],y(.512),-.140*SH["glutes"]))
def ss(a, b, x): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def only(n, v): w = np.zeros((len(v),len(B)),np.float32); w[:,BI[n]] = 1; return w
_IN = V(d1[1],-d1[0],0)                                    # across the arm, from its axis toward the ribs
def arm_mask(q):
    """1 on the arm, 0 on the trunk. Outside of the shoulder: a short blend. Under the arm: ribs, bust and everything a top covers stay 0 and the inner arm eases in over
    about 5 cm, so no skin is dragged out into a wing. Past the armpit the arm is all arm, also close to a wide hip."""
    p = np.asarray(q,np.float32); a = p-J["Arm"]; s = a@d1; f = d_trunk(p)-d_arm(p); t = ss(-.020,.020,a@_IN)*(1-ss(.150,.215,s))
    out = ss(-.010,.010,f+.026*ss(-.02,.05,s))*(1-ss(.030,.062,q[:,2])*(q[:,0] < .19*SW)); return (out*(1-t)+ss(-.004,.046,f)*t)*ss(-.030,.042,s)*(q[:,1] > y(.4186))
def d_under(P):                                          # what underwear bottoms are cut from: the body with the small gap between the legs bridged, so nothing shows
    return sm(d_trunk(P),ell(P,V(0,y(.4960),-.008),V(.0360,.0600,.0700)),.024)
def skin(v, noarm=False):
    v = np.asarray(v,float); n = len(v); w = np.zeros((n,len(B)),np.float32); ax, vy, z = np.abs(v[:,0]), v[:,1], v[:,2]; left = ss(-.018,.018,v[:,0]); q = np.stack([ax,vy,z],1); rem = np.ones(n)
    for (k, f), hw in zip((("Hips",.575),("Spine",.630),("Spine1",.690),("Spine2",.818),("Neck",.858)),(.030,.028,.028,.014,.012)): up = ss(y(f-hw),y(f+hw),vy); w[:,BI[k]] += rem*(1-up); rem = rem*up
    w[:,BI["Head"]] += rem
    def push(k, f):
        nonlocal w
        w = w*(1-f)[:,None]; w[:,BI["Left"+k]] += f*left; w[:,BI["Right"+k]] += f*(1-left)
    am = np.zeros(n) if noarm else arm_mask(q); K_, An, To = J["Leg"], J["Foot"], J["ToeBase"]
    push("UpLeg", ss(y(.545),y(.462),vy-.25*np.clip(ax-.07,0,.1))*ss(0,.026,np.maximum(ax,ss(y(.490),y(.462),vy)*.026))*(1-am)); push("Leg", ss(K_[1]+.048,K_[1]-.044,vy)); push("Foot", ss(An[1]+.028,An[1]-.018,vy)); push("ToeBase", ss(To[2]-.022,To[2]+.014,z)*ss(.085,.055,vy))
    gl = np.linalg.norm((q-V(.078*SH["hips"],y(.515),-.090*SH["glutes"]))/(V(.080,.075,.065)*SH["glutes"]),axis=1); gw = .55*ss(1.30,.92,gl)*ss(-.030,-.060,z); w = w*(1-gw)[:,None]; w[:,BI["Jiggle_Glute_L"]] += gw*left; w[:,BI["Jiggle_Glute_R"]] += gw*(1-left)
    if not noarm:
        push("Shoulder", ss(.026,.090,ax)*ss(y(.755),y(.785),vy)*.7*(am < .99)); w = w*(1-am)[:,None]; w[:,BI["LeftArm"]] += am*left; w[:,BI["RightArm"]] += am*(1-left); push("ForeArm", ss(-.034,.034,(q-J["ForeArm"])@d2)*(am > 0)); push("Hand", ss(-.026,.018,(q-J["Hand"])@d2)*(am > 0))
    d = np.linalg.norm((q-BC)/(V(.086,.092,.080)*(.35+.65*SH["bust"])),axis=1); bw = .80*ss(1.22,.86,d)*ss(.016,.060,z)*(1-am); l2 = ss(-.010,.010,v[:,0]); w = w*(1-bw)[:,None]; w[:,BI["Jiggle_Bust_L"]] += bw*l2; w[:,BI["Jiggle_Bust_R"]] += bw*(1-l2); return w
def skin_hand(v):
    v = np.asarray(v,float); n = len(v); w = np.zeros((n,len(B)),np.float32); p = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)-J["Hand"]; a, b = p@S.hx/HK, p@S.hz/HK; side = np.where(v[:,0] >= 0,0,1)
    idx = np.stack([np.abs(b-FING[f][0]*1.0) for f in FING],1).argmin(1); th = (b > .034+.12*np.maximum(0,.02-a))&(a < .092)&(a > -.005)
    for k, t in enumerate(("Left","Right")):
        m = side == k; u = ss(-.040,.005,a[m]); r = np.where(m)[0]; w[r,BI[t+"ForeArm"]] += 1-u; w[r,BI[t+"Hand"]] += u
        for fi, f in enumerate(FING):
            q = np.where(m&(idx == fi)&~th)[0]
            for i in (1,2,3): j = (J[f"Hand{f}{i}"]-J["Hand"])@S.hx/HK; c = ss(j-.007,j+.007,a[q]); w[q] *= (1-c)[:,None]; w[q,BI[f"{t}Hand{f}{i}"]] += c
        q = np.where(m&th)[0]; dr = J["HandThumb3"]-J["HandThumb1"]; dr = dr/np.linalg.norm(dr)
        for i in (1,2,3): c = ss(-.012,.012,(np.concatenate([np.abs(v[q,:1]),v[q,1:]],1)-J[f"HandThumb{i}"])@dr); w[q] *= (1-c)[:,None]; w[q,BI[f"{t}HandThumb{i}"]] += c
    return w
