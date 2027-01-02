"""The star-born seer: fortune teller and smuggler, 31, with four ivory horns, pointed ears, long hair from white to fire and a slim tail. Built to her approved drawing, reference.webp. Body: seer.json. Hair: seer_hair.py. Every piece is separate, closed and removable."""
import sys, pathlib; sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent/"brawler"))
import kit; from body import FIT, HS as _hs, hp as _hp
kit.EX, kit.EY = FIT["face"]["eye"][0]*_hs, float(_hp((0,FIT["face"]["eye"][1],0))[1])                                                     # her eyes sit where the drawing has them
from paint import *
import paint as PT, slice_ready, cover, ink, json, os
PT.ex0, PT.ey0 = FIT["face"]["eye"]; PT.FACE_PX, PT.FACE_SS = .0007, 3
SKIN = "64618a"; tone(SKIN,blush="84527c",light="8582ab",shade="48456c"); PT.LIP[:] = [rgb("4c476c"),rgb("716c96"),rgb("a9a4cb")]
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1; both = lambda f: (lambda P: f(q_(P)))
noarm = lambda v: skin(v,noarm=True); unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v); at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); bone_w = lambda n: (lambda v: only(n,v))
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
def weave(b, l, d, amount=.45):
    """Clean flat cloth or leather, as in the drawing. The light and dark tones are only used for soft, wide shading."""
    b, l, d = rgb(b), rgb(l), rgb(d); return lambda X, Y: mixc(full(X,b),l,.10+.10*np.sin(Y*49.1))
C = lambda a, b, c, k=.45: (weave(a,b,c,k),TILE,.004)
line = lambda d, w, on=True: (np.abs(d) < w)&on
FINE = lambda f, box, px: (f,box,px,3)
# ---------------------------------------------------------------- colors, sampled from the drawing
HAIR = ("e6e2ec","fbf9fd","a99fb8","b0559c"); MAG, PINK, ORA, ORA_L = "b4509c", "cf4f6c", "e8742f", "f6a04e"; CREAM, CREAM_L, CREAM_D = "f0e2c8","faf1de","cdb896"; RUST, RUST_L, RUST_D = "bd5a34","d2744a","8f3f25"; NAVY, NAVY_L, NAVY_D = "2b2f4b","3e4469","1e2038"; GOLD, GOLD_L, INK = "c79f58","f0d48c","1d1420"; STAR, STAR_L = "f2cf86", "fff3d2"
def sparkle(c, x, y, px, py, r, col, k=1.):
    """A four pointed star."""
    a, b = np.abs(x-px)/r, np.abs(y-py)/r; m = np.sqrt(a)+np.sqrt(b) < 1; return mixc(c,rgb(col),k*m.astype(float))
CHEEK = [(1,.0588,1.6690,.0042),(1,.0522,1.6662,.0017),(1,.0538,1.6585,.0016),(1,.0488,1.6607,.0011),(1,.0434,1.6620,.0009),(1,.0440,1.6650,.0008),(1,.0412,1.6555,.0009),(1,.0436,1.6535,.0008),(1,.0620,1.6740,.0009),(1,.0588,1.6590,.0009),(1,.0640,1.6715,.0008),(1,.0525,1.6430,.0009),(1,.0262,1.6660,.0008),(1,.0230,1.6645,.0008),
         (-1,.0560,1.6655,.0042),(-1,.0472,1.6632,.0020),(-1,.0410,1.6525,.0018),(-1,.0422,1.6600,.0009),(-1,.0545,1.6600,.0010),(-1,.0532,1.6585,.0008),(-1,.0600,1.6720,.0013),(-1,.0452,1.6560,.0008),(-1,.0360,1.6590,.0008),(-1,.0322,1.6530,.0009),(-1,.0205,1.6620,.0008),(-1,.0190,1.6585,.0007),(-1,.0480,1.6405,.0009),(-1,.0610,1.6650,.0009),(1,.0215,1.7485,.0010),(1,.0110,1.7405,.0010),(-1,.0240,1.7460,.0011),(-1,.0350,1.7400,.0009),(1,.0340,1.7520,.0009),(-1,.0060,1.7560,.0008)]
def stars(c, x, y):
    for s, px, py, r in CHEEK: c = sparkle(c,x,y,s*px,py,r*1.25,STAR if r < .003 else "fbdc94"); c = sparkle(c,x,y,s*px,py,r*.6,STAR_L) if r > .0015 else c
    return c
#   Her skin has a picture of its own, packed tight so the stars stay small and sharp: trunk in front and behind, legs in front and behind, one arm in front and behind. Both arms and both legs share theirs
SKIN_BOX = (1.18,1.06,0,0)
def skin_uv():
    u, w = unit_(d1[:2]), unit_([d1[1],-d1[0]])
    for p in PARTS:
        if p["tex"] != "Skin": continue
        v, t = p["v"], p["t"]; P3 = v[t]; bk = np.cross(P3[:,1]-P3[:,0],P3[:,2]-P3[:,0])[:,2] < 0; A = np.abs(P3[...,0]); y_ = P3[...,1]
        if p["name"].startswith(("Arm","Hand")): a, b = (A-A0[0])*u[0]+(y_-A0[1])*u[1], (A-A0[0])*w[0]+(y_-A0[1])*w[1]; q = np.stack([np.clip(a+.05,.002,.77),.76+np.clip(b+.055,.002,.148)+bk[:,None]*.15],-1)
        elif p["name"].startswith("Leg"): q = np.stack([.802+np.clip(A,0,.184)+bk[:,None]*.19,np.clip(y_,.002,1.05)],-1)
        else: q = np.stack([.20+np.clip(P3[...,0],-.197,.197)+bk[:,None]*.40,np.clip(y_-.80,.002,.745)],-1)
        p["uv"] = q.reshape(-1,2).astype(np.float32)
_r = np.random.RandomState(31); SPECK = [(_r.uniform(.02,.22),_r.normal(.002,.016),_r.uniform()) for _ in range(34)]+[(_r.uniform(.25,.47),_r.normal(.004,.016),_r.uniform()) for _ in range(74)]+[(_r.uniform(.47,.58),_r.normal(.02,.018),_r.uniform()) for _ in range(16)]          # along her arm, across it
BODY_ST = [(s*_r.normal(.086,.020),_r.uniform(1.085,1.20),_r.uniform()) for s in (1,-1) for _ in range(22)]+[(_r.normal(0,.034),_r.uniform(1.325,1.41),_r.uniform()) for _ in range(30)]+[(s*_r.normal(.11,.03),_r.normal(1.395,.018),_r.uniform()) for s in (1,-1) for _ in range(22)]
LEG_ST = [(_r.uniform(.03,.17),_r.normal(.80,.07),_r.uniform()) for _ in range(44)]
def skin_paint(X, Y):                                      # deep night indigo: a few soft drawn shadows, and tiny gold and white stars on arms, belly, chest and thighs
    c = full(X,PT.SK); arm = (Y >= .76)&(X < .79); leg = X >= .80; tr = ~arm&~leg; bk = np.where(arm,Y >= .91,np.where(leg,X >= .992,X >= .40)); x_ = np.where(leg,X-.802-.19*bk,X-.20-.40*bk); h = np.where(leg,Y,Y+.80); a, b = X-.05, Y-.76-.055-.15*bk; u_ = U(h); a_ = np.abs(x_); g = lambda m, k, col: mixc(c,col,np.clip(m,0,1)*k); sd = rgb("4d4a73"); lt = rgb("7a77a2"); f = ~bk&tr; B_ = bk&tr; under = rgb("47446b"); N_ = NAVEL
    c = g(ss(CHIN_Y-.050,CHIN_Y-.012,h)*tr,1.,under); c = g(g2(x_,h-1.325,.0070,.045)*f,.55,sd); c = g(g2(a_-.052,h-(1.428+.03*np.maximum(a_-.05,0)),.040,.0030)*f,.45,sd); c = g(g2(x_,h-N_,.0042,.0085)*f,.95,rgb("2f2c4c")); c = g(g2(x_,u_-.690,.0080,.085)*B_,.55,sd)
    c = g(g2(x_,h-(N_+.060),.0050,.045)*f,.22,sd); c = g(g2(a_-.034-.10*(h-N_),h-(N_+.035),.0060,.050)*f,.28,sd); c = g(g2(a_-.050,h-(N_-.030),.030,.012)*f,.20,lt); c = g(g2(a_-.040,h-1.395,.030,.020)*f,.25,lt); c = g(g2(a-.252,b+.004,.012,.014)*(arm&~bk),.35,sd)
    def dots(L, p_, q_, on, w=1.):
        nonlocal c
        for p, q, k in L: r = .0008+.0011*((k*5)%1)**2; c = mixc(c,rgb(STAR if k < .6 else STAR_L),(.55+.45*((k*7)%1))*np.clip(1.5-np.hypot(p_-p,q_-q)/r,0,1)*on)
    dots(SPECK,a,b,arm); dots(BODY_ST,x_,h,tr&~bk); dots([(-p,q,k) for p, q, k in BODY_ST],x_,h,B_); dots(LEG_ST,x_,h,leg)
    for px, py, r in ((.310,.006,.0075),(.415,.012,.0055),(.120,-.010,.0060)): c = np.where((arm&~bk)[...,None],sparkle(c,a,b,px,py,r,STAR_L),c)
    for px, py, r in ((.092,1.120,.0070),(-.084,1.168,.0055),(-.030,1.372,.0060),(.050,1.350,.0050)): c = np.where(f[...,None],sparkle(c,x_,h,px,py,r,STAR_L),c)
    return c
