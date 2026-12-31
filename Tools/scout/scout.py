"""The guild pathfinder and mapmaker: slim, calm and curious, with moth antennae. Built to the approved drawing reference.webp. Body: scout.json. Every piece is separate, closed and removable."""
import sys, pathlib; sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent/"brawler"))
import kit; from body import FIT, HS as _hs, hp as _hp
kit.EX, kit.EY = FIT["face"]["eye"][0]*_hs, float(_hp((0,FIT["face"]["eye"][1],0))[1])                                                     # her eyes sit where the drawing has them
from paint import *
import paint as PT, hair as HR, slice_ready, cover, ink, json, os
PT.ex0, PT.ey0 = FIT["face"]["eye"]; PT.FACE_PX, PT.FACE_SS = .0007, 3
SKIN = "f3cdb4"; tone(SKIN,blush="f2bba5",light="ffe4cf",shade="cfa08a"); PT.LIP[:] = [rgb("dc9a8c"),rgb("ebb09f"),rgb("ffd8c8")]
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1; both = lambda f: (lambda P: f(q_(P)))
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012); unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); bone_w = lambda n: (lambda v: only(n,v))
# ---------------------------------------------------------------- colors and patterns, sampled from the drawing
HAIR = ("d5c5d7","efe5ee","7f7089","bcaac3"); TEAL, TEAL_L, TEAL_D, CREAM, CREAM_D = "46595f","55686d","37474c","ecd6b6","d3ba95"; STITCH = "8f7460"
def weave(b, l, d, amount=.45):
    """Clean flat cloth or leather, as in the drawing. The light and dark tones are only used for soft, wide shading."""
    b, l, d = rgb(b), rgb(l), rgb(d)
    def f(X, Y): return mixc(full(X,b),l,.10+.10*np.sin(Y*49.1))
    return f
C = lambda a, b, c, k=.45: (weave(a,b,c,k),TILE,.004)
line = lambda d, w, on=True: (np.abs(d) < w)&on
def tunic_c(X, Y):                                         # seams down the middle and over the chest, a stitched hem
    c = weave("eed9c5","f5e6d6","dcc5b0",.30)(X,Y); A = np.abs(X); s = rgb("b39c89"); p = np.interp(Y,[.96,1.12,1.21,1.32,1.45],[.074,.066,.060,.066,.074]); c[line(X,.0024)] = s; c[line(A-p,.0024,Y < 1.44)] = s; dash = ((X+1)/.0135)%1 < .68; c[line(Y-.988,.0014,dash)] = s; return c
def pants_c(X, Y):                                         # front on the left half of the picture, back on the right half
    bk = X > .30; X = np.where(bk,X-.60,X); c = weave("625b5d","6c6567","554e51",.16)(X,Y); A = np.abs(X); s, d = rgb(STITCH), rgb("443d42"); dash = ((A*.7+Y)/.0140)%1 < .70
    h = .735+.42*np.maximum(A-.045,0); c[line(Y-h,.0016,dash&(A > .02))] = s; c[line(Y-h-.0062,.0012,A > .02)] = d                             # seam above the knee, front and back
    f = ~bk; k = np.hypot((A-KNEE)/.0425,(Y-.606)/.0605); c[f&(k > .97)&(k < 1.06)] = d; c[f&(k > 1.10)&(k < 1.17)&(noise(np.arctan2(A-KNEE,Y-.606)*9,0*Y,2) > .30)] = s; c[line(X,.0024,f&(Y > .80))] = d; c[line(A-.016,.0016,f&(Y > .91)&dash)] = s; c[line(Y-(1.000-.9*(A-.090)),.0016,f&(A > .090)&(A < .135))] = d                         # fly and pocket
    c[line(X,.0024,bk&(Y > .80))] = d
    for e, w in ((.610,.030),(.588,.024)): c[line(Y-e-.9*(A-.100)**2/.03,.0016,bk&(np.abs(A-.100) < w))] = d                                                 # folds behind the knee
    return c
def cape_c(X, Y):
    """X: 0 the slit down her back, 1 the front edge. Y: 0 the neck, 1 the hem. Past 1.05 is the lining."""
    c = weave(TEAL,TEAL_L,TEAL_D,.25)(X*.5,Y*.6); cr_, bg = rgb(CREAM), rgb(TEAL); x, h = X*.52, Y*.70                             # near enough to meters
    def drop(ax, ay, bx, by, r0, r1):                      # a petal from a to b
        abx, aby = bx-ax, by-ay; t = np.clip(((x-ax)*abx+(h-ay)*aby)/(abx**2+aby**2),0,1); return np.hypot(x-ax-t*abx,h-ay-t*aby)-(r0+(r1-r0)*t**1.6)
    low = np.interp(x,[0,.10,.20,.32,.42,.52],[.630,.605,.590,.565,.535,.505]); scal = low-.020*np.abs(np.sin(X*np.pi*3.5+.3)); c[h > scal] = cr_                    # wide cream hem with a scalloped upper edge
    for a in ((.050,.185,.142,.455,.0015,.020),(.080,.180,.262,.405,.002,.031),(.120,.172,.385,.352,.002,.026)): c[drop(*a) < 0] = cr_
    for px, py, r in ((.088,.530,.042),(.215,.505,.021),(.325,.462,.030),(.440,.425,.024)): d = np.hypot(x-px,(h-py)*.80); c[d < r+.010] = bg; c[d < r] = cr_; c[d < r*.40] = bg
    top = np.interp(x,[.05,.20,.36,.50],[.190,.235,.265,.215]); c[line(h-top,.0048,(x > .05)&(X < .97))] = cr_                                                    # the long line over the wing
    c[X > .955] = cr_; c[(X < .030)&(h > .10)] = cr_; k = X > 1.02; c[k] = weave("e8d0b0","f1ddc2","d9bf9c",.30)(X,Y)[k]; return c
def hood_c(X, Y):
    """Y: 0 to 1 round the roll, from her neck over the rim and down the outside."""
    c = weave(TEAL,TEAL_L,TEAL_D,.25)(X*.5,Y*.3); c[Y < .20] = rgb(CREAM_D); c[(Y >= .20)&(Y < .335)] = rgb(CREAM); c[Y > .80] = rgb(CREAM_D); d = rgb("33434a"); c[line(Y-.52-.03*np.sin(X*9),.012,(X > .10)&(X < .90))] = d; c[line(Y-.64+.03*np.cos(X*7),.010,(X > .24)&(X < .76))] = d; return c
def tube_c(X, Y):
    c = full(X,rgb("c69a6a")); c = mixc(c,rgb("dab582"),.5*np.exp(-((X%.128-.045)/.016)**2))
    for x, a in ((.018,.5),(.036,.35),(.061,.55),(.083,.4),(.104,.5)): c = mixc(c,rgb("9c7448"),a*np.clip(1-np.abs(X%.128-x-.0016*np.sin(Y*60+x*90))/.0011,0,1)*(np.sin(Y*31+x*200) > -.35))
    return c
def hair_p(X, Y, HAIR=HAIR, glow=1., root=.45):            # X: across a lock, Y: root to tip. Silver lilac, darker where it comes out from under another lock, strand lines that get finer to the tip, and one broken band of light with small teeth, as drawn
    b, l, d, tip = (rgb(k) for k in HAIR); X = X%1; c = full(X,b); c = mixc(c,tip,.75*np.clip((Y-.50)/.50,0,1)**1.4); c = mixc(c,d,root*np.clip(1-Y/.20,0,1)**1.3)
    saw = lambda k, o: np.abs(((X*k+o)%1)-.5)*2; lo, hi = .240+.055*saw(13,.2)+.035*saw(31,.6), .350-.050*saw(17,.4)+.040*saw(37,.1); gap = ((X*2.9+.13)%1 < .72)&(X < .70); m = (Y > lo)&(Y < hi)&gap; c = mixc(c,l,.80*glow*m); m2 = (Y > .375+.02*saw(21,0))&(Y < .420-.03*saw(15,.3))&(((X*4.3+.4)%1) < .30)&(X < .66); c = mixc(c,l,.55*glow*m2)
    for x, a, y0, y1 in ((.075,.8,.04,1),(.13,.45,.42,.97),(.20,.70,.00,.55),(.27,.40,.38,.90),(.345,.85,.10,.93),(.42,.35,.00,.40),(.49,.65,.30,1),(.56,.45,.05,.62),(.625,.75,.18,.96)):
        q = np.abs(X-x-.010*np.sin(Y*5+x*30)); w = .0044*(1-.65*np.clip((Y-y0)/max(y1-y0,.1),0,1)); c = mixc(c,d,a*.70*np.clip(1.25-q/w,0,1)*np.clip((Y-y0)/.08,0,1)*np.clip((y1-Y)/.10,0,1))
    return c
def antenna_c(X, Y):                                       # X: across, -1 to 1. Y: root to tip. Cream, turning lilac at the end, soft barbs, a quill and one brown line round the whole feather
    A = np.abs(X); c = mixc(full(X,rgb("f0e2c4")),rgb("a98bbd"),np.clip((Y-.60-.10*(X > 0))/.16,0,1)); f = np.clip((Y-.32)/.05,0,1); e = np.abs(((Y*13+A*1.1)%1)-.5); c = mixc(c,c*.80,np.clip(1-e/.10,0,1)*np.clip((A-.12)/.1,0,1)*f*.7); c = mixc(c,rgb("8a6a55"),np.clip(1-A/.075,0,1)*.6*f); return mixc(c,rgb("4a3230"),np.clip((A-np.where(Y < .32,.66,.80))/.07,0,1))
