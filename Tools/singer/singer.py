"""The tavern singer: a tall woman of 30 from a deep-sea people, sly and warm. Periwinkle skin, glowing freckles, fin ears and a bundle of jelly tendrils for hair. Built to her approved drawing, reference.webp. Body: singer.json. Hair and ears: singer_hair.py. Every piece is separate, closed and removable."""
import sys, pathlib; sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent/"brawler"))
import kit; from body import FIT, HS as _hs, hp as _hp
kit.EX, kit.EY = FIT["face"]["eye"][0]*_hs, float(_hp((0,FIT["face"]["eye"][1],0))[1])                                                     # her eyes sit where the drawing has them
from paint import *
import paint as PT, slice_ready, cover, ink, json, os
PT.ex0, PT.ey0 = FIT["face"]["eye"]; PT.FACE_PX, PT.FACE_SS = .0007, 3
SKIN = "a59fd9"; tone(SKIN,blush="b893cd",light="c6c0f0",shade="867fbf"); PT.LIP[:] = [rgb("8a78bd"),rgb("a086cc"),rgb("bda9e6")]; TEALSKIN = "3f7f92"
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1; both = lambda f: (lambda P: f(q_(P)))
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012); unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); bone_w = lambda n: (lambda v: only(n,v))
C = lambda a, b, c, k=.45: (weave(a,b,c,k),TILE,.004)
def weave(b, l, d, amount=.45):
    """Clean flat cloth or leather, as in the drawing. The light and dark tones are only used for soft, wide shading."""
    b, l, d = rgb(b), rgb(l), rgb(d); return lambda X, Y: mixc(full(X,b),l,.10+.10*np.sin(Y*49.1))
line = lambda d, w, on=True: (np.abs(d) < w)&on
soft_line = lambda d, w: np.clip(1.25-np.abs(d)/w,0,1)
FINE = lambda f, box, px: (f,box,px,3)
# ---------------------------------------------------------------- her skin: soft drawn shadows, deep teal at forearms and shins, glowing freckles
AL_, FL_ = float(np.linalg.norm(F0-A0)), float(np.linalg.norm(HD-F0)); _u1, _w1 = unit_(d1[:2]), unit_([d1[1],-d1[0]]); _u2, _w2 = unit_(d2[:2]), unit_([d2[1],-d2[0]])
_r = np.random.RandomState(21); SPOTS = []                 # (place along x, height, size) on the picture of her front. Mirrored, and a few on her back
for a, b, r in ((.010,-.010,.0085),(.038,-.016,.0050),(.030,.006,.0036),(.060,.000,.0044),(.050,-.026,.0030),(.018,.012,.0026),(.082,-.012,.0030),(.072,.014,.0022),(.100,.004,.0024)): c_ = A0[:2]+_u1*a+_w1*b; SPOTS.append((c_[0],c_[1],r,1))
for _ in range(26): c_ = A0[:2]+_u1*_r.uniform(-.02,.13)+_w1*_r.normal(0,.019); SPOTS.append((c_[0],c_[1],_r.uniform(.0011,.0022),.9))
for x, h, r in ((.070,1.178,.0042),(.078,1.160,.0026),(.062,1.168,.0022),(.084,1.140,.0034),(.094,1.122,.0024),(.074,1.136,.0018),(.102,1.100,.0036),(.112,1.080,.0026),(.120,1.052,.0040),(.126,1.020,.0026),(.112,1.034,.0022),(.122,.800,.0046),(.134,.780,.0030),(.112,.786,.0026),(.132,.815,.0026),(.120,.760,.0034),(.110,.748,.0020),(.130,.744,.0026),(.118,.832,.0020)): SPOTS.append((x,h,r,1))
for _ in range(30): h = _r.uniform(.73,1.18); SPOTS.append((float(np.interp(h,[.73,.90,1.0,1.10,1.19],[.118,.128,.124,.098,.070]))+_r.normal(0,.010),h,_r.uniform(.0010,.0018),.85))
def glow_spots(c, x, y, L, core="d6ffff", mid="6fe6f2", halo="62b9e6"):
    """Cyan freckles with a bright middle and a soft halo. L: (x, y, size, strength), mirrored left and right."""
    a = np.abs(x)
    for px, py, r, k in L:
        m = (np.abs(a-px) < r*3.2)&(np.abs(y-py) < r*3.2)
        if not m.any(): continue
        d = np.hypot(a[m]-px,y[m]-py)/r; q = c[m]; q = mixc(q,rgb(halo),.50*k*np.exp(-(d/1.7)**2)); q = mixc(q,rgb(mid),k*np.clip((1.12-d)/.30,0,1)); c[m] = mixc(q,rgb(core),k*np.clip((.72-d)/.35,0,1))
    return c
def skin_paint(X, Y):
    c = full(X,PT.SK); bk = X > .62; x_ = np.where(bk,X-1.24,X); u_ = U(Y); A = np.abs(x_); g = lambda m, k, col: mixc(c,col,np.clip(m,0,1)*k); sd = rgb("8b84c6"); f = ~bk; under = rgb("8a83c4"); teal = rgb(TEALSKIN)
    a2, b2 = (A-F0[0])*_u2[0]+(Y-F0[1])*_u2[1], (A-F0[0])*_w2[0]+(Y-F0[1])*_w2[1]; L2 = float(np.hypot(*(HD-F0)[:2])); k = a2/L2; near = np.clip((.085-np.abs(b2))/.02,0,1)*(A > .17); t = ss(.10,.86,k)*(1-.85*ss(1.08,1.42,k))*near; c = mixc(c,teal,.92*t); c = mixc(c,rgb("2c6478"),.35*ss(.70,1.,k)*(1-ss(1.0,1.2,k))*near)          # teal toward the wrist, back to violet at the fingers
    t = ss(.66,.26,Y)*(A < .24); c = mixc(c,teal,.90*t); c = mixc(c,rgb("2c6478"),.45*ss(.34,.08,Y)*(A < .24))
    c = g(ss(.815,.838,u_),1.,under); c = g(g2(x_,u_-.742,.0060,.026)*f,.45,sd); c = g(g2(A-.050,u_-(.800+.03*np.maximum(A-.05,0)),.036,.0022)*f,.26,sd); c = g(g2(x_,u_-.6045,.0034,.0048)*f,.75,sd*.80); c = g(g2(x_,u_-.690,.0070,.080)*bk,.50,sd); c = g(g2(x_,u_-.645,.0036,.040)*f,.26,sd)
    c = g(g2(A-.030,u_-.655,.030,.004)*f,.22,sd); c = g(g2(A-.045,u_-.645,.006,.020)*f,.18,PT.LT)
    return glow_spots(c,np.where(bk,1e3,x_),Y,SPOTS) if not bk.all() else c
#   three sharper skin pictures for the parts with freckles: name start, texture, shift of the back half, box, size of a painted pixel. Same paint, so no seam shows
CLOSE = (("Torso","SkinTorso",.44,(.90,.72,-.225,.845),.0018),("Leg_Thigh","SkinThigh",.40,(.80,.46,-.20,.500),.0017),("Arm_Upper","SkinArm",.22,(.46,.34,.080,1.180),.0010))
def close_skin():
    for p in PARTS:
        for n, k, sh, _, _ in CLOSE:
            if p["name"].startswith(n): v, t = p["v"], p["t"]; b = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0; u = fuv(v)[t.reshape(-1)]; u[:,0] = np.abs(u[:,0]) if k == "SkinArm" else u[:,0]; u[np.repeat(b,3),0] += sh; p["uv"] = u.astype(np.float32); p["tex"] = k
def frecks(c, x, y):
    """The glowing freckles of her face, as on the face sheet."""
    S1 = .235/435; P = [((a-366.3)*S1,1.580+(487.5-b)*S1,r*S1,k) for a, b, r, k in ((474,324,6.0,1),(486,305.7,2.6,1),(449,330.5,2.8,1),(437,343,2.4,1),(413.5,327.5,1.9,.95),(460,341.5,1.8,.9),(470,356,2.7,1),(480,315,1.2,.8),(485,331,1.0,.7),(451,204,4.6,1),(430,176,2.9,1),(470.5,212.5,2.5,1),(453.5,188,1.5,.85),(440,215,1.1,.7),(462,232,1.2,.6),(425,338,1.1,.7))]
    return glow_spots(c,x,y,P)
def wake(L, wide=1.08, high=1.28, big=1.24):
    """The eyes of the design sheet are a little larger than on the face sheet. The design wins, so the traced lines are scaled round the middle of the eye. The iris stays round, brow and fold move up with the lid."""
    c0 = (.0370,1.6840); f = lambda p: [round(c0[0]+(p[0]-c0[0])*wide,5),round(c0[1]+(p[1]-c0[1])*high,5)]; g = lambda v: f(v) if not isinstance(v[0],list) else [g(q) for q in v]
    for k in ("top","lid_top","low","lash","low_lashes"): L[k] = g(L[k])
    up = .0030; L["crease"] = [[round(c0[0]+(x-c0[0])*wide,5),round(y+up,5)] for x, y in L["crease"]]; L["brow"] = [[x,round(y+up,5)] for x, y in L["brow"]]; L["brows"] = {n:[[x,round(y+(up if n != "Angry" else 0),5)] for x, y in v] for n, v in L["brows"].items()}
    I = L["iris"]; c = I["c"]; n = [c[0],round(c0[1]+(c[1]-c0[1])*high+.0002,5)]; h = lambda p: [round(n[0]+(p[0]-c[0])*big,5),round(n[1]+(p[1]-c[1])*big,5)]; I["pupil"] = [h(I["pupil"][0]),[round(q*big,5) for q in I["pupil"][1]]]; I["light"] = [[h(p),[round(q*big,5) for q in a],t] for p, a, t in I["light"]]; I["r"] = [round(q*big,5) for q in I["r"]]; I["c"] = n; return L