NAVEL = float(y(.6062))
LOOK = dict(name="Seer",speech=True,hair=HAIR,eye=("f6e2a0","d9bd76","8f7440","4a3a34"),mouth="calm",mouth_y=1.6195,brow=(0,0,0),brow_color="e9e4f0",extra=stars,fine=dict(lines=json.load(open(pathlib.Path(__file__).resolve().parent/"face_lines.json")),ink="17101f",line="332c50",shade="4a466e",lip="4e4870",lip2="736e99",deep="3a1f3a",tongue="a8597e",iris_glow="fff2c0",droop=.27,dots=0,shine="a19dc6",lip_shine="aaa5ce",split=1.6450))          # split: above it a face belongs to the eyes, below it to the mouth
#   her moods, measured on the drawn ones: brow = height, extra height of her left brow, tilt
MOOD_EYES = {"Happy":dict(shut=("happy","both"),brow=(.0050,0,-.0030)),"Wink":dict(shut=("happy","left"),brow=(.0006,-.0050,.0010)),"Surprised":dict(droop=.16,wide=1.10,iris=.84,brow=(.0085,.0010,-.0040)),"Angry":dict(droop=.36,tilt=.20,low=.06,brow=(-.0085,0,.0150)),
 "Sad":dict(droop=.30,tilt=-.08,low=.05,shape="Sad",brow=(0,0,0)),"Pain":dict(shut=("blink","both"),brow=(-.0080,0,.0100),knit=True),"Worried":dict(droop=.22,iris=.94,shape="Sad",brow=(.0012,0,.0050)),"Wary":dict(droop=.44,tilt=.12,low=.14,brow=(-.0045,.0075,.0045)),"Bored":dict(droop=.56,low=.06,brow=(-.0012,0,0))}
MOOD_SET = {"Angry":("Angry","frown"),"Smile":("Normal","soft")}
MOOD_SHEET = {"Blink":("Closed",None),"Angry":("Angry","frown"),"Pain":("Pain","grit")}
def own_head_uv(v):
    """Where the paint of her face lands: seen from the front, but the sides of the head are unrolled, so nothing smears there."""
    q = uh(v); u = np.minimum(np.abs(q[:,0])+np.maximum(.026-q[:,2],0),.1180)*np.where(q[:,0] < 0,-1.,1.); return np.stack([u*HS,q[:,1]*HS+hp((0,0,0))[1]],1)
def tidy_head_uv(p):
    """The rounds of smoothing follow the number of triangles, or the chin would melt on a coarse mesh. The underside of the jaw and the neck take one spot of color, and no triangle at the back of the head reaches across the face."""
    v, t = p["v"].astype(float), p["t"]; q = uh(v); m = np.maximum(ss(1.5905,1.5830,q[:,1])*ss(.034,.050,q[:,2]),.8*ss(1.770,1.802,q[:,1]))[:,None]; e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])          # one soft point at the chin
    for _ in range(max(1,round(12*len(t)/16000))): a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v += m*.6*(a/np.bincount(e[:,0],minlength=len(v))[:,None]-v)
    for _ in range(24):                                     # thin triangles that fold over would show as specks of ink
        f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn = np.zeros_like(v); [np.add.at(vn,t[:,k],f) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); f /= np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12); b = np.unique(t[(f*vn[t].mean(1)).sum(1) < .90])
        if not len(b): break
        a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v[b] += .5*((a/np.bincount(e[:,0],minlength=len(v))[:,None])[b]-v[b])
    p["v"] = v.astype(np.float32); q = uh(p["v"]); jaw = np.array(LOOK["fine"]["lines"]["jaw"]).T; u = p["uv"].reshape(-1,3,2); c = q[p["t"]].mean(1); A_ = np.abs(u[:,:,0])/HS; low = (c[:,2] < .046)&(uh(p["v"])[p["t"]][:,:,1] < np.minimum(np.interp(A_,*jaw)+.0004,1.604)).all(1); k_ = .0275*FIT.get("neck",1); on_neck = (cone(q.astype(np.float32),V(0,1.542,-.024),V(0,1.626,-.034),k_,k_+.0045)[t] < .0028).all(1)&(c[:,1] < 1.632); low |= on_neck; u[low] = [0,hp((0,1.560,0))[1]]; back = c[:,2] < -.02; u[back,:,0] = np.abs(u[back,:,0]); p["uv"] = u.reshape(-1,2)
kit.head_uv = own_head_uv; import drawn_face
kit.TRIS.update({"Body":22000,"Hands":3200,"Eyelids":(30,18),"Head_Flesh":6000,"Underwear_Top":5200,"Underwear_Bottom":4600})
def hair_p(X, Y, cols=HAIR, glow=1., root=.45, fire=None, shade=0.):
    """X: across a lock, Y: root to tip. White, a cool lilac where it comes out from under another lock, strand lines that get finer to the tip, one broken band of light. fire: the colors after .50, .64 and .80, in tongues that follow the strands."""
    b, l, d, _ = (rgb(k) for k in cols); X = X%1; c = full(X,b); c = mixc(c,d,root*np.clip(1-Y/.16,0,1)**1.3); q_x = np.clip((X-.05)/.64,0,1); c = mixc(c,d,np.clip(.60*np.exp(-(q_x/.10)**2)+.60*np.exp(-((1-q_x)/.10)**2),0,1)*(X < .72)*.8)          # darker where it meets its neighbors
    saw = lambda k, o: np.abs(((X*k+o)%1)-.5)*2; band = lambda lo, hi, e: ss(lo-e,lo+e,Y)*(1-ss(hi-e,hi+e,Y)); c = mixc(c,d,.20*glow*band(.16,.50,.05)*(.5+.5*np.sin(X*31+1))*(X < .70)); wave = .5+.5*np.sin(X*47+2*np.sin(X*19)); c = mixc(c,l,glow*(.55+.45*wave)*band(.205+.06*saw(13,.2)+.03*saw(31,.6),.355-.070*saw(17,.4)+.040*saw(37,.1),.010)*(X < .70)*np.clip(q_x*6,0,1)*np.clip((1-q_x)*6,0,1))          # a broad band of light with a ragged edge
    if fire:
        m0, m1, o0, o1 = (rgb(k) for k in fire); j = .50*saw(9,.35)+.30*saw(23,.8)+.20*saw(57,.1); e = .07*(j-.5)*2; y_ = Y+e; k0 = ss(.485,.600,y_); k1 = ss(.600,.700,y_); k2 = ss(.690,.800,y_); k3 = ss(.80,.97,y_); c = mixc(c,m0,k0); c = mixc(c,m1,k1*.85); c = mixc(c,o0,k2); c = mixc(c,o1,k3*.75*(.4+.6*saw(7,.1))); dk = mixc(mixc(full(X,d),m0*.62,k0),o0*.66,k2); c = mixc(c,dk,np.clip(.55*np.exp(-(q_x/.09)**2)+.55*np.exp(-((1-q_x)/.09)**2),0,1)*k0*(X < .72))
    else: dk = full(X,d)
    for x, a, y0, y1 in ((.075,.8,.04,1),(.13,.45,.42,.97),(.20,.70,.00,.55),(.27,.40,.38,.90),(.345,.85,.10,.93),(.42,.35,.00,.40),(.49,.65,.30,1),(.56,.45,.05,.62),(.625,.75,.18,.96)):
        q_l = np.abs(X-x-.010*np.sin(Y*5+x*30)); w = .0044*(1-.65*np.clip((Y-y0)/max(y1-y0,.1),0,1)); m = a*.60*np.clip(1.25-q_l/w,0,1)*np.clip((Y-y0)/.08,0,1)*np.clip((y1-Y)/.10,0,1); c = c*(1-m[...,None])+dk*m[...,None]
    return mixc(c,rgb("8d80a4"),full(X,1.)[...,0]*shade) if shade else c
def horn_c(X, Y):                                          # ivory, darker at the root, with a few fine growth lines and one long light
    c = full(X,rgb("e9dcc0")); c = mixc(c,rgb("b59e7c"),.85*np.clip(1-Y/.34,0,1)**1.2); c = mixc(c,rgb("c3ad8b"),.55*ss(.55,.75,(X+.02)%1)); c = mixc(c,rgb("fffaf0"),.70*np.exp(-((X-.26)/.055)**2)*(Y > .10)*(Y < .88))
    for y0, k in ((.16,.7),(.27,.5),(.37,.6),(.50,.35),(.62,.25)): c = mixc(c,rgb("8d765a"),k*np.clip(1.3-np.abs(Y-y0-.012*np.sin(X*6.28*2+y0*40))/.0045,0,1)*(np.sin(X*12.6+y0*60) > -.2))
    return c
def ear_c(X, Y):
    """Left half: her ear, X across (0 back edge, 1 front edge), Y from the lobe to the tip. Right half: the tail, X round it, Y from root to tip."""
    tl = X > 1.; c = full(X,PT.SK); x, y = X, Y; sd, dp = rgb("4b4771"), rgb("332f54"); mid = .52-.10*y; r = np.clip(1-np.abs(x-mid)/np.maximum(.40*(1-y)**.8+.02,.01),0,1)*(y > .10)*(y < .93); e = mixc(c,sd,ss(.10,.22,r)); e = mixc(e,dp,ss(.42,.55,r)*(y < .66)); e = mixc(e,rgb("7c79a4"),.6*np.exp(-((x-.10)/.06)**2)*(y > .15)*(y < .9)); e = mixc(e,rgb(INK),.8*np.clip(1.3-np.abs(r-.11)/.022,0,1)*(y > .12)*(y < .90)); fold = np.abs(x-(.40+.22*y)); e = mixc(e,rgb("716e99"),.9*(fold < .045)*(y > .18)*(y < .60)); e = mixc(e,rgb(INK),.7*(np.abs(fold-.045) < .010)*(y > .20)*(y < .58))
    q = (X-1.)%1; t = mixc(c,rgb("7e7ba6"),.55*np.exp(-((q-.30)/.10)**2)); t = mixc(t,sd,.5*ss(.55,.80,q)); t = mixc(t,sd,.5*ss(.80,1.,Y)); return np.where(tl[...,None],t,e)