def wrap_c(X, Y): c = weave("617b7e","6e888b","526a6d",.35)(X,Y); t = (Y+.16*X)/.034; c[t%1 < .13] = rgb("41565a"); return c          # Y: along the forearm
def dial_c(X, Y):                                          # the compass card: a star with eight points
    r, a = np.hypot(X,Y), np.arctan2(X,Y); c = full(X,rgb("eed9a6")); c[(r > .0335)&(r < .0362)] = rgb("9a7a45"); k = np.abs(((a/(np.pi/4))+.5)%1-.5)*np.pi/4; big = (np.round(a/(np.pi/4)).astype(int)%2) == 0; c[r*np.sin(k) < np.maximum(np.where(big,.0060,.0040)*(1-r/np.where(big,.031,.021)),0)] = rgb("4a3527"); c[r < .0036] = rgb("d9a441"); return c
_r = np.random.RandomState(5); SPOTS = [(_r.normal(.055,.045),_r.normal(0,.026),_r.uniform(.0014,.0026),_r.uniform()) for _ in range(46)]
def freckled(X, Y):                                        # her skin with mint freckles over the shoulders and the outer upper arm
    c = full(X,PT.SK); bk = X > .62; x_ = np.where(bk,X-1.24,X); u_ = U(Y); a_ = np.abs(x_); g = lambda m, k, col: mixc(c,col,np.clip(m,0,1)*k); sd = rgb("dcab91"); f = ~bk; under = rgb("d9ae97")
    c = g(ss(.812,.836,u_),1.,under); c = g(g2(x_,u_-.742,.0060,.026)*f,.45,sd); c = g(g2(a_-.052,u_-(.806+.03*np.maximum(a_-.05,0)),.036,.0022)*f,.18,sd); c = g(g2(x_,u_-.6062,.0034,.0042)*f,.75,sd*.82); c = g(g2(x_,u_-.690,.0070,.080)*bk,.50,sd)          # one soft shadow under the chin, collarbones, navel and spine
    c = g(g2(a_-.092,u_-.290,.028,.015),.30,PT.BL); c = g(g2(a_-.47,Y-.90,.05,.05),.25,PT.BL)
    A = np.abs(np.where(bk,X-1.24,X)); u, w = unit_(d1[:2]), unit_([d1[1],-d1[0]]); a, b = (A-A0[0])*u[0]+(Y-A0[1])*u[1], (A-A0[0])*w[0]+(Y-A0[1])*w[1]
    for p, q, r_, k in SPOTS: c = mixc(c,rgb("a3d8bf" if k < .8 else "d4fae6"),.75*np.clip((r_*1.4-np.hypot(a-p,b-q))/(r_*.7),0,1))
    return c
LOOK = dict(name="Scout",speech=True,hair=HAIR,eye=("f3bb55","c98427","70401f","42241f"),mouth="calm",mouth_y=1.6236,brow=(0,0,0),brow_color="b19cc4",fine=dict(lines=json.load(open(pathlib.Path(__file__).resolve().parent/"face_lines.json")),ink="241a26",line="4a3036",shade="d9ae97",lip="d9a591",lip2="f1b5a1",mint="a3d8b4",droop=.27,seed=11,split=1.6390))          # split: above it a face belongs to the eyes, below it to the mouth
#   her moods, measured on the drawn ones: brow = height, extra height of her left brow, tilt
MOOD_EYES = {"Happy":dict(low=.10,brow=(.0030,0,-.0010)),"Wink":dict(shut=("happy","left"),brow=(.0010,-.0050,.0010)),"Surprised":dict(droop=.18,wide=1.10,iris=.86,brow=(.0075,.0040,-.0010)),"Angry":dict(droop=.33,tilt=.16,low=.05,brow=(-.0062,0,.0180)),
 "Sad":dict(droop=.30,tilt=-.10,low=.05,brow=(.0022,0,-.0155)),"Pain":dict(shut=("blink","both"),brow=(-.0046,0,.0125),knit=True),"Worried":dict(droop=.22,iris=.93,brow=(.0040,0,-.0120)),"Wary":dict(droop=.42,tilt=.14,low=.16,brow=(-.0035,.0060,.0050)),"Bored":dict(droop=.55,low=.06,brow=(-.0010,0,0))}
MOOD_SET = {"Angry":("Angry","frown"),"Smile":("Normal","soft")}
MOOD_SHEET = {"Blink":("Closed",None),"Angry":("Angry","frown"),"Pain":("Pain","grit")}
def brass_c(X, Y): c = full(X,rgb("c79c52")); return mixc(c,rgb("f0d591"),.75*np.exp(-((X%.04-.012)/.0045)**2))
FINE = lambda f, box, px: (f,box,px,3)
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
    p["v"] = v.astype(np.float32); q = uh(p["v"]); jaw = np.array(LOOK["fine"]["lines"]["jaw"]).T; u = p["uv"].reshape(-1,3,2); c = q[p["t"]].mean(1); a = np.abs(u[:,:,0]).mean(1)/HS; low = (c[:,2] < .046)&(c[:,1] < np.minimum(np.interp(a,*jaw)+.0010,1.598)); u[low] = [0,hp((0,1.560,0))[1]]; back = c[:,2] < -.02; u[back,:,0] = np.abs(u[back,:,0]); p["uv"] = u.reshape(-1,2)
kit.head_uv = own_head_uv; import drawn_face
kit.TRIS.update({"Body":22000,"Hands":3200,"Eyelids":(30,18),"Head_Flesh":6000,"Underwear_Top":4400,"Underwear_Bottom":4600,"Shirt_D0":5200,"Shirt_Collar":1700,"Pants_D0":7600,"Pants_Knee_L":520,"Pants_Knee_R":520,"Belt_Sash":1200,"Belt":1500,"Harness_D0":4800,"Boot_L_D0":1500,"Boot_R_D0":1500,"Boot_L_Cuff":780,"Boot_R_Cuff":780,"Wrap_L_D0":1500,"Wrap_R_D0":1500,"Glove_L_D0":2000,"Glove_R_D0":2000,"Glove_L_Cuff":500,"Glove_R_Cuff":500})          # about a third to a half of what the sculpt gives. Tools/shared/thin_check.py measures how far a surface moves
LOOK["tex"] = {"EarIn":FINE(drawn_face.ear(LOOK["fine"]["lines"]["ear"],PT,PT.SK,rgb("d0a48d"),rgb("ae8674"),rgb("4a3036")),(.052,.080,-.064,1.628),.00055),"Skin":FINE(freckled,BIG,.0050),"Hair":FINE(hair_p,(1,1,0,0),.0039),"HairMid":FINE(lambda X, Y: hair_p(X,Y,("c7b6cb","dccfdd","75667f","a08fac"),.45,.70),(1,1,0,0),.0039),"HairLow":FINE(lambda X, Y: hair_p(X,Y,("88789a","a595b1","574a6e","69597f"),.35,.60),(1,1,0,0),.0039),"Antenna":FINE(antenna_c,(2.,1.02,-1.,-.01),.0060),
 "Under":C("efe6d8","fbf5ea","dfd3c1"),"Tunic":FINE(tunic_c,(.54,.66,-.27,.90),.0030),"Collar":C("eed9c5","f5e6d6","dcc5b0"),"Pants":FINE(pants_c,(1.18,.84,-.29,.26),.0032),"Knee":C("665f61","706a6c","595255"),"Cape":FINE(cape_c,(1.24,1.,0,0),.0036),"Hood":FINE(hood_c,(1.,1.02,0,-.01),.0060),
 "Leather":C("725042","80604f","5f4236"),"LeatherDk":C("5f4438","6d5145","4d362b"),"Glove":C("775849","85665a","65483b"),"Sash":C("43575c","516469","36464b"),"Cuff":C("566d70","637a7d","495d60"),"Wrap":FINE(wrap_c,(.128,.24,-.064,-.215),.0022),"Boot":C("b18d6a","bd9b79","9d7a58"),"Sole":C("50453f","5b5049","3f3630"),"Tube":FINE(tube_c,(.128,.64,0,0),.0022),"Dial":FINE(dial_c,(.084,.084,-.042,-.042),.0010),"Brass":FINE(brass_c,(.04,.04,0,0),.0010)}
# ---------------------------------------------------------------- shapes under the outfit
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T); BELT = 1.114; KNEE = float(lc(.320)[0])+.004
PA, PB = trousers(((.505,-.004),(.440,-.006),(.360,-.006),(.300,-.006),(.250,-.006),(.190,-.006)),.0070,.5640,.175,.001,drop=.018,snug=True,bridge=.085,gap=.0045); PA, PB = ((lambda f: lambda P: f(P)-.0045*np.exp(-((Y_(P)-.560)/.050)**2))(f) for f in (PA,PB))          # a little more room at the shin, so a bent knee stays covered
def d_tunic(P):
    """Distance to the outside of the tunic: close to her body above the waist, over the trousers below it."""
    t = ss(1.145,1.065,P[...,1]); return np.minimum(d_trunk(P)-.0092,d_body(P)-.0050+1.2*np.maximum(1.370-P[...,1],0))*(1-t)+(PB(P)-.0065)*t          # over the shoulder it covers the skin there too