HAIR = ("8ed0bd","d9f6ea","4f8f9a","eba9ba")
LOOK = dict(name="Singer",speech=True,hair=HAIR,eye=("f3cb74","dc933c","b56a2c","8f4d24"),mouth="calm",mouth_y=1.6194,brow=(0,0,0),brow_color="5f989b",extra=frecks,fine=dict(lines=wake(json.load(open(pathlib.Path(__file__).resolve().parent/"face_lines.json"))),ink="1f1a2c",line="40356e",shade="9089c8",lip="8f7fc2",lip2="a78cce",deep="5d3a63",tongue="b0698f",droop=.27,dots=0,shine="d3cdf6",lip_shine="c9b4ee",iris_glow="fbe08e",split=1.6460))          # split: above it a face belongs to the eyes, below it to the mouth
#   her moods, measured on the drawn ones: brow = height, extra height of her left brow, tilt
MOOD_EYES = {"Happy":dict(low=.10,brow=(.0016,.0010,-.0010)),"Wink":dict(shut=("happy","left"),brow=(.0006,-.0040,.0010)),"Surprised":dict(droop=.16,wide=1.14,iris=.90,shape="Surprised",brow=(0,0,0)),"Angry":dict(droop=.36,tilt=.20,low=.05,shape="Angry",brow=(0,0,0),knit=True),
 "Sad":dict(droop=.34,tilt=-.08,low=.05,shape="Sad",brow=(0,0,0)),"Pain":dict(shut=("blink","both"),shape="Angry",brow=(-.0010,0,0),knit=True),"Worried":dict(droop=.22,iris=.94,shape="Sad",brow=(.0016,0,.0030)),"Wary":dict(droop=.46,tilt=.14,low=.14,brow=(-.0040,.0070,.0060)),"Bored":dict(droop=.56,low=.06,brow=(-.0010,.0016,.0010))}
MOOD_SET = {"Angry":("Angry","frown"),"Smile":("Normal","soft"),"Wink":("Wink","soft")}
MOOD_SHEET = {"Blink":("Closed",None),"Angry":("Angry","frown"),"Pain":("Pain","grit")}
def own_head_uv(v):
    """Where the paint of her face lands: seen from the front, but the sides of the head are unrolled, so nothing smears there."""
    q = uh(v); u = np.minimum(np.abs(q[:,0])+np.maximum(.026-q[:,2],0),.1180)*np.where(q[:,0] < 0,-1.,1.); return np.stack([u*HS,q[:,1]*HS+hp((0,0,0))[1]],1)
def fb_head(q): import female_base as fb; return fb.HEAD(np.asarray(q,np.float32))
def tidy_head_uv(p):
    """The rounds of smoothing follow the number of triangles, or the chin would melt on a coarse mesh. The underside of the jaw and the neck take one spot of color, and no triangle at the back of the head reaches across the face."""
    v, t = p["v"].astype(float), p["t"]; q = uh(v); m = np.maximum(ss(1.5905,1.5830,q[:,1])*ss(.034,.050,q[:,2]),.8*ss(1.770,1.802,q[:,1]))[:,None]; e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])          # one soft point at the chin
    for _ in range(max(1,round(12*len(t)/16000))): a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v += m*.6*(a/np.bincount(e[:,0],minlength=len(v))[:,None]-v)
    for _ in range(24):                                     # thin triangles that fold over would show as specks of ink
        f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn = np.zeros_like(v); [np.add.at(vn,t[:,k],f) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); f /= np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12); b = np.unique(t[(f*vn[t].mean(1)).sum(1) < .90])
        if not len(b): break
        a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v[b] += .5*((a/np.bincount(e[:,0],minlength=len(v))[:,None])[b]-v[b])
    p["v"] = v.astype(np.float32); q = uh(p["v"]); jaw = np.array(LOOK["fine"]["lines"]["jaw"]).T; u = p["uv"].reshape(-1,3,2); c = q[p["t"]].mean(1); A_ = np.abs(u[:,:,0])/HS; low = (c[:,2] < .046)&(uh(p["v"])[p["t"]][:,:,1] < np.minimum(np.interp(A_,*jaw)+.0004,1.604)).all(1); k_ = .0275*FIT.get("neck",1); on_neck = (cone(q.astype(np.float32),V(0,1.542,-.024),V(0,1.626,-.034),k_,k_+.0045)[t] < .0028).all(1)&(c[:,1] < 1.632); low |= on_neck|((fb_head(c) > .0014)&(c[:,1] < 1.640)); u[low] = [0,hp((0,1.560,0))[1]]; back = c[:,2] < -.02; u[back,:,0] = np.abs(u[back,:,0]); p["uv"] = u.reshape(-1,2)
kit.head_uv = own_head_uv; kit.TRIS.update({"Body":22000,"Hands":3200,"Eyelids":(30,18),"Head_Flesh":7000,"Underwear_Top":4600,"Underwear_Bottom":4400})
# ---------------------------------------------------------------- jelly hair, fins
def jelly(X, Y, cols=HAIR, tip=.60, gloss=1., root=.55, pearl=0.):
    """One tendril. X: round it, .5 is the side that looks away from her head. Y: root to tip. Seafoam jelly: dark at the root and along both sides, wet light down the middle, then gray lilac and pink, with a bright drop of light in the round tip."""
    b, l, d, p = (rgb(k) for k in cols); X = X%1; c = full(X,b); s = np.abs(X-.5)*2; c = mixc(c,d,root*np.clip(1-Y/.22,0,1)**1.4); c = mixc(c,d,.62*ss(.42,.86,s)); wob = .035*np.sin(Y*11+1.3)
    k = ss(tip-.12,tip+.06,Y+.03*np.sin(X*19)); c = mixc(c,rgb("b3b9c6"),.72*k*(1-ss(tip+.06,tip+.20,Y))); k = ss(tip+.02,tip+.24,Y+.02*np.sin(X*23)); c = mixc(c,p,.95*k); c = mixc(c,rgb("c98aa6"),.55*k*ss(.45,.9,s)); c = mixc(c,rgb("f8c9d2"),.75*ss(tip+.22,.97,Y)*(1-ss(.35,.8,s)))
    if pearl: c = mixc(c,rgb("dcb3c4"),pearl*np.exp(-((Y-.255)/.060)**2-((X-.60)/.14)**2)); c = mixc(c,rgb("6fb0c0"),.5*pearl*np.exp(-((Y-.36)/.070)**2-((X-.47)/.11)**2))
    streak = lambda x0, w, y0, y1, e=.03: np.clip(1.3-np.abs(X-x0-wob)/w,0,1)*ss(y0-e,y0+e,Y)*(1-ss(y1-e,y1+e,Y)); saw = .5+.5*np.sin(X*90+3*np.sin(Y*40)); c = mixc(c,l,gloss*.85*streak(.40,.055,.12+.03*saw[0:] if 0 else .13,.27)*(.55+.45*saw)); c = mixc(c,l,gloss*.60*streak(.54,.020,.15,.24)); c = mixc(c,l,gloss*.55*streak(.42,.022,.36,.56,.05)); c = mixc(c,rgb("ffffff"),gloss*.62*streak(.45,.026,tip+.10,tip+.25,.04))
    c = mixc(c,rgb("fff6f4"),gloss*.92*np.clip(1.35-np.hypot((X-.45)/.085,(Y-.945)/.030),0,1)); return c
def scalp_c(X, Y): b, l, d, _ = (rgb(k) for k in HAIR); X = X%1; s = np.abs(X-.5)*2; c = mixc(full(X,b),d,.30*ss(.75,1,Y)+.10); c = mixc(c,d,.66*ss(.50,.92,s)); saw = .5+.5*np.sin(X*80+2*np.sin(Y*30)); c = mixc(c,l,.72*np.clip(1.3-np.abs(X-.44-.03*np.sin(Y*9))/.085,0,1)*ss(.20,.27,Y+.04*saw)*(1-ss(.40,.47,Y-.03*saw))); return mixc(c,l,.45*np.clip(1.3-np.abs(X-.53)/.022,0,1)*ss(.50,.54,Y)*(1-ss(.68,.74,Y)))
def fin_c(X, Y):
    """Her ear. X 0 to 1: inner side, past 1.02 the back. 0, 1/3, 2/3 and 1 are the spines. Y: root to edge."""
    bk = X > 1.01; x = np.clip(np.where(bk,X-1.02,X),0,1); q = np.abs(x*3-np.round(x*3)); c = full(X,PT.SK); c = mixc(c,rgb("857ec6"),.55*ss(.06,.40,q)*ss(.10,.5,Y)); c = mixc(c,rgb("c2bcf0"),.6*np.clip(1-q/.07,0,1)*ss(.05,.2,Y)*(1-ss(.8,1,Y))); c = mixc(c,rgb("7a73b8"),.45*ss(.10,.02,Y)); return np.where(bk[...,None],mixc(c,rgb("8f88cd"),.35+0*X),c)