def brass_c(X, Y): c = full(X,rgb(GOLD)); return mixc(c,rgb(GOLD_L),.75*np.exp(-((X%.04-.012)/.0045)**2))
HP = lambda **k: FINE(lambda X, Y: hair_p(X,Y,**k),(1,1,0,0),.0039)
LOW = ("cdc6d8","e2dcea","8d82a0","9c4a8c"); FIRE = (MAG,PINK,ORA,ORA_L); FIRE_D = ("a0468e","bd4560","d9642a","e88a3e"); FIRE_S = ("dd5f7c","cf4f86","a74a9e","8d4aa6")
LOOK["tex"] = {"EarIn":FINE(ear_c,(2.,1.,0,0),.0060),"Skin":FINE(skin_paint,SKIN_BOX,.0024),"Under":C("d9cfe0","e9e2ee","bdb0c8"),"Brass":FINE(brass_c,(.04,.04,0,0),.0010),"Horn":FINE(horn_c,(1,1,0,0),.0060),
 "Hair":HP(),"HairFire":HP(fire=FIRE),"HairLow":HP(cols=LOW,glow=.30,root=.8,fire=FIRE_D),"HairSide":HP(fire=FIRE_S),"HairCap":HP(cols=("d6cfe0","e6e0ec","a79cb6","a79cb6"),glow=.3,root=0)}
import seer_hair as SH_; from seer_hair import PROFILE, PTOP
LOCKS = {}                                                 # which color every lock has on the lock map, for the test render
HORN = {"1":((.0470,1.7520,-.0060,.0140),(.0700,1.7830,-.0170,.0168),(.0815,1.8040,-.0235,.0158),(.0868,1.8260,-.0285,.0130),(.0850,1.8470,-.0290,.0094),(.0785,1.8650,-.0255,.0054),(.0700,1.8800,-.0200,.0007)),
        "2":((.0640,1.7240,-.0220,.0110),(.0970,1.7350,-.0370,.0132),(.1130,1.7475,-.0445,.0122),(.1215,1.7650,-.0500,.0098),(.1235,1.7830,-.0530,.0066),(.1205,1.7990,-.0540,.0036),(.1150,1.8125,-.0530,.0006))}          # her left horns, mirrored for the right: x, y, z, half thickness, from the front and side of the face sheet, as tall as on the design sheet
# ---------------------------------------------------------------- shapes under the outfit
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T)
def lazy(fn, lo, hi, step=.011, near=.024):
    """The same shape, worked out exactly only close to its surface. Everywhere else a coarse net of values is enough. Several times faster for cloth over her whole trunk."""
    from scipy.interpolate import RegularGridInterpolator as RG
    ax = [np.arange(a-step,b+2*step,step) for a, b in zip(lo,hi)]; G = np.stack(np.meshgrid(*ax,indexing="ij"),-1).astype(np.float32); r = RG(ax,fn(G).astype(float),bounds_error=False,fill_value=None)
    def f(P): o = r(P.reshape(-1,3)).astype(np.float32).reshape(P.shape[:-1]); m = np.abs(o) < near; o[m] = fn(P[m]) if m.any() else 0; return o
    return f
SEAM = seam_y(.032); WAIST = lambda P: 1.064+.018*ss(.02,.12,np.abs(P[...,0]))          # where belt and trousers end, a little lower in the middle
PA_, PB = trousers(((.505,-.016),(.440,-.018),(.360,-.018),(.300,-.017),(.220,-.017),(.150,-.014),(.100,-.012)),.0060,.640,.098,.001,drop=.032,snug=True,bridge=.100,gap=.0045)
PA_ = lazy(PA_,(0,.06,-.24),(.27,1.14,.18)); PA = lambda P: np.maximum(PA_(P),P[...,1]-WAIST(P))
TE = lambda x: np.interp(x,[0,.012,.040,.086,.100,.125,.160,.25],[1.306,1.309,1.330,1.3585,1.3570,1.338,1.318,1.300]).astype(np.float32)          # upper edge of the crop top in front
def te(P): k = ss(-.030,.030,P[...,2]); return TE(np.abs(P[...,0]))*k+1.292*(1-k)
def d_span(P, c=.046):
    """Her trunk with the hollow between the two sides bridged, as a tight cloth does, less toward the neckline."""
    P = q_(P); w = c*ss(1.318,1.262,P[...,1]); q = np.concatenate([np.sqrt(P[...,:1]**2+w[...,None]**2),P[...,1:]],-1).astype(np.float32); return np.minimum(d_trunk(P),d_trunk(q))
def d_top(P): return d_span(P)-.0046
XS = lambda y_: np.abs(.0800-(y_-1.352)*1.16)               # the crossed straps, measured outward from the middle: from the cups over the breastbone to the other side of the neck
def d_hang(P):
    """What a short jacket hangs on: over the top, and straight down from the fullest part instead of following her waist."""
    q = P.copy(); o = d_top(P)
    for k in (.04,.08,.12,.16): q = P.copy(); q[...,1] = np.minimum(P[...,1]+k,np.maximum(P[...,1],1.300)); o = np.minimum(o,d_trunk(q)-.0046+.10*k)
    return o
def puff(P): a = al2(P); return .0100+.0105*np.exp(-((a-.120)/.060)**2)+.0015*np.sin(a*150+2.2*np.arctan2(Z_(P)-A0[2],absx(P)-A0[0]))*ss(.06,.11,a)
def d_jacket(P):
    """Outside of the bolero: body and short puffed sleeves in one."""
    a = d_arm(P)-puff(P); b = np.minimum(d_hang(P),d_body(P)+.6*np.maximum(1.36-P[...,1],0)+.02*(P[...,1] < 1.30))-.0120+.9*np.maximum(P[...,0]-.128,0)*ss(1.375,1.415,P[...,1]); return sm(a,b,.030)
JE = lambda h: np.interp(h,[1.10,1.155,1.21,1.28,1.335,1.372,1.386,1.400,1.430,1.452,1.475],[.1280,.1290,.1310,.1310,.1230,.1080,.1100,.0950,.0660,.0470,.0420])          # its front edge: falls open, with a pointed lapel
_sh = [[float(k) for k in r] for r in ((0,.060,.080,.100,.120,.140,.160,.180,.200,.220,.240,.260,.300),(1.474,1.474,1.468,1.4620,1.4600,1.457,1.443,1.418,1.392,1.365,1.335,1.305,1.25))]; JT = lambda x: np.interp(x,*_sh).astype(np.float32)          # the top of her shoulders, so the cloth lies on them
JH = lambda P: 1.160-.018*ss(.03,-.10,P[...,2])             # its hem, lower at the back
def round_shell(base, out, inn, region, r=.0045, far=.014):
    """A strap or plate with soft edges, so its ink line stays even. The slow distance to her body is only worked out close to the piece."""
    def f(P):
        g = np.asarray(region(P),np.float32); m = g < far; o = g.copy()
        if m.any(): d = base(P[m]); o[m] = smx(np.maximum(d-out,-(d+inn)),g[m],r)
        return o
    return f
box2 = lambda a, b, w, h, r=.006: (lambda x, z: np.hypot(np.maximum(x,0),np.maximum(z,0))+np.minimum(np.maximum(x,z),0)-r)(np.abs(a)-w+r,np.abs(b)-h+r)
def swap_back(name, shift):                                # triangles that look backward take their picture from the other half
    p = PARTS[-1]; assert p["name"] == name; v, t = p["v"], p["t"]; b = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0; p["uv"][np.repeat(b,3),0] += shift
# ---------------------------------------------------------------- cloth and leather
def seg2(X, Y, a, b): d = np.array(b,float)-a; t = np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/(d@d),0,1); return np.hypot(X-a[0]-t*d[0],Y-a[1]-t*d[1]), t
def top_c(X, Y):
    """The wrap top from in front (left) and from behind (right half): cream cloth, a burnt orange edge that runs on over the middle and under the bust, and the lines of the layers below it."""
    bk = X > .21; X = np.where(bk,X-.42,X); f = ~bk; c = weave(CREAM,CREAM_L,CREAM_D,.3)(X,Y); A = np.abs(X); o, d, li = rgb(RUST), rgb(CREAM_D), rgb("4a3326"); e = TE(A); c = mixc(c,d,.65*ss(1.222,1.206,Y)*f); c = mixc(c,d,.55*np.exp(-(((A-.070)/.050)**2+((Y-1.246)/.012)**2)))
    def band(a, b, w, on=True):
        nonlocal c; q, t = seg2(X,Y,a,b); m = on&(q < w)&(t > 0)&(t < 1); c[m] = o; c[on&(np.abs(q-w) < .0011)&(t > 0)&(t < 1)] = li; c[m&(q > w*.55)&(Y < a[1]+(b[1]-a[1])*t)] = rgb(RUST_D)*.5+o*.5
    fold = lambda a, b, w: c.__setitem__((lambda q: f&(q[0] < w*np.sin(np.pi*np.clip(q[1],.03,.97))))(seg2(X,Y,a,b)),d*.92)
    for a, b, w in (((-.085,1.262),(-.030,1.252),.0022),((-.040,1.290),(.015,1.262),.0020),((.040,1.268),(.095,1.285),.0022),((-.100,1.300),(-.082,1.268),.0018),((.108,1.300),(.092,1.262),.0018),((-.070,1.232),(-.010,1.236),.0016)): fold(a,b,w)
    m = f&(Y > e-.0185)&(A < .088)&(X > -.004); c[m] = o; c[f&(np.abs(Y-e+.0185) < .0011)&(A < .088)&(X > -.004)] = li          # the edge on her left
    for a, b, w in (((-.110,1.196),(.120,1.222),.0011),((-.120,1.218),(-.010,1.229),.0011),((.030,1.226),(.125,1.206),.0011)): q, t = seg2(X,Y,a,b); c[f&(q < w)] = li
    band((-.030,1.2325),(.150,1.186),.0095,f); band((-.088,1.354),(.072,1.236),.0095,f); m = f&(Y > e-.0190)&(X < .0)&(A < .088); c[m] = o; c[f&(np.abs(Y-e+.0190) < .0011)&(X < -.006)&(A < .088)] = li; c[bk&(np.abs(Y-1.245) < .0085)] = o; c[bk&(np.abs(np.abs(Y-1.245)-.0085) < .0011)] = li
    c[(np.abs(Y-e) < .0016)&(A < .10)&f] = rgb(RUST_D); return c