def d_cape_in(P): q = q_(P); return np.minimum(np.minimum(d_tunic(q)-.0125,d_arm(q)-.0125),np.where(q[...,1] > y(.80),d_body(q)-.0180,1.))       # what the cape must stay clear of: tunic, harness and arms
round_shell = lambda base, out, inn, region, r=.0045: lambda P: smx(np.maximum(base(P)-out,-(base(P)+inn)),region(P),r)          # a strap with soft edges, so its ink line stays even
def swap_back(name, shift):                                # triangles that look backward take their picture from the other half
    p = PARTS[-1]; assert p["name"] == name; v, t = p["v"], p["t"]; b = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0; p["uv"][np.repeat(b,3),0] += shift
# ---------------------------------------------------------------- cape and hood
CM, CN, SLIT = 26, 30, 4                                   # columns on each side of the back, rows, and the row where the slit starts (hidden under the hood)
curve_ = lambda K, t: np.stack([Pc(np.linspace(0,1,len(K)),[k[i] for k in K])(t) for i in range(3)],-1)
EDGE = ((.022,1.448,.050),(.072,1.422,.080),(.134,1.380,.072),(.205,1.305,.056),(.285,1.232,.040),(.342,1.182,-.004),(.352,1.140,-.054),(.349,1.085,-.104),(.336,1.030,-.148))                       # the front edge, from the clasp over the arm to the outer corner
SLITS = ((.012,1.440,-.132),(.055,1.410,-.122),(.080,1.340,-.120),(.099,1.230,-.126),(.105,1.120,-.150),(.107,1.000,-.190),(.107,.858,-.218))
HEM = ((.107,.858,-.218),(.150,.905,-.222),(.220,.955,-.215),(.285,.992,-.190),(.336,1.030,-.148))
def hold_seat():
    """Trousers next to the underwear take its bone weights, and their front seam stays with the hips. So nothing shows between the legs in a lunge, on her knees or in a run, also with plain bones."""
    from scipy.spatial import cKDTree
    p, u = (next(q for q in PARTS if q["name"] == n) for n in ("Pants_D0","Underwear_Bottom")); v = p["v"]*PETITE; d, j = cKDTree(u["v"]*PETITE).query(v,k=12); g = np.exp(-(d/.012)**2)+1e-9; near = (u["W"][j]*g[...,None]).sum(1)/g.sum(1,keepdims=True)
    m = (1-ss(.02,.05,d[:,0]))[:,None]; w = p["W"]*(1-m)+near*m; k = ((1-ss(.004,.030,np.abs(v[:,0])))*ss(.785,.800,v[:,1])*(1-ss(.880,.900,v[:,1]))*ss(.025,.055,v[:,2])*.8)[:,None]; w = w*(1-k); w[:,BI["Hips"]] += k[:,0]; p["W"] = w.astype(np.float32)
def cape_net():
    p, v = np.linspace(0,1,CM), np.linspace(0,1,CN); pol = lambda X: np.stack([np.arctan2(X[...,0],-(X[...,2]+.018)),np.hypot(X[...,0],X[...,2]+.018),X[...,1]],-1); S_, E_, Hm = pol(curve_(SLITS,v)), pol(curve_(EDGE,v)), pol(curve_(HEM,p)); a = S_[0,0]+p*(E_[0,0]-S_[0,0]); To = np.stack([a,np.interp(p,[0,.5,.8,1],[S_[0,1],.136,.112,E_[0,1]]),np.interp(p,[0,.5,1],[S_[0,2],1.452,E_[0,2]])],-1)
    U_, W_ = p[:,None,None], v[None,:,None]; K = (1-U_)*S_[None]+U_*E_[None]+(1-W_)*To[:,None]+W_*Hm[:,None]-((1-U_)*(1-W_)*S_[0]+U_*(1-W_)*E_[0]+(1-U_)*W_*S_[-1]+U_*W_*E_[-1]); back = lambda K: np.stack([np.sin(K[...,0])*K[...,1],K[...,2],-.018-np.cos(K[...,0])*K[...,1]],-1)          # a patch between the four edges, measured as angle, distance and height
    far = np.full(K.shape[:2],0.)                           # how far out she reaches in that direction, so the cloth starts outside of shoulder and arm
    for q in np.arange(.40,.04,-.004): T_ = K.copy(); T_[...,1] = q; m = (far == 0)&(d_cape_in(back(T_).reshape(-1,3).astype(np.float32)).reshape(far.shape) < 0); far[m] = q+.004
    k = ss(1.17,1.22,K[...,2])*(np.arange(CM) > 0)[:,None]*(np.arange(CM) < CM-1)[:,None]; K[...,1] += np.maximum(far-K[...,1],0)*k; hold = np.zeros((CM,CN)); hold[:,0] = 1; hold[:,-1] = .96; hold[:,-2] = .5; hold[0] = .92; hold[-1] = .92; hold[1] = hold[-2] = .45; P = drape(back(K),None,lambda q: d_cape_in(q),120,.5,hold)
    PP, VV = np.meshgrid(p,v,indexing="ij"); N = np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N /= np.linalg.norm(N,axis=2,keepdims=True); N *= np.sign((N*P*[1,0,1]).sum()); P = P+N*(.030*np.exp(-((P[...,1]-1.300)/.062)**2)*ss(.35,.62,PP)*ss(1.02,.90,PP))[...,None]; P = P+N*(ss(.35,1.,VV)*ss(.10,.35,PP)*ss(1,.80,PP)*.010*(1-np.cos(PP*np.pi*2*3.0)))[...,None]; P = drape(P,None,d_cape_in,3,.25,hold)          # soft folds that open toward the hem
    mid = P[0]*[0,1,1]; Q = np.concatenate([P[::-1]*[-1,1,1],mid[None],P]); keep = np.ones((2*CM,CN-1),bool); keep[CM-1:CM+1,SLIT:] = False; uv = np.stack([np.concatenate([PP[::-1],0*PP[:1],PP]),np.concatenate([VV[::-1],VV[:1],VV])],-1); return Q, keep, uv
def near_skin(v, w):
    """Cloth that lies right on her shoulders bends exactly like the skin under it, so no shoulder comes through when an arm goes up."""
    k = ss(.050,.022,d_body(q_(np.asarray(v,np.float32))))*ss(1.16,1.28,v[:,1])*ss(.070,.110,np.abs(v[:,0])); return w*(1-k)[:,None]+skin(v)*k[:,None]
def cape_w(v):
    """The middle hangs from the upper back, the sides lie on the shoulders and follow the arms like a wing."""
    v = np.asarray(v,float); w = np.zeros((len(v),len(B)),np.float32); x, h = np.abs(v[:,0]), v[:,1]; arm = ss(.120,.285,x)*ss(.86,1.16,h+.9*np.maximum(x-.20,0)); sh = ss(.050,.130,x)*ss(1.20,1.36,h)*(1-arm)*.75; r = 1-arm-sh; lo = ss(1.30,.95,h); w[:,BI["Spine2"]] = r*(1-.55*lo); w[:,BI["Spine1"]] = r*.35*lo; w[:,BI["Spine"]] = r*.20*lo; l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = arm[m]; w[m,BI[t+"Shoulder"]] = sh[m]
    return near_skin(v,w)
def hood_net():
    t = np.linspace(0,360,49)[:-1]; K = np.array([0,30,60,90,135,180.]); f = lambda *v: Pc(np.r_[K,360-K[-2::-1]],np.r_[v,v[-2::-1]])(t); a = np.radians(t)
    ring = lambda r, h: np.stack([np.sin(a)*f(*r),f(*h),-.018+np.cos(a)*f(*r)],1)
    A = ring((.066,.062,.062,.062,.066,.068),(1.456,1.474,1.487,1.490,1.485,1.474)); I = ring((.069,.072,.080,.088,.096,.098),(1.458,1.474,1.484,1.484,1.470,1.452)); Rm = ring((.074,.084,.100,.112,.134,.134),(1.462,1.482,1.497,1.503,1.504,1.488)); O = ring((.080,.102,.122,.134,.151,.151),(1.461,1.477,1.490,1.493,1.492,1.474))
    M_ = ring((.085,.114,.144,.157,.164,.160),(1.453,1.461,1.466,1.468,1.458,1.426)); D_ = ring((.083,.114,.150,.170,.168,.158),(1.444,1.445,1.448,1.450,1.423,1.382)); E_ = ring((.075,.100,.140,.156,.153,.143),(1.441,1.438,1.442,1.448,1.405,1.358)); F_ = ring((.067,.085,.118,.136,.136,.126),(1.444,1.446,1.450,1.452,1.415,1.374)); G_ = ring((.065,.068,.080,.092,.092,.088),(1.450,1.460,1.472,1.474,1.465,1.450))
    R = np.stack([A,I,Rm,O,M_,D_,E_,F_,G_],1); m = R.shape[1]; Q = np.empty((len(t),2*m,3)); nx, pv, n2 = np.roll(R,-1,1), np.roll(R,1,1), np.roll(R,-2,1); Q[:,::2] = R; Q[:,1::2] = (9*(R+nx)-(pv+n2))/16                    # rounder outline
    for s in range(3):                                      # never closer to her than the cape under it
        q = Q.reshape(-1,3).astype(np.float32); d = d_cape_in(q)-.0062; i = np.where(d < 0)[0]
        if len(i): g = np.stack([d_cape_in(q[i]+o)-d_cape_in(q[i]-o) for o in np.eye(3,dtype=np.float32)*.003],-1); g /= np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); q[i] -= g*d[i,None]*.9
        Q = q.reshape(Q.shape).astype(float)
    for _ in range(3): Q[:,6:15] = .25*np.roll(Q[:,6:15],1,0)+.5*Q[:,6:15]+.25*np.roll(Q[:,6:15],-1,0)          # one soft line all the way round
    rad, low = np.hypot(Q[...,0],Q[...,2]+.018), np.r_[9:2*m]
    for i in range(len(t)):                                 # the lining lies on top of the underside, also where a shoulder pushes that up
        o = np.argsort(rad[i,low]); base = np.interp(rad[i],rad[i,low][o],np.maximum.accumulate(Q[i,low,1][o][::-1])[::-1]); up = np.r_[0:7,2*m-1]; Q[i,up,1] = np.maximum(Q[i,up,1],base[up]+np.where(rad[i,up] < rad[i,low].max()-.004,.007,-1.))
    k = np.arange(2*m+1)/(2*m); return Q, np.stack(np.meshgrid(np.arange(len(t)+1)/len(t),(k+.03)%1.0001,indexing="ij"),-1)