def glow_c(X, Y):
    """The glowing skin between the spines: violet at the root, bright cyan toward the edge, with fine rays."""
    bk = X > 1.01; x = np.clip(np.where(bk,X-1.02,X),0,1); q = np.abs(x*3-np.round(x*3)); c = mixc(full(X,rgb("8e9fdb")),rgb("6fe3e8"),ss(.12,.62,Y+.25*q)); c = mixc(c,rgb("a9fbf3"),.75*ss(.55,.95,Y)); c = mixc(c,rgb("5bb9d6"),.40*np.clip(1-q/.10,0,1)); ray = .5+.5*np.sin(x*150+6*np.sin(x*31)); c = mixc(c,rgb("c9fffa"),.30*ray**4*ss(.3,.8,Y)); return np.where(bk[...,None],rgb("8a86d0"),c)
JE = lambda **k: FINE(lambda X, Y: jelly(X,Y,**k),(1,1,0,0),.0039)
LOOK["tex"] = {**{k:FINE((lambda sh, edge: lambda X, Y: skin_paint(np.where(X > edge,X-sh+1.24,X),Y))(sh,bx[2]+bx[0]/2),bx,px) for _, k, sh, bx, px in CLOSE},"Skin":FINE(skin_paint,BIG,.0050),"EarIn":FINE(fin_c,(2.06,1.,0,0),.0060),"Glow":FINE(glow_c,(2.06,1.,0,0),.0060),"Under":C("d9d6ea","ecebf6","bdb9d6"),"Hair":JE(pearl=.75),"HairFront":JE(),"HairLow":JE(cols=("6fb0ae","a9dcd3","3f7c8a","d98fa8"),gloss=.45,root=.75),"HairTop":FINE(scalp_c,(1,1,0,0),.0045),"HairCap":C("5c9fa3","6fb0b0","4a8790")}
import singer_hair as SH_
LOCKS = {}                                                 # which color every tendril has in the test render
# ---------------------------------------------------------------- cloth, shell and glass. Colors sampled from the drawing
PLUM, PLUM_L, PLUM_D, PIPE, WINE, WINE_L, WINE_D = "613d59","7a4e6e","432b43","96657d","7f5472","946783","5c3954"
HEM, TD0, TD1 = 1.2040, 1.3780, 1.4400                     # lower edge of the top. Middle of the round end and the point of the drop shaped opening
ARMH = Pc([1.20,1.27,1.31,1.35,1.39,1.43,1.465,1.495,1.56],[.240,.180,.1400,.1230,.1120,.0965,.0780,.0610,.0560])          # how far the front and back reach to the side, per height
def drop(x, y): t = np.clip((y-TD0)/(TD1-TD0),0,1); return np.hypot(x,y-TD0-t*(TD1-TD0))-(.0215-.0205*t)          # distance to the edge of the opening
def leaf(c, A, Y, ax, ay, bx, by, w, col, bow=.004, k=1.):
    """A painted fold: a leaf of shade with pointed ends."""
    t = np.clip(((A-ax)*(bx-ax)+(Y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2),0,1); d = np.hypot(A-ax-t*(bx-ax),Y-ay-t*(by-ay)-bow*np.sin(np.pi*t)); return mixc(c,rgb(col),k*np.clip((w*np.sin(np.pi*np.clip(t,.02,.98))**.8-d)/.0012+.5,0,1))
def top_c(X, Y):
    """Plum cloth. Front on the left half of the picture, back on the right. Piping along every edge, two slanted seams from the clasp, a line under the chest."""
    bk = X > .17; x = np.where(bk,X-.34,X); f = ~bk; A = np.abs(x); c = full(X,rgb(PLUM)); pipe = rgb(PIPE); dk = rgb(PLUM_D); arm = ARMH(np.clip(Y,1.20,1.56))
    c = mixc(c,rgb(PLUM_L),.75*f*np.exp(-((A-.062)/.034)**2-((Y-1.352)/.030)**2)); c = mixc(c,dk,.60*f*ss(1.292,1.258,Y)*(1-.35*ss(1.235,1.215,Y))); c = mixc(c,dk,.35*f*np.exp(-(A/.020)**2)*ss(1.36,1.30,Y))
    for q in ((.030,1.262,.085,1.276,.0030),(.092,1.300,.128,1.322,.0028),(.100,1.400,.084,1.372,.0024)): c = np.where(f[...,None],leaf(c,A,Y,*q,PLUM_D,k=.8),c)
    for q in ((.030,1.420,.052,1.350,.0040),(.070,1.395,.060,1.330,.0034),(.018,1.300,.030,1.250,.0032),(.080,1.290,.066,1.240,.0034)): c = np.where(bk[...,None],leaf(c,A,Y,*q,PLUM_D,k=.8),c)
    c = mixc(c,dk,.8*bk*soft_line(x,.0014)*(Y < 1.47)); sl = (Y-1.452)+.560*(A-.010); c = mixc(c,dk,f*soft_line(np.abs(sl)-.0030,.0010)*(A > .010)); c = mixc(c,pipe,f*soft_line(sl,.0026)*(A > .010))          # slanted seams
    c = mixc(c,dk,.7*f*soft_line(Y-1.2480-.010*np.cos(np.clip((A-.060)/.055,-1.5,1.5)),.0011)*(A < .135)); d = drop(x,Y); c = mixc(c,pipe,f*np.clip((.0062-d)/.0010,0,1)); c = mixc(c,dk,f*soft_line(d-.0066,.0009))
    e = arm-A; on = (Y > 1.285)&(Y < 1.50); c = mixc(c,pipe,on*np.clip((.0066-e)/.0010,0,1)); c = mixc(c,dk,on*soft_line(e-.0070,.0009)); e = Y-HEM; c = mixc(c,pipe,np.clip((.0096-e)/.0010,0,1)); return mixc(c,dk,soft_line(e-.0100,.0010))
def collar_c(X, Y):
    """X: round her neck from the front, in meters. Y: height. Piping along the upper edge and both front edges."""
    c = mixc(full(X,rgb(PLUM)),rgb(PLUM_D),.35*ss(1.500,1.470,Y)); top = 1.533+.20*np.maximum(.0015-.0480*np.cos(np.minimum(X/.055,np.pi)),0); e = np.minimum(top-Y,X-.0035-.19*np.maximum(Y-1.487,0)); c = mixc(c,rgb(PIPE),np.clip((.0058-e)/.0010,0,1)); return mixc(c,rgb(PLUM_D),soft_line(e-.0062,.0009))
def curl(c, x, y, cx, cy, r, col, turn=1, w=.0011, n=1.6):
    """One painted wave curl: a spiral line."""
    a = np.arctan2(y-cy,(x-cx)*turn); d = np.hypot(x-cx,y-cy); m = np.zeros(x.shape)
    for k in range(3): q = r*np.clip(1-(a+2*np.pi*k+np.pi)/(2*np.pi*n),0,1); m = np.maximum(m,np.clip(1.3-np.abs(d-q)/w,0,1)*(q > .0006))
    return mixc(c,rgb(col),m)
SLIT = (.1130,.9980)                                       # where the side slit of the skirt begins: across, height
def skirt_hem(x, z): f = np.interp(x,[-.21,-.12,-.02,.05,.078,.100,.120,.21],[.846,.838,.825,.813,.808,.838,.842,.846]); k = ss(-.035,.035,z); return f*k+.846*(1-k)
def slit_d(x, h): return (.0012+.165*np.maximum(SLIT[1]-h,0))-np.abs(x-SLIT[0]+.045*np.maximum(SLIT[1]-h,0))-1.5*np.maximum(h-SLIT[1],0)          # above 0 inside the opening
def skirt_c(X, Y):
    """Wine red wrap skirt. Front on the left half of the picture, back on the right. Piping along hem and slit, two pink wave curls beside the slit."""
    bk = X > .215; x = np.where(bk,X-.43,X); f = ~bk; c = full(X,rgb(WINE)); dk, li = rgb(WINE_D), rgb(WINE_L); hem = np.where(bk,.846,skirt_hem(x,np.where(f,.1,-.1))); e = Y-hem; s = -slit_d(x,Y); c = mixc(c,li,.5*np.exp(-((x+.06)/.05)**2-((Y-.93)/.05)**2)*f); c = mixc(c,dk,.35*ss(1.02,1.07,Y))
    for q in ((-.150,1.010,-.060,.900,.0060),(-.040,1.020,.050,.905,.0055),(-.165,.960,-.120,.880,.0040),(.020,1.000,.085,.930,.0045)): c = np.where(f[...,None],leaf(c,x,Y,*q,WINE_D,.010,.75),c)
    for q in ((-.120,.985,.060,.970,.0050),(-.060,.930,.110,.945,.0045),(-.150,.900,-.050,.890,.0040),(.040,1.010,.130,.990,.0040)): c = np.where(bk[...,None],leaf(c,x,Y,*q,WINE_D,.008,.75),c)
    for cx, cy, r, t in ((.040,.848,.0180,1),(.066,.874,.0125,-1),(.012,.838,.0100,-1),(.060,.902,.0085,1),(.071,.925,.0055,-1),(.148,.872,.0140,-1),(.166,.893,.0090,1),(.142,.902,.0070,-1)): q = curl(c,x,Y,cx,cy,r,"cf8ba0",t,.0015); c = np.where(f[...,None],q,c)
    e = np.minimum(e,np.where(f&(Y < SLIT[1]+.004),s,9)); c = mixc(c,dk,soft_line(e-.0112,.0011)); return mixc(c,rgb("a9708a"),np.clip((.0105-e)/.0010,0,1))
def sash_c(X, Y):
    """X: way round her hips, in meters. Y: height on the band, 0 in the middle."""
    c = mixc(full(X,rgb("a18c94")),rgb("bba9aa"),.5*ss(-.01,.018,Y)); x = X%.082; 
    for cx, cy, r, t in ((.018,.001,.0165,1),(.050,-.002,.0140,-1),(.070,.007,.0080,1),(.034,.010,.0070,-1)): c = curl(c,x,Y,cx,cy,r,"d8c9bd",t,.0012)
    for cx, cy, r, t in ((.0195,-.0005,.0165,1),(.0515,-.0035,.0140,-1)): c = curl(c,x,Y,cx,cy,r,"76666f",t,.0007)
    e = .0250-np.abs(Y); c = mixc(c,rgb("c6b6ae"),np.clip((.0048-e)/.0010,0,1)); return mixc(c,rgb("6b5b66"),soft_line(e-.0052,.0009))
def sleeve_c(X, Y):
    """X: across, Y: way along the arm from the shoulder joint. Sheer mauve at the top that runs over violet into deep teal at the wrist."""
    c = full(X,rgb("a7949f")); c = mixc(c,rgb("9a90b4"),ss(.20,.29,Y)); c = mixc(c,rgb("5f8aa2"),ss(.28,.37,Y)); c = mixc(c,rgb("2f6e80"),ss(.35,.455,Y)); c = mixc(c,rgb("c4b2b8"),.45*np.exp(-((X-.010)/.010)**2)*(1-ss(.25,.34,Y))); c = mixc(c,rgb("7fb3c0"),.30*np.exp(-((X-.008)/.007)**2)*ss(.34,.40,Y))
    for y0, y1, a in ((.232,.243,1),(.250,.262,-1),(.272,.281,1),(.215,.224,-1)): c = leaf(c,X*a,Y,-.030,y0,.020,y1,.0022,"7c6c84",.004,.7)
    c = mixc(c,rgb("85727f"),np.clip((.1340-Y)/.0010,0,1)); return mixc(c,rgb("5d4d5e"),soft_line(Y-.1345,.0009))
def shorts_c(X, Y): c = full(X,rgb("343346")); A = np.abs(X); c = mixc(c,rgb("4d4c63"),.7*np.exp(-((A-.085)/.020)**2)); c = mixc(c,rgb("232233"),.8*soft_line(Y-.7860,.0010)); return mixc(c,rgb("232233"),.6*soft_line(X,.0014))
def boot_c(X, Y):
    """Soft leather: dark violet at the thigh, teal at the foot, one seam down the front, folds at knee and ankle."""
    A = np.abs(X); c = full(X,rgb("4d4669")); c = mixc(c,rgb("445573"),ss(.56,.38,Y)); c = mixc(c,rgb("30697a"),ss(.42,.18,Y)); c = mixc(c,rgb("2d6a70"),ss(.16,.07,Y)); hi = mixc(full(X,rgb("6a6490")),rgb("5b98a3"),ss(.52,.25,Y)); k = np.exp(-((A-.108)/.013)**2)*(.35+.25*np.sin(Y*23)); c = c*(1-k[...,None])+hi*k[...,None]; dk = mixc(full(X,rgb("332f4d")),rgb("1f4753"),ss(.50,.22,Y)); xm = np.interp(Y,[.05,.15,.3,.45,.6,.72],[.131,.124,.112,.100,.094,.091]); m = .75*soft_line(A-xm,.0011)*(Y > .17); c = c*(1-m[...,None])+dk*m[...,None]
    for ax, ay, bx, by, w in ((.070,.560,.118,.578,.0034),(.064,.536,.100,.522,.0030),(.120,.520,.086,.505,.0028),(.100,.166,.140,.176,.0034),(.108,.190,.136,.182,.0028),(.112,.128,.142,.134,.0026)): t = np.clip(((A-ax)*(bx-ax)+(Y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2),0,1); m = .7*np.clip((w*np.sin(np.pi*np.clip(t,.02,.98))-np.hypot(A-ax-t*(bx-ax),Y-ay-t*(by-ay)))/.0012+.5,0,1); c = c*(1-m[...,None])+dk*m[...,None]
    return c
def pearl_c(X, Y):
    """Mother of pearl on a fluted plate. X: along its edge, Y: from where the ribs meet to the edge. Cream with bands of pink, mint and lilac that follow the edge, a dark line in every groove, a smooth rim. Past 1.01 is the inner side."""
    bk = X > 1.01; x = np.where(bk,X-1.02,X); c = full(X,rgb("dcd6d0")); w = Y+.05*np.sin(x*21); c = mixc(c,rgb("e9bcc8"),.75*np.exp(-((w-.34)/.075)**2)); c = mixc(c,rgb("a9dccb"),.75*np.exp(-((w-.52)/.085)**2)); c = mixc(c,rgb("bfb0dd"),.60*np.exp(-((w-.70)/.065)**2)); c = mixc(c,rgb("f3cfd0"),.55*np.exp(-((w-.83)/.045)**2)); g = np.abs(((x*9)%1)-.5); c = mixc(c,rgb("fdfaf5"),.55*np.clip(1-g/.16,0,1)*ss(.10,.25,Y)); k = np.abs(x*9-np.round(x*9)); c = mixc(c,rgb("7d7186"),.85*np.clip(1.3-k/.045,0,1)*ss(.12,.22,Y)*(Y < .90)); c = mixc(c,rgb("f1ece4"),np.clip((Y-.90)/.01,0,1)); c = mixc(c,rgb("7d7186"),soft_line(Y-.895,.008)); return np.where(bk[...,None],rgb("b7aeb4"),c)
def glass_c(X, Y):
    """X, Y: place on the ball from its middle, 1 is the edge."""
    r = np.hypot(X,Y); c = mixc(full(X,rgb("a3d3cf")),rgb("5f9ea6"),ss(.55,1.,r)); c = mixc(c,rgb("d6f5ee"),.9*np.exp(-((X+.05)/.5)**2-((Y+.45)/.28)**2)); c = mixc(c,rgb("f4fffd"),np.clip(1.5-np.hypot((X+.34)/.22,(Y-.38)/.16),0,1)); return mixc(c,rgb("dff8f4"),.7*np.clip(1.4-np.hypot((X-.36)/.08,(Y+.30)/.16),0,1))
LOOK["tex"].update({"Top":FINE(top_c,(.68,.34,-.17,1.185),.00135),"Collar":FINE(collar_c,(.24,.14,0,1.43),.0012),"Skirt":FINE(skirt_c,(.86,.33,-.215,.79),.00172),"Sash":FINE(sash_c,(.58,.064,0,-.032),.0013),"Sleeve":FINE(sleeve_c,(.16,.46,-.08,.10),.0019),"Shorts":FINE(shorts_c,(.50,.36,-.25,.74),.0040),"Boot":FINE(boot_c,(.60,.78,-.30,0),.0024),"Cuff":C("3d5f72","4e7385","2c4757"),"BootStrap":C("3a3552","4b456a","2a263d"),"Sole":C("2b2c42","383a55","1f2031"),"Pearl":FINE(pearl_c,(2.06,1.04,0,0),.0055),"Shell":C("e6dccf","f6f0e6","c9bcab"),"Coral":C("e07a66","f0998a","bd5a4c"),"Glass":FINE(glass_c,(2.2,2.2,-1.1,-1.1),.018),"Rope":C("a98a6c","c4a684","836850")})
kit.TRIS.update({"Top_D0":6600,"Top_Collar":1700,"Pants_D0":4200,"Skirt_D0":4600,"Belt":1900,"Pauldron_R_D0":3000,"Pauldron_R_Low":1400,**{f"{a}_{s}_{b}":n for s in "LR" for a, b, n in (("Boot","D0",3000),("Boot","Cuff",1500),("Boot","Strap_1",300),("Boot","Strap_2",300),("Boot","Buckle_1",480),("Boot","Buckle_2",440),("Wrap","D0",2700),("Pants","Strap",420))}})
# ---------------------------------------------------------------- shapes under the outfit
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T))
def d_top(P):
    """Outside of the halter top: close to her, but stretched flat between both sides of her chest, as cloth does."""
    c = .024*ss(1.200,1.265,P[...,1])*ss(1.450,1.375,P[...,1])*(P[...,2] > 0); q = np.concatenate([np.sqrt(P[...,:1]**2+c[...,None]**2),P[...,1:]],-1).astype(np.float32); crease = .0030*np.exp(-((P[...,1]-1.258)/.020)**2)*ss(0,.05,P[...,2]); return sm(d_trunk(P),d_trunk(q),.016)-.0058-crease