def pants_c(X, Y):                                         # fitted dark leggings. Front on the left half of the picture, back on the right half
    bk = X > .30; X = np.where(bk,X-.60,X); f = ~bk; A = np.abs(X); c = weave("38363e","45434d","2a2830",.16)(X,Y); hi, d = rgb("56545f"), rgb("201e26"); cx = np.interp(Y,[.10,.30,.50,.62,.80,.95],[.074,.083,.076,.076,.086,.088]); w = np.interp(Y,[.10,.30,.57,.80,.95],[.008,.013,.010,.017,.020])
    c = mixc(c,hi,.60*np.exp(-((A-cx+.014)/w)**2)*(.55+.45*np.sin(Y*13+1))*f); c = mixc(c,hi,.55*np.exp(-((A-cx)/(w*1.1))**2)*(.5+.5*np.sin(Y*11+2))*bk); c = mixc(c,d,.55*ss(.030,.006,A)*ss(SEAM+.05,SEAM-.02,Y))
    c = mixc(c,hi,.35*np.exp(-((A-.075)/.040)**2-((Y-.905)/.040)**2)*bk); c[line(X,.0018,Y > SEAM+.01)] = d; c[line(A-.016,.0013,f&(Y > .965)&(Y < 1.055))] = d; c[f&(np.abs(Y-.965-3.5*(A-.0)**2*10) < .0013)&(A < .016)] = d
    for a, b, k in (((.020,.905),(.100,.945),.0026),((.018,.892),(.075,.905),.0022),((.060,.590),(.100,.598),.0020),((.050,.560),(.096,.565),.0018)): q, t = seg2(A,Y,a,b); c[f&(q < k*np.sin(np.pi*np.clip(t,.03,.97)))] = d
    for a, b, k in (((.045,.565),(.110,.572),.0024),((.050,.545),(.105,.540),.0018),((.030,.868),(.120,.880),.0022)): q, t = seg2(A,Y,a,b); c[bk&(q < k*np.sin(np.pi*np.clip(t,.03,.97)))] = d
    for p, q, k in PST: c = mixc(c,rgb(STAR if k < .7 else STAR_L),(.45+.5*k)*np.clip(1.3-np.hypot(X-p,Y-q)/.0019,0,1)*f)
    return c
PST = [(_r.normal(.145,.018),_r.uniform(.62,.94),_r.uniform()) for _ in range(46)]+[(-_r.normal(.125,.020),_r.uniform(.64,.84),_r.uniform()) for _ in range(20)]
JW = .84                                                   # the jacket's picture: front 0 to .23, back .24 to .47, sleeves .48 to .84 across, 0 to .46 up. Left and right share it
def jacket_c(X, Y):
    """Navy cloth with an orange yoke that ends in a point on each sleeve, gold piping along every edge and a few stitched stars."""
    o, n, g, li = rgb(RUST), rgb(NAVY), rgb(GOLD), rgb(INK); Yh = Y+1.10; fr, bk, sl = X < .235, (X >= .235)&(X < .475), X >= .475; c = weave(NAVY,NAVY_L,NAVY_D,.4)(X,Y); A = np.abs(np.where(fr,X,X-.24))
    c = mixc(c,rgb(NAVY_L),.45*np.exp(-((A-.150)/.020)**2)*(Yh < 1.33)*fr); c = mixc(c,rgb(NAVY_L),.40*np.exp(-((A-.060)/.022)**2)*(Yh < 1.33)*bk); c = mixc(c,rgb(NAVY_D),.5*np.exp(-((A-.100)/.012)**2)*(Yh < 1.30)*bk)
    yf = 1.372-.55*np.maximum(.112-A,0)*(A < .112)-.25*np.maximum(A-.118,0); yb = 1.352+.10*np.maximum(.07-A,0); yk = np.where(fr,yf,yb); m = ~sl&(Yh > yk); c[m] = o; c = mixc(c,rgb(RUST_L),.6*np.exp(-((Yh-1.415)/.020)**2)*m); c[~sl&(np.abs(Yh-yk) < .0024)] = g; c[~sl&(np.abs(np.abs(Yh-yk)-.0036) < .0010)] = li
    dash = ((A*1.1+Yh)/.0125)%1 < .55; c[~sl&(np.abs(Yh-yk-.0095) < .0011)&dash] = rgb("eab38a")
    e = JE(Yh); c[fr&(A < e+.0075)] = g; c[fr&(np.abs(A-e-.0085) < .0011)] = li; hem = np.where(fr,1.160,1.143); m = ~sl&(Yh < hem+.016); c[m] = o; c[~sl&(np.abs(Yh-hem-.0175) < .0018)] = g; c[~sl&(np.abs(Yh-hem-.0200) < .0009)] = li; c[fr&(A < e+.0070)] = g
    
    c = np.where(fr[...,None],sparkle(c,A,Yh,.1230,1.394,.0120,GOLD_L),c)
    a, t = (X-.66)/.18, Y/.46*.30-.05                     # the sleeve: a runs round the arm, 0 outside, +-1 at the armpit, t is meters along it
    p = .118-.125*np.abs(a)**.9; ms = sl&(t < p); c[ms] = o; c = mixc(c,rgb(RUST_L),.6*np.exp(-((a+.25)/.16)**2)*ms); c[sl&(np.abs(t-p) < .0026)] = g; c[sl&(np.abs(np.abs(t-p)-.0040) < .0011)] = li; c[sl&(np.abs(t-p+.0100) < .0012)&(((a*7)%1) < .55)] = rgb("eab38a")
    for px, py, r in ((.0,.150,.017),(-.30,.128,.009),(.28,.126,.0085),(-.50,.158,.006),(.52,.160,.006)): u = np.abs(a-px)*.155/r; v = np.abs(t-py)/r/1.25; c = np.where((sl&(np.sqrt(u)+np.sqrt(v) < 1))[...,None],rgb(GOLD_L if r > .01 else GOLD),c)
    for k in (-.72,.70,-.42): c[sl&(np.abs(a-k-.05*np.sin(t*40)) < .010*np.sin(np.pi*np.clip((t-.08)/.10,0,1)))] = rgb(NAVY_D)
    return c
def cuff_c(X, Y):                                          # X: round the arm, 0 is outside. Y: along it, 0 to 1
    c = weave(RUST,RUST_L,RUST_D,.4)(X,Y); g, li = rgb(GOLD), rgb(INK); n = .42*np.clip(1-np.abs(X)/.16,0,1); m = Y > 1-n-.0; c[Y < .11] = g; c[np.abs(Y-.135) < .022] = li; c = np.where((Y < .11+n)[...,None]&(np.abs(X) < .16)[...,None],g,c); c = np.where((Y < n-.02)[...,None]&(np.abs(X) < .15)[...,None],rgb(NAVY),c); return mixc(c,rgb(RUST_D),.5*np.exp(-((X-.55)/.10)**2))
def cape_c(X, Y):
    """X: 0 the front edge, 1 the back edge. Y: 0 the belt, 1 the hem. Past 1.1 is the dark red lining."""
    c = weave("463d4c","54495b","352e3b",.5)(X*.5,Y); w = .5+.5*np.cos(X*np.pi*2*3.0+.4); c = mixc(c,rgb("5d5166"),.45*w*ss(.15,.6,Y)); c = mixc(c,rgb("2f2836"),.45*(1-w)*ss(.15,.6,Y)); g, li = rgb(GOLD), rgb(INK); e = np.minimum(np.minimum(X*.52,(1-X)*.52),(1-Y)*.70); c[e < .0115] = g; c = mixc(c,rgb(GOLD_L),.6*(np.abs(e-.0045) < .0020)); c[np.abs(e-.0128) < .0013] = li
    k = X > 1.05; q = X-1.2; r = weave("6c3038","7c3b42","54242c",.5)(X,Y); r = mixc(r,rgb("4c1f28"),.55*(.5+.5*np.cos(q*np.pi*6+.4))*ss(.1,.5,Y)); c[k] = r[k]; c[Y < .0] = li*0+g; return c
def leather_c(b, l, d, seam=None):
    """A strap: plain leather with a lighter middle, dark edges and a row of stitches. Y: 0 to 1 across it."""
    b, l, d = rgb(b), rgb(l), rgb(d)
    def f(X, Y): c = mixc(full(X,b),l,.5*np.exp(-((Y-.62)/.20)**2)); c = mixc(c,d,.8*(ss(.10,.0,Y)+ss(.90,1.,Y))); return c
    return f
