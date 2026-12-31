"""The tavern brawler: an adult mouse woman of 27, sturdy and cocky. Built to her approved drawings, see references/. Body: brawler.json. Every piece is separate, closed and removable."""
import sys, pathlib; H_ = pathlib.Path(__file__).resolve().parent
import kit; from body import FIT, HS as _hs, hp as _hp
kit.EX, kit.EY = FIT["face"]["eye"][0]*_hs, float(_hp((0,FIT["face"]["eye"][1],0))[1])                                                     # her eyes sit where the drawing has them
from paint import *
import paint as PT, hair as HR, locks as LK, slice_ready, cover, ink, json, os, drawn_face
PT.ex0, PT.ey0 = FIT["face"]["eye"]; PT.FACE_PX, PT.FACE_SS = .0007, 3
SKIN = "f4c2a1"; tone(SKIN,blush="f0a184",light="ffe2c9",shade="cf9a7c"); PT.LIP[:] = [rgb("d58f78"),rgb("f0b096"),rgb("ffd9c4")]
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1; both = lambda f: (lambda P: f(q_(P)))
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012); unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v); step = lambda x, xs, ys: np.interp(x,xs,ys).astype(np.float32)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); bone_w = lambda n: (lambda v: only(n,v))
# ---------------------------------------------------------------- colors and patterns, sampled from the drawing
INK_, ORANGE, ORANGE_D, RIB, NAVY = "4a4044", "de6d3c", "b4522b", "5a4e54", "4d586e"
def weave(b, l, d, amount=.45):
    """Clean flat cloth or leather, as in the drawing. The light and dark tones are only used for soft, wide shading."""
    b, l, d = rgb(b), rgb(l), rgb(d); return lambda X, Y: mixc(full(X,b),l,.10+.10*np.sin(Y*49.1))
C = lambda a, b, c, k=.45: (weave(a,b,c,k),TILE,.004); FINE = lambda f, box, px: (f,box,px,3); line = lambda d, w, on=True: (np.abs(d) < w)&on
EDGE_INK = rgb("241a22")
def edged(f, w=.0024):
    """The same paint with a dark line along the edge of a piece. X is the distance to the edge, below 0 inside, Y whatever the paint wants."""
    def g(X, Y): c = f(X,Y); return mixc(c,EDGE_INK,np.clip((X+w)/.0008+.5,0,1)*.92)
    return g
def along(region, up=lambda v: v[:,1]): return lambda v: np.stack([np.clip(region(np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)),-.0595,.0030),up(v)],1)          # texture place: distance to the edge, and height
EBOX = (.064,.064,-.060,0)
def ribs(X, Y): c = full(X,rgb(RIB)); c = mixc(c,rgb("463c42"),np.clip(1.6-np.abs(((X/.0107)%1)-.5)/.13,0,1)*.85); return mixc(c,EDGE_INK,np.clip((Y+.0022)/.0008+.5,0,1)*.92)          # knitted ribs that run across the band
def top_c(X, Y):
    y_ = Y; c = weave("524548","5c4f52","43383b")(X,Y); c[(y_ > 1.2655)&(y_ < 1.2860)] = rgb("d4682f"); c[(y_ > 1.2530)&(y_ <= 1.2655)] = rgb("f0c050"); s = rgb("3a3034"); c[line(y_-1.2870,.0013)] = s; c[line(y_-1.2520,.0010)] = s; return mixc(c,EDGE_INK,np.clip((X+.0024)/.0008+.5,0,1)*.92)
STITCH = "8fa0b8"; ROWS = (.968,.826,.690,.552,.406,.268)
def pants_c(X, Y):                                         # front on the left half of the picture, back on the right half
    bk = X > .46; X = np.where(bk,X-.92,X); c = weave(NAVY,"56627a","424c60",.2)(X,Y); A = np.abs(X); d = rgb("343c4f"); f = ~bk; st = rgb(STITCH)
    for i, h in enumerate(ROWS):                           # pale woven rows: small blocks, a little lower at the inside of the leg
        yy = Y-h-(.060 if i else .030)*(A-(.13 if i else .10)); m = np.abs(yy) < .0060; b = ((A/.0118)%1 > .20); b2 = ((A/.0118+.5)%1 > .72)&(np.abs(yy) < .0060); c = mixc(c,st,(m&b)*(.62+.28*noise(A/.0118,0*Y,i+3))); c = mixc(c,d,(b2&~b)*.25)
    c[line(X-.004,.0016,f&(Y > .865))] = d; c[line(X-.004-.026*np.sqrt(np.clip((Y-.905)/.05,0,1)),.0014,f&(Y > .905)&(Y < 1.03))] = d          # fly
    r = np.hypot((A-.196)/.080,(Y-1.050)/.085); c[line(r-1,.018,f&(A > .10)&(Y < 1.04))] = d                                                                          # front pockets
    c[line(X,.0016,bk&(Y > .86))] = d
    for e in (0,.0032): q = np.maximum(np.abs(A-.082)-.046+e,np.maximum(.925+.10*np.abs(A-.082)-Y+e,Y-1.012+e)); c[line(q,.0011,bk)] = d                             # back pockets
    c = mixc(c,rgb("3b4458"),.75*np.exp(-((Y-(.560-1.05*np.abs(A-.150)))/.010)**2)*(A > .085)*(A < .215)*f*.7); c = mixc(c,rgb("3b4458"),.7*np.exp(-((Y-(.345+.55*(A-.100)))/.012)**2)*(A > .080)*(A < .200)*.8); return c
def jacket_c(X, Y):                                        # past .62 is the lining
    inn = X > .62; c = weave(ORANGE,"ea7e4c","c95c2f",.3)(X,Y); A = np.abs(X); s = rgb("9c4522"); u, n = d1[:2]/np.linalg.norm(d1[:2]), np.array([d1[1],-d1[0]])/np.linalg.norm(d1[:2]); a = (A-A0[0])*u[0]+(Y-A0[1])*u[1]; b = (A-A0[0])*n[0]+(Y-A0[1])*n[1]
    for p, q, w in ((.205,.35,.0085),(.240,-.30,.0075)): c = mixc(c,rgb(ORANGE_D),.65*np.exp(-((a-p-q*b)/w)**2)*(~inn)*(np.abs(b) < .062))          # two soft folds at the elbow
    c[line(Y-1.243,.0011,(A < .13)&~inn&(Y > 1.0))] = s; c[inn] = rgb("6a3d33"); return c
def wrap_c(X, Y):                                          # a bandage: crossing layers with soft edges
    c = full(X,rgb("e9dfd2")); d, l = rgb("b5a596"), rgb("f7f1e8")
    for k, w, o in ((.55,.031,.0),(-.75,.037,.4),(.10,.044,.7)): t = ((Y+k*X)/w+o)%1; c = mixc(c,d,np.clip(1-np.abs(t-.5)/.035,0,1)*.75); c = mixc(c,l,np.clip(1-np.abs(t-.60)/.07,0,1)*.5)
    return mixc(c,EDGE_INK,np.clip((np.abs(Y+.005)-.0726)/.0008+.5,0,1)*.9)