def hood_w(v): v = np.asarray(v,float); w = np.zeros((len(v),len(B)),np.float32); x = np.abs(v[:,0]); s = ss(.055,.150,x)*.55; n = ss(1.475,1.525,v[:,1])*(1-s)*.35; w[:,BI["Neck"]] = n; w[:,BI["Spine2"]] = 1-s-n; l = v[:,0] >= 0; w[l,BI["LeftShoulder"]] = s[l]; w[~l,BI["RightShoulder"]] = s[~l]; return near_skin(v,w)
def cape():
    P, keep, uvc = cape_net()
    pan = lambda q: .0060+.0040*ss(1.150,1.185,q[...,1]); x, h = np.linspace(-.116,.116,15), np.linspace(1.44,1.126,18); Xb, Yb = np.meshgrid(x,h,indexing="ij"); g = np.stack([Xb,Yb,0*Yb-.30],-1).astype(np.float32)
    hit = np.zeros(Xb.shape,bool)
    for z in np.arange(-.300,-.040,.0020): c = g.copy(); c[...,2] = z; e = (d_tunic(q_(c))-pan(c) < 0)&~hit; g[...,2][e] = z-.0020; hit |= e          # the plain back panel lies against the harness: the first touch coming from behind
    g[...,2][~hit] = g[...,2][hit].max()
    g = drape(g.astype(float),None,lambda q: d_tunic(q_(q))-pan(q),30,.5,np.pad(np.zeros((13,16)),1,constant_values=.9)); bu = np.stack([np.full(Xb.shape,.31),np.full(Xb.shape,.06)],-1); v, t, u, n = sheet(g,.0030,None,bu,(.75,0),(.31,.06)); add("Cape_Back",v,t,u,noarm(v),"Cape",.0026,True,n); Q, uv = hood_net(); cx = P.reshape(-1,3)
    for i in range(len(Q)):                                 # its lower edge rests on the cape all the way round
        for j in (9,10,11,12):
            a = np.hypot(cx[:,0]-Q[i,j,0],cx[:,2]-Q[i,j,2]); m = (a < .024)&(cx[:,1] > Q[i,j,1]-.045)&(np.abs(Q[i,j,0]) > .080)&(Q[i,j,2] > -.125)
            if m.any(): Q[i,j,1] = min(Q[i,j,1],np.average(cx[m,1],weights=1/(a[m]+.004))+(.0005 if j != 9 else .008))
    from scipy.spatial import cKDTree; cn = np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)).reshape(-1,3); cn /= np.maximum(np.linalg.norm(cn,axis=1,keepdims=True),1e-9); cn *= np.sign((cn*(cx-[0,1.25,-.018])).sum(1,keepdims=True)); KT = cKDTree(cx)
    for _ in range(8):                                      # and it stays outside of the cape itself, in one soft line
        q = Q[:,4:15].reshape(-1,3); d, k = KT.query(q,4); h = ((q[:,None]-cx[k])*cn[k]).sum(2).min(1); m = (d[:,0] < .045)&(h < .0075)&(h > -.04); q[m] += cn[k[m,0]]*(.0075-h[m])[:,None]; Q[:,4:15] = q.reshape(len(Q),11,3); Q[:,4:15] = .15*np.roll(Q[:,4:15],1,0)+.7*Q[:,4:15]+.15*np.roll(Q[:,4:15],-1,0)
    map_tubes(P,Q,g); rim, turn = np.hypot(Q[:,4,0],Q[:,4,2]+.018), lambda q: np.hypot(q[:,0],q[:,2]+.018)
    for j in range(4): k = np.minimum(1,(rim-.0055*(4-j)-.002)/np.maximum(turn(Q[:,j]),1e-6)); Q[:,j,0] *= k; Q[:,j,2] = (Q[:,j,2]+.018)*k-.018; Q[:,j,1] = np.minimum(Q[:,j,1],Q[:,4,1]-.0015*(4-j))          # the lining stays inside the rim
    v, t, u, n = sheet(P,.0036,keep,uvc,(1.06,0),(.985,.5)); u[:,0] = np.where(u[:,0] > 1.05,1.06+(u[:,0]-1.06)*.17,u[:,0]); h_ = len(v)//2; w_ = cape_w((v[:h_]+v[h_:])/2) if len(v) == 2*h_ and np.linalg.norm(v[:h_]-v[h_:],axis=1).max() < .02 else None; assert w_ is not None; add("Cape_D0",v,t,u,np.concatenate([w_,w_]),"Cape",.0030,True,n); hard("Cape_Hood",*loop_mesh(Q,True,uv),hood_w,"Hood"); PARTS[-1]["smooth"] = True
    p = np.array([0,1.456,Q[0,:,2].max()+.002]); ax = rx(-.32); W_ = at_(p); hard("Cape_Clasp",*tube([(*(p-ax[:,2]*.006),.0232,.0232),(*(p+ax[:,2]*.003),.0232,.0232),(*(p+ax[:,2]*.0075),.0190,.0190)],14,side=ax[:,0]),W_,"Brass",.0022); hard("Cape_Clasp_Center",*tube([(*(p+ax[:,2]*.004),.0150,.0150),(*(p+ax[:,2]*.0095),.0135,.0135),(*(p+ax[:,2]*.0125),.0060,.0060)],10,side=ax[:,0]),W_,"Brass",.0010)
def map_tubes(P, Q, G):
    """Two map tubes in a leather holder. Slid in along the back until they touch the cape, and the hood gives way under them."""
    R_ = .0325; d = unit_((.56,1.,-.20)); s = unit_(np.cross(d,(0,0,-1.))); s = s*np.sign(s[0]); o = np.cross(d,s); o = o*np.sign(-o[2]); L = .218; X = P.reshape(-1,3); X = np.concatenate([X[d_cape_in(X.astype(np.float32)) < .012],G.reshape(-1,3)]); C_ = []          # they rest on what lies close to her: the shoulders and the back panel. Loose cloth gives way
    def near(c, r, a, b): q = X-c; h = q@d; return (np.linalg.norm(q-h[:,None]*d,axis=1)-r)[(h > a)&(h < b)].min()
    for k, c in enumerate((np.array([.062,1.328,-.45]),np.array([.132,1.295,-.45]))):
        for _ in range(80): c = c-o*np.clip(near(c,R_,-L-.01,L+.01)-.0040,-.01,.05)*.6
        C_.append(c)
    m = max(((c-C_[0])@o for c in C_)); C_[1] = C_[0]+s*(2*R_+.0040)+d*((C_[1]-C_[0])@d)+o*m; C_[0] = C_[0]+o*m; W_ = bone_w("Spine2"); ax = np.stack([s,d,o],1)
    for _ in range(3):                                      # the soft hood is pressed flat where a tube lies on it
        for c in C_: q = Q-c; h = q@d; e = q-h[...,None]*d; l = np.linalg.norm(e,axis=2); a = e@s; w = np.sqrt(np.maximum((R_+.0016)**2-a**2,0)); m = (np.abs(h) < L+.03)&(np.abs(a) < R_+.0016)&(e@o < w)&(e@o > -w); Q[m] += (o*(-(w+e@o))[...,None])[m]
    for _ in range(4):
        for c in C_: q = P-c; h = q@d; e = q-h[...,None]*d; a = e@s; w = np.sqrt(np.maximum((R_+.0060)**2-a**2,0)); m = (np.abs(h) < L+.02)&(np.abs(a) < R_+.0060)&(e@o < w); P[m] += (o*(-(w+e@o))[...,None])[m]*(e@o > -w)[m][:,None]
        P[1:-1,1:-1] += .22*(P[2:,1:-1]+P[:-2,1:-1]+P[1:-1,2:]+P[1:-1,:-2]-4*P[1:-1,1:-1])*(np.linalg.norm((P[1:-1,1:-1]-C_[0]),axis=2) < .30)[...,None]*.5          # the cloth around them follows softly
    for k, c in enumerate(C_):
        n = f"Map_Tube_{k+1}"; hard(n,*tube([(*(c-d*L),R_*.95,R_*.95),(*(c+d*L),R_*.95,R_*.95)],14,side=s),W_,"Tube"); hard(n+"_Cap_Top",*tube([(*(c+d*(L-.014)),R_+.0024,R_+.0024),(*(c+d*(L+.010)),R_+.0024,R_+.0024),(*(c+d*(L+.012)),R_-.005,R_-.005)],14,side=s),W_,"Brass",.0020); hard(n+"_Cap_Low",*tube([(*(c-d*(L+.013)),R_*.62,R_*.62),(*(c-d*(L+.006)),R_*.96,R_*.96),(*(c-d*(L-.030)),R_+.0020,R_+.0020)],14,side=s),W_,"Leather",.0020)
    mid = (C_[0]+C_[1])/2; half = abs((C_[1]-C_[0])@s)/2
    for i, (h, w) in enumerate(((-.020,.021),(-.100,.021))):                          # two leather bands hold both tubes
        a = (np.arange(20)+.5)/20*2*np.pi; r = R_+.0034; prof = np.stack([np.cos(a)*r+np.sign(np.cos(a))*half,np.sin(a)*r],1); rows = [mid+d*(h+z)+np.outer(prof[:,0]*g,s)+np.outer(prof[:,1]*g,o) for z, g in ((-w,.93),(-w,1.),(w,1.),(w,.93))]; hard(f"Map_Band_{i+1}",*loop_mesh(rows),W_,"Leather",.0024)
        p = mid-s*half+d*h+o*(r+.0030)+(s*.012 if i == 0 else 0); f, pin = frame_buckle(p,ax,.042,.040); hard(f"Map_Band_{i+1}_Buckle",*f,W_,"Brass",.0014); hard(f"Map_Band_{i+1}_Buckle_Pin",*pin,W_,"Brass",.0008)
    X = np.concatenate([P.reshape(-1,3),G.reshape(-1,3)]); tx = np.linspace(.030,-.108,12); w = .0155*np.r_[np.ones(10),.86,.30]; net = np.empty((12,3,3))          # the loose end of the lower band crosses her back
    for i, x in enumerate(tx):
        for k in range(3): h = 1.312+.10*(.03-x)+(k-1)*w[i]; m = (np.abs(X[:,0]-x) < .030)&(np.abs(X[:,1]-h) < .035); net[i,k] = x,h,X[m,2].min()-.0050
    net[:,:,2] = net[:,:,2].min(1)[:,None]; [net[1:-1,:,2].__iadd__((net[2:,:,2]+net[:-2,:,2]-2*net[1:-1,:,2])*.25) for _ in range(6)]; v, t, u, n = sheet(net,.0036,None,np.stack([net[...,0],net[...,1]],-1)); add("Map_Band_Tail",v,t,u,W_(v),"Leather",.0020,False)
    return C_