LOOK["tex"].update({"Top":FINE(top_c,(.84,.24,-.21,1.15),.0017),"Strap":C(CREAM,CREAM_L,CREAM_D),"Pants":FINE(pants_c,(1.18,1.02,-.29,.10),.0030),"Jacket":FINE(jacket_c,(JW,.46,0,0),.0017),"Cuff":FINE(cuff_c,(2.,1.,-1.,0),.0070),"Collar":C(RUST,RUST_L,RUST_D),"Cape":FINE(cape_c,(2.30,1.,0,0),.0052),
 "Belt":FINE(leather_c("50454d","6a5c66","332b33"),(.128,1.,0,0),.0040),"Leather":C("4e434b","63555f","38303a"),"Boot":C("37323c","4a4450","27232c"),"Sole":C("2b2630","3a343f","1f1b24"),"GoldCloth":C(GOLD,GOLD_L,"95723c")})
kit.TRIS.update({"Top_D0":5400,"Top_Neck":900,"Top_Straps":2400,"Pants_D0":8200,"Jacket_D0":9800,"Jacket_Collar":1300,"Jacket_Cuff_L":900,"Jacket_Cuff_R":900,"Belt":1300,"Belt_Low":1400,"Belt_Thin":1000,"Garter_Band":520,**{f"Boot_{s}_{b}":n for s in "LR" for b, n in (("D0",2300),("Toe",620),("Sole",620),("Heel",360),("Edge",400))}})
def part_info(**k): PARTS[-1]["info"] = k                  # how a piece is worn, where the names alone do not say it. See Tools/unreal/layer_data.py
def stud(name, p, ax, W, r=.0060, h=.0035, tex="Brass", ol=.0010): hard(name,*tube([(*(p-ax[:,2]*.003),r,r),(*(p+ax[:,2]*h*.45),r*.95,r*.95),(*(p+ax[:,2]*h),r*.55,r*.55)],9,side=ax[:,0]),W,tex,ol)
def moon(R, w, t, span=128, n=14, m=6):
    """A crescent in its own plane: x across, y up, z thick. Opens upward."""
    a = np.radians(np.linspace(-span,span,n+1)); k = np.clip(np.cos(a*90/np.radians(span)/90*np.pi/2*1.0),0,1)**.75; r = []
    for q, f in zip(a,k): c = np.array([np.sin(q)*(R-w*.55*(1-f)),-np.cos(q)*(R-w*.55*(1-f)),0]); e = np.array([np.sin(q),-np.cos(q),0]); b = np.arange(m)/m*2*np.pi; r.append(c+np.outer(np.cos(b)*max(w*f,.0007),e)+np.outer(np.sin(b)*max(t*f,.0006),[0,0,1.]))
    return loop_mesh(r)
def belt_uv(h0, hw, slope=0.): return lambda v: np.stack([np.arctan2(v[:,0],v[:,2]+.02)*.14,np.clip((v[:,1]-h0-slope*v[:,0]+hw)/(2*hw),.02,.98)],1)
# ---------------------------------------------------------------- the outfit
def own_bra():
    """Her underwear top: full cups up to just under the edge of the crop top, and a broad band all the way round, without straps."""
    PARTS[:] = [p for p in PARTS if p["name"] != "Underwear_Top"]
    def bra(P):                                            # its edge stays well inside the edge of the top, also seen from the side. No straps: the crossed straps of the top would not hide them in every pose
        e = lambda dx: te(np.concatenate([absx(P)[...,None]+dx,P[...,1:]],-1)); up = np.minimum(np.minimum(te(P),e(.030)),e(-.022))-.0130-.0070*ss(.050,.015,absx(P)); d = d_trunk(P); a = np.maximum(P[...,1]-up,absx(P)-.20); cup = np.maximum(np.maximum(d-.0019+.0012*ss(0,.008,P[...,1]-up+.008)+.0006*ss(.016,.002,P[...,1]-BUST_LOW-.015),-(d+.0016)),np.maximum(BUST_LOW+.015+.009*ss(.085,.020,absx(P))*(P[...,2] > 0)+.007*ss(.030,-.010,P[...,2])-P[...,1],a))
        return cup
    brief = lambda P: np.maximum(np.maximum(d_under(P)-.0012,-(d_under(P)+.0032)),np.maximum(P[...,1]-y(.548),brief_low(P)-P[...,1])); PARTS[:] = [p for p in PARTS if p["name"] != "Underwear_Bottom"]; sm_part("Underwear_Bottom",brief,(0,.74,-.19),(.20,.97,.12),.0027,10000,"Under",W=noarm,ol=.0012)          # thin, because her leggings fit closely
    sm_part("Underwear_Top",bra,(0,BUST_LOW-.04,-.16),(.24,1.47,.26),.0021,24000,"Under",W=noarm,ol=.0012)