def hair_p(X, Y, HAIR, glow=1., root=.45, lo0=.24):        # X: across a lock, Y: root to tip. Gold, darker where it comes out from under another lock, a few strand lines and one broken band of light
    b, l, d, tip = (rgb(k) for k in HAIR); X = X%1; c = full(X,b); c = mixc(c,tip,.70*np.clip((Y-.50)/.50,0,1)**1.4); c = mixc(c,d,root*np.clip(1-Y/.20,0,1)**1.3)
    saw = lambda k, o: np.abs(((X*k+o)%1)-.5)*2; lo, hi = lo0+.055*saw(13,.2)+.035*saw(31,.6), lo0+.110-.050*saw(17,.4)+.040*saw(37,.1); m = (Y > lo)&(Y < hi)&((X*2.9+.13)%1 < .72)&(X < .70); c = mixc(c,l,.90*glow*m); m2 = (Y > lo0+.135+.02*saw(21,0))&(Y < lo0+.180-.03*saw(15,.3))&(((X*4.3+.4)%1) < .30)&(X < .66); c = mixc(c,l,.6*glow*m2)
    for x, a, y0, y1 in ((.075,.7,.04,1),(.20,.55,.00,.55),(.27,.35,.38,.90),(.345,.75,.10,.93),(.49,.55,.30,1),(.56,.40,.05,.62),(.625,.6,.18,.96)):
        q = np.abs(X-x-.010*np.sin(Y*5+x*30)); w = .0044*(1-.65*np.clip((Y-y0)/max(y1-y0,.1),0,1)); c = mixc(c,d,a*.70*np.clip(1.25-q/w,0,1)*np.clip((Y-y0)/.08,0,1)*np.clip((y1-Y)/.10,0,1))
    return c
GOLD = ("f9b648","ffe09a","b96f22","f3a63c"); GOLD_D = ("f0a93f","fac96c","b0691f","e39a36")
def pony_c(X, Y):                                          # Y: along the whole ponytail, 0 at the tie. Gold, then orange, then a deep red at the end
    c = hair_p(X,Y,GOLD,.9,.35,.12); k = np.clip((Y-.25-.05*np.sin(X*17))/.70,0,1); r = np.stack([np.interp(k,np.linspace(0,1,5),[rgb(q)[i] for q in ("f9b648","f08a3c","dd5a30","bf3c28","96291f")]) for i in range(3)],-1); m = np.clip((Y-.25)/.10,0,1)[...,None]; c = c*(1-m)+r*m*(.75+.25*c/rgb("f9b648"))
    for x, a in ((.12,.5),(.33,.6),(.52,.5),(.68,.4)): q = np.abs(X%1-x-.012*np.sin(Y*7+x*30)); c = mixc(c,rgb("7c2218"),a*.45*np.clip(1.25-q/.006,0,1)*np.clip((Y-.42)/.1,0,1)*np.clip((1-Y)/.05,0,1))
    return c
def ear_in(X, Y):                                          # inside of a mouse ear, pink, deeper toward the head. X toward the outside, Y up, in shares of the ear
    r = np.hypot(X,Y); c = full(X,rgb("e59c8c")); c = mixc(c,rgb("cf7f76"),.85*np.clip(1.25-np.hypot((X+.42)/.52,(Y+.20)/.55),0,1)**.8); return mixc(c,rgb("f2b3a0"),.6*np.clip((r-.66)/.2,0,1)*(Y > -.2))
def fur(X, Y): return mixc(full(X,rgb("7d5a55")),rgb("8f6a64"),.5+.5*np.sin(Y*41))
def tail_c(X, Y): c = full(X,rgb("7a5853")); return mixc(c,rgb("916c66"),.8*np.exp(-(((X/.12)%1-.30)/.10)**2))
def brass_c(X, Y): c = full(X,rgb("d8a53e")); c = mixc(c,rgb("f8dc86"),.8*np.exp(-((X%.04-.012)/.0045)**2)); return mixc(c,rgb("a87428"),.6*np.exp(-((X%.04-.030)/.0060)**2))
def shoe_c(X, Y): return full(X,rgb("efe9e2"))
def skin_p(X, Y):
    c = full(X,PT.SK); bk = X > .62; x_ = np.where(bk,X-1.24,X); u_ = U(Y); a_ = np.abs(x_); g = lambda m, k, col: mixc(c,col,np.clip(m,0,1)*k); sd = rgb("d39a7c"); f = ~bk; under = rgb("cf9a7c")
    c = g(ss(.812,.836,u_)*f,.9,under); c = g(g2(x_,u_-.742,.0060,.026)*f,.45,sd); c = g(g2(a_-.052,u_-(.806+.03*np.maximum(a_-.05,0)),.036,.0022)*f,.30,sd); c = g(g2(x_,u_-.6062,.0034,.0052)*f,.85,sd*.86); c = g(((np.abs(x_) < .0021)&(np.abs(u_-.6062) < .0048)&f)*1.,.85,rgb("9c5c44")); c = g(g2(x_,u_-.640,.0022,.016)*f,.35,sd)
    c = g(g2(a_-(.088-(.556-u_)*1.0),u_-.545,.0040,.014)*f,.40,sd); c = g(g2(x_,u_-.690,.0070,.080)*bk,.50,sd); c = g(g2(a_-.092,u_-.290,.028,.015),.30,PT.BL); return g(g2(a_-.47,Y-.90,.05,.05),.25,PT.BL)
LOOK = dict(name="Brawler",speech=True,hair=GOLD,eye=("d58ae6","a45cc6","6c3c9c","43256e"),mouth="grin",mouth_y=1.6226,brow=(0,0,0),brow_color="e0a03a",lash="d9704a",
 fine=dict(lines=json.load(open(H_/"face_lines.json")),ink="1c141c",line="4f3030",shade="d09b7e",lip="dc9a80",lip2="f3b49a",iris_glow="efb6ee",dots=0,droop=.27,seed=11,split=1.6400))          # split: above it a face belongs to the eyes, below it to the mouth
#   her moods: the brows and closed eyes are traced one by one from her features sheet, the lids move by these numbers
MOOD_EYES = {"Happy":dict(shut=("happy","both"),shape="Happy",brow=(0,0,0)),"Wink":dict(shut=("happy","left"),shape="Wink",brow=(0,0,0)),"Surprised":dict(droop=.12,wide=1.14,iris=.90,shape="Surprised",brow=(0,0,0)),"Angry":dict(droop=.36,tilt=.26,low=.03,iris=.97,shape="Angry",brow=(0,0,0),knit=True,socket=False),
 "Sad":dict(droop=.30,tilt=-.14,low=.03,shape="Sad",brow=(0,0,0)),"Pain":dict(shut=("blink","both"),shape="Pain",brow=(0,0,0),knit=True,socket=False),"Worried":dict(droop=.22,iris=.93,shape="Sad",brow=(.0035,0,0)),"Wary":dict(droop=.46,tilt=.16,low=.14,brow=(-.0040,.0075,.0030)),"Bored":dict(droop=.56,low=.06,brow=(-.0010,0,-.0040)),"Closed":dict(shut=("blink","both"),brow=(-.0010,0,0))}
MOOD_SET = {"Wink":("Wink","Own"),"Smile":("Normal","soft")}
MOOD_SHEET = {"Wink":("Wink","Own"),"Smirk":("Normal","soft"),"Angry":("Angry","grit"),"Pain":("Pain","grit"),"Closed smile":("Normal","flat"),"Blink":("Closed",None)}
def own_head_uv(v):
    """Where the paint of her face lands: seen from the front, but the sides of the head are unrolled, so nothing smears there."""
    q = uh(v); u = np.minimum(np.abs(q[:,0])+np.maximum(.026-q[:,2],0),.1180)*np.where(q[:,0] < 0,-1.,1.); return np.stack([u*HS,q[:,1]*HS+hp((0,0,0))[1]],1)