#   underwear: a full cup with a soft heart line, held by two straps that run to the neck, so the halter top hides them
def bra(P):
    ax, h = absx(P), Y_(P); d = d_trunk(P); k = ss(-.030,.034,Z_(P)); up = np.interp(ax,[0,.016,.030,.046,.066,.082,.094,.106,.118,.142],[1.3200,1.3230,1.3440,1.3620,1.3680,1.3600,1.3460,1.3320,1.3200,1.3000])*k+1.2950*(1-k); xs = np.interp(h,[1.36,1.43,1.475,1.52],[.0650,.0570,.0455,.0420]); cut = np.minimum(np.maximum(h-up,ax-.20),np.maximum(np.maximum(h-1.503,1.28-h),np.abs(ax-xs)-.0044)); return np.maximum(np.maximum(d-.0026+.0014*ss(0,.012,h-up),-(d+.005)),np.maximum(BUST_LOW+.0045-h,cut))
_part = kit.sm_part
def own_part(name, fn, *a, **k): return _part(name,bra if name == "Underwear_Top" else fn,*a,**k)
kit.sm_part = own_part
PA, PB_ = trousers(((.505,.000),(.460,.000),(.430,.000),(.400,.000),(.360,.001),(.320,.002)),.0052,.5700,.4080,.0,drop=.030,snug=True,bridge=.085,gap=.0045); PB = PB_
SK_H = np.array([.78,.82,.84,.87,.90,.93,.96,.99,1.02,1.05,1.08,1.105,1.13]); SK_W = np.array([.2070,.2020,.1995,.1955,.1920,.1880,.1835,.1790,.1725,.1640,.1550,.1450,.1350]); SK_F = np.array([.1140,.1130,.1120,.1108,.1095,.1085,.1075,.1065,.1058,.1050,.1045,.1035,.1030]); SK_B = -np.array([.1500,.1498,.1496,.1492,.1486,.1480,.1474,.1455,.1400,.1290,.1130,.0950,.0830])
_sw, _sf, _sb = (Pc(SK_H,a) for a in (SK_W,SK_F,SK_B))
def d_skirt(P):
    """Outside of the wrap skirt: it lies on her hips and hangs from there, a little wider toward the hem."""
    h = np.clip(Y_(P),.78,1.13); w, f, b = (g(h).astype(np.float32) for g in (_sw,_sf,_sb)); zc, r = (f+b)/2, (f-b)/2; x, z = absx(P)/w, np.abs(Z_(P)-zc)/r; e = 2.30; q = (x**e+z**e+1e-9)**(1/e); d = (q-1)*np.minimum(w,r)*np.clip(1+.35*(x/np.maximum(q,1e-3))**2,1,1.35); return np.minimum(d,sm(d_trunk(P),PB(np.concatenate([absx(P)[...,None],P[...,1:]],-1)),.01)-.0108).astype(np.float32)