def outfit():
    # the wrap top, its crossed straps and the neck band
    hem = lambda P: np.minimum(1.196+.016*ss(.075,.0,absx(P))*(P[...,2] > 0),BUST_LOW-.010)
    ds_, dt_ = (lazy(f,(0,1.07,-.22),(.29,1.47,.29)) for f in (d_span,d_trunk)); sm_part("Top_D0",lambda P: smx(np.maximum(ds_(P)-.0056,-(dt_(P)+.0034)),np.maximum(np.maximum(P[...,1]-te(P),hem(P)-P[...,1]),absx(P)-.215),.0030),(0,1.10,-.19),(.26,1.44,.26),.0028,16000,"Top",W=noarm,ol=.0020,nfix=lambda v, n: n); swap_back("Top_D0",.42)
    d_nk = lambda P: np.minimum(d_body(P),sm(cone(P,V(0,1.430,-.020),V(0,1.505,-.024),.0455,.0418),d_trunk(P),.010)); sl = lambda P: .0125-.0040*ss(1.400,1.450,P[...,1])
    sm_part("Top_Straps",round_shell(lambda P: d_trunk(q_(P)),.0050,.0012,lambda P: np.maximum(np.maximum((np.abs(absx(P)-XS(P[...,1]))-sl(P))*.655,te(P)-.005-P[...,1]),np.maximum(P[...,1]-1.468,.006-P[...,2])),.0026),(-.14,1.30,-.02),(.14,1.47,.22),.0024,5200,"Strap",W=noarm,sided=True,ol=.0016,nfix=lambda v, n: n)
    nk = lambda P: np.minimum(d_trunk(P),cone(P,V(0,1.440,-.0195),V(0,1.500,-.0250),.0440,.0425)); ny = lambda P: P[...,1]-.10*(P[...,2]+.02)*-1
    sm_part("Top_Neck",round_shell(nk,.0042,.0020,lambda P: np.maximum(np.abs(P[...,1]-1.4740+.16*(P[...,2]+.022))-.0145,np.hypot(P[...,0],P[...,2]+.022)-.0590),.0030),(0,1.40,-.12),(.10,1.50,.08),.0022,2600,"Strap",W=noarm,ol=.0016,nfix=lambda v, n: n)
    # dark leggings with a cut-out on the outer left thigh
    YC, ZC = .7830, float(lc(.44)[2]); cx = float(lc(.44)[0]); th = lambda P: np.arctan2(P[...,2]-ZC,P[...,0]-cx)
    def hole(P): h = .058*np.clip(1-(np.abs(th(P)+.10)/1.30)**2,0,1); y_ = np.abs(P[...,1]-YC); return np.where((P[...,0] > cx)|(np.abs(th(P)) < 1.5),np.maximum(y_-h,.0042-y_),.05)
    sm_part("Pants_D0",lambda P: smx(PA(q_(P)),-hole(P)*.8,.0025),(-.27,.10,-.20),(.27,1.10,.15),.0046,17000,"Pants",W=noarm,sided=True,nfix=lambda v, n: n); swap_back("Pants_D0",.60)
    # belts: a broad one at the waist, a slanted one with the moon buckle, and a thin one
    low = lambda P: PB(q_(P)); c1 = lambda P: WAIST(P)-.0115
    sm_part("Belt",round_shell(low,.0052,.0015,lambda P: np.abs(P[...,1]-c1(P))-.0165,.0035),(-.25,.98,-.20),(.25,1.12,.16),.0036,3200,"Belt",W=noarm,sided=True,ol=.0020,nfix=lambda v, n: n,uv=lambda v: np.stack([np.arctan2(v[:,0],v[:,2]+.02)*.14,np.clip((v[:,1]-c1(v)+.0165)/.033,.02,.98)],1))
    S2, H2 = .235, 1.0350; S3, H3 = -.33, 1.0300
    sm_part("Belt_Low",round_shell(low,.0098,-.0030,lambda P: np.abs(P[...,1]-H2-S2*P[...,0])*.97-.0150,.0035),(-.25,.90,-.20),(.25,1.13,.16),.0036,3200,"Belt",W=noarm,sided=True,ol=.0020,nfix=lambda v, n: n,uv=belt_uv(H2,.0155,S2)); part_info(garment="Belt_Low",role="cloth")
    sm_part("Belt_Thin",round_shell(low,.0068,-.0005,lambda P: np.abs(P[...,1]-H3-S3*P[...,0])*.95-.0078,.0030),(-.25,.90,-.20),(.25,1.13,.16),.0036,2400,"Belt",W=noarm,sided=True,ol=.0016,nfix=lambda v, n: n,uv=belt_uv(H3,.0082,S3)); part_info(garment="Belt_Low",role="cloth")
    bx = .070; p, ax = on((bx,H2+S2*bx,.14),.0125,low); ax = ax@rz(1.95).astype(float); mv, mt, mu = moon(.0270,.0088,.0042); hard("Belt_Moon_Buckle",p+mv@ax.T,mt,mu,at_(p),"Brass",.0016); PARTS[-1]["smooth"] = True; part_info(garment="Belt_Low",role="ride",on="Belt_Low")
    for k, x in enumerate((-.045,-.018,.012,.118)): p, ax = on((x,H2+S2*x,.14),.0098,low); stud(f"Belt_Low_Stud_{'ABCD'[k]}",p,ax,at_(p),.0042,.0026,"Brass",.0008); part_info(garment="Belt_Low",role="ride",on="Belt_Low")
    p, ax = on((-.070,H2-S2*.070,.14),.0112,low); cv = np.array([[-.010,0],[.006,.0145],[.0105,.0145],[-.0045,0],[.0105,-.0145],[.006,-.0145]]); ch = loop_mesh([np.concatenate([cv,np.full((6,1),z)],1) for z in (-.003,.0022)]); hard("Belt_Low_Stud_Arrow",p+ch[0]@ax.T,ch[1],ch[2],at_(p),"Brass",.0008); part_info(garment="Belt_Low",role="ride",on="Belt_Low")
    p, ax = on((-.150,1.000-.020,.040),.0330,low); d_ = unit_(np.array([ax[0,2],0,ax[2,2]])); ax = np.stack([np.cross([0,1.,0],d_),[0,1.,0],d_],1); W_ = at_(p-ax[:,2]*.03); hard("Pouch_01",*pad(p-ax[:,1]*.014,(.078,.112,.046),ax,((-.5,.88),(-.42,1.),(.10,1.),(.38,.96),(.46,.88))),W_,"Leather",.0024); hard("Pouch_01_Flap",*pad(p+ax[:,1]*.020+ax[:,2]*.0016,(.0850,.062,.0530),ax,((-.5,.58),(-.36,.86),(-.10,1.),(.36,1.),(.5,.84))),W_,"Leather",.0022)
    q = p-ax[:,1]*.004+ax[:,2]*.0275; hard("Pouch_01_Stud",*tube([(*(q-ax[:,2]*.004),.0085,.0110),(*(q+ax[:,2]*.0015),.0080,.0105),(*(q+ax[:,2]*.0038),.0040,.0060)],9,side=ax[:,0]),W_,"Brass",.0010); q = p-ax[:,1]*.026+ax[:,2]*.0245; hard("Pouch_01_Ring",*tube([(*(q+ax[:,0]*np.cos(b)*.0068+ax[:,1]*np.sin(b)*.0068),.0016,.0016) for b in np.linspace(0,2*np.pi,11)],5,side=ax[:,2]),W_,"Brass",.0007); part_info(garment="Belt",role="ride",on="Pouch_01")
    for k, e in ((-1,"A"),(1,"B")): q, a2 = on((-.150+k*.010,H2-S2*.150,.040+k*.022),.0120,low); r = p+ax[:,1]*.046-ax[:,2]*.012+ax[:,0]*k*-.020; c = (q+r)/2; b = np.stack([a2[:,0],unit_(q-r),np.cross(a2[:,0],unit_(q-r))],1); hard(f"Pouch_01_Loop_{e}",*pad(c,(.0150,np.linalg.norm(q-r)+.036,.0070),b),W_,"Leather",.0014); part_info(garment="Belt",role="ride",on="Pouch_01")
    # a strap round her right thigh with a buckle and a small sheath
    yb = lambda P: .7940+.03*(P[...,2]+.02); one("Garter_Band",round_shell(PB,.0052,.0008,lambda P: np.abs(P[...,1]-yb(P))-.0135,.0030),-1,(.01,.72,-.14),(.20,.88,.10),.0034,1000,"Belt",W=noarm,ol=.0018,nfix=lambda v, n: n,uv=lambda v: np.stack([np.arctan2(v[:,0]+cx,v[:,2]-ZC)*.07,np.clip((v[:,1]-yb(v)+.0135)/.027,.02,.98)],1)); part_info(garment="Garter",role="cloth")
    m = np.array([-1,1,1.]); p, ax = on((.100,.795,.09),.0092,PB); R_ = np.diag(m)@ax; f_, pin = frame_buckle(p*m,R_,.024,.036,.0030); hard("Garter_Buckle",*f_,at_(p*m),"Brass",.0010); part_info(garment="Garter",role="ride",on="Garter_Band"); hard("Garter_Buckle_Pin",*pin,at_(p*m),"Brass",.0007); part_info(garment="Garter",role="ride",on="Garter_Buckle")
    p, ax = on((.155,.772,.022),.0095,PB); R_ = np.diag(m)@ax; hard("Garter_Sheath",*pad(p*m,(.025,.092,.0125),R_,((-.5,.55),(-.44,.80),(.30,1.),(.44,1.),(.5,.86)),10),at_(p*m),"Leather",.0016); part_info(garment="Garter",role="ride",on="Garter_Band"); q = p*m+R_[:,1]*.054-R_[:,2]*.0015; hard("Garter_Sheath_Grip",*tube([(*(q-R_[:,1]*.012),.0046,.0046),(*(q+R_[:,1]*.012),.0042,.0042),(*(q+R_[:,1]*.022),.0052,.0052),(*(q+R_[:,1]*.026),.0034,.0034)],8,side=R_[:,0]),at_(p*m),"Brass",.0010); part_info(garment="Garter",role="ride",on="Garter_Sheath")
    jacket(); cape(); boots()
    # two brass rings that rest on her left wrist
    for k, (t, tx, tz) in enumerate(((-.030,.16,.10),(-.012,-.14,-.12))):
        c = HD+d2*t; w_ = float(FIT["arm"][-1][1])+.0052; a = unit_(d2+np.array([0,tz,tx])); s_ = unit_(np.cross(a,[0,0,1.])); f_ = np.cross(a,s_); r_ = w_+.0016; drop = -s_*np.sign(s_[1])*.0016; hard(f"Bracelet_L_{k+1}",*tube([(*(c+drop+(s_*np.cos(b)+f_*np.sin(b))*r_),.0029,.0029) for b in np.linspace(0,2*np.pi,21)],6,side=a),bone_w("LeftForeArm"),"Brass",.0012); PARTS[-1]["smooth"] = True; part_info(garment=f"Bracelet_{k+1}",role="cloth")
def jacket():
    skin_j = lambda v: skin(v)
    def reg(P):
        f = np.where(P[...,2] > -.020,(JE(P[...,1]).astype(np.float32)-absx(P))*.9,-1.); nk = np.where(P[...,1] > 1.38,.0640-np.hypot(P[...,0],P[...,2]+.030),-1.); a = al2(P); return np.maximum(np.maximum(np.maximum(f,nk),np.maximum(JH(P)-P[...,1],np.where((a > .03)&(d_arm(P) < .06),a-.2000,-1.))),(P[...,1]-JT(absx(P))-.0125)*.85)
    dj = lazy(d_jacket,(0,1.02,-.22),(.40,1.56,.30)); sm_part("Jacket_D0",lambda P: smx((lambda d: np.maximum(d,-(d+.0056)))(dj(P)),reg(P),.0035),(0,1.05,-.20),(.36,1.47,.27),.0030,30000,"Jacket",W=skin_j,ol=.0022,nfix=lambda v, n: n)
    p = PARTS[-1]; v, t = p["v"].astype(float), p["t"]; c = v[t].mean(1); n = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); cq = np.concatenate([np.abs(c[:,:1]),c[:,1:]],1); a = (cq-A0)@d1; sl_ = (a > .012)&(d_arm(cq.astype(np.float32)) < d_trunk(cq.astype(np.float32))+.004); u = np.zeros((len(t),3,2)); P3 = v[t]; x, h = P3[...,0], P3[...,1]
    back = c[:,2] < -.020; u[...,0] = np.clip(np.abs(x),0,.229)+.24*back[:,None]; u[...,1] = h-1.10; Q = q[t]-A0; al_ = Q@d1; w1 = unit_(np.cross(d1,[0,0,1.])); w1 = w1*np.sign(w1[0]); r1, r2 = Q@w1, Q[...,2]; ang = np.arctan2(r2,r1)/np.pi; ang = np.where(np.ptp(ang,axis=1,keepdims=True) > 1,np.where(ang < 0,ang+2,ang),ang); u[sl_] = np.stack([.66+np.clip(ang,-.99,.99)*.18,np.clip((al_+.05)/.30*.46,.002,.458)],-1)[sl_]; p["uv"] = u.reshape(-1,2).astype(np.float32)
    # a folded collar that stands at the back of her neck
    cb = lambda P: cone(P,V(0,1.405,-.030),V(0,1.505,-.034),.0980,.0590); sm_part("Jacket_Collar",lambda P: smx(np.maximum(cb(P)-.0025,-(cb(P)+.0030)),np.maximum(np.maximum(np.minimum(1.4260,JE(1.43)*0+1.4260)-P[...,1]-.0,P[...,1]-1.4860+.30*np.maximum(P[...,2]+.045,0)),np.where(P[...,2] > -.03,(.0470+.55*np.maximum(P[...,1]-1.440,0))-absx(P),-1.)),.0025),(0,1.38,-.16),(.14,1.50,.08),.0026,3600,"Collar",W=noarm,ol=.0018,nfix=lambda v, n: n)
    for s, n_ in ((1,"L"),(-1,"R")):
        cu = lambda P: d_arm(P)-.0150+.0016*np.cos(np.arctan2(P[...,2]-A0[2],P[...,0]-A0[0])*3); one(f"Jacket_Cuff_{n_}",lambda P: smx(np.maximum(cu(P)-.0052,-(cu(P)+.0045)),np.abs(al2(P)-.2060)-.0235,.0030),s,(.18,1.08,-.10),(.40,1.36,.09),.0032,1800,"Cuff",W=skin_arm,ol=.0020,nfix=lambda v, n: n)
        p = PARTS[-1]; q = np.concatenate([np.abs(p["v"][:,:1]),p["v"][:,1:]],1)-A0; an = np.arctan2(q[:,2],q@w1)/np.pi; a3 = an[p["t"]]; a3 = np.where(np.ptp(a3,axis=1,keepdims=True) > 1,np.where(a3 < 0,a3+2,a3),a3); p["uv"] = np.stack([np.clip(a3,-.99,.99),np.clip(((q@d1)[p["t"]]-.1825)/.047,.02,.98)],-1).reshape(-1,2).astype(np.float32)