def tidy_head_uv(p):
    """One soft point at the chin, no triangles that fold over, and one spot of color under the jaw. The rounds of smoothing follow the number of triangles."""
    v, t = p["v"].astype(float), p["t"]; q = uh(v); m = np.maximum(ss(1.5905,1.5830,q[:,1])*ss(.034,.050,q[:,2]),.8*ss(1.770,1.802,q[:,1]))[:,None]; e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])
    for _ in range(max(1,round(12*len(t)/16000))): a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v += m*.6*(a/np.bincount(e[:,0],minlength=len(v))[:,None]-v)
    for _ in range(24):
        f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn = np.zeros_like(v); [np.add.at(vn,t[:,k],f) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); f /= np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12); b = np.unique(t[(f*vn[t].mean(1)).sum(1) < .90])
        if not len(b): break
        a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v[b] += .5*((a/np.bincount(e[:,0],minlength=len(v))[:,None])[b]-v[b])
    p["v"] = v.astype(np.float32); q = uh(p["v"]); jaw = np.array(LOOK["fine"]["lines"]["jaw"]).T; u = p["uv"].reshape(-1,3,2); c = q[p["t"]].mean(1); a = np.abs(u[:,:,0]).mean(1)/HS; g = np.cross(q[p["t"]][:,1]-q[p["t"]][:,0],q[p["t"]][:,2]-q[p["t"]][:,0]); g /= np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-15); low = (HEAD(np.abs(c*[1,0,0])+c*[0,1,1]) > .0010)&(c[:,1] < 1.66)|(g[:,1] < -.94)&(c[:,1] < 1.600); u[low] = [0,hp((0,1.560,0))[1]]; back = c[:,2] < -.02; u[back,:,0] = np.abs(u[back,:,0]); p["uv"] = u.reshape(-1,2)
kit.head_uv = own_head_uv; kit.HEAD_BOX = (.13,1.80,.16)
kit.TRIS.update({"Body":20500,"Hands":3200,"Eyelids":(30,18),"Head_Flesh":6000,"Underwear_Top":4400,"Underwear_Bottom":4600})
LOOK["tex"] = {"EarSkin":FINE(drawn_face.ear(LOOK["fine"]["lines"]["ear"],PT,PT.SK,rgb("d39f84"),rgb("b57f68"),rgb("4f3030")),(.052,.080,-.064,1.628),.00055),"Skin":FINE(skin_p,BIG,.0050),"Hair":FINE(lambda X, Y: hair_p(X,Y,GOLD),(1,1,0,0),.0039),"HairLow":FINE(lambda X, Y: hair_p(X,Y,GOLD_D,.35,.20,.46),(1,1,0,0),.0039),"HairPony":FINE(pony_c,(1,1.02,0,-.01),.0039),"Fur":FINE(fur,(.128,.32,0,0),.0040),"Tail":FINE(tail_c,(.120,.32,0,0),.0040),"EarIn":FINE(ear_in,(2.,2.,-1.,-1.),.0110),
 "Under":C("efe6d8","fbf5ea","dfd3c1"),"Top":FINE(top_c,(.064,.34,-.060,1.19),.0011),"Strap":C(INK_,"564b4f","3b3236"),"Belt":C("443a38","51464a","352c2b"),"Rib":FINE(ribs,(.0856,.032,0,-.028),.0009),"StrapE":FINE(edged(weave(INK_,"564b4f","3b3236")),EBOX,.0010),"BeltE":FINE(edged(weave("443a38","51464a","352c2b")),EBOX,.0010),"Lace":C("d9dce4","e8eaf0","bcc1cd"),"GrayE":FINE(edged(weave("c3c9d6","d5dae4","a9b0c0"),.0020),EBOX,.0010),"LaceE":FINE(edged(weave("d9dce4","e8eaf0","bcc1cd"),.0013),EBOX,.0010),"Jacket":FINE(jacket_c,(1.24,.62,-.54,.90),.0036),"Lining":C("6a3d33","784a3e","5a332b"),"Pants":FINE(pants_c,(1.80,.98,-.44,.17),.0037),"Navy":C(NAVY,"586580","434d62"),"Loop":C("505c74","5a6880","465168"),
 "Pouch":C("dc6b38","e87c4a","c25a2c"),"Wrap":FINE(wrap_c,(.30,.30,-.10,-.10),.0024),"Boot":FINE(shoe_c,(.128,.2,0,0),.0030),"Gray":C("c3c9d6","d5dae4","a9b0c0"),"Lace":C("d9dce4","e8eaf0","bcc1cd"),"Sole":C("db5f30","ec7746","b84c24"),"Brass":FINE(brass_c,(.04,.04,0,0),.0010)}
# ---------------------------------------------------------------- shapes under the outfit
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T); BELT = 1.060
kit.BAND = lambda P: .0140*ss(.040,.066,absx(P))*ss(.090,.075,Z_(P))          # the lower edge of the underwear stands a little higher at her sides, so a short tear in the hem of the top shows skin and nothing else
kit.STRAP = lambda P: np.where(P[...,2] > -.012,step(P[...,1],[1.34,1.40,1.47,1.52],[.090,.087,.079,.075]),step(P[...,1],[1.30,1.45,1.52],[.080,.077,.075]))           # the straps of the underwear follow the slanted straps of her top and stay hidden
_pa, _pb = trousers(((.510,.018),(.440,.020),(.375,.022),(.330,.021),(.285,.032),(.230,.043),(.180,.052),(.150,.051),(.128,.035),(.108,.027)),.0130,.5800,.108,.022)
def folds(P):                                              # soft, uneven rolls of cloth: behind and below the knee, and where it bunches over the cuff
    h = Y_(P); x, z = absx(P)-.14, Z_(P)+.03; a = np.arctan2(x,z); g = lambda c, w, k, f: k*np.exp(-((h-c-.012*np.sin(a*f+c*40))/w)**2); return (g(.585,.030,-.0070,1)+g(.470,.022,-.0060,2)+g(.372,.020,-.0050,1)+g(.520,.030,.0040,1)+g(.300,.030,.0050,2)).astype(np.float32)*(h < .70)
fly = lambda P: .0040*np.exp(-(X_(P)/.060)**2-((Y_(P)-y(.505))/.060)**2)*(Z_(P) > 0)
PA, PB = (lambda P: _pa(P)-folds(P)-np.where(Y_(P) < y(.5640),fly(P),0)), (lambda P: _pb(P)-folds(P))
round_shell = lambda base, out, inn, region, r=.0045: lambda P: smx(np.maximum(base(P)-out,-(base(P)+inn)),region(P),r)          # a strap with soft edges, so its ink line stays even
def unroll(name, shift):
    """Paint for trousers: seen from the front, but the sides are rolled out, so the woven rows keep their size all round. Triangles that look backward take their picture from the other half."""
    p = PARTS[-1]; assert p["name"] == name; v, t = p["v"], p["t"]; b = np.repeat(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0,3); q = v[t.reshape(-1)]; k = ss(.98,.80,q[:,1]); d = np.where(b,np.maximum(q[:,2]+.075,0),np.maximum(.012-q[:,2],0))*k; p["uv"][:,0] = np.sign(q[:,0]+1e-9)*np.minimum(np.abs(q[:,0])+d*(np.abs(q[:,0]) > .13),.43)+b*shift