def sole(n, s, boot, a):
    """A flat sole with a clean edge, cut from the outline of the boot just above it, with a tread under the ball of the foot and a separate heel block."""
    c = a[[0,2]]+np.array([.005,.055]); t = np.arange(40)/40*2*np.pi; d = np.stack([np.sin(t),np.cos(t)],1); R_ = np.arange(.01,.22,.001); X = c+d[:,None]*R_[:,None]; Q_ = lambda h: np.where(X[...,0] < .012,1.,boot(np.stack([X[...,0],np.full(X.shape[:2],h),X[...,1]],-1).astype(np.float32))); f = np.min([Q_(h) for h in (.022,.030,.038)],0); e = np.array([R_[max(np.argmax(q > 0)-1,0)] for q in f])
    for _ in range(3): e = .25*np.roll(e,1)+.5*e+.25*np.roll(e,-1)
    o = c+d*(e+.0035)[:,None]; V_ = []; F_ = []; U_ = []; k = 0; m = np.array([s,1,1.])
    for lo, hi, z0, z1 in ((.0085,.0230,-9,9),(0,.0100,a[2]+.052,9),(0,.0100,-9,a[2]+.012)):          # the sole itself, the tread, the heel
        q = np.stack([o[:,0],np.clip(o[:,1],z0,z1)],1); v, f, u = loop_mesh([np.stack([(c+(q-c)*g)[:,0],np.full(40,h),np.clip((c+(q-c)*g)[:,1],z0,z1)],1)*m for h, g in ((lo,.985),(lo+.002,1.),(hi-.002,1.),(hi,.985))])
        w = v[f]; f, u = (f,u) if np.einsum("ij,ij->i",w[:,0]-v.mean(0),np.cross(w[:,1]-v.mean(0),w[:,2]-v.mean(0))).sum() > 0 else (f[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2)); V_.append(v); F_.append(f+k); U_.append(u); k += len(v)
    v = np.concatenate(V_); add(f"Boot_{n}_Sole",v,np.concatenate(F_),np.concatenate(U_),noarm(v),"Sole",.0022,False)