# ---------------------------------------------------------------- the half skirt
CM, CN = 26, 26
def spl(K, t): from scipy.interpolate import CubicSpline; K = np.asarray(K,float); return CubicSpline(np.linspace(0,1,len(K)),K,bc_type="natural")(t)
HEMS = ((-.222,.262,.075),(-.300,.345,.020),(-.325,.415,-.060),(-.270,.475,-.135),(-.165,.515,-.185),(-.070,.535,-.200))          # its lower edge from the front tip round her right side to the back
def cape_net():
    from scipy.spatial import cKDTree
    gear = cKDTree(np.concatenate([p_["v"] for p_ in PARTS if p_["name"].startswith("Garter_Sheath")]))          # the cloth hangs over the small sheath on her thigh
    low = lambda P: PB(q_(P)); p, v = np.linspace(0,1,CM), np.linspace(0,1,CN); az = np.radians(spl([-36,-62,-92,-122,-150,-166],p)); top = []
    for a in az: q, _ = on((np.sin(a)*.17,1.0300,-.03+np.cos(a)*.15),.0050,low); q = np.array(q); q[1] = 1.0300; top.append(q)
    top = np.array(top); hm = spl(HEMS,p); PP, VV = np.meshgrid(p,v,indexing="ij"); d = hm-top; e = VV[...,None]; P = top[:,None]*(1-e)+hm[:,None]*e; r = np.stack([P[...,0],0*P[...,0],P[...,2]+.03],-1); r /= np.maximum(np.linalg.norm(r,axis=2,keepdims=True),1e-9)
    P = P+r*(.030*np.sin(np.pi*VV)**1.2*ss(0,.12,VV))[...,None]; P = P+r*(.016*ss(.12,.9,VV)*np.cos(PP*np.pi*2*3.0+.4))[...,None]; hold = np.zeros((CM,CN)); hold[:,0] = hold[:,1] = 1; hold[:,-1] = .97; hold[0] = hold[-1] = .9; hold[:,2] = .6; return drape(P,None,lambda q: np.minimum(low(q)-.0085,(gear.query(q)[0]-.019).astype(np.float32)),14,.25,hold), np.stack([PP,VV],-1)
def cape_w(v):
    """It hangs from the belt and swings with her right thigh."""
    v = np.asarray(v,float); w = np.zeros((len(v),len(B)),np.float32); k = ss(1.000,.780,v[:,1])*(.80-.35*ss(-.10,-.19,v[:,2])); w[:,BI["Hips"]] = 1-k; w[:,BI["RightUpLeg"]] = k; return w
def cape():
    P, uv = cape_net(); v, t, u, n = sheet(P,.0032,None,uv,inside=(1.2,0),rim=(.005-0,.5)); add("Cape_D0",v,t,u,cape_w(v),"Cape",.0022,True,None)
# ---------------------------------------------------------------- ankle boots with brass toes and heels
def boots():
    a, b = J["Foot"], J["ToeBase"]; hc = np.array([a[0]-.001,0,a[2]-.030]); top_ = .2480
    zg = np.arange(hc[2]-.022,b[2]+.02,.004); yg = np.arange(.002,.14,.002); G = np.stack(np.meshgrid(np.arange(a[0]-.03,a[0]+.035,.004),yg,zg,indexing='ij'),-1).astype(np.float32); lo_ = yg[(d_leg(G) < 0).any(0).argmax(0)]; lo_ = np.convolve(np.pad(np.minimum.accumulate(lo_[::-1])[::-1]*0+lo_,2,mode='edge'),np.ones(5)/5,'valid')
    SLZ = lambda z: np.maximum(np.interp(z,zg,lo_)-.0055,.0115).astype(np.float32)          # the sole seen from the side
    ft = lambda P: sm(path(P,[(V(*(a+[0,.004,-.004])),.0350),(V(*(a+[.001,-.030,.016])),.0345),(V(*((a+b)/2+[.001,.004,.004])),.0325),(V(b[0],.0310,b[2]-.004),.0280)],.030),sm(ell(P,V(b[0]+.001,.0250,b[2]+.016),V(.0420,.0270,.0560)),ell(P,V(hc[0],a[1]-.040,hc[2]+.004),V(.0300,.0420,.0330)),.02),.030)
    sh = lambda P: path(P,[(V(*a),.0350),(V(float(lc(.095)[0]),.190,float(lc(.095)[2])-.002),.0390),(V(float(lc(.125)[0]),.236,float(lc(.125)[2])-.003),.0435),(V(float(lc(.14)[0]),.275,float(lc(.14)[2])-.003),.0460)],.03); sl = lambda P: .0042*np.exp(-((P[...,1]-.158)/.026)**2)*np.sin((P[...,1]-.25*P[...,2])*190)
    bt = lambda P: np.minimum(sm(sm(ft(P),sh(P),.030),d_leg(P)-.0042,.012),PB(P)-.0030+.3*np.maximum(.20-P[...,1],0))-sl(P); vee = lambda P: np.where(P[...,2] > a[2]+.005,(P[...,1]-.196)*.30-np.abs(P[...,0]-float(lc(.12)[0])),-1.)
    def outline(P): q = P.copy(); q[...,1] = np.maximum(P[...,1],SLZ(P[...,2])+.016); return bt(q)
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",lambda P: smx(np.maximum(bt(P),np.minimum(vee(P),bt(P)+.0060)),np.maximum(P[...,1]-top_-.010*ss(-.02,.03,P[...,0]-a[0]),SLZ(P[...,2])-P[...,1]),.0030),s,(.005,0,-.17),(.18,.30,.16),.0040,5200,"Boot",W=noarm,ol=.0022,nfix=lambda v, n: n)
        one(f"Boot_{n}_Toe",lambda P: smx(np.maximum(bt(P)-.0026,-(bt(P)+.0012)),np.maximum(b[2]+.006+.42*(P[...,1]-.012)+4.*(P[...,0]-b[0])**2-P[...,2],SLZ(P[...,2])+.0005-P[...,1]),.0020),s,(.005,0,-.02),(.18,.12,.16),.0030,1800,"Brass",W=noarm,ol=.0018,nfix=lambda v, n: n)
        one(f"Boot_{n}_Sole",lambda P: smx(outline(P)-.0026,np.maximum(P[...,1]-SLZ(P[...,2])-.0012,SLZ(P[...,2])-.0105-P[...,1]),.0020),s,(.005,0,-.17),(.18,.14,.16),.0030,1800,"GoldCloth",W=noarm,ol=.0014,nfix=lambda v, n: n)
        k = lambda P: np.clip(P[...,1]/.075,0,1); hl = lambda P: (((np.abs(P[...,0]-hc[0])/(.0185+.0075*k(P)))**2.6+(np.abs(P[...,2]-hc[2]+.0035*(1-k(P))-.001)/(.0175+.0085*k(P)))**2.6+1e-9)**(1/2.6)-1)*.018
        one(f"Boot_{n}_Heel",lambda P: smx(hl(P),np.maximum(P[...,1]-SLZ(P[...,2])+.0060,.0008-P[...,1]),.0020),s,(.02,0,-.15),(.15,.10,-.02),.0030,900,"Brass",W=lambda v: only(("Left" if s > 0 else "Right")+"Foot",v),ol=.0016,nfix=lambda v, n: n)
# ---------------------------------------------------------------- hair, ears, horns and tail
def hang_w(names, pts, h0=1.705, h1=1.610):
    f = chain_w(names,pts,.7); return lambda v: (lambda w: only("Head",v)*(1-w)+f(v)*w)(ss(hp((0,h0,0))[1],hp((0,h1,0))[1],np.asarray(v,float)[:,1])[:,None])