def untangle(p, low=.35, thin=.0014, rounds=8):
    """Needle triangles and triangles that turned over when the mesh got coarser show as ticks of ink. Needles swap their long edge with the neighbor, and corners of turned ones move to the middle of their neighbors."""
    v, t, n = p["v"].astype(float), p["t"].copy(), p["n"]; nf = lambda q: np.cross(q[...,1,:]-q[...,0,:],q[...,2,:]-q[...,0,:]); un = lambda a: a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-15)
    for _ in range(400):                                    # slivers without any width fold up along their shortest edge
        L = np.linalg.norm(v[t]-v[np.roll(t,-1,1)],axis=2); h = np.linalg.norm(nf(v[t]),axis=1)/np.maximum(L.max(1),1e-12); ok = False
        for i in np.argsort(h)[:40]:
            if h[i] > .0004: break
            k = int(L[i].argmin()); a, b = int(t[i,k]), int(t[i,(k+1)%3]); A, B_ = (set(t[(t == q).any(1)].ravel()) for q in (a,b))
            if len(A&B_) != 4: continue                     # a and b themselves and exactly two shared neighbors, else the surface would pinch
            v[a] = (v[a]+v[b])/2; t[t == b] = a; t = t[(t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2])]; ok = True; break
        if not ok: break
    for _ in range(rounds):
        E = {}; [E.__setitem__((int(q[k]),int(q[(k+1)%3])),i) for i, q in enumerate(t) for k in range(3)]; L = np.linalg.norm(v[t]-v[np.roll(t,-1,1)],axis=2); h = np.linalg.norm(nf(v[t]),axis=1)/L.max(1); done = set(); hits = 0
        for i in np.where(h < thin)[0]:
            k = int(L[i].argmax()); a, b, c = (int(t[i,(k+m)%3]) for m in range(3)); j = E.get((b,a))
            if j is None or i in done or j in done: continue
            d = int(t[j].sum()-a-b)
            if d == c or (c,d) in E or (d,c) in E: continue
            new = np.array([[a,d,c],[d,b,c]]); g = nf(v[new]); old = un(nf(v[t[j]]))
            if (un(g)@old).min() < .5 or (np.linalg.norm(g,axis=1)/np.linalg.norm(v[new]-v[np.roll(new,-1,1)],axis=2).max(1)).min() <= h[i]*1.2: continue
            t[i], t[j] = new; done |= {i,j}; hits += 1
            for q in ((c,a),(b,c),(a,d),(d,b)): E.pop(q,None)
        f = un(nf(v[t])); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]]); b = np.unique(t[(f[:,None]*n[t]).sum(2).max(1) < low])
        if len(b): a = np.zeros_like(v); np.add.at(a,e[:,0],v[e[:,1]]); v[b] += .5*((a/np.maximum(np.bincount(e[:,0],minlength=len(v)),1)[:,None])[b]-v[b])
        if not hits and not len(b): break
    use, t = np.unique(t,return_inverse=True); t = t.reshape(-1,3); v = v[use]; p["n"], p["W"] = n[use], p["W"][use]; p["v"], p["t"] = v.astype(np.float32), t; p["uv"] = fuv(p["v"])[t.reshape(-1)]
def hold_seat():
    """Trousers next to the underwear take its bone weights, and their front seam stays with the hips. So nothing shows between the legs in a lunge, on her knees or in a run, also with plain bones."""
    from scipy.spatial import cKDTree
    p, u = (next(q for q in PARTS if q["name"] == n) for n in ("Pants_D0","Underwear_Bottom")); v = p["v"]*PETITE; d, j = cKDTree(u["v"]*PETITE).query(v,k=12); g = np.exp(-(d/.012)**2)+1e-9; near = (u["W"][j]*g[...,None]).sum(1)/g.sum(1,keepdims=True); m = (1-ss(.02,.05,d[:,0]))[:,None]; w = p["W"]*(1-m)+near*m
    a, b = y(.470)*PETITE, y(.545)*PETITE; k = ((1-ss(.004,.030,np.abs(v[:,0])))*ss(a-.030,a-.012,v[:,1])*(1-ss(b-.02,b,v[:,1]))*ss(.025,.055,v[:,2])*.8)[:,None]; w = w*(1-k); w[:,BI["Hips"]] += k[:,0]; p["W"] = w.astype(np.float32)
# ---------------------------------------------------------------- the jacket: one garment, worn off the shoulders. Two puffy sleeves and a loose back, open in front
on_arm = lambda s: A0+d1*s; on_fore = lambda s: F0+d2*s; dn = V(0,-1,0)
SLEEVE = [(on_arm(.010),.050),(on_arm(.080),.0600),(on_arm(.128),.0730),(on_arm(.172),.0720),(on_arm(.212),.0560),(on_fore(.012)+dn*.002,.0580),(on_fore(.056)+dn*.008,.0840),(on_fore(.098)+dn*.011,.0890),(on_fore(.128)+dn*.008,.0770),(on_fore(.148)+dn*.002,.0500),(on_fore(.160),.0400),(on_fore(.205),.0340)]
def d_sleeve(P):                                           # the puff ends in a soft pinch, so the knitted cuff closes it
    a = al(P); r = np.sqrt(np.maximum(((q_(P)-HD)**2).sum(-1)-a*a,0)); pinch = (r-step(a,[-.150,-.112,-.090,-.072,-.058,0],[.140,.0980,.0800,.0580,.0420,.0400]))*.75; return smx(np.minimum(path(P,SLEEVE,.022),d_arm(P)-.0085),np.where(a > -.160,pinch,-1.),.022)
JHEM, JZ = 1.148, .046; jtop = lambda P: 1.306+.62*np.maximum(absx(P)-.045,0)**1.25
d_back = lambda P, trunk=None: (d_trunk(P) if trunk is None else trunk)-.0180-.0330*np.exp(-((Y_(P)-1.212)/.046)**2)*ss(.02,-.07,Z_(P)); OPEN_ = .072
def d_coat(P): return sm(d_sleeve(P),d_back(P),.030)
def coat_edge(q, s_, b_):
    """0 at the upper edge of the jacket, below 0 on the cloth: along the arm on a sleeve, by height on her back, one soft line in between."""
    w = ss(-.014,.014,b_-s_); return w, w*(OPEN_-al2(q))+(1-w)*(Y_(q)-jtop(q))
def jacket(q):                                             # mirrored: her left half is worked out, the right one follows
    s_, b_ = d_sleeve(q), d_back(q); c = sm(s_,b_,.030); w, e = coat_edge(q,s_,b_); low = w*np.maximum(al(q)+.040,-.03)+(1-w)*np.maximum(JHEM-Y_(q),Z_(q)-JZ); return np.maximum(np.maximum(c,np.maximum(e,low)),-(c+.0058)).astype(np.float32)