SASH_Y = lambda x: 1.0480+.175*x                            # the sash hangs lower on her right
def round_shell(base, out, inn, region, r=.0045):
    """A strap or plate with soft edges, so its ink line stays even. The slow distance to her body is only worked out close to the piece."""
    def f(P): g = np.asarray(region(P),np.float32); m = g < .014; o = g.copy(); d = base(P[m]); o[m] = smx(np.maximum(d-out,-(d+inn)),g[m],r); return o
    return f
def swap_back(name, shift):                                # triangles that look backward take their picture from the other half
    p = PARTS[-1]; assert p["name"] == name; v, t = p["v"], p["t"]; b = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0; p["uv"][np.repeat(b,3),0] += shift
def hold_seat():
    """Shorts next to the underwear take its bone weights, and their front seam stays with the hips. So nothing shows between the legs in a lunge, on her knees or in a run, also with plain bones."""
    from scipy.spatial import cKDTree
    p, u = (next(q for q in PARTS if q["name"] == n) for n in ("Pants_D0","Underwear_Bottom")); v = p["v"]*PETITE; d, j = cKDTree(u["v"]*PETITE).query(v,k=12); g = np.exp(-(d/.012)**2)+1e-9; near = (u["W"][j]*g[...,None]).sum(1)/g.sum(1,keepdims=True)
    m = (1-ss(.034,.066,d[:,0]))[:,None]; w = p["W"]*(1-m)+near*m; k = ((1-ss(.004,.030,np.abs(v[:,0])))*ss(.785,.800,v[:,1])*(1-ss(.880,.900,v[:,1]))*ss(.025,.055,v[:,2])*.12)[:,None]; w = w*(1-k); w[:,BI["Hips"]] += k[:,0]; p["W"] = w.astype(np.float32)
def skirt_w(v):
    """The waist moves with the hips, the hem with both thighs. In the middle it passes slowly from left to right, so front and back span the gap like one sheet."""
    v = np.asarray(v,float); w = noarm(v); q = v.copy(); q[:,0] = np.maximum(np.abs(v[:,0]),.085); u = noarm(q); l = ss(-.062,.062,v[:,0])
    for n, i in BI.items():
        if not n.startswith("Left") and not n.endswith("_L"): continue
        j = BI["Right"+n[4:] if n[:4] == "Left" else n[:-1]+"R"]; t = u[:,i]+u[:,j]; u[:,i], u[:,j] = t*l, t*(1-l)
    for a in ("Left","Right"): k = u[:,BI[a+"Leg"]].copy(); u[:,BI[a+"Leg"]] = 0; u[:,BI[a+"UpLeg"]] += k
    m = ss(1.060,1.010,v[:,1])[:,None]; return (w*(1-m)+u*m).astype(np.float32)
# ---------------------------------------------------------------- small hard pieces
def ball(c, r, m=12, k=8, ax=np.eye(3)): a = np.linspace(.22,np.pi-.22,k); return tube([(*(np.asarray(c)+ax[:,1]*(-math.cos(q)*r)),math.sin(q)*r,math.sin(q)*r) for q in a],m,side=ax[:,0])
def flat_uv(c, ax, r=1.): p = PARTS[-1]; p["uv"] = np.stack([((p["v"]-c)@ax[:,k]/r)[p["t"].reshape(-1)] for k in (0,1)],1).astype(np.float32)
def join(M):
    """Several closed pieces in one part, like the knots of a net."""
    V_, F_, U_, k = [], [], [], 0
    for v, t, u in M:
        v = np.asarray(v,float); t = np.asarray(t); u = np.asarray(u); c = v-v.mean(0)
        if np.einsum("ij,ij->i",c[t[:,0]],np.cross(c[t[:,1]],c[t[:,2]])).sum() < 0: t = t[:,::-1]; u = u.reshape(-1,3,2)[:,::-1].reshape(-1,2)
        V_.append(v); F_.append(t+k); U_.append(u); k += len(v)
    return np.concatenate(V_), np.concatenate(F_), np.concatenate(U_)
def ring_(c, a, b, r, w, m=16, k=5): q = np.arange(m)/m*2*np.pi; s = np.arange(k)/k*2*np.pi; n = np.cross(a,b); return loop_mesh([np.asarray(c)+(a*math.cos(t)+b*math.sin(t))*r+np.cos(s)[:,None]*(a*math.cos(t)+b*math.sin(t))*w+np.sin(s)[:,None]*n*w for t in q],True)
def scallop(c, ax, w, h, ribs=7, thick=.006):
    """A little fan shell with ribs, closed."""
    m, n = ribs*3+1, 6; a = np.linspace(-1.18,1.18,m); r = np.linspace(.10,1,n); R = np.empty((m,n,3)); 
    for i, t in enumerate(a):
        g = math.cos((t+1.18)/2.36*ribs*2*np.pi); e = 1+.045*g
        for j, s in enumerate(r): R[i,j] = np.asarray(c)+ax[:,0]*math.sin(t)*w/2*s*e*1.08+ax[:,1]*(-h*.42+math.cos(t*.86)*h*s*e)*1.+ax[:,2]*(thick*(1.25*math.sin(math.pi*min(.15+s*.75,1))+.16*g*s))
    v, t, u, _ = sheet(R,thick*.9,None,np.stack([R[...,0]*0+np.linspace(0,.1,m)[:,None],R[...,0]*0+np.linspace(0,.1,n)],-1)); return v, t, u
def sole(n, s, boot, a):
    """A slim sole with a clean edge, cut from the outline of the boot just above it, with a tread under the ball of the foot and a separate heel block."""
    c = a[[0,2]]+np.array([.005,.055]); t = np.arange(40)/40*2*np.pi; d = np.stack([np.sin(t),np.cos(t)],1); R_ = np.arange(.01,.22,.001); X = c+d[:,None]*R_[:,None]; Q_ = lambda h: np.where(X[...,0] < .012,1.,boot(np.stack([X[...,0],np.full(X.shape[:2],h),X[...,1]],-1).astype(np.float32))); f = np.min([Q_(h) for h in (.024,.031,.038)],0); e = np.array([R_[max(np.argmax(q > 0)-1,0)] for q in f])
    for _ in range(3): e = .25*np.roll(e,1)+.5*e+.25*np.roll(e,-1)
    o = c+d*(e+.0026)[:,None]; V_ = []; F_ = []; U_ = []; k = 0; m = np.array([s,1,1.])
    for lo, hi, z0, z1 in ((.0110,.0235,-9,9),(0,.0120,a[2]+.050,9),(0,.0120,-9,a[2]+.018)):          # the sole itself, the tread, the heel
        q = np.stack([o[:,0],np.clip(o[:,1],z0,z1)],1); v, f, u = loop_mesh([np.stack([(c+(q-c)*g)[:,0],np.full(40,h),np.clip((c+(q-c)*g)[:,1],z0,z1)],1)*m for h, g in ((lo,.985),(lo+.002,1.),(hi-.002,1.),(hi,.985))])
        w = v[f]; f, u = (f,u) if np.einsum("ij,ij->i",w[:,0]-v.mean(0),np.cross(w[:,1]-v.mean(0),w[:,2]-v.mean(0))).sum() > 0 else (f[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2)); V_.append(v); F_.append(f+k); U_.append(u); k += len(v)
    v = np.concatenate(V_); add(f"Boot_{n}_Sole",v,np.concatenate(F_),np.concatenate(U_),noarm(v),"Sole",.0020,False)