import body as BD_
_side = {n:hang_w([f"Jiggle_Side_{n}",f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}_3"],BD_.SIDE(s)) for s, n in ((1,"L"),(-1,"R"))}; _bk = {n:hang_w([("Jiggle_Back_" if n == "C" else f"Jiggle_Back_{n}_")+str(i+1) for i in range(4)],BD_.BACK[n]) for n in "LCR"}
def back_w(v): x = uh(np.asarray(v,float))[:,0]; l, r = ss(.030,.105,x)[:,None], ss(.030,.105,-x)[:,None]; return _bk["L"](v)*l+_bk["R"](v)*r+_bk["C"](v)*(1-l-r)
EAR_T = ((.0760,1.6900,-.0280),(.0900,1.7020,-.0480),(.1050,1.7080,-.0700),(.1194,1.7085,-.0870)); EAR_B = ((.0640,1.6440,-.0240),(.0740,1.6395,-.0340),(.0887,1.6540,-.0510),(.0997,1.6670,-.0630),(.1107,1.6850,-.0770),(.1194,1.7085,-.0870)); EAR_0, EAR_K = np.array([.0700,1.6650,-.0260]), np.array([1.46,1.24,1.14])          # upper and lower edge of her left ear, and how much larger the design sheet draws it
def ear_edges(n=12): t = np.linspace(0,1,n+1); f = lambda K: EAR_0+(spl(K,t)-EAR_0)*EAR_K; return f(EAR_T), f(EAR_B)
def ear_mesh(n=12, m=8):
    A, B_ = ear_edges(n); ax = A[-1]-(A[0]+B_[0])/2; ax /= np.linalg.norm(ax); rows, uv = [], []; k = np.linspace(0,1,m+1)
    for i in range(n+1):
        a, b = A[i], B_[i]; w = np.linalg.norm(a-b); f = np.cross(ax,a-b); f = f/max(np.linalg.norm(f),1e-9); f = f if f[2] > 0 else -f; w = max(w,.0016); a_, b_ = (a+b)/2+(a-b)*.5*w/max(np.linalg.norm(a-b),1e-9), (a+b)/2-(a-b)*.5*w/max(np.linalg.norm(a-b),1e-9); c = b_+np.outer(k,a_-b_); bow = 4*k*(1-k); s = i/n; rows.append(np.concatenate([c+np.outer(-.17*w*bow+.0012*min(1,(1-s)*6),f),(c+np.outer(-.24*w*bow-.0026*min(1,(1-s)*6),f))[::-1]])); uv.append(np.concatenate([np.stack([k,0*k+s],1),np.stack([0*k+.03,0*k+s],1),[[0,s]]]))
    return loop_mesh(rows,False,np.array(uv))
def tail():
    R = (.0235,.0220,.0195,.0165,.0135,.0110,.0095); K = [(0,1.0000,-.040,.0240,.0240)]+[(*p,r,r) for p, r in zip(TAIL,R)]; W0 = chain_w([f"Jiggle_Tail_{i+1}" for i in range(6)],TAIL,.5)
    def W(v):                                               # the buried root follows the hips, so it never swings out of her back
        w = W0(v); v = np.asarray(v,float); f = ss(-.165,-.115,v[:,2])[:,None]*(v[:,1] > .90)[:,None]; h = np.zeros_like(w); h[:,BI["Hips"]] = 1; return w*(1-f)+h*f
    v, t, u = tube(K,8,26,side=(1,0,0)); L_ = u[:,1].max(); uv = np.stack([1.+np.clip((u[:,0]/.02)/8,.002,.998)*.98+.01,np.clip(u[:,1]/max(L_,1e-6),.01,.99)],1); hard("Tail",v,t,uv,W,"EarIn",.0020); PARTS[-1]["smooth"] = True
    C_ = np.array(TAIL); d = unit_(C_[-1]-C_[-2]); s_ = unit_(np.cross(d,[.30,.25,.92])); ax = np.stack([s_,d,np.cross(s_,d)],1); mv, mt, mu = moon(.0500,.0185,.0095,112,16,6); mv = mv+[0,.0455,0]; hard("Tail_Moon",C_[-1]+mv@ax.T,mt,np.stack([np.full(len(mu),1.45),np.full(len(mu),.5)],1),W,"EarIn",.0018); PARTS[-1]["smooth"] = True
def head_extras():
    W = {"Back_Low":back_w,"Back_Mid":back_w,"Back_Top":back_w,"Crown":back_w,"Loose_L":_bk["L"],"Loose_R":_bk["R"],"Side_L":_side["L"],"Side_R":_side["R"]}; ol_ = {"Hair":.0018,"HairFire":.0018,"HairSide":.0017,"HairLow":.0015}
    for name, g, V_, F_, U_, tex, col in SH_.locks(): LOCKS[name] = col; v = (V_-HC0)*HS+HC; add(name,v,F_,U_,W.get(g,HW)(v),tex,ol_[tex],False); PARTS[-1]["smooth"] = True
    cov = lambda P: np.maximum(d_head(P)-.0085,d_scalp(P)-.030)
    def fn(P): q = (P-HC)/HS+HC0; x, h, z = np.abs(q[...,0]), q[...,1], q[...,2]; hl = np.maximum(1.766-.050*ss(.030,.085,x)-.150*ss(.040,-.050,z),1.602); return smx(np.maximum(cov(P),-(d_head(P)+.006)),(hl-h)*HS,.003)
    v, t = surface(fn,*fit((0,1.40,-.20),(.14,1.80,.15)),.0042,1500); n = grad(fn,v); t = orient(v,t,n); q = uh(v); add("Hair_Cap",v,t,np.stack([np.abs(np.arctan2(q[:,0],q[:,2]+.024))/np.pi*3,.60+.38*np.clip((1.780-q[:,1])/.16,0,1)],1),HW(v),"HairCap",0,True,n)
    az = np.linspace(0,360,25)[:-1]; ring = lambda h, o: np.array([(p-HC0)*HS+HC for p in SH_.around(az,h,o)]); top_h = PTOP+.0006; rows = [ring(1.8080,-.0100),ring(1.8110,-.0020),ring(1.8200,.0022),ring(1.8300,.0034),ring(1.8385,.0034),ring(1.8430,.0030),ring(1.8460,.0022),ring(PTOP-.0002,.0006)]; cv, ct, cu = loop_mesh(rows); cu = np.stack([(cu[:,0]/.02)/24*6*.70%1*.7,.46+.0*cu[:,1]],1); hard("Hair_Whorl",cv,ct,cu,HW,"Hair",0); PARTS[-1]["smooth"] = True; PARTS[-1]["W"] = HW(cv)          # the locks come out from under this round piece, so no root ends show
    ev, et, eu = ear_mesh(); A, B_ = ear_edges(40)
    for s, n in ((1,"L"),(-1,"R")):
        m = np.array([s,1,1.]); hard(f"Ear_{n}_Flesh",np.array([hp(p*m) for p in ev]),et,eu,HW,"EarIn",.0016); PARTS[-1]["smooth"] = True
        for k, i in enumerate((20,25)): c, d = B_[i], unit_(B_[i+1]-B_[i-1]); o = unit_((A[i]-B_[i])-d*((A[i]-B_[i])@d)); f = np.cross(d,o); r = .0064; c = c+o*.0030; hard(f"Earring_{n}_{k+1}",*tube([(*hp((c+(o*np.cos(b)+f*np.sin(b)*.80)*r)*m),.0034*HS,.0023*HS) for b in np.linspace(0,2*np.pi,13)],6,side=tuple(d*m)),HW,"Brass",.0009); PARTS[-1]["smooth"] = True
        for k, H_ in HORN.items(): K = [(*hp((s*x,h,z)),r*HS,r*HS) for x, h, z, r in H_]; v, t, u = tube(K,12,18,side=(0,0,1)); L_ = u[:,1].max(); hard(f"Horn_{n}_{k}",v,t,u/np.array([.02*12,L_]),HW,"Horn",.0016); PARTS[-1]["smooth"] = True
MUST = ("Top_D0","Top_Straps","Top_Neck","Pants_D0","Belt","Belt_Low","Belt_Thin","Belt_Moon_Buckle","Pouch_01","Garter_Band","Garter_Sheath","Jacket_D0","Jacket_Collar","Jacket_Cuff_L","Jacket_Cuff_R","Cape_D0","Boot_L_D0","Boot_R_D0","Boot_L_Toe","Boot_R_Toe","Boot_L_Heel","Boot_R_Heel","Bracelet_L_1","Bracelet_L_2","Tail","Tail_Moon","Ear_L_Flesh","Ear_R_Flesh","Horn_L_1","Horn_L_2","Horn_R_1","Horn_R_2")
LAYERS_ = [dict(name="Belt_Low",stuff="leather",layer=3),dict(name="Garter",stuff="leather",layer=3),dict(name="Bracelet_1",stuff="plate",layer=2),dict(name="Bracelet_2",stuff="plate",layer=2),dict(name="Cape",stuff="cloth",layer=2,under="Belt_Low")]
def save(path_, dressed=True, hair=True):
    PARTS.clear(); body_parts(fine=True); own_bra(); skin_uv(); P = dict(LOOK); h_ = next(p for p in PARTS if p["name"] == "Head_Flesh"); h_["ol"] = .0010; tidy_head_uv(h_)          # a thin line, so no ring shows round the tip of her nose
    if dressed: outfit()
    if hair: head_extras(); tail()
    if dressed and "--nocover" not in sys.argv: gone = [n for n in MUST if n not in {p["name"] for p in PARTS}]; assert not gone, f"missing: {gone}"
    S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"label":"SK_Seer","shape":SH,"locks":LOCKS,"layers":LAYERS_,"damage":{"Top":{"tears":0,"len":.009,"wide":.008,"hem":2,"sides":(100,170),"fine":.030},"Jacket":{"tears":4,"len":.060,"hem":4,"depth":.016},"Pants":{"depth":.030},"Boot_L":{"depth":.024},"Boot_R":{"depth":.024},"Cape":{"tears":4,"hem":5}},"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"],"fine":True,
            "shades":{"EarIn":"skin:lilac","Face":"face:lilac","Lids":"face:lilac","Iris":"face:peach","Skin":"lilac",**{k: "lilac" for k in ("Hair","HairSide","HairCap","Under","Jacket","Pants","Boot","Sole","Belt","Leather","Cape")},**{k: "soft" for k in ("HairFire","HairLow","Horn","Top","Strap","Collar","Cuff","Brass","GoldCloth")}}}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    if dressed and "--nocover" not in sys.argv: cover.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    ink_ = ink.weights(PARTS,lining=("Cape_D0",),seams=(("Jacket_Collar","Jacket_D0"),("Top_Straps","Top_D0"),("Top_Straps","Top_Neck"))) if dressed else {}
    for i, p in enumerate(PARTS):
        if i in ink_ and not p["name"].startswith(("Tail","Earring")): arr[f"{i}_ink"] = ink_[i]
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]],**p.get("info",{})})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; save(a[0] if a else "seer.npz","--bare" not in sys.argv and "--body" not in sys.argv,"--body" not in sys.argv)
    if not any(q in sys.argv for q in ("--bare","--body","--nocover")): import extras; extras.finish(a[0] if a else "seer.npz")          # --bare: body, underwear and hair. --body: body and underwear only