# ---------------------------------------------------------------- the outfit
def outfit():
    # sleeveless tunic with a high collar and a split hem
    arm_ = Pc([1.24,1.30,1.35,1.385,1.41,1.44,1.47,1.50,1.56],[.30,.200,.140,.115,.106,.1045,.110,.122,.135]); hole = lambda P: absx(P)-arm_(np.clip(Y_(P),1.24,1.56)).astype(np.float32); hem = .976; slit = lambda P: .0032+.10*np.maximum(1.045-Y_(P),0)-np.abs(X_(P)-.086)+np.where((Z_(P) > .0)&(Y_(P) < 1.050),0,-1.)
    ck = lambda P: cone(P,V(0,1.440,-.018),V(0,1.535,-.016),.0660,.0560); ts = both(d_tunic); tun = lambda P: np.maximum(np.maximum(np.maximum(ts(P),np.maximum(np.minimum(Y_(P)-1.462,.0004-ck(P)),Y_(P)-1.520)),np.maximum(np.maximum(hem-Y_(P),np.where(Y_(P) > 1.45,.050-np.hypot(X_(P),Z_(P)+.017),-1.)),hole(P))),slit(P)); sm_part("Shirt_D0",tun,(-.25,.80,-.20),(.25,1.47,.21),.0036,10500,"Tunic",W=noarm,sided=True,nfix=lambda v, n: n)
    sm_part("Shirt_Collar",lambda P: np.maximum(np.maximum(ck(P)-.0050,-(ck(P)+.0012)),np.maximum(np.maximum(1.4300-Y_(P),Y_(P)-1.527-.16*np.maximum(-Z_(P)-.02,0)),np.maximum(.0016+.30*np.maximum(Y_(P)-1.490,0)-np.where(Z_(P) > 0,absx(P),1.),-.0022-d_tunic(P)))),(0,1.33,-.12),(.10,1.50,.08),.0021,3400,"Collar",W=noarm,ol=.0018,nfix=lambda v, n: n)
    # trousers with stitched knee panels
    pants_part("Pants_D0",PA,(0,.27,-.20),(.26,1.00,.17),11500); swap_back("Pants_D0",.60); hold_seat()
    for s, n in ((1,"L"),(-1,"R")): one(f"Pants_Knee_{n}",lambda P: np.maximum(np.maximum(PB(P)-.0030,-(PB(P)+.0040)),np.maximum(np.hypot((X_(P)-KNEE)/.040,(Y_(P)-.606)/.058)-1,.012-Z_(P))*.03),s,(.02,.30,-.02),(.22,.66,.12),.0036,900,"Knee",W=noarm,ol=.0020)
    # sash and belt with its buckle, pouches and compass
    sm_part("Belt_Sash",round_shell(ts,.0040,.0030,lambda P: np.abs(Y_(P)-BELT+.004)-.0440),(0,.90,-.22),(.26,1.16,.17),.0042,2400,"Sash",W=noarm); bl = lambda P: np.abs(Y_(P)-BELT)-.0255; sm_part("Belt",round_shell(ts,.0092,.0010,bl),(0,.90,-.22),(.26,1.16,.17),.0034,3000,"Leather",W=noarm,nfix=lambda v, n: n)
    p, ax = on((0,BELT,.16),.0165,ts); ax = np.eye(3); f, pin = frame_buckle(p,ax,.074,.068,.0062); hard("Belt_Buckle",*f,at_(p),"Brass",.0020); hard("Belt_Buckle_Pin",*pin,at_(p),"Brass",.0012)
    low = lambda P: np.minimum(ts(P),both(PB)(P)-.0060)
    for i, s in enumerate((1,-1)):
        p, ax = on((s*(.141 if s > 0 else .152),1.012,.108),.034,low); ax = ax.copy(); W_ = at_(p); n = f"Pouch_{i+1:02d}"; h = .128; hard(n,*pad(p-ax[:,1]*.012,(.106,h,.064),ax,((-.5,.80),(-.40,.98),(.0,1.),(.36,.92),(.42,.86))),W_,"Leather"); hard(n+"_Flap",*pad(p+ax[:,1]*.034+ax[:,2]*.002,(.118,.074,.078),ax,((-.5,.84),(-.40,.97),(.30,1.),(.5,.80))),W_,"Leather"); q = p+ax[:,1]*.012+ax[:,2]*.0400; hard(n+"_Stud",*tube([(*(q-ax[:,2]*.004),.0090,.0090),(*(q+ax[:,2]*.002),.0085,.0085),(*(q+ax[:,2]*.0045),.0040,.0040)],8,side=ax[:,0]),W_,"Brass",.0012)
        for k in (-1,1): hard(f"{n}_Rib_{'A' if k < 0 else 'B'}",*pad(p-ax[:,1]*.038+ax[:,0]*k*.024+ax[:,2]*.0312,(.0080,.052,.0060),ax),W_,"LeatherDk",.0008)
        q, a2 = on((s*.136,BELT,.080),.0105,ts); r = p+ax[:,1]*.062-ax[:,2]*.022; c = (q+r)/2; b = np.stack([a2[:,0],unit_(q-r),np.cross(a2[:,0],unit_(q-r))],1); hard(n+"_Loop",*pad(c,(.034,np.linalg.norm(q-r)+.050,.0085),b),W_,"LeatherDk",.0016)
    p, ax = on((-.071,1.015,.15),.0270,low); W_ = at_(p); hard("Belt_Compass",*tube([(*(p-ax[:,2]*.0090),.0420,.0420),(*(p-ax[:,2]*.0060),.0462,.0462),(*(p+ax[:,2]*.0050),.0462,.0462),(*(p+ax[:,2]*.0080),.0425,.0425)],18,side=ax[:,0]),W_,"Brass",.0022)
    e = np.linspace(0,2*np.pi,21)[:-1]; rim_ = np.stack([np.cos(e),np.sin(e)],1); dr = [p+ax[:,2]*z+(rim_*r)@ax[:,:2].T for z, r in ((.0070,.0380),(.0100,.0380))]; dv, dt, _ = loop_mesh(dr); du = np.stack([(dv-p)@ax[:,0],(dv-p)@ax[:,1]],1)[dt.reshape(-1)]*.97; hard("Belt_Compass_Card",dv,dt,du,W_,"Dial",.0012)
    c = p+ax[:,1]*.0550; hard("Belt_Compass_Ring",*tube([(*(c+(ax[:,0]*np.cos(b)+ax[:,1]*np.sin(b))*.0110),.0032,.0032) for b in np.linspace(0,2*np.pi,11)],5,side=ax[:,2]),W_,"Brass",.0012); q, a2 = on((-.071,BELT-.012,.15),.0125,ts); r = c+ax[:,1]*.008; b = np.stack([a2[:,0],unit_(q-r),np.cross(a2[:,0],unit_(q-r))],1); hard("Belt_Compass_Strap",*boxm((q+r)/2,(.0140,np.linalg.norm(q-r)+.016,.0070),b),W_,"Brass",.0014)
    # harness: two straps over the shoulders that cross in front, and a band round the ribs
    seg = lambda P, a, b, w: (lambda q, d_: np.linalg.norm(q-np.clip((q@d_)/(d_@d_),0,1)[...,None]*d_,axis=-1)-w)(np.stack([X_(P)-a[0],Y_(P)-a[1]],-1),np.array([b[0]-a[0],b[1]-a[1]])); fr = lambda P: .012-Z_(P); bk_ = lambda P: Z_(P)-.012; sx = .070; RIB = 1.226; cr0 = (-.082,1.225); w_s = .0165
    st, _ = on((.092,RIB,.10),.0072,ts)
    def strap(P):
        f = np.minimum(np.minimum(seg(P,(.078,1.432),cr0,w_s),seg(P,cr0,(-.122,1.165),w_s)),np.minimum(seg(P,(-.088,1.440),(-.083,1.300),w_s*.92),seg(P,(-.083,1.300),(-.064,1.120),w_s*.62))); b = np.minimum(seg(P,(.074,1.440),(-.010,1.270),w_s),seg(P,(-.074,1.440),(.010,1.270),w_s)); top = np.maximum(np.minimum(np.abs(X_(P)-.078),np.abs(X_(P)+.082))-w_s,1.425-Y_(P)); r = np.maximum(np.abs(Y_(P)-RIB)-.0205,np.where((X_(P) < st[0]-.012)&(X_(P) > -.100)&(Z_(P) > 0),.01,-1.)); return np.minimum(np.minimum(np.maximum(f,fr(P)),np.maximum(b,bk_(P))),np.minimum(top,r))
    sm_part("Harness_D0",round_shell(ts,.0066,.0036,strap),(-.25,.98,-.19),(.25,1.47,.22),.0030,9000,"Leather",W=noarm,sided=True,ol=.0020,nfix=lambda v, n: n); ang = lambda a, b: math.atan2(b[0]-a[0],b[1]-a[1])
    for i, (x, h, tilt, w, k) in enumerate(((.055,1.4080,-ang(cr0,(.078,1.432)),.046,.92),(-.0870,1.3780,-ang((-.083,1.300),(-.088,1.440)),.044,1.35),(-.0700,1.2330,-ang(cr0,(.078,1.432)),.044,1.0))): p, ax = on((x,h,.16),.0110,ts); ax = ax@rz(tilt).astype(float); f, pin = frame_buckle(p,ax,w,w*k*.90,.0038); hard(f"Harness_Buckle_{i+1}",*f,at_(p),"Brass",.0014); hard(f"Harness_Buckle_{i+1}_Pin",*pin,at_(p),"Brass",.0008)
    p, ax = on((.092,RIB,.10),.0072,ts); hard("Harness_Stud",*tube([(*(p-ax[:,2]*.003),.0065,.0065),(*(p+ax[:,2]*.003),.0045,.0045)],8,side=ax[:,0]),at_(p),"Brass",.0010)
    cape()
    # knee boots with a folded cuff
    a = J["Foot"]; ft = lambda P: sm(path(P,[(a+V(0,-.006,-.022),.0420),(a+V(.002,-.034,.030),.0430),(a+V(.008,-.050,.100),.0330)],.034),ell(P,a+V(.010,-.054,.138),V(.0500,.0300,.0680)),.020); top_ = .412
    slouch = lambda P: .0068*np.exp(-((Y_(P)-.165)/.036)**2)*np.sin((Y_(P)+.16*Z_(P))*128)                                                    # two or three soft folds above the ankle
    lg2 = lambda P: path(P,[(a+V(0,.01,-.004),.0410),(lc(.090),.0430),(lc(.122),.0430),(lc(.147),.0470),(lc(.171),.0545),(lc(.250),.0645)],.03); bt = lambda P: sm(sm(ft(P),lg2(P),.036),d_leg(P)-.0050,.014)-slouch(P); b = lambda P: np.maximum(np.maximum(sm(bt(P),PB(P)-.0035,.012),Y_(P)-top_),.018-Y_(P)); dip = lambda P: .022*np.exp(-((X_(P)-lc(.21)[0]-.006)/.022)**2)*(Z_(P) > lc(.21)[2])
    cu = lambda P: np.minimum(lg2(P),PB(P)-.0010)-.0030-.09*np.maximum(.440-Y_(P),0)
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",b,s,(.02,0,-.14),(.28,top_+.02,.25),.0044,2800,"Boot",W=noarm); sole(n,s,b,a)
        one(f"Boot_{n}_Cuff",lambda P: np.maximum(np.maximum(cu(P)-.0070,-cu(P)),np.maximum(.350-dip(P)-Y_(P),Y_(P)-.441+dip(P))),s,(.02,.26,-.14),(.28,.46,.16),.0044,1400,"Cuff",W=noarm)
        # arm wraps and fingerless gloves
        wr = lambda P: d_arm(P)-.0044-.0026*((((al(P)+.16*Z_(P))/.034)%1)); one(f"Wrap_{n}_D0",lambda P: np.maximum(np.maximum(wr(P),-(d_arm(P)-.0006)),np.maximum(al(P)+.030,-.200-al(P))),s,(.20,.90,-.12),(.52,1.30,.12),.0032,3600,"Wrap",W=skin_arm,ol=.0022,uv=lambda v: np.stack([v[:,2],al(v)],1))
        one(f"Glove_{n}_D0",lambda P: np.maximum(np.maximum(gl(P)-.0036,-(gl(P)-.0002)),np.maximum(-.040-al(P),al(P)-.0880)),s,(.30,.74,-.13),(.68,1.18,.15),.0026,5200,"Glove",W=glove_w,ol=.0018,nfix=lambda v, n: n)
        cf = lambda P: gl(P)-.0062; one(f"Glove_{n}_Cuff",lambda P: np.maximum(np.maximum(cf(P),-(cf(P)+.0052)),np.abs(al(P)+.036)-.0120),s,(.26,.86,-.13),(.60,1.24,.13),.0034,900,"Glove",W=skin_arm,smooth=False,ol=.0022)
        for k in (-1,1): c = HD-d2*.036; out_ = unit_(np.array([.75,.60,.25])-d2*np.dot([.75,.60,.25],d2)); sd = unit_(np.cross(d2,out_)); p, ax = on(c+out_*.05+sd*k*.011,.0066,d_arm); m = np.array([s,1,1.]); hard(f"Glove_{n}_Stud_{'A' if k < 0 else 'B'}",*tube([(*((p-ax[:,2]*.002)*m),.0044,.0044),(*((p+ax[:,2]*.002)*m),.0032,.0032)],7),bone_w("LeftForeArm" if s > 0 else "RightForeArm"),"Brass",.0008)
# ---------------------------------------------------------------- hair, ears, antennae
def L3(*k): return HR.spline([np.array(p,float) for p in k],11)
LINES = json.load(open(pathlib.Path(__file__).resolve().parent/"hair_lines.json")); PROFILE = np.array(LINES["profile"]); PTOP = float(PROFILE[-1,0])          # traced from her hair sheet: the outline of the hair per height (half width, back, front), and two edges for every lock
def around(az, h, k=0.):
    """A point on the outline of the drawn hair. az: 0 face, 90 her left, 180 back. h: height in head units. k: how far inside. Half widths, back and front were measured from the drawing."""
    a = np.radians(az); w, b, f = (np.interp(h,PROFILE[:,0],PROFILE[:,i]) for i in (1,2,3)); c = np.cos(a); r = np.where(c > 0,f+.024,-b-.024); w, r = np.maximum(w-k,.001), np.maximum(r-k,.001); return np.stack([np.sin(a)*w,np.broadcast_to(h,np.shape(a)),-.024+c*r],-1)