def flat_tube(K, O, m=8):
    """A ribbon with soft edges along a line: (x, y, z, half width, half thickness). O(p): the point its flat side looks away from."""
    K = np.asarray(K,float); P = K[:,:3]; T_ = unit_rows(np.gradient(P,axis=0)); D = P-np.array([O(p) for p in P]); N = unit_rows(D-T_*(D*T_).sum(1,keepdims=True)); B_ = np.cross(T_,N); a = np.arange(m)/m*2*np.pi; c, q = np.cos(a), np.sin(a); c, q = np.sign(c)*np.abs(c)**.8, np.sign(q)*np.abs(q)**.8; return loop_mesh(P[:,None]+c[None,:,None]*B_[:,None]*K[:,3,None,None]+q[None,:,None]*N[:,None]*K[:,4,None,None])
def on_skirt(th, h, off, base):
    """The point on the cloth in one direction round her (degrees, 0 front, 90 her left) at one height."""
    a = math.radians(th); d = np.array([math.sin(a),0,math.cos(a)]); R_ = np.arange(.02,.34,.001); P = (np.array([0,h,-.020])+d*R_[:,None]).astype(np.float32); f = base(P)-off; i = np.where(f < 0)[0]; r = R_[i[-1]] if len(i) else .05; return np.array([0,h,-.020])+d*r