def sleeve_w(v):
    """Loose cloth bends over a longer stretch than the arm in it, the wider the longer. So the puff stays round at the elbow and leaves no tip."""
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); a = (q-F0)@d2; c = np.where((a < 0)[:,None],F0+((q-F0)@d1)[:,None]*d1,F0+a[:,None]*d2); f = ss(-1,1,a/(.060+.060*ss(.040,.080,np.linalg.norm(q-c,axis=1)))); w = np.zeros((len(v),len(B)),np.float32); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
def jacket_w(v):                                           # below the armpit the sleeve belongs to the arm alone, also where the puff hangs close to her ribs. A little spine weight there pulled it into a spike when the arm went up
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1).astype(np.float32); s = al2(q); a = np.maximum(ss(-.030,.045,d_trunk(q)-d_arm(q))*ss(.030,.085,s),ss(-.006,.024,d_back(q)-d_sleeve(q))*ss(.090,.150,s))[:,None]; return noarm(v)*(1-a)+sleeve_w(v)*a
# ---------------------------------------------------------------- the outfit
def loft_sole(n, s, boot, a):
    """A thick orange sole with a clean edge, cut from the outline of the shoe just above it, with a notch before the heel."""
    c = a[[0,2]]+np.array([.004,.054]); t = np.arange(44)/44*2*np.pi; d = np.stack([np.sin(t),np.cos(t)],1); R_ = np.arange(.01,.24,.001); X = c+d[:,None]*R_[:,None]; Q_ = lambda h: np.where(X[...,0] < .008,1.,boot(np.stack([X[...,0],np.full(X.shape[:2],h),X[...,1]],-1).astype(np.float32))); f = np.min([Q_(h) for h in (.034,.042,.050)],0); e = np.array([R_[max(np.argmax(q > 0)-1,0)] for q in f])
    k0 = e.copy()
    for _ in range(3): e = np.maximum(.25*np.roll(e,1)+.5*e+.25*np.roll(e,-1),k0)
    o = c+d*(e+.0075)[:,None]; V_, F_, U_, k = [], [], [], 0; m = np.array([s,1,1.])
    for lo, hi, z0, z1 in ((.0120,.0420,-9,9),(0,.0135,a[2]+.050,9),(0,.0135,-9,a[2]+.018)):
        q = np.stack([o[:,0],np.clip(o[:,1],z0,z1)],1); lift = .0100*ss(a[2]+.12,a[2]+.19,q[:,1])*(hi > .02); v, g_, u = loop_mesh([np.stack([(c+(q-c)*g)[:,0],np.full(44,h)+lift*(h > lo+.01),np.clip((c+(q-c)*g)[:,1],z0,z1)],1)*m for h, g in ((lo,.985),(lo+.0025,1.),(hi-.0015,1.),(hi,.992))])
        w = v[g_]; g_, u = (g_,u) if np.einsum("ij,ij->i",w[:,0]-v.mean(0),np.cross(w[:,1]-v.mean(0),w[:,2]-v.mean(0))).sum() > 0 else (g_[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2)); V_.append(v); F_.append(g_+k); U_.append(u); k += len(v)
    v = np.concatenate(V_); add(f"Boot_{n}_Sole",v,np.concatenate(F_),np.concatenate(U_),noarm(v),"Sole",.0022,False)