EYE = np.array([0,1.690,-.024])                            # the point all locks are pushed away from
def level(P): w, b, f = (np.interp(P[...,1],PROFILE[:,0],PROFILE[:,i]) for i in (1,2,3)); z = P[...,2]+.024; return np.hypot(P[...,0]/w,z/np.where(z > 0,f+.024,-b-.024))-1+100*np.maximum(P[...,1]-PTOP,0)
def onto(P):
    """Moves points onto the outline, straight away from the middle of the head. Returns the points and that direction."""
    D = P-EYE; D = D/np.maximum(np.linalg.norm(D,axis=-1,keepdims=True),1e-9); lo, hi = np.zeros(D.shape[:-1]), np.full(D.shape[:-1],.25)
    for _ in range(26): m = (lo+hi)/2; g = level(EYE+D*m[...,None]) > 0; hi = np.where(g,m,hi); lo = np.where(g,lo,m)
    return EYE+D*lo[...,None], D
AZ_ = np.linspace(0,360,1441)
def seen(view, u, h, z=0.):
    """view: her turn in degrees. 999: (u, h, z) is a point in space. The point of the outline that is seen at (u, h) in one drawn view, plus what reaches out past the outline."""
    if view == 999: q = np.array([u,h,z],float); K = onto(q[None])[0][0]; e = q-K; return K, (e if np.linalg.norm(e) > .0015 else e*0)
    c, t = 0., math.radians(view); r = np.array([math.cos(t),0,math.sin(t)]); d = np.array([-math.sin(t),0,math.cos(t)]); K = around(AZ_,h); U = K@r; ok = (K-EYE)@d >= -1e-6; u = u-c; i = np.where(ok)[0][np.argmin(np.abs(U[ok]-u))]; e = u-U[i] if h < 1.79 else 0.; return K[i], (r*e if abs(e) > .0015 else r*0)