def tag(**k): PARTS[-1].update(k)
# ---------------------------------------------------------------- the outfit
def outfit():
    # cropped halter top with a drop shaped opening, a high collar, and a shell clasp between two pearls
    hole = lambda P: np.maximum((absx(P)-ARMH(np.clip(Y_(P),1.20,1.56)).astype(np.float32))*np.where(Y_(P) > 1.31,.9,1.),(d_trunk(P)-both(d_arm)(P)-.0010-.0320*ss(1.352,1.310,Y_(P)))*np.where(Y_(P) > 1.36,0,.7)-np.where(Y_(P) > 1.36,9,0)); ts = both(d_top); ck = lambda P: cone(P*V(1.13,1,1),V(0,1.452,-.0240),V(0,1.545,-.0215),.0850,.0500)
    op = lambda P: np.where(Z_(P) > .02,-drop(X_(P),Y_(P)),-1.); sm_part("Top_D0",lambda P: smx(np.maximum(np.maximum(0*X_(P)-9,np.maximum(np.minimum(Y_(P)-1.495,.0040-ck(P)),Y_(P)-1.509)),np.maximum(np.maximum(HEM-Y_(P),np.where(Y_(P) > 1.46,.044-np.hypot(X_(P),Z_(P)+.023),-1.)),np.maximum(hole(P),op(P)))).astype(np.float32),(lambda d, near: np.maximum(d,np.where(near,-(d_trunk(P)+.0040),-(d+.0082))))(ts(P),((Z_(P) > .02)&(drop(X_(P),Y_(P)) < .0062))|(hole(P) > -.0075)),.0042),(-.19,1.10,-.15),(.19,1.47,.20),.0024,30000,"Top",W=noarm,sided=True,nfix=lambda v, n: n); swap_back("Top_D0",.34)
    cb = lambda P: np.minimum(ck(P),d_top(P)+.0016); sm_part("Top_Collar",lambda P: np.maximum(np.maximum(cb(P)-.0050,-(cb(P)+.0008+.0240*ss(1.513,1.506,Y_(P)))),np.maximum(np.maximum(np.maximum(1.4820+.05*np.maximum(-Z_(P)-.02,0)-Y_(P),ck(P)-.0080),Y_(P)-1.533-.20*np.maximum(-Z_(P)-.02,0)),.0030+.19*np.maximum(Y_(P)-1.487,0)-np.where(Z_(P) > 0,absx(P),1.))),(0,1.40,-.14),(.13,1.50,.11),.0020,3600,"Collar",W=noarm,ol=.0018,nfix=lambda v, n: n,uv=lambda v: np.stack([np.abs(np.arctan2(v[:,0],v[:,2]+.022))*.055,v[:,1]],1))
    lay = lambda P: np.minimum(ts(P),both(cb)(P)-.0046); p, ax = on((0,1.462,.10),.0030,lay); ax = np.eye(3)@rx(-.42); W_ = at_(p); hard("Top_Clasp",*scallop(p,ax,.041,.034),W_,"Shell",.0012); tag(smooth=True)
    for s, n in ((1,"L"),(-1,"R")): p, ax = on((s*.0300,1.4675,.10),.0050,lay); hard(f"Top_Pearl_{n}",*ball(p,.0078,10,7),W_,"Shell",.0010); flat_uv(p,ax,.5); tag(role="ride",on="Top_Clasp",smooth=True)
    K = [[on_skirt(s*th,1.4690+.0230*float(ss(22,52,th)),.0022-.0040*float(ss(44,56,th)),ts) for th in np.linspace(21,56,8)] for s in (1,-1)]; hard("Top_Cord",*join([tube([(*q,.0021,.0021) for q in k],5,side=(0,1,0)) for k in K]),noarm,"Rope",.0008); tag(role="ride",on="Top_D0",smooth=True)          # from the pearls up under the collar
    # fitted dark shorts with two thin hip straps
    sm_part("Pants_D0",PA,(0,.68,-.20),(.24,1.00,.14),.0044,9000,"Shorts",W=pants_w,nfix=lambda v, n: n); hold_seat()
    for s, n in ((1,"L"),(-1,"R")): K = [(*on_skirt(s*th,1.0500+.0860*max(1-((th-88)/66)**2,0)**.62,.0016,both(d_trunk)),.0052,.0021) for th in np.linspace(23,153,25)]; v, t, u = flat_tube(K,lambda p: [0,p[1],-.02]); hard(f"Pants_{n}_Strap",v,t,np.stack([np.full(len(t)*3,.10),np.full(len(t)*3,.90)],1),noarm,"Shorts",.0011); tag(role="strap",garment="Pants",smooth=True)
    # wrap skirt with a side slit, over the shorts
    dsk = both(d_skirt); top_ = lambda P: 1.0740+.30*np.maximum(absx(P)-.045,0)*ss(-.05,.05,Z_(P))+.0200*ss(.03,-.05,Z_(P)); cut = lambda P: np.where(Z_(P) > .0,slit_d(X_(P),Y_(P)),-1.)
    sm_part("Skirt_D0",lambda P: smx(np.maximum(np.maximum(dsk(P),-(dsk(P)+.0040)),np.maximum(Y_(P)-top_(P),skirt_hem(X_(P),Z_(P)).astype(np.float32)-Y_(P))),cut(P).astype(np.float32),.0020),(-.23,.70,-.18),(.23,1.10,.15),.0030,16000,"Skirt",W=skirt_w,sided=True,ol=.0024,nfix=lambda v, n: n); swap_back("Skirt_D0",.43); tag(garment="Skirt",role="cloth")
    # patterned sash, a rope with glass floats
    sm_part("Belt",round_shell(dsk,.0056,.0010,lambda P: np.abs(Y_(P)-SASH_Y(X_(P)).astype(np.float32))*.985-.0250),(-.22,.90,-.18),(.22,1.14,.14),.0030,5000,"Sash",W=skirt_w,sided=True,ol=.0022,nfix=lambda v, n: n,uv=lambda v: np.stack([np.abs(np.arctan2(v[:,0],v[:,2]+.020))*.165,v[:,1]-SASH_Y(v[:,0])],1))
    lay = lambda P: np.minimum(dsk(P),np.maximum(dsk(P)-.0056,np.abs(Y_(P)-SASH_Y(X_(P)).astype(np.float32))-.0250)); HOOK = (-150,-92,-44,-16,50,118); K = []          # the rope hangs from six loops under the sash
    hr = lambda th: (lambda x: float(SASH_Y(x))-.0290)(float(on_skirt(th,1.03,0,dsk)[0]))
    for th in np.linspace(-180,180,61)[:-1]: H_ = np.array(sorted([*HOOK,HOOK[0]+360,HOOK[-1]-360])); i = np.searchsorted(H_,th); a, b = H_[i-1], H_[min(i,len(H_)-1)]; f = (th-a)/max(b-a,1e-6); sag = .00052*(b-a)*4*f*(1-f)*.5; K.append(on_skirt(th,hr(th)-sag,.0036,lay))
    K = np.array(K); K = (np.roll(K,1,0)+2*K+np.roll(K,-1,0))/4; T_ = unit_rows(np.roll(K,-1,0)-np.roll(K,1,0)); O_ = unit_rows(K-np.stack([0*K[:,0],K[:,1],0*K[:,0]-.02],1)); B_ = np.cross(T_,O_); b = np.arange(5)/5*2*np.pi; hard("Belt_Rope",*loop_mesh(K[:,None]+np.cos(b)[None,:,None]*O_[:,None]*.0034+np.sin(b)[None,:,None]*B_[:,None]*.0034,True),skirt_w,"Rope",.0010); tag(role="ride",on="Belt",smooth=True)
    for k, (th, r, dn) in enumerate(((-58,.0270,.050),(-31,.0125,.034),(-97,.0250,.052),(-138,.0125,.032),(-118,.0230,.050))):
        h0 = float(hr(th))-.006; q = on_skirt(th,h0,.0030,lay); c = on_skirt(th,h0-dn-r*.55,r+.0022,dsk); o_ = unit_([c[0],0,c[2]+.02]); ax = np.stack([np.cross([0,1.,0],o_),[0,1.,0],o_],1); W_ = (lambda c: lambda v: np.repeat(skirt_w(np.array([c])),len(v),0))(c-o_*r); n = f"Belt_Float_{k+1}"; hard(n,*ball(c,r,12,8),W_,"Glass",.0014); flat_uv(c,ax,r*1.02); tag(role="ride",on="Belt",smooth=True); t_ = c+np.array([0,r,0])
        net = [ring_(c,ax[:,0],ax[:,1],r+.0008,.0021,13,4),ring_(c,ax[:,2],ax[:,1],r+.0008,.0021,13,4),ring_(c,ax[:,0],ax[:,2],r+.0008,.0021,13,4)] if r > .02 else [ring_(c,ax[:,0],ax[:,1],r+.0005,.0013,12,4)]; net.append(tube([(*(t_-[0,.002,0]),.0052,.0052),(*(t_+[0,.0045,0]),.0060,.0060),(*(t_+[0,.0080,0]),.0030,.0030),(*((t_+q)/2+o_*.001),.0022,.0022),(*q,.0026,.0026)],6,side=ax[:,0])); hard(n+"_Net",*join(net),W_,"Rope",.0008); tag(role="ride",on=n,smooth=True)
    th = 50; q = on_skirt(th,hr(th)-.004,.0050,lay); o_ = unit_([q[0],0,q[2]+.02]); sd = np.cross([0,1.,0],o_); q2 = on_skirt(th,q[1]-.034,.0060,dsk); hard("Belt_Knot",*join([ball(q,.0070,8,6),tube([(*q,.0030,.0030),(*(q*.5+q2*.5+sd*.004),.0026,.0026),(*(q2+sd*.009),.0042,.0030),(*(q2+sd*.011-[0,.006,0]),.0014,.0012)],5,side=sd),tube([(*q,.0030,.0030),(*(q*.5+q2*.5-sd*.003),.0026,.0026),(*(q2-sd*.006+[0,.006,0]),.0042,.0030),(*(q2-sd*.008),.0014,.0012)],5,side=sd)]),skirt_w,"Rope",.0008); tag(role="ride",on="Belt",smooth=True)
    # one shell plate on her right shoulder: a fluted fan, a smaller plate below it and a spiral where the ribs meet
    pc, R3 = V(.1235,1.4180,-.0180), V(.0860,.0830,.0850); pn = unit_([.74,.67,.02]); fz = unit_(np.array([0,0,1.])-pn*pn[2]); gx = np.cross(pn,fz); W_p = lambda v: np.tile((lambda a: a/a.sum())(.58*only("RightShoulder",v[:1])[0]+.42*only("RightArm",v[:1])[0]),(len(v),1)).astype(np.float32); way = lambda pol, psi: pn*math.cos(pol)+(fz*math.cos(psi)+gx*math.sin(psi))*math.sin(pol); low_ = math.atan2(*(np.array([unit_([.55,-.83,.10])@gx,unit_([.55,-.83,.10])@fz])))          # directions from the middle of her shoulder: how far from the axis of the plate, and round it from the front
    def plate(name, A_, rim, ribs, per, nv, size, rise, thick, **k):
        """A fluted shell plate: ribs that fan out from one spot over a dome to a scalloped edge. A_: where they meet, rim(u): the direction of the edge."""
        m = ribs*per+1; U_ = np.linspace(0,1,m); V_ = np.linspace(.06,1,nv); Q = np.empty((m,nv,3)); uv = np.stack(np.meshgrid(U_,V_,indexing="ij"),-1)
        for i, u in enumerate(U_):
            e = rim(u); g = abs(math.sin(math.pi*u*ribs)); om = math.acos(np.clip(A_@e,-1,1))*(1+.030*g)
            for j, v in enumerate(V_): t_ = unit_(e-A_*(A_@e)); d = A_*math.cos(om*v)+t_*math.sin(om*v); Q[i,j] = pc+d*R3*size*(1+rise*g*ss(.05,.45,v)+.035*ss(.84,1.,v))
        v, t, u, n = sheet(Q,thick,None,uv*[1.,1.],(1.02,0),(.5,1.02)); v = v*[-1,1,1]; add(name,v,t[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2),W_p(v),"Pearl",.0022,True,n*[-1,1,1]); tag(**k)
    tw = math.radians(38)+low_*0; apex = way(math.radians(66),math.radians(28)); plate("Pauldron_R_D0",apex,lambda u: way(math.radians(70),math.radians(28)+math.radians(38)+math.radians(284)*u),9,4,10,1.,.045,.0042)
    a2 = way(math.radians(40),low_); plate("Pauldron_R_Low",a2,lambda u: way(math.radians(99-10*abs(2*u-1)**2),low_+math.radians(62)*(1-2*u)),5,4,7,.955,.030,.0036,garment="Pauldron_R",role="ride",on="Pauldron_R_D0")
    c = (pc+apex*R3*1.045)*[-1,1,1]; zz = unit_(apex/R3)*[-1,1,1]; xx = unit_(np.cross([0,1.,0],zz)); yy = np.cross(zz,xx); K = [(*(c+xx*math.cos(a)*r+yy*math.sin(a)*r+zz*(.0070*(1-r/.0165))),.0040*(.45+.55*r/.0165),.0040*(.45+.55*r/.0165)) for a, r in ((t,.0165*(1-t/(2*np.pi*2.1))+.0006) for t in np.linspace(0,2*np.pi*2.0,30))]; hard("Pauldron_R_Spiral",*join([tube(K,6,side=(0,0,1)),ball(c-zz*.0080,.0140,12,6)]),W_p,"Shell",.0010); tag(garment="Pauldron_R",role="ride",on="Pauldron_R_D0",smooth=True)
    # thigh-high boots with folded cuffs and coral buckles
    a = J["Foot"]; ft = lambda P: sm(path(P,[(a+V(0,-.006,-.022),.0375),(a+V(.002,-.036,.030),.0375),(a+V(.008,-.054,.100),.0300)],.034),ell(P,a+V(.010,-.060,.140),V(.0440,.0270,.0640)),.020); lg2 = lambda P: path(P,[(a+V(0,.012,-.004),.0385),(lc(.090),.0385),(lc(.118),.0395)],.03); top_ = .7260
    fold_ = lambda P: .0026*np.exp(-((Y_(P)-.170)/.030)**2)*np.sin((Y_(P)+.16*Z_(P))*140)+.0018*np.exp(-((Y_(P)-.545)/.030)**2)*np.sin((Y_(P)-.20*Z_(P))*130); bt = lambda P: sm(sm(ft(P),lg2(P),.036),d_leg(P)-.0060,.014)-fold_(P); b_ = lambda P: np.maximum(np.maximum(bt(P),Y_(P)-top_),.0190-Y_(P)); cx = lambda h: np.interp(h,[.60,.74],[float(lc(.60/1.1/1.72)[0]),float(lc(.74/1.1/1.72)[0])]); vee = lambda P, h0, s: np.where(Z_(P) > .0,(Y_(P)-h0)*s-np.abs(X_(P)-cx(Y_(P))),-1.).astype(np.float32); m = np.array([1,1,1.])
    cu = lambda P: d_leg(P)-.0108-.085*np.maximum(Y_(P)-.6480,0)-.0030*np.exp(-((Y_(P)-.7320)/.010)**2)
    def coral(P, p, ax, k):                                # a little branch of coral
        q = ((P-p)@ax/k).astype(np.float32); d = None
        for a_, b_2, r0, r1 in ((( -.004,-.016,.002),(.002,.004,.006),.0050,.0046),((.002,.004,.006),(.004,.024,.006),.0044,.0030),((.000,.000,.005),(-.016,.014,.006),.0042,.0028),((.002,.002,.006),(.018,.012,.006),.0040,.0027),((.003,.012,.006),(.014,.026,.007),.0034,.0024),((-.009,.009,.006),(-.011,.022,.007),.0032,.0024),((-.003,-.010,.003),(-.016,-.010,.005),.0036,.0026),((.010,.008,.006),(.020,.001,.006),.0030,.0022)): e = cone(q,V(*a_),V(*b_2),r0,r1); d = e if d is None else sm(d,e,.0026)
        return d*k
    for s, n in ((1,"L"),(-1,"R")):
        m = np.array([s,1,1.]); one(f"Boot_{n}_D0",lambda P: np.maximum(b_(P),np.minimum(vee(P,.6720,.36),bt(P)+.0110)),s,(.02,0,-.16),(.26,top_+.02,.24),.0042,7000,"Boot",W=noarm,ol=.0024); sole(n,s,b_,a)
        one(f"Boot_{n}_Cuff",lambda P: smx(np.maximum(cu(P),-(cu(P)+.0052)),np.maximum(np.maximum(.6440-Y_(P),Y_(P)-.7340),vee(P,.6560,.40)),.0025),s,(.02,.56,-.16),(.24,.76,.14),.0029,5200,"Cuff",W=noarm,ol=.0022)
        for k, (h, w, o, sl) in enumerate(((.6340,.0085,.0050,0),(.1500,.0095,.0050,.10))): one(f"Boot_{n}_Strap_{k+1}",round_shell(bt,o,.0010,lambda P: np.abs(Y_(P)-h-sl*(Z_(P)+.03))-w,.003),s,(.02,h*.9-.03,-.16),(.26,h+.04,.14),.0032,900,"BootStrap",W=noarm,ol=.0016)
        for k, (x, h, z, g, pz) in enumerate(((.20,.6380,.012,1.22,.020),(.20,.1560,-.012,1.0,.018))):
            p, ax = on((x,h,z),.0040,bt); c_ = p*m; W_ = (lambda c: lambda v: np.repeat(noarm(c[None].astype(np.float32)),len(v),0))(c_); one(f"Boot_{n}_Buckle_{k+1}",lambda P: coral(P,p,ax,g),s,(.09,h-.06,-.10),(.26,h+.06,.10),.0019,1500,"Coral",W=W_,ol=.0010,smooth=True)
            q, a2 = on((x-.01,h-.008,z+pz),.0070,bt); hard(f"Boot_{n}_Stud_{k+1}",*ball(q*m,.0062,9,6),W_,"Shell",.0008); flat_uv(q*m,np.eye(3),.5); tag(smooth=True)
        # sheer fingerless sleeves that end in a point over the back of the hand
        hb = lambda P: (q_(P)-HD)@S.hz.astype(np.float32); hn_ = lambda P: (q_(P)-HD)@S.hn.astype(np.float32); end = lambda P: .0100+.0480*np.clip(1-np.abs(hb(P)-.002)/.030,0,1)*ss(.004,-.006,hn_(P)); sl_ = lambda P: gl(P)-.0034-.0016*np.exp(-((al2(P)-.134)/.007)**2)-.0014*np.exp(-((al2(P)-.240)/.030)**2)*np.sin(al2(P)*260)
        along = lambda v: (lambda q: np.where((q-F0)@d2 > 0,AL_+(q-F0)@d2,np.minimum((q-A0)@d1,AL_)))(np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)); one(f"Wrap_{n}_D0",lambda P: np.maximum(np.maximum(sl_(P),-(sl_(P)+.0030)),np.maximum(.1260-al2(P),al(P)-end(P))),s,(.14,.86,-.10),(.52,1.36,.11),.0026,8000,"Sleeve",W=glove_w,ol=.0016,nfix=lambda v, n: n,uv=lambda v: np.stack([v[:,2],along(v)],1))