def ring_uv(v, k=1., e=None): return np.stack([np.arctan2(np.abs(v[:,0]),v[:,2])*.10*k,np.full(len(v),-.02) if e is None else np.clip(e(np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)),-.026,.0035)],1)
def outfit():
    # crop top with slanted straps
    neck_ = lambda P: np.where(absx(P) < .080,1.382+.030*(absx(P)/.080)**2,1.412-.0*absx(P)-1.10*np.maximum(absx(P)-.112,0)); bk = lambda P: step(absx(P),[0,.06,.10,.16],[1.332,1.338,1.352,1.352]); up_ = lambda P: (lambda k: neck_(P)*k+bk(P)*(1-k))(ss(-.035,.030,Z_(P)))
    rg = lambda P: np.maximum(np.maximum(1.2335-Y_(P),Y_(P)-up_(P)),absx(P)-.185); sm_part("Top_D0",shell(lambda P: d_trunk(P)-.0030*ss(.080,.105,absx(P)),.0085,.0090,rg),(0,1.12,-.17),(.24,1.40,.25),.0036,5200,"Top",W=noarm,nfix=lambda v, n: n,uv=along(rg,lambda v: v[:,1]-.10*np.minimum(v[:,0]**2,.03)))
    mid = lambda P: (lambda k: step(Y_(P),[1.34,1.41,1.47,1.52],[.096,.0945,.0830,.0750])*k+step(Y_(P),[1.30,1.45,1.52],[.082,.0780,.0750])*(1-k))(ss(-.024,.004,Z_(P))); st = lambda P: np.maximum(np.abs(absx(P)-mid(P))-.0150,np.maximum(1.315-Y_(P),Y_(P)-1.56)); sm_part("Top_Straps",lambda P: (lambda d: smx(np.maximum(d-.0072-.0030*ss(-.006,.007,Y_(P)-up_(P)),-(d+.0060)),st(P),.003))(d_trunk(P)),(0,1.20,-.17),(.13,1.52,.20),.0030,2000,"StrapE",W=noarm,ol=.0020,uv=along(lambda P: np.abs(absx(P)-mid(P))-.0150))
    # trousers with pale woven rows, cargo pockets and knitted cuffs
    pants_part("Pants_D0",PA,(0,.10,-.22),(.29,1.04,.19),8200); unroll("Pants_D0",.92); hold_seat()
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Pants_Cuff_{n}",round_shell(PB,.0035,.0100,lambda P: np.abs(Y_(P)-.2120)-.0190,.004),s,(.02,.10,-.18),(.30,.24,.14),.0038,900,"Rib",W=noarm,uv=lambda v: ring_uv(np.stack([np.abs(v[:,0])-.150,v[:,1],v[:,2]+.035],1),1.,lambda P: np.abs(Y_(P)-.2120)-.0190))
        W_ = bone_w(("Left" if s > 0 else "Right")+"UpLeg"); p, ax = on((s*.24,.745,-.020),.0,both(PB)); ax = np.stack([np.cross([0,1.,0],unit_(ax[:,2]*[1,0,1])),[0,1.,0],unit_(ax[:,2]*[1,0,1])],1); box = lambda h, d_, sz, rows=((-.5,.93),(-.42,1.),(.42,1.),(.5,.95)): pad(p+ax[:,1]*h+ax[:,2]*d_,sz,ax,rows,16,7.)
        hard(f"Pants_Pocket_{n}",*box(-.006,.008,(.118,.166,.052)),W_,"Navy",.0022); hard(f"Pants_Pocket_{n}_Flap",*box(.058,.013,(.128,.068,.058),((-.5,.96),(-.36,1.),(.36,1.),(.5,.92))),W_,"Loop",.0022); q = p+ax[:,1]*.036+ax[:,2]*.0415; hard(f"Pants_Pocket_{n}_Stud",*tube([(*(q-ax[:,2]*.003),.0062,.0062),(*(q+ax[:,2]*.0025),.0056,.0056)],9,side=ax[:,0]),W_,"Brass",.0012)
    # belt with its loops, buckle and pouch
    wst = lambda P: (lambda q: np.minimum(PB(q),d_trunk(q)-.0130))(q_(P)); bl = lambda P: np.abs(Y_(P)-BELT)-.0265
    sm_part("Belt",round_shell(wst,.0072,.0010,bl),(0,.88,-.22),(.24,1.12,.17),.0034,2600,"BeltE",W=noarm,nfix=lambda v, n: n,uv=along(bl)); p, ax = on((0,BELT,.16),.0135,wst); ax = np.eye(3); f, pin = frame_buckle(p,ax,.080,.066,.0068); hard("Belt_Buckle",*f,at_(p),"Brass",.0020); hard("Belt_Buckle_Pin",*boxm(p+[.012,0,.0036],(.040,.0075,.0075),ax),at_(p),"Brass",.0012); p, ax = on((.062,BELT,.16),.0098,wst); hard("Belt_Buckle_Tip",*pad(p,(.026,.026,.0070),ax,m=12,e=3.),at_(p),"Brass",.0014)
    for i, (x, z) in enumerate(((-.108,.10),(.108,.10),(-.150,-.05),(.150,-.05),(0,-.16))): p, ax = on((x,BELT-.002,z),.0092,wst); hard(f"Belt_Loop_{i+1}",*pad(p,(.021,.062,.0085),ax,m=12,e=6.),at_(p),"Loop",.0016)
    low = lambda P: np.minimum(wst(P)-.0060,both(PB)(P)); p, ax = on((-.118,1.004,.12),.0260,low); W_ = at_(p); f_ = unit_(ax[:,2]*[1,0,1]); ax = np.stack([np.cross([0,1.,0],f_),[0,1.,0],f_],1); p = p+f_*.004; hard("Pouch_01",*pad(p-ax[:,1]*.014,(.078,.094,.050),ax,((-.5,.88),(-.42,.98),(.40,1.),(.5,.96)),16,7.),W_,"Pouch",.0022); hard("Pouch_01_Flap",*pad(p+ax[:,1]*.030+ax[:,2]*.0015,(.086,.040,.058),ax,((-.5,.97),(-.32,1.),(.32,1.),(.5,.90)),16,7.),W_,"Belt",.0022); q = p+ax[:,1]*.013+ax[:,2]*.0295; hard("Pouch_01_Stud",*tube([(*(q-ax[:,2]*.004),.0088,.0088),(*(q+ax[:,2]*.002),.0084,.0084),(*(q+ax[:,2]*.0045),.0040,.0040)],10,side=ax[:,0]),W_,"Brass",.0012); hard("Pouch_01_Loop",*pad(p+ax[:,1]*.056-ax[:,2]*.012,(.040,.030,.012),ax),W_,"Belt",.0016)
    # sneakers
    a = J["Foot"]; ft = lambda P: sm(sm(path(P,[(a+V(0,-.012,-.018),.0570),(a+V(.002,-.022,.034),.0570),(a+V(.006,-.044,.084),.0450)],.03),ell(P,a+V(.009,-.046,.116),V(.0700,.0480,.0830)),.024),ell(P,a+V(0,-.040,-.030),V(.0560,.0540,.0560)),.020)
    shaft = lambda P: cone(P,a+V(0,.000,-.010),a+V(.004,.120,-.010),.0480,.0550); bt = lambda P: np.minimum(sm(ft(P),shaft(P),.032),d_leg(P)-.0060); b = lambda P: np.maximum(np.maximum(bt(P),Y_(P)-.2020-.006*np.clip((Z_(P)-a[2])*8,-1,1)),.030-Y_(P)); mx = lambda P: absx(P)-a[0]-.004-.06*np.maximum(Z_(P),0); over = lambda out, e, r_=.003: round_shell(bt,out,.0060,e,r_)
    toe_ = lambda P: a[2]+.096+.55*np.maximum(Y_(P)-.050,0)-Z_(P); heel_ = lambda P: np.maximum(Z_(P)-a[2]+.036,Y_(P)-.098-.30*(a[2]-.03-Z_(P))); tong = lambda P: np.maximum(np.abs(mx(P))-.0275,np.maximum(a[2]+.026-Z_(P),np.maximum(Z_(P)-a[2]-.112,.060-Y_(P)))); strap_ = lambda P: np.abs(Y_(P)-.1530+.05*(Z_(P)-a[2]))-.0150
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",b,s,(.02,0,-.15),(.27,.23,.24),.0042,2200,"Boot",W=noarm); loft_sole(n,s,b,a)
        one(f"Boot_{n}_Toe",over(.0034,lambda P: np.maximum(toe_(P),.024-Y_(P))),s,(.03,0,.02),(.27,.15,.25),.0034,1000,"GrayE",W=noarm,uv=along(toe_)); one(f"Boot_{n}_Heel",over(.0030,lambda P: np.maximum(heel_(P),.026-Y_(P))),s,(.03,0,-.15),(.24,.15,.02),.0036,600,"GrayE",W=noarm,uv=along(heel_))
        one(f"Boot_{n}_Tongue",over(.0036,tong,.004),s,(.04,.04,-.03),(.24,.23,.14),.0034,700,"Lace",W=noarm)
        for k, (h, z) in enumerate(((.121,.054),(.109,.072),(.098,.090))): e_ = lambda P: np.maximum(np.abs((Z_(P)-a[2]-z)*.78-(Y_(P)-h)*.62)-.0056,np.abs(mx(P))-.0310); one(f"Boot_{n}_Lace_{k+1}",over(.0082,lambda P: np.maximum(e_(P),a[2]+.018-Z_(P))),s,(.04,.05,-.03),(.24,.20,.13),.0028,280,"LaceE",W=noarm,ol=.0014,uv=along(e_))
        one(f"Boot_{n}_Strap",over(.0082,strap_,.0035),s,(.02,.10,-.14),(.26,.23,.12),.0034,1000,"BeltE",W=noarm,uv=along(strap_))
        for k, x in enumerate((-.022,.022)): p, ax = on(((a[0]+x),.1510,.05),.0092,lambda q: bt(q_(q))); m = np.array([s,1,1.]); hard(f"Boot_{n}_Stud_{'A' if k == 0 else 'B'}",*boxm(p*m,(.0050,.0150,.0050),ax*m[:,None]),at_(p*m),"Brass",.0009)
        # bandaged hands
        hz_ = lambda P: ((q_(P)-HD)@S.hz)/HK; one(f"Wrap_{n}_D0",lambda P: np.maximum(np.maximum(gl(P)-.0042-.0010*np.sin((al(P)+.5*Z_(P))*190),-(gl(P)-.0002)),np.maximum(np.maximum(al(P)-.0700,-.080-al(P)),hz_(P)-.0460+.35*np.maximum(al(P)-.030,0))),s,(.28,.76,-.12),(.62,1.12,.13),.0028,2100,"Wrap",W=glove_w,ol=.0018,uv=lambda v: np.stack([v[:,2],al(v)],1))
    # jacket
    nn = lambda v, n: n; sm_part("Jacket_D0",jacket,(0,.86,-.22),(.60,1.46,.16),.0050,8200,"Jacket",W=jacket_w,nfix=nn,ol=.0024); p = PARTS[-1]; untangle(p); c = p["v"][p["t"]].mean(1); inn = d_coat(q_(c)) < -.0040; p["uv"].reshape(-1,3,2)[inn] = [.66,1.2]
    def collar(P, only_edge=False):                         # a knitted band round both arms and across her back
        s_, b_ = d_sleeve(P), d_back(P); c = sm(s_,b_,.030); w, e = coat_edge(P,s_,b_); e = np.maximum(np.abs(e+.0070)-.0170,(Z_(P)-JZ)*(1-w)-.03*w); return (smx(np.maximum(c-.0080,-(c+.0085)),e,.004) if not only_edge else e).astype(np.float32)
    def collar_uv(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1).astype(np.float32); w = ss(-.014,.014,d_back(q)-d_sleeve(q)); return np.stack([np.where(w > .5,np.arctan2((q-A0)@S.hz,(q-A0)@S.hn)*.085,q[:,0]),np.clip(collar(q,True),-.026,.0035)],1)
    sm_part("Jacket_Collar",collar,(0,1.12,-.20),(.40,1.48,.14),.0038,3400,"Rib",W=jacket_w,uv=collar_uv)
    sm_part("Jacket_Hem",lambda P: (lambda b_: smx(np.maximum(b_-.0052,-(b_+.0085)),np.maximum(np.abs(Y_(P)-JHEM)-.0190,Z_(P)-JZ-.002),.004).astype(np.float32))(d_back(P)),(0,1.05,-.20),(.26,1.20,.08),.0040,1500,"Rib",W=noarm,uv=lambda v: ring_uv(v,1.6,lambda P: np.maximum(np.abs(Y_(P)-JHEM)-.0190,Z_(P)-JZ-.002)))
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Jacket_Cuff_{n}",round_shell(lambda P: d_arm(P)-.0205,.0050,.0160,lambda P: np.abs(al(P)+.0420)-.0230,.004),s,(.24,.84,-.13),(.60,1.16,.13),.0036,900,"Rib",W=skin_arm,uv=lambda v: (lambda q: np.stack([np.arctan2(np.abs((q-HD)@S.hz),(q-HD)@S.hn)*.07,np.abs(al(q)+.0420)-.0230],1))(q_(v)))
        one(f"Jacket_Zip_{n}",round_shell(d_back,.0060,.0080,lambda P: np.maximum(np.abs(Z_(P)-JZ)-.0060,np.maximum(JHEM-.018-Y_(P),Y_(P)-jtop(P)-.004)),.0025),s,(.05,1.08,-.02),(.24,1.44,.10),.0032,500,"BeltE",W=noarm,ol=.0018,uv=along(lambda P: np.abs(Z_(P)-JZ)-.0060))
        m = np.array([s,1,1.]); o_ = unit_(np.array([.82,.50,.20])-d1*np.dot([.82,.50,.20],d1)); c0 = on_arm(.168)
        for _ in range(30): e = c0+o_*0; break
        r = np.linspace(.03,.12,91); hit = r[np.argmax(d_sleeve((c0+o_*r[:,None]).astype(np.float32)) > 0)]; p = c0+o_*hit; ax = np.stack([np.cross(-d1,o_),-d1,o_],1).astype(float); ax_ = ax*m[:,None];
        hard(f"Jacket_Pocket_{n}",*pad((p-d1*-.020)*m,(.058,.066,.016),ax_,m=14,e=6.),sleeve_w,"Pouch",.0018); hard(f"Jacket_Pocket_{n}_Flap",*pad((p-d1*.012+o_*.002)*m,(.066,.032,.022),ax_,m=14,e=6.),sleeve_w,"Belt",.0020)
    # choker and pendant
    ck = lambda P: np.abs(Y_(P)-1.5130-.10*(Z_(P)+.02))-.0120; sm_part("Choker",round_shell(d_body,.0058,.0060,lambda P: np.maximum(ck(P),absx(P)-.060),.003),(0,1.40,-.12),(.09,1.50,.07),.0026,900,"StrapE",W=noarm,ol=.0018,uv=along(ck)); p, ax = on((0,1.5000,.06),.0090); r = np.linspace(0,2*np.pi,15)
    hard("Choker_Charm",*tube([(*(p+(ax[:,0]*np.cos(b)+ax[:,1]*np.sin(b))*.0110),.0050,.0040) for b in r],7,side=ax[:,2]),at_(p),"Brass",.0014); hard("Choker_Charm_Mark",*tube([(*(p-ax[:,2]*.0030),.0080,.0080),(*(p+ax[:,2]*.0008),.0080,.0080)],12,side=ax[:,0]),at_(p),"Belt",.0)