def leaf(A, B_, up=0., lift=0., t=.010, n=16, m=6, side=0., back=0., deep=0., end=None, tilt=0., bend=.62, dip=0., flame=0, fat=0.):
    """One long lock between two traced edges. side: how far the end swings out sideways. back: how far it lies back toward the ear. A, B_: (view, across, height) from the root to the shared tip. up: which layer it lies in. lift: how far the end swings away from the head. deep: how far it is filled toward the head near the root. end: the point its tip swings out and up to, full width until close to the tip. tilt: like a roof tile, one edge higher than the other. bend: where the swing begins. dip: how much deeper the root half lies, under the locks above it. flame: one width curve like a long flame, widest at 38 % and then evenly down to nothing. 2: the traced width, only the end runs out evenly. fat: how round the swinging end is, as a share of its width, so a tip looks full from every side. Lens shaped with a sharp edge, closed."""
    def curve(K): Q = [seen(*k) for k in K]; return HR.spline([q[0] for q in Q],n), HR.spline([q[1] for q in Q],n)
    (a, ea), (b, eb) = curve(A), curve(B_); n = int(np.clip(round(float(np.linalg.norm(np.diff((a+b)/2,axis=0),axis=1).sum())/.0125),11,n)); (a, ea), (b, eb) = curve(A), curve(B_); s = np.linspace(0,1,n+1); V, F, U = [], [], []; k = np.linspace(0,1,m+1); bow = np.clip(1-(2*k-1)**2,0,1); fade = np.minimum(1,.45+s*3)*np.minimum(1,(1-s)*3.2+.05)
    def row(i, off): Q = row_(i,off); r2 = Q[:,0]**2+(Q[:,2]+.030)**2; g = PTOP-.0030-1.9*r2-Q[:,1]; Q[:,1] += g*.72*(1-ss(.040,.090,np.sqrt(r2)))*(1-ss(.020,.045,np.abs(g))); return Q          # the crown is one round line
    def row_(i, off): c = a[i]*(1-k[:,None])+b[i]*k[:,None]; e = ea[i]*(1-k[:,None])+eb[i]*k[:,None]; P, D = onto(c); q = max((s[i]-.45)/.55,0)**2.2; return P+e+D*(up+lift*q+off)[:,None]+np.array([side*q,-.20*abs(side)*q,-back*ss(.15,.75,s[i])])+D*(tilt*(.5-k)*np.minimum(1,(1-s[i])*3))[:,None]-D*(.0040*(1-ss(0,.12,s[i]))+dip*(1-ss(.38,.66,s[i])))
    outer = [row(i,t*fade[i]*bow**.60-.0035) for i in range(n)]; inner = [row(i,-(.30*t*fade[i]+deep*(1-ss(.50,.90,s[i])))*bow-.0035) for i in range(n)]; tip = row(n,0*k-.0035).mean(0); ii = [2*m//3,m//3]; W = m+1+len(ii)          # the side toward the head needs two points only
    if end is not None:                                    # the last third swings out: its middle line follows a curve that leaves the head outward and a little up
        i0 = int(bend*n); C0, C1 = (np.r_[outer[j][:1],outer[j][-1:]].mean(0) for j in (i0-2,i0)); T0 = (C1-C0)/np.linalg.norm(C1-C0); end = np.array(end); L_ = np.linalg.norm(end-C1); D1 = (end-EYE)*[1,0,1]; D1 = D1/np.linalg.norm(D1)+T0*[.75,.38,.75]+[0,.16,0]; D1 /= np.linalg.norm(D1); P1, P2 = C1+T0*L_*.46, end-D1*L_*.40; base = [outer[i0], inner[i0]]; wd = base[0][0]-base[0][-1]; nn = np.cross(T0,wd); nn /= np.linalg.norm(nn); nn *= np.sign(nn@(base[0].mean(0)-EYE)); puff = fat*np.linalg.norm(wd)*.5*(bow[:,None]**.7)*nn
        for j in range(i0+1,n): q = (j-i0)/(n-i0); C = (1-q)**3*C1+3*q*(1-q)**2*P1+3*q*q*(1-q)*P2+q**3*end; T = (1-q)**2*(P1-C1)+2*q*(1-q)*(P2-P1)+q*q*(end-P2); T /= np.linalg.norm(T); x = np.cross(T0,T); c = T0@T; R = np.eye(3)+(X_ := np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]))+X_@X_/(1+c); g = 1 if flame else 1-q**1.8; up_ = ss(-.15,.40,q); outer[j], inner[j] = (C+((b_+sg*puff*up_-C1)*g)@R.T for b_, sg in zip(base,(1.,-1.)))
        tip = end
    if flame:
        w_ = np.array([np.linalg.norm(o[0]-o[-1]) for o in outer]); top = np.percentile(w_[:n//2],85)
        for j in range(n): f = (.62+.38*ss(0,.38,s[j])) if s[j] < .38 else 1-((s[j]-.38)/.62)**1.18; f = min(1,((1-s[j])/.34)**.75) if flame == 2 else np.clip(top*f/max(w_[j],1e-6),0,1.45); C = (outer[j][0]+outer[j][-1])/2; outer[j], inner[j] = C+(outer[j]-C)*f, C+(inner[j]-C)*f
    V = np.concatenate([np.concatenate([o,q[ii]]) for o, q in zip(outer,inner)]+[[tip]]); ku = np.r_[.05+.64*k,.90,.84]
    for i in range(n-1):
        for j in range(W): p, q, r, o = i*W+j, i*W+(j+1)%W, (i+1)*W+(j+1)%W, (i+1)*W+j; u0, u1 = ku[j], ku[(j+1)%W]; F += [(p,q,r),(p,r,o)]; U += [(u0,s[i]),(u1,s[i]),(u1,s[i+1]),(u0,s[i]),(u1,s[i+1]),(u0,s[i+1])]
    e = (n-1)*W
    for j in range(W): F.append((e+j,e+(j+1)%W,W*n)); U += [(ku[j],s[n-1]),(ku[(j+1)%W],s[n-1]),((ku[j]+ku[(j+1)%W])/2,1)]
    for j in range(1,W-1): F.append((0,j+1,j)); U += [(ku[0],0),(ku[j+1],0),(ku[j],0)]
    F = np.array(F); U = np.array(U)
    if np.einsum('ij,ij->i',V[F[:,0]]-V.mean(0),np.cross(V[F[:,1]]-V.mean(0),V[F[:,2]]-V.mean(0))).sum() < 0: F = F[:,::-1]; U = U.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    return V, F, U
def scout_hair():
    """A short layered bob. Every lock is cut out of the lock map of her hair sheet: bangs, face locks, a top layer from the parting, a middle layer and a darker nape layer, each a closed piece of its own."""
    h = HR.Hair(dict(HR.STYLES["bob"],volume=1.0,mess=0),7); h.color = []
    for L in LINES["locks"]: h.out.append((L["name"],*leaf([tuple(q) for q in L["A"]],[tuple(q) for q in L["B"]],n=20,m=6,**{k: v for k, v in L.items() if k in ("up","lift","t","side","back","deep","end","tilt","bend","dip","flame","fat")}))); h.color.append((L["color"],L["tone"]))
    return h
def antenna(pts, n=13, stem=.32):
    """A moth antenna as drawn: a smooth thin stem that opens into a slim feather with a few soft barbs. Its brown edge is painted."""
    from kit import cr
    C = cr(pts,n); m = len(C)-1; s = np.linspace(0,1,m+1); W = np.maximum(C[:,3],.0008); C = C[:,:3]; T_ = np.gradient(C,axis=0); T_ /= np.linalg.norm(T_,axis=1,keepdims=True); S_ = np.cross(np.array([[0,.30,.95]]),T_); S_ /= np.linalg.norm(S_,axis=1,keepdims=True); Q = np.cross(T_,S_); th = .0034*(1-.6*s); V_, F_, U = [], [], []
    def at_(p, u): V_.append(p); U.append(u); return len(V_)-1
    top = [at_(C[k]+Q[k]*th[k],(0,s[k])) for k in range(m)]; low = [at_(C[k]-Q[k]*th[k],(0,s[k])) for k in range(m)]; tip = at_(C[m],(0,1)); E = {}
    for g in (1,-1):
        E[g] = nt = [at_(C[k]+S_[k]*g*(W[k] if s[k] <= stem else W[k]*.80),(g,s[k])) for k in range(m)]
        for k in range(m):
            q = s[k] > stem; j = min(k+1,m); e = at_(C[j]+T_[j]*np.linalg.norm(C[j]-C[k])*.10+S_[j]*g*W[j]*1.34 if q and k < m-1 else (C[k]+C[j])/2+S_[k]*g*W[k]*(1 if not q else .5),(g,s[k]+.6/m)); nx, t1, l1 = (nt[k+1],top[k+1],low[k+1]) if k < m-1 else (tip,tip,tip)
            for c0, c1, f in ((top[k],t1,g > 0),(low[k],l1,g < 0)):
                for tr in ((c0,nt[k],e),(c0,e,c1),(e,nx,c1)):
                    if len(set(tr)) == 3: F_.append(tr if f else tr[::-1])
    a, b, c, d = top[0], E[1][0], low[0], E[-1][0]; F_ += [(a,d,b),(c,b,d)]; F_ = np.array(F_); return np.array(V_), F_, np.array(U,float)[F_.reshape(-1)]
LOCK = [(.0760,1.735,.008),(.0815,1.7120,.0020),(.0855,1.688,-.0040),(.0880,1.662,-.0085),(.0875,1.632,-.0090),(.0862,1.603,.0110),(.0850,1.5800,.0270)]
LOCKS = {}                                                 # which color every lock has on the lock map, for the test render
def head_extras():
    W = {"Back_Low":back_w,"Back_Top":back_w,"Nape":back_w,"Side_L":side_w(1),"Side_R":side_w(-1)}; h = scout_hair(); h.put("Side_L",L3(*LOCK),.0118,.0125,wide=.45,sharp=.62,section=HR.FINE); h.put("Side_L",L3((.0885,1.5560,.0410),(.0920,1.5400,.0570),(.0950,1.5180,.0820),(.0920,1.4840,.1060)),.0120,.0110,wide=.35,section=HR.FINE)
    for k, (name, g, V_, F_, U_) in enumerate(h.named()): col, up_ = h.color[k] if k < len(h.color) else ("fff01e",0); LOCKS[name] = col; v = (V_-HC0)*HS+HC; add(name,v,F_,U_,W.get(g,HW)(v),("Hair","HairMid","HairLow")[up_],(.0019,.0017,.0012)[up_],False); PARTS[-1]["smooth"] = True
    b = lambda q, r: (*hp((.0850,q,.0305)),r*HS,r*HS); hard("Hair_Bead",*tube([*[b(1.5685+.0135*math.cos(a),.0135*math.sin(a)) for a in np.linspace(.42,math.pi-.42,9)]],12),side_w(1),"Brass",.0020); PARTS[-1]["smooth"] = True
    def dome(P): Q = (P-HC)/HS+HC0; D = Q-EYE; r = np.linalg.norm(D,axis=-1); L_ = np.broadcast_to(Q,Q.shape); w, b, f = (np.interp(np.minimum(L_[...,1],PTOP-.0005),PROFILE[:,0],PROFILE[:,i]) for i in (1,2,3)); z = L_[...,2]+.024; q = np.hypot(L_[...,0]/w,z/np.where(z > 0,f+.024,-b-.024)); return np.maximum((q-1)*np.minimum(w,.10)*HS+.0270-.0110*ss(1.735,1.785,L_[...,1])-.0095*ss(1.790,1.830,L_[...,1]),(L_[...,1]-PTOP+.0105+1.9*(L_[...,0]**2+(L_[...,2]+.030)**2))*HS).astype(np.float32)
    fn = lambda P: np.maximum(np.maximum(dome(P),-(d_scalp(P)+.010)),np.maximum(np.maximum(hp((0,1.800,0))[1]-np.where(P[...,0] > 0,1.55*np.maximum(P[...,0]-.034,0),1.20*np.maximum(-P[...,0]-.012,0))-1.70*np.maximum(.040-(P[...,2]-HC[2]),0),np.minimum(hp((0,1.786,0))[1]-1.10*np.maximum(np.abs(P[...,0])-.055,0)-1.70*np.maximum(.020-(P[...,2]-HC[2]),0),hp((0,1.712,0))[1])),hp((0,1.606,0))[1])-P[...,1])          # a smooth closed cap under the locks, so no gap shows skin or air
    cut = hp((0,1.690,0))[1]
    for name, f, tris, tex, ol in (("Hair_Cap",lambda P: np.maximum(fn(P),cut-P[...,1]),1300,"Hair",.0013),("Hair_Cap_Low",lambda P: np.maximum(fn(P),P[...,1]-cut+.0005),800,"HairLow",0)): v, t = surface(f,*fit((0,1.40,-.20),(.14,1.80,.15)),.0040,tris); n = grad(dome,v); t = orient(v,t,grad(f,v)); q = (v-HC)/HS+HC0; add(name,v,t,np.stack([np.abs(np.arctan2(q[:,0],q[:,2]+.024))/np.pi*3,.40+.60*np.clip((1.730-q[:,1])/.12,0,1)],1),HW(v),tex,ol,True)
    v, t = solid(d_ear,(.05,1.48,-.08),(.13,1.70,.04),.0016,1300); n = grad(d_ear,v); t = orient(v,t,n)
    for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}_Flesh",v[u],i.reshape(-1,3),np.stack([uh(v[u])[:,2],uh(v[u])[:,1]],1),HW(v[u]),"EarIn",.0014,n=n[u])
    for s, n in ((1,"L"),(-1,"R")): K = [hp((s*x,h_,z)) for x, h_, z, _ in ANTENNA]; pts = [(*k,a[3]*HS) for k, a in zip(K,ANTENNA)]; v, t, u = antenna(pts); u[:,0] *= s; hard(f"Antenna_{n}",v,t,u,chain_w([f"Jiggle_Antenna_{n}",f"Jiggle_Antenna_{n}_2",f"Jiggle_Antenna_{n}_3"],[K[0],K[3],K[5],K[7]],.5),"Antenna",0)
def save(path_, dressed=True, hair=True):
    PARTS.clear(); body_parts(fine=True); P = dict(LOOK); h_ = next(p for p in PARTS if p["name"] == "Head_Flesh"); h_["ol"] = .0010; tidy_head_uv(h_)          # a thin line, so no ring shows round the tip of her nose
    if dressed: outfit()
    if hair: head_extras()
    if dressed and "--nocover" not in sys.argv: gone = [n for n in ("Shirt_D0","Shirt_Collar","Pants_D0","Belt","Belt_Sash","Pouch_01","Pouch_02","Belt_Compass","Harness_D0","Cape_D0","Cape_Back","Cape_Hood","Cape_Clasp","Map_Tube_1","Map_Tube_2","Boot_L_D0","Boot_R_D0","Glove_L_D0","Glove_R_D0","Wrap_L_D0","Wrap_R_D0") if n not in {p["name"] for p in PARTS}]; assert not gone, f"missing: {gone}"
    S_ = spec(P);  used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"label":"SK_Scout","shape":SH,"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"],"fine":True,"locks":LOCKS,"shades":{"EarIn":"skin:peach","Face":"face:peach","Lids":"face:peach","Iris":"face:peach","Skin":"peach","Hair":"lilac","HairLow":"lilac","HairMid":"lilac","Antenna":"lilac","Under":"soft","Tunic":"soft","Collar":"soft","Hood":"soft",**{k: "soft" for k in ("Knee","Leather","LeatherDk","Glove","Boot","Sole","Tube","Brass","Dial")},**{k: "lilac" for k in ("Pants","Cape","Sash","Cuff","Wrap")}}}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    if dressed and "--nocover" not in sys.argv: cover.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    ink_ = ink.weights(PARTS,lining=("Cape_D0","Cape_Back"),folds=("Cape_Hood",),seams=(("Shirt_Collar","Shirt_D0"),)) if dressed else {}
    for i, p in enumerate(PARTS):
        if i in ink_: arr[f"{i}_ink"] = ink_[i]
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; save(a[0] if a else "scout.npz","--bare" not in sys.argv and "--body" not in sys.argv,"--body" not in sys.argv)
    if not any(q in sys.argv for q in ("--bare","--body","--nocover")): import extras; extras.finish(a[0] if a else "scout.npz")          # --bare: body, underwear and hair. --body: body and underwear only