unit_rows = lambda a: a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def head_extras():
    tie = (SH_.BC_-HC0)*HS+HC; pony = chain_w([f"Jiggle_Pony_{i+1}" for i in range(4)],PONY,.5)
    def pony_w(v): v = np.asarray(v,float); f = ss(.045,.100,np.linalg.norm(v-tie,axis=1)+1.2*np.maximum(tie[1]-.03-v[:,1],0))[:,None]; return only("Head",v)*(1-f)+pony(v)*f
    def front_w(s): g = side_w(s); return g
    W = {"Side_L":front_w(1),"Side_R":front_w(-1),"Pony":pony_w,"Head":HW}; ol_ = {"Hair":.0018,"HairFront":.0018,"HairLow":.0014,"HairTop":.0015}
    for name, g, V_, F_, U_, tex, col, tip in SH_.tendrils()+SH_.scalp(): LOCKS[name] = col; v = (V_-HC0)*HS+HC; add(name,v,F_,U_,W[g](v),tex,ol_[tex],False); PARTS[-1]["smooth"] = True
    v, t, u = loop_mesh(SH_.band(),True); hard("Hair_Band",(v-HC0)*HS+HC,t,u,HW,"Band",.0016); PARTS[-1]["smooth"] = True
    hl = lambda P: (lambda q: np.maximum(1.6180-q[...,1],q[...,2]-np.interp(q[...,1],[1.60,1.64,1.67,1.70,1.735,1.765,1.785,1.795],[-.100,-.066,-.034,-.006,.018,.042,.062,.160])-.0*q[...,0]))((P-HC)/HS+HC0).astype(np.float32)*HS
    crown = float(hp((0,1.8150,0))[1]); dh = lambda P: d_head(np.stack([P[...,0],np.minimum(P[...,1],crown-.0045),P[...,2]],-1)); fn = lambda P: smx(np.maximum(np.maximum(dh(P)-.0042,P[...,1]-crown-.0035),-(dh(P)+.008)),hl(P),.005); v, t = surface(fn,(0,1.42,-.22),(.15,1.90,.16),.0036,1400); n = grad(d_head,v); t = orient(v,t,grad(fn,v)); add("Hair_Cap",v,t,fuv(v),HW(v),"HairCap",0,True)          # a smooth dark cap under the lobes, so no gap shows skin
    for name, v, t, u in SH_.ears():
        for s, n in ((1,"L"),(-1,"R")):
            q = (v*[s,1,1]-HC0)*HS+HC; tt, uu = (t,u) if s > 0 else (t[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2)); r = hp((s*.072,1.672,-.026)); f = lambda p: ss(.010,.045,np.linalg.norm(np.asarray(p,float)-r,axis=1))[:,None]; w = only("Head",q)*(1-f(q))+only(f"Jiggle_Ear_{n}",q)*f(q); add(f"Ear_{n}_{name}",q,tt,uu,w,"EarIn" if name == "Flesh" else "Glow",.0014 if name == "Flesh" else 0,True)
LOOK["tex"]["Band"] = C("a8788f","c496a8","845b70")
NEED = ("Top_D0","Top_Collar","Top_Clasp","Top_Pearl_L","Top_Pearl_R","Top_Cord","Pants_D0","Pants_L_Strap","Pants_R_Strap","Skirt_D0","Belt","Belt_Rope","Belt_Float_1","Belt_Float_3","Pauldron_R_D0","Pauldron_R_Low","Pauldron_R_Spiral","Boot_L_D0","Boot_R_D0","Boot_L_Cuff","Boot_R_Cuff","Boot_L_Buckle_1","Boot_R_Buckle_1","Wrap_L_D0","Wrap_R_D0")
def save(path_, dressed=True, hair=True):
    PARTS.clear(); body_parts(fine=True); P = dict(LOOK); h_ = next(p for p in PARTS if p["name"] == "Head_Flesh"); h_["ol"] = .0010; tidy_head_uv(h_); close_skin()          # a thin line, so no ring shows round the tip of her nose
    if dressed: outfit()
    if hair: head_extras()
    if dressed and "--nocover" not in sys.argv: gone = [n for n in NEED if n not in {p["name"] for p in PARTS}]; assert not gone, f"missing: {gone}"
    S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"label":"SK_Singer","shape":SH,"locks":LOCKS,"damage":{"Top":{"tears":0,"hem":4,"len":.026,"wide":.014,"fine":.030},"Pants":{"tears":0,"hem":3,"len":.030,"wide":.016,"depth":.022,"sides":[35,150],"full":.100,"share":1.6},"Skirt":{"tears":3,"hem":4,"len":.060,"wide":.016},"Boot_L":{"depth":.024},"Boot_R":{"depth":.024}},"layers":[{"name":"Skirt","stuff":"cloth","layer":2,"under":"Belt"},{"name":"Belt","stuff":"cloth","layer":3}],"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"],"fine":True,
     "shades":{"Face":"face:lilac","Lids":"face:lilac","Iris":"face:lilac","Skin":"lilac",**{k:"lilac" for _, k, *_ in CLOSE},"EarIn":"lilac","Glow":"glow",**{k:"lilac" for k in ("Hair","HairFront","HairLow","HairTop","HairCap","Band","Under","Top","Collar","Skirt","Sash","Sleeve","Shorts","Boot","Cuff","BootStrap","Sole","Pearl","Shell","Glass")},"Coral":"soft","Rope":"soft"}}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    if dressed and "--nocover" not in sys.argv: cover.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    ink_ = ink.weights(PARTS,lining=("Skirt_D0",),seams=(("Top_Collar","Top_D0"),)) if dressed else {}
    for i, p in enumerate(PARTS):
        if i in ink_: arr[f"{i}_ink"] = ink_[i]
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]],**{k:p[k] for k in ("garment","role","on") if k in p}})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; save(a[0] if a else "singer.npz","--bare" not in sys.argv and "--body" not in sys.argv,"--body" not in sys.argv)
    if not any(q in sys.argv for q in ("--bare","--body","--nocover")): import extras; extras.finish(a[0] if a else "singer.npz")          # --bare: body, underwear and hair. --body: body and underwear only