# ---------------------------------------------------------------- ears, tail and hair
def mouse_ear(s, n):
    """A round ear like a shallow dish: a thick dark rim, a rounded back, a pink inside and one gold cuff."""
    R_, m = .0845, 32; c = np.array([s*EAR[0],EAR[1]+.022,EAR[2]+.012]); up = unit_([s*.42,.90,-.10]); f = np.array([s*.52,.02,.85]); f = unit_(f-up*f.dot(up)); r = np.cross(up,f); r = r*np.sign(r[0]*s); c = c+f*.0150; a = np.arange(m)/m*2*np.pi; ring = lambda g, d: c+(r*np.cos(a)[:,None]*g*.98+up*np.sin(a)[:,None]*g*1.03)*R_+f*d*R_
    W = bone_w(f"Jiggle_Ear_{n}"); P_ = lambda q: (np.asarray(q)-HC0)*HS+HC
    v, t, u = loop_mesh([P_(ring(*k)) for k in ((.10,-.34),(.45,-.31),(.76,-.20),(.94,-.05),(1.,.07),(.965,.16),(.90,.17),(.845,.10),(.80,-.02),(.45,-.13),(.10,-.15))]); hard(f"Ear_{n}",v,t,u*[1,1],W,"Fur",.0024); PARTS[-1]["smooth"] = True
    v, t, _ = loop_mesh([P_(ring(*k)) for k in ((.10,-.140),(.45,-.118),(.78,-.020),(.850,.085),(.840,.112),(.77,.010),(.45,-.090),(.10,-.115))]); q = uh(v)-c; uv = np.stack([q@r/R_/.86,q@up/R_/.86],1)[t.reshape(-1)]; hard(f"Ear_{n}_Inner",v,t,uv,W,"EarIn",0); PARTS[-1]["smooth"] = True
    b = np.radians(-34); e = np.array(r)*np.cos(b)+up*np.sin(b); p = c+e*R_*.965+f*.05*R_; q = np.linspace(0,2*np.pi,15); side = np.cross(e,f); hard(f"Ear_{n}_Ring_01",*tube([(*P_(p+e*.0060*0+(e*np.cos(k)*.0150+f*np.sin(k)*.0165)),.0085*HS,.0032*HS) for k in q],8,side=side),W,"Brass",.0014); PARTS[-1]["smooth"] = True
def tail_():
    P = [(*p,r,r) for p, r in zip(TAIL,(.0235,.0225,.0215,.0200,.0170,.0120,.0010))]; W0 = chain_w([f"Jiggle_Tail_{i+1}" for i in range(6)],TAIL,.5); P[0] = (0,TAIL[0][1]+.006,-.060,.0250,.0250)
    def W(v): w = W0(v); v = np.asarray(v,float); f = ss(-.190,-.125,v[:,2])[:,None]*(np.abs(v[:,0]) < .06)[:,None]; h = np.zeros_like(w); h[:,BI["Hips"]] = 1; return w*(1-f)+h*f          # the buried root follows the hips, so it never swings out of her back
    v, t, u = tube(P,10,30,side=(1,0,0),uw=.012); u[:,1] = u[:,1]%.32; hard("Tail",v,t,u,W,"Tail",.0024); PARTS[-1]["smooth"] = True; Cc = cr([np.array(p) for p in P],90); L = np.r_[0,np.cumsum(np.linalg.norm(np.diff(Cc[:,:3],axis=0),axis=1))]; L /= L[-1]; at = lambda x, g: tuple(np.interp(x,L,Cc[:,i])+(g if i > 2 else 0) for i in range(5))
    for i, (x0, x1, g) in enumerate(((.590,.622,.0072),(.735,.765,.0070))): hard(f"Tail_Band_{i+1:02d}",*tube([at(x0,g*.55),at(x0+.004,g),at(x1-.004,g),at(x1,g*.55)],14,side=(1,0,0)),W,"Brass",.0018); PARTS[-1]["smooth"] = True
    x = np.linspace(.768,.900,9); v, t, u = tube([at(k,.0032 if j%2 else .0042) for j, k in enumerate(x)],10,side=(1,0,0),uw=.030); u[:,1] = u[:,1]%.10-.050; hard("Tail_Band_03",v,t,u,W,"Wrap",.0018); PARTS[-1]["smooth"] = True
LOCKS = {}                                                 # which color every lock has on the lock map, for the test render
def head_extras():
    W = {"Back_Low":HW,"Back_Top":HW,"Nape":HW,"Bang":HW}; count = {}; P_ = lambda q: (np.asarray(q)-HC0)*HS+HC
    def put(name, col, V_, F_, U_, w, tex, ol): count[name] = count.get(name,0)+1; n = f"Hair_{name}_{count[name]:02d}"; LOCKS[n] = col; v = P_(V_); add(n,v,F_,U_,w(v),tex,ol,True)
    keys = ("up","lift","t","m","deep","end","tilt","bend","dip","taper","fat","face","slim","sink")
    for L in LK.LINES["locks"]:
        s = 1 if L["name"].endswith("_L") else -1; w = side_w(s) if L["bone"] == "side" else HW; put(L["name"],L["color"],*LK.leaf(L["A"],L["B"],**{k: v for k, v in L.items() if k in keys}),w,"HairLow" if L.get("under") else "Hair",.0011 if L.get("under") else .0017)
    B_ = LK.Pony(); WP = chain_w([f"Jiggle_Pony_{i+1}" for i in range(5)],PONY,.5)
    for (n, c, a0, a1, b0, b1, t1, up, th, r) in LK.LINES["strands"]: v, f, u = LK.strand(B_,a0,a1,b0,b1,t1,up=up,t=th,r=r); u = u.copy(); u[:,1] = t1*u[:,1]**1.3; put(n,c,v,f,u,WP,"HairPony",.0017)
    e = np.arange(18)*20.; v, f, u = loop_mesh([B_.at(np.full(18,t),e,k,o) for t, k, o in ((.002,.80,.0),(.006,1.,.0150),(.020,1.,.0180),(.036,1.,.0165),(.040,.80,.0))]); put("Tie","fff000",v,f,u,HW,"Tie",.0016)
    def dome(P): Q = (P-HC)/HS+HC0; return (LK.level(Q)*.105+.0125+.0060*ss(-.010,.030,Q[...,2])*ss(1.75,1.79,Q[...,1])+.0045*ss(1.79,1.825,Q[...,1]))*HS
    def edge(P): Q = (P-HC)/HS+HC0; z = Q[...,2]; return (step(z,[-.120,-.085,-.070,-.050,-.030,-.005,.020,.050],[1.600,1.597,1.612,1.642,1.672,1.735,1.790,1.806])-Q[...,1])*HS          # the hairline: high over the forehead, down behind the ear, a point at the nape
    fn = lambda P: np.maximum(np.maximum(dome(P),-(d_scalp(P)+.012)),edge(P)); v, t = surface(fn,(0,1.40,-.24),(.17,1.90,.16),.0046,1900); n = grad(dome,v); t = orient(v,t,grad(fn,v)); q = uh(v); add("Hair_Cap",v,t,np.stack([np.abs(np.arctan2(q[:,0],q[:,2]+.024))/np.pi*3,.42+.5*np.clip((1.760-q[:,1])/.16,0,1)],1),HW(v),"HairLow",0,True)
    v, t = solid(d_ear,(.05,1.48,-.08),(.13,1.70,.04),.0016,1000); n = grad(d_ear,v); t = orient(v,t,n)
    for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}_Flesh",v[u],i.reshape(-1,3),np.stack([uh(v[u])[:,2],uh(v[u])[:,1]],1),HW(v[u]),"EarSkin",.0014,n=n[u])
    for s, n in ((1,"L"),(-1,"R")): mouse_ear(s,n)
    tail_()
LOOK["tex"]["Tie"] = C("8a3a22","9c4a30","74301b")
MUST = ("Top_D0","Top_Straps","Pants_D0","Belt","Belt_Buckle","Pouch_01","Boot_L_D0","Boot_R_D0","Wrap_L_D0","Wrap_R_D0","Jacket_D0","Jacket_Collar","Jacket_Hem","Jacket_Cuff_L","Jacket_Cuff_R","Choker","Choker_Charm","Ear_L","Ear_R","Tail")
def save(path_, dressed=True, hair=True):
    PARTS.clear(); body_parts(fine=True); P = dict(LOOK); h_ = next(p for p in PARTS if p["name"] == "Head_Flesh"); h_["ol"] = .0010; tidy_head_uv(h_)          # a thin line, so no ring shows round the tip of her nose
    if dressed: outfit()
    if hair: head_extras()
    if dressed and hair and "--nocover" not in sys.argv: gone = [n for n in MUST if n not in {p["name"] for p in PARTS}]; assert not gone, f"missing: {gone}"
    S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}; soft = lambda *k: {q: "soft" for q in k}
    meta = {"name":P["name"],"label":"SK_Mouse_Brawler","shape":SH,"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"],"fine":True,"damage":{"Top":{"tears":0,"hem":2,"len":.0150,"wide":.0100,"sides":(38,80),"share":1.6}},"locks":LOCKS,"shades":{"EarSkin":"skin:peach","Face":"face:peach","Lids":"face:peach","Iris":"face:peach","Skin":"peach","EarIn":"peach","Hair":"gold","HairLow":"gold","HairPony":"gold",**soft("Under","Wrap","Pouch","Jacket","Lining","Sole","Brass","Fur","Tail","Tie","Boot"),**{k: "lilac" for k in ("Pants","Navy","Loop","GrayE","LaceE","Belt","BeltE","StrapE","Top","Rib")}}}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    if dressed and "--nocover" not in sys.argv: cover.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    ink_ = ink.weights(PARTS) if dressed else {}
    for i, p in enumerate(PARTS):                           # pieces with a painted line along their edge need no ink there
        k = {"Rib":1,"Top":0,"StrapE":0,"BeltE":0,"GrayE":0,"LaceE":0}.get(p["tex"])
        if i in ink_ and k is not None: e = np.full(len(p["v"]),-1.); np.maximum.at(e,p["t"].reshape(-1),p["uv"][:,k]); ink_[i] = (ink_[i]*ss(-.0015,-.0065,e)).astype(np.float32)
    for i, p in enumerate(PARTS):
        if i in ink_: arr[f"{i}_ink"] = ink_[i]
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; save(a[0] if a else "brawler.npz","--bare" not in sys.argv and "--body" not in sys.argv,"--body" not in sys.argv)
    if not any(q in sys.argv for q in ("--bare","--body","--nocover")): import extras; extras.finish(a[0] if a else "brawler.npz")          # --bare: body, underwear and hair. --body: body and underwear only
