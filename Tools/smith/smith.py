"""The guild smith: a tall, powerful woman of 34 with small ram horns and choppy teal hair with orange tips. Built to her approved drawing, references/design.webp. Body: smith.json. Hair: smith_hair.py. Every piece is separate, closed and removable."""
import sys, pathlib; sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent/"brawler"))
import kit; from body import FIT, HS as _hs, hp as _hp
kit.EX, kit.EY = FIT["face"]["eye"][0]*_hs, float(_hp((0,FIT["face"]["eye"][1],0))[1])                                                     # her eyes sit where the drawing has them
from paint import *
import paint as PT, slice_ready, cover, ink, json, os
PT.ex0, PT.ey0 = FIT["face"]["eye"]; PT.FACE_PX, PT.FACE_SS = .0007, 3
SKIN = "b67b5b"; tone(SKIN,blush="b4664c",light="cf9672",shade="8a573f"); PT.LIP[:] = [rgb("95593f"),rgb("b97459"),rgb("d69a7c")]
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1; both = lambda f: (lambda P: f(q_(P)))
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012); unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); bone_w = lambda n: (lambda v: only(n,v))
C = lambda a, b, c, k=.45: (weave(a,b,c,k),TILE,.004)
def weave(b, l, d, amount=.45):
    """Clean flat cloth or leather, as in the drawing. The light and dark tones are only used for soft, wide shading."""
    b, l, d = rgb(b), rgb(l), rgb(d); return lambda X, Y: mixc(full(X,b),l,.10+.10*np.sin(Y*49.1))
line = lambda d, w, on=True: (np.abs(d) < w)&on
FINE = lambda f, box, px: (f,box,px,3)
# ---------------------------------------------------------------- colors and patterns, sampled from the drawing
HAIR = ("3b6664","74aba0","203f41","c96a3a")
def soot(c, x, y):
    """Light soot and two small burn marks on her left cheek, as on the design sheet."""
    q = np.hypot((x-.0545-.35*(y-1.654))/.0085,(y-1.654)/.0040)+.35*np.sin(x*900+y*500)*np.sin(y*1100-x*300); c = mixc(c,rgb("6b4636"),.55*np.clip((1.05-q)/.45,0,1))
    for a, b, r, k in ((.0405,1.6655,.0013,.55),(.0450,1.6690,.0010,.5),(.0490,1.6640,.0015,.55),(.0440,1.6615,.0009,.45),(.0530,1.6675,.0010,.4)): c = mixc(c,rgb("8f3b2c"),k*np.clip((r*1.35-np.hypot((x-a)*.8+(y-b)*.3,y-b))/(r*.7),0,1))
    return c
def skin_paint(X, Y):                                      # her skin: a few soft drawn shadows, and the lines of her muscles
    c = full(X,PT.SK); bk = X > .62; x_ = np.where(bk,X-1.24,X); u_ = U(Y); a_ = np.abs(x_); g = lambda m, k, col: mixc(c,col,np.clip(m,0,1)*k); sd = rgb("8f5d44"); f = ~bk; under = rgb("8a573f")
    c = g(ss(.812,.836,u_),1.,under); c = g(g2(x_,u_-.742,.0060,.026)*f,.45,sd); c = g(g2(a_-.052,u_-(.794+.03*np.maximum(a_-.05,0)),.036,.0022)*f,.30,sd); c = g(g2(x_,u_-.6062,.0034,.0042)*f,.75,sd*.82); c = g(g2(x_,u_-.690,.0070,.080)*bk,.50,sd)
    c = g(g2(x_,u_-.645,.0040,.045)*f,.35,sd); c = g(g2(a_-.032,u_-.640,.0040,.040)*f,.22,sd)
    A = np.abs(x_); u, w = unit_(d1[:2]), unit_([d1[1],-d1[0]]); a, b = (A-A0[0])*u[0]+(Y-A0[1])*u[1], (A-A0[0])*w[0]+(Y-A0[1])*w[1]          # along her upper arm, and across it
    c = g(np.clip(1.25-np.abs(a-.088+9*(b+.004)**2)/.0016,0,1)*(np.abs(b+.004) < .032),.55,sd); c = g(np.clip(1.25-np.abs(b-.012-.10*(a-.12))/.0013,0,1)*((a > .100)&(a < .170)),.45,sd)          # under the shoulder muscle, and beside the biceps
    return c
def brass_c(X, Y): c = full(X,rgb("cf9a3c")); return mixc(c,rgb("f3d07e"),.75*np.exp(-((X%.04-.012)/.0045)**2))
def wake(L, wide=1.10, high=1.27, big=1.23):
    """The eyes of the design sheet are larger, compared with the face, than on the face sheet. The design wins, so the traced lines are scaled round the middle of the eye. The iris stays round, the brows move up with the lids."""
    f = lambda p: [round(.0405+(p[0]-.0392)*wide,5),round(1.6905+(p[1]-1.6925)*high,5)]; g = lambda v: f(v) if not isinstance(v[0],list) else [g(q) for q in v]
    for k in ("top","lid_top","low","lash","crease","low_lashes"): L[k] = g(L[k])
    L["brow"] = [[round(.0405+(x-.0405)*1.06,5),round(y+.0042,5)] for x, y in L["brow"]]; L["brows"] = {n: [[round(.0405+(x-.0405)*1.06,5),round(y+.0042,5)] for x, y in v] for n, v in L.get("brows",{}).items()}; L["socket"] = [[x,round(y+.0030,5)] for x, y in L["socket"]]; L["knit"] = [[x,round(y+.0015,5)] for x, y in L["knit"]] if "knit" in L else None
    I = L["iris"]; h = lambda p: [round(I["c"][0]+(p[0]-I["c"][0])*big,5),round(I["c"][1]+(p[1]-I["c"][1])*big,5)]; I["pupil"] = [h(I["pupil"][0]),[round(q*big,5) for q in I["pupil"][1]]]; I["light"] = [[h(c),[round(q*big,5) for q in a],t] for c, a, t in I["light"]]; I["r"] = [round(q*big,5) for q in I["r"]]
    c0 = I["c"]; n = f(c0); d = [n[0]-c0[0],n[1]+.0004-c0[1]]; I["c"] = [round(c0[0]+d[0],5),round(c0[1]+d[1],5)]; I["pupil"][0] = [round(a+b,5) for a, b in zip(I["pupil"][0],d)]; I["light"] = [[[round(a+b,5) for a, b in zip(c,d)],q,t] for c, q, t in I["light"]]; return L
LOOK = dict(name="Smith",speech=True,hair=HAIR,eye=("f7bd4e","dd8f27","84440f","3a1d10"),mouth="calm",mouth_y=1.6247,brow=(0,0,0),brow_color="2c5458",extra=soot,fine=dict(lines=wake(json.load(open(pathlib.Path(__file__).resolve().parent/"face_lines.json"))),ink="17110f",line="4a2a1e",shade="93604a",lip="935c44",lip2="ba7759",deep="4d2427",tongue="cf7873",droop=.27,dots=0,shine="d79c7a",lip_shine="d29a7d",split=1.6425))          # split: above it a face belongs to the eyes, below it to the mouth
#   her moods, measured on the drawn ones: brow = height, extra height of her left brow, tilt
MOOD_EYES = {"Happy":dict(low=.10,brow=(.0045,0,-.0085)),"Wink":dict(shut=("happy","left"),brow=(.0006,-.0056,.0010)),"Surprised":dict(droop=.18,wide=1.10,iris=.90,brow=(.0085,.0030,-.0100)),"Angry":dict(droop=.34,tilt=.18,low=.05,brow=(-.0088,0,.0135)),
 "Sad":dict(droop=.30,tilt=-.08,low=.05,shape="Sad",brow=(0,0,0)),"Pain":dict(shut=("blink","both"),brow=(-.0086,0,.0090),knit=True),"Worried":dict(droop=.22,iris=.94,shape="Sad",brow=(.0012,0,.0055)),"Wary":dict(droop=.44,tilt=.14,low=.16,brow=(-.0055,.0070,.0050)),"Bored":dict(droop=.56,low=.06,brow=(-.0010,0,0))}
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
    p["v"] = v.astype(np.float32); q = uh(p["v"]); jaw = np.array(LOOK["fine"]["lines"]["jaw"]).T; u = p["uv"].reshape(-1,3,2); c = q[p["t"]].mean(1); a = np.abs(u[:,:,0]).mean(1)/HS; A_ = np.abs(u[:,:,0])/HS; low = (c[:,2] < .046)&(uh(p["v"])[p["t"]][:,:,1] < np.minimum(np.interp(A_,*jaw)+.0004,1.604)).all(1); k_ = .0275*FIT.get("neck",1); on_neck = (cone(q.astype(np.float32),V(0,1.542,-.024),V(0,1.626,-.034),k_,k_+.0045)[t] < .0028).all(1)&(c[:,1] < 1.632); low |= on_neck; u[low] = [0,hp((0,1.560,0))[1]]; back = c[:,2] < -.02; u[back,:,0] = np.abs(u[back,:,0]); p["uv"] = u.reshape(-1,2)
kit.BRA_SIDE = 1.5; kit.head_uv = own_head_uv; import drawn_face
kit.TRIS.update({"Body":22000,"Hands":3200,"Eyelids":(30,18),"Head_Flesh":6000,"Underwear_Top":4400,"Underwear_Bottom":4600})
LOOK["tex"] = {"EarIn":FINE(drawn_face.ear(LOOK["fine"]["lines"]["ear"],PT,PT.SK,rgb("8f5f46"),rgb("6d4534"),rgb("2a1812")),(.055,.084,-.071,1.630),.00055),"Skin":FINE(skin_paint,BIG,.0050),"Under":C("e9dcc6","f7eedd","d6c6ab"),"Brass":FINE(brass_c,(.04,.04,0,0),.0010)}
def hair_p(X, Y, cols=HAIR, glow=1., root=.45, orange=None):
    """X: across a lock, Y: root to tip. Teal, darker where it comes out from under another lock, strand lines that get finer to the tip, one broken band of light. orange: where the tip color begins and where it is full."""
    b, l, d, tip = (rgb(k) for k in cols); X = X%1; c = full(X,b); c = mixc(c,d,root*np.clip(1-Y/.20,0,1)**1.3); c = mixc(c,mixc(full(X,rgb("44817a")),b,0*Y),.55*np.clip((Y-.55)/.45,0,1)) if orange is None else c
    q_x = np.clip((X-.05)/.64,0,1); c = mixc(c,d,np.clip(.62*np.exp(-(q_x/.11)**2)+.62*np.exp(-((1-q_x)/.11)**2),0,1)*(X < .72)*(1-.5*np.clip(Y,0,1)))          # darker where it meets its neighbors
    saw = lambda k, o: np.abs(((X*k+o)%1)-.5)*2; band = lambda lo, hi, e: ss(lo-e,lo+e,Y)*(1-ss(hi-e,hi+e,Y)); wave = .5+.5*np.sin(X*47+2*np.sin(X*19)); c = mixc(c,l,glow*(.34+.52*wave)*band(.215+.06*saw(13,.2)+.03*saw(31,.6),.395-.070*saw(17,.4)+.040*saw(37,.1),.016)*(X < .70)*np.clip(q_x*6,0,1)*np.clip((1-q_x)*6,0,1))          # a broad soft shine with a ragged edge
    c = mixc(c,l,.30*glow*band(.44+.03*saw(21,0),.56-.05*saw(15,.3),.020)*(((X*4.3+.4)%1) < .42)*(X < .66)); c = mixc(c,d,.16*(.5+.5*np.sin(X*83+3*np.sin(Y*2.1)))*(X < .72))
    if orange:                                             # the tip color comes in softly over about a third of the lock, along fine strands
        o0, o1 = orange; j_ = .45*saw(11,.35)+.30*saw(29,.8)+.25*saw(67,.1); e = o0+(o1-o0)*(.25+.5*j_); k_ = ss(e-.13,e+.11,Y); c = mixc(c,mixc(full(X,rgb("7d5f42")),tip,ss(.35,.8,k_)),np.clip(k_*1.25,0,1)); d = mixc(np.broadcast_to(np.asarray(d,float),c.shape),rgb("93492a"),k_); l = tip
    for x, a, y0, y1 in ((.075,.8,.04,1),(.13,.45,.42,.97),(.20,.70,.00,.55),(.27,.40,.38,.90),(.345,.85,.10,.93),(.42,.35,.00,.40),(.49,.65,.30,1),(.56,.45,.05,.62),(.625,.75,.18,.96)):
        q_l = np.abs(X-x-.010*np.sin(Y*5+x*30)); w = .0044*(1-.65*np.clip((Y-y0)/max(y1-y0,.1),0,1)); m = a*.62*np.clip(1.25-q_l/w,0,1)*np.clip((Y-y0)/.08,0,1)*np.clip((y1-Y)/.10,0,1); c = c*(1-m[...,None])+np.asarray(d)*m[...,None]
    return c
def horn_c(X, Y):                                          # three dark steps at the root, then one smooth light point, as on the design sheet
    c = full(X,rgb("6f5644")); c = np.where((Y > .30)[...,None],rgb("80634c"),c); c = np.where((Y > .43)[...,None],rgb("bd9166"),c); c = mixc(c,rgb("d8b384"),.8*np.clip((Y-.55)/.35,0,1)); c = mixc(c,rgb("3d2d25"),np.clip(1.4-np.abs(Y-.30)/.006,0,1)*.8+np.clip(1.4-np.abs(Y-.43)/.006,0,1)*.8); return mixc(c,rgb("eed3a6"),.55*np.exp(-((X-.30)/.05)**2)*(Y > .50)*(Y < .85))
HP = lambda **k: FINE(lambda X, Y: hair_p(X,Y,**k),(1,1,0,0),.0039)
LOW = ("33595a","56877f","1c3638","bf6237")
LOOK["tex"].update({"Hair":HP(),"HairBang":HP(orange=(.60,.90)),"HairTip":HP(cols=HAIR,glow=.35,root=.75,orange=(.44,.92)),"HairLow":HP(cols=LOW,glow=.15,root=.8,orange=(.40,.92)),"HairCap":HP(cols=("30585a","42706e","1f4143","30585a"),glow=.3,root=0),"HairCapLow":HP(cols=("254648","315759","1a3436","254648"),glow=0,root=0),"Horn":FINE(horn_c,(1,1,0,0),.0060)})
import smith_hair as SH_; from smith_hair import PROFILE, PTOP, EYE
LOCKS = {}                                                 # which color every lock has on the lock map, for the test render
HORN = ((.0720,1.7840,-.0220,.0148),(.0930,1.7960,-.0330,.0156),(.1130,1.8110,-.0450,.0148),(.1230,1.8280,-.0520,.0126),(.1190,1.8450,-.0470,.0090),(.1050,1.8590,-.0350,.0050),(.0860,1.8690,-.0230,.0008))          # her left horn, mirrored for the right: x, y, z, half thickness, from the front and the side of the design sheet
# ---------------------------------------------------------------- cloth, leather and steel
def blur(X, Y, *w):
    """Soft waves that run into each other: the base of the forge pattern and of the spots on steel."""
    a, b = X, Y
    for i, (f, k) in enumerate(w): a, b = a+k*np.sin(b*f+i*1.7), b+k*.7*np.sin(a*f*.83+i*2.3)
    return a, b
def shirt_c(X, Y):                                         # dark cloth, a little lighter on top, soft folds at the neck and side seams
    c = weave("3d4346","50575a","2c3134",.3)(X,Y); A = np.abs(X); d = rgb("262b2e"); c = mixc(c,rgb("4a5154"),.6*ss(1.30,1.46,Y)); c[line(A-(.128+.10*np.maximum(Y-1.24,0)),.0016,Y < 1.40)] = d
    for x0, x1, h0, h1 in ((.018,.060,1.470,1.452),(.012,.044,1.446,1.432),(.070,.108,1.462,1.440)): t = np.clip((A-x0)/(x1-x0),0,1); c[line(Y-(h0+(h1-h0)*t-.006*np.sin(np.pi*t)),.0013*np.sin(np.pi*np.clip(t,.12,.88)),(A > x0)&(A < x1))] = d
    return c
def pants_c(X, Y):                                         # olive work trousers. Front on the left half of the picture, back on the right half
    bk = X > .30; X = np.where(bk,X-.60,X); f = ~bk; c = weave("6b6049","766b53","554c3a",.16)(X,Y); A = np.abs(X); s, d, sh = rgb("a39877"), rgb("463f30"), rgb("574e3b"); dash = ((A*.7+Y)/.0140)%1 < .66
    def fold(ax, ay, bx, by, w, on, dark=False):          # a painted fold: a leaf of shade with a pointed end
        t = np.clip(((A-ax)*(bx-ax)+(Y-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2),0,1); m = on&(np.hypot(A-ax-t*(bx-ax),Y-ay-t*(by-ay)-.004*np.sin(np.pi*t)) < w*np.sin(np.pi*np.clip(t,.02,.98))**.8); c[m] = d if dark else sh
    for a in ((.070,.530,.140,.512,.0060),(.076,.448,.150,.420,.0075),(.062,.560,.090,.530,.0040),(.050,.700,.095,.725,.0045),(.045,.665,.080,.650,.0035)): fold(*a,f)
    for a in ((.060,.560,.150,.545,.0060),(.066,.455,.160,.432,.0070),(.150,.600,.090,.585,.0045),(.045,.770,.120,.795,.0045),(.050,.735,.105,.750,.0035)): fold(*a,bk)
    c[line(Y-.467-.010*np.sin((A-.115)*30),.0015,dash)] = s; c[line(X,.0022,Y > .83)] = d; c[line(A-.018,.0014,f&(Y > .95)&dash)] = s; c[line(A-.092,.0018,bk&(Y < .001))] = d
    c[line(Y-1.008-.06*(A-.075),.0020,bk&(A > .040)&(A < .112))] = d; c[line(Y-1.000-.06*(A-.075),.0012,bk&(A > .040)&(A < .112)&dash)] = s; return c
def apron_c(X, Y):
    """The wavy forge pattern: broad bands of light and dark that wander down the leather, like heat on steel."""
    a, b = blur(X*1.,Y*1.,(17,.012),(41,.006)); t = ss(1.02,1.22,Y); p = a*41*(1-.35*t)+2.3*np.sin(b*25+.5)+(.8+.5*t)*np.sin(b*57+a*30)+1.7*t*np.sin(b*39+a*23); w = np.sin(p); v = np.sin(p+1.9)
    c = full(X,rgb("84532f")); c = mixc(c,rgb("95613c"),.95*ss(.34,.46,w)); c = mixc(c,rgb("6f4629"),.95*ss(.52,.64,v)*(w < .34)); return mixc(c,rgb("a16c47"),.6*ss(.86,.93,w))
def steel_c(X, Y, base="7b7d84", light="9b9da5", dark="5f6168"):          # worn steel: flat gray with hard edged lighter and darker spots
    a, b = blur(X,Y,(61,.010),(130,.006),(260,.003)); w = np.sin(a*92)*np.sin(b*77+1)+.45*np.sin(a*190+b*120); c = full(X,rgb(base)); c = mixc(c,rgb(light),.80*ss(.62,.70,w)); return mixc(c,rgb(dark),.75*ss(-.70,-.78,w))
def knee_c(X, Y):                                          # a steel plate with a wide bevel: light from above, each edge its own tone
    a, b = np.abs(X)/.0460, np.abs(Y)/.0640; c = steel_c(X+.1,Y+.1,"868890","9da0a8","6b6d75"); e = np.minimum(.0460-np.abs(X),.0640-np.abs(Y)); side = (.0460-np.abs(X)) < (.0640-np.abs(Y)); m = e < .0150
    c[m&~side&(Y > 0)] = rgb("a2a5ad"); c[m&~side&(Y < 0)] = rgb("55575e"); c[m&side] = rgb("70727a"); c[line(e-.0150,.0008)] = rgb("3f4147"); return c
def glow_c(X, Y): return mixc(full(X,rgb("ffb24e")),rgb("ff8a34"),.35+.35*np.sin(X*160+Y*120))
def gold_c(X, Y): c = full(X,rgb("cf9c3e")); return mixc(c,rgb("e3b95c"),.6*ss(1.500,1.522,Y))
LOOK["tex"].update({"Shirt":FINE(shirt_c,(.54,.66,-.27,.90),.0028),"Gold":FINE(gold_c,(.20,.10,-.10,1.45),.0012),"Pants":FINE(pants_c,(1.18,.90,-.29,.26),.0030),"Apron":FINE(apron_c,(.36,.84,-.18,.62),.0021),"Leather":C("6e4630","7c5239","583625"),"LeatherDk":C("553526","62402f","44291d"),"Glove":C("7d5536","8a6140","694528"),"Boot":C("4f3527","5a3f30","3f291e"),"Sole":C("372c29","41352f","2a211e"),"Steel":FINE(steel_c,(.50,.50,-.25,0),.0016),"Knee":FINE(knee_c,(.0960,.1320,-.0480,-.0660),.0006),"SteelDk":C("5d5f66","6c6e75","4c4e55"),"Glow":(glow_c,TILE,.004)})
kit.TRIS.update({"Shirt_D0":5200,"Shirt_Collar":1300,"Pants_D0":8200,"Pants_Pocket_L":520,"Pants_Pocket_R":520,"Pants_Pocket_L_Flap":360,"Pants_Pocket_R_Flap":360,"Apron_D0":5200,"Apron_Straps":3400,"Belt":1500,"Pauldron_L_D0":1800,**{f"{a}_{s}_{b}":n for s in "LR" for a, b, n in (("Boot","D0",1900),("Boot","Toe",700),("Boot","Strap_1",430),("Boot","Strap_2",430),("Boot","Strap_3",400),("Boot","Strap_4",400),("Boot","Strap_5",340),("Glove","D0",2600),("Glove","Cuff",460),("Glove","Patch",240))},"Enchant_L":1000,"Enchant_R":1000})
# ---------------------------------------------------------------- shapes under the outfit
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); BELT = 1.085; KNEE = V(.112,.590,.10)
PA, PB_ = trousers(((.505,.000),(.440,.003),(.400,.008),(.360,.013),(.320,.016),(.280,.018),(.245,.018),(.215,.008),(.190,.004)),.0085,.5900,.178,.001,drop=.018,snug=True,bridge=.085,gap=.0045)
bag = lambda P: (.0070*np.sin((Y_(P)+.22*np.abs(X_(P)-.115)-.10*Z_(P))*96)*np.exp(-((Y_(P)-.440)/.040)**2)+.0045*np.sin((Y_(P)-.25*Z_(P))*88+1)*np.exp(-((Y_(P)-.545)/.045)**2)*ss(-.02,-.06,Z_(P))+.0060*np.exp(-((Y_(P)-.425)/.030)**2)+.0150*np.exp(-((Y_(P)-.940)/.075)**2)*ss(-.020,-.085,Z_(P))*ss(.012,.050,np.abs(X_(P)))).astype(np.float32)          # the legs bag over the boots, with a few soft folds, and the seat has room
PA, PB = ((lambda f: lambda P: f(P)-bag(P))(f) for f in (PA,PB_))
def d_shirt(P):
    """Distance to the outside of the shirt: close to her, and thinner where it is tucked into the trousers."""
    t = ss(1.150,1.095,P[...,1]); k = ss(1.455,1.480,P[...,1])*ss(.080,.067,np.hypot(P[...,0],P[...,2]+.025)); return np.minimum(d_trunk(P)-(.0092-.0055*k)*(1-t)-.0046*t,d_body(P)-.0050-.0036*ss(1.415,1.375,P[...,1])+.8*np.maximum(1.335-P[...,1],0))
hull_x, hull_z = .210, .127
def d_front(P):
    """The board an apron hangs on below the belt: flat in front of her thighs, curving back at the sides."""
    q = np.abs(X_(P))/hull_x; z = Z_(P); r = (q**3+(np.maximum(z,0)/hull_z)**3+1e-9)**(1/3); return ((r-1)*hull_z).astype(np.float32)
def d_apron(P):
    """Outer side of the leather apron: over the shirt, stretched a little under the chest, over the trousers and hanging free below the belt."""
    t = ss(1.120,1.035,P[...,1]); top = sm(d_shirt(P),ell(P,V(0,1.225,.018),V(.092,.150,.079)),.045)-.0082; low = np.minimum(sm(d_front(P),PB(P)-.0125,.018),PB(P)-.0125); return top*(1-t)+low*t
AP_H = ([.60,.700,.900,1.056,1.085,1.114,1.160,1.250,1.340,1.390,1.440],[.140,.137,.127,.112,.107,.103,.097,.092,.087,.083,.081])          # half its width, per height
ap_side = lambda P: absx(P)-np.interp(Y_(P),*AP_H).astype(np.float32)
def d_all(P):                                              # everything the belt lies on
    return np.minimum(np.minimum(d_shirt(P),PB(P)-.0004),d_apron(P)+.55*np.maximum(ap_side(P)+.004,0)+9.*np.maximum(-Z_(P),0))
def round_shell(base, out, inn, region, r=.0045):
    """A strap or plate with soft edges, so its ink line stays even. The slow distance to her body is only worked out close to the piece."""
    def f(P): g = np.asarray(region(P),np.float32); m = g < .014; o = g.copy(); d = base(P[m]); o[m] = smx(np.maximum(d-out,-(d+inn)),g[m],r); return o
    return f
box2 = lambda a, b, w, h, r=.006: (lambda x, z: np.hypot(np.maximum(x,0),np.maximum(z,0))+np.minimum(np.maximum(x,z),0)-r)(np.abs(a)-w+r,np.abs(b)-h+r)
def swap_back(name, shift):                                # triangles that look backward take their picture from the other half
    p = PARTS[-1]; assert p["name"] == name; v, t = p["v"], p["t"]; b = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2] < 0; p["uv"][np.repeat(b,3),0] += shift
def hold_seat():
    """Trousers next to the underwear take its bone weights, and their front seam stays with the hips. So nothing shows between the legs in a lunge, on her knees or in a run, also with plain bones."""
    from scipy.spatial import cKDTree
    p, u = (next(q for q in PARTS if q["name"] == n) for n in ("Pants_D0","Underwear_Bottom")); v = p["v"]*PETITE; d, j = cKDTree(u["v"]*PETITE).query(v,k=12); g = np.exp(-(d/.012)**2)+1e-9; near = (u["W"][j]*g[...,None]).sum(1)/g.sum(1,keepdims=True)
    m = (1-ss(.02,.05,d[:,0]))[:,None]; w = p["W"]*(1-m)+near*m; k = ((1-ss(.004,.030,np.abs(v[:,0])))*ss(.785,.800,v[:,1])*(1-ss(.880,.900,v[:,1]))*ss(.025,.055,v[:,2])*.8)[:,None]; w = w*(1-k); w[:,BI["Hips"]] += k[:,0]; p["W"] = w.astype(np.float32)
def apron_w(v):
    """Above the belt the apron moves with the shirt, below it with the thighs. In the middle it passes slowly from left to right, so it spans the gap like one hanging sheet."""
    v = np.asarray(v,float); w = noarm(v); q = v.copy(); q[:,0] = np.maximum(np.abs(v[:,0]),.075); q[:,2] = np.minimum(q[:,2],.085); u = noarm(q); l = ss(-.038,.038,v[:,0])
    for n, i in BI.items():
        if not n.startswith("Left") and not n.endswith("_L"): continue
        j = BI["Right"+n[4:] if n[:4] == "Left" else n[:-1]+"R"]; t = u[:,i]+u[:,j]; u[:,i], u[:,j] = t*l, t*(1-l)
    for a in ("Left","Right"): k = u[:,BI[a+"Leg"]].copy(); u[:,BI[a+"Leg"]] = 0; u[:,BI[a+"UpLeg"]] += k          # it ends above the knee, so the shin never pulls on it
    m = ss(1.062,1.022,v[:,1])[:,None]; return (w*(1-m)+u*m).astype(np.float32)
def sole(n, s, boot, a):
    """A thick flat sole with a clean edge, cut from the outline of the boot just above it, with a tread under the ball of the foot and a separate heel block."""
    c = a[[0,2]]+np.array([.005,.055]); t = np.arange(40)/40*2*np.pi; d = np.stack([np.sin(t),np.cos(t)],1); R_ = np.arange(.01,.22,.001); X = c+d[:,None]*R_[:,None]; Q_ = lambda h: np.where(X[...,0] < .012,1.,boot(np.stack([X[...,0],np.full(X.shape[:2],h),X[...,1]],-1).astype(np.float32))); f = np.min([Q_(h) for h in (.030,.038,.046)],0); e = np.array([R_[max(np.argmax(q > 0)-1,0)] for q in f])
    for _ in range(3): e = .25*np.roll(e,1)+.5*e+.25*np.roll(e,-1)
    o = c+d*(e+.0045)[:,None]; V_ = []; F_ = []; U_ = []; k = 0; m = np.array([s,1,1.])
    for lo, hi, z0, z1 in ((.0070,.0310,-9,9),(0,.0140,a[2]+.050,9),(0,.0140,-9,a[2]+.018)):          # the sole itself, the tread, the heel
        q = np.stack([o[:,0],np.clip(o[:,1],z0,z1)],1); v, f, u = loop_mesh([np.stack([(c+(q-c)*g)[:,0],np.full(40,h),np.clip((c+(q-c)*g)[:,1],z0,z1)],1)*m for h, g in ((lo,.985),(lo+.002,1.),(hi-.002,1.),(hi,.985))])
        w = v[f]; f, u = (f,u) if np.einsum("ij,ij->i",w[:,0]-v.mean(0),np.cross(w[:,1]-v.mean(0),w[:,2]-v.mean(0))).sum() > 0 else (f[:,::-1],u.reshape(-1,3,2)[:,::-1].reshape(-1,2)); V_.append(v); F_.append(f+k); U_.append(u); k += len(v)
    v = np.concatenate(V_); add(f"Boot_{n}_Sole",v,np.concatenate(F_),np.concatenate(U_),noarm(v),"Sole",.0022,False)
def stud(name, p, ax, W, r=.0060, h=.0035, tex="Brass", ol=.0010): hard(name,*tube([(*(p-ax[:,2]*.003),r,r),(*(p+ax[:,2]*h*.45),r*.95,r*.95),(*(p+ax[:,2]*h),r*.55,r*.55)],9,side=ax[:,0]),W,tex,ol)
# ---------------------------------------------------------------- the outfit
def outfit():
    # dark sleeveless shirt with a high gold collar
    arm_ = Pc([1.24,1.29,1.32,1.35,1.385,1.41,1.44,1.47,1.50,1.56],[.32,.235,.190,.156,.1285,.1220,.1245,.128,.134,.145]); hole = lambda P: np.maximum(absx(P)-arm_(np.clip(Y_(P),1.24,1.56)).astype(np.float32),(d_trunk(P)-both(d_arm)(P)-.0010-.0320*ss(1.405,1.365,Y_(P))-.9*np.maximum(Y_(P)-1.390,0))*.7); ts = both(d_shirt); neck = V(0,1.455,-.0250), V(0,1.545,-.0250); ck = lambda P: cone(P,*neck,.0812,.0566)
    sm_part("Shirt_D0",lambda P: np.maximum(np.maximum(np.maximum(ts(P),np.maximum(np.minimum(Y_(P)-1.462,.0004-ck(P)),Y_(P)-1.512)),np.maximum(np.maximum(1.040-Y_(P),np.where(Y_(P) > 1.45,.050-np.hypot(X_(P),Z_(P)+.025),-1.)),hole(P))),-(d_trunk(P)+.012)),(-.25,.85,-.20),(.25,1.47,.21),.0036,10500,"Shirt",W=noarm,sided=True,nfix=lambda v, n: n)
    cb = lambda P: np.minimum(ck(P),d_shirt(P)+.0016); sm_part("Shirt_Collar",lambda P: np.maximum(np.maximum(cb(P)-.0054,-(cb(P)+.0010)),np.maximum(np.maximum(np.maximum(1.4790+.06*np.maximum(-Z_(P)-.02,0)-Y_(P),ck(P)-.0085),Y_(P)-1.537-.10*np.maximum(-Z_(P)-.02,0)),.0012+.10*np.maximum(Y_(P)-1.500,0)-np.where(Z_(P) > 0,absx(P),1.))),(0,1.40,-.14),(.14,1.50,.11),.0021,3400,"Gold",W=noarm,ol=.0018,nfix=lambda v, n: n)
    # olive work trousers with cargo pockets and steel knee plates
    pants_part("Pants_D0",PA,(0,.27,-.22),(.28,1.02,.19),12500); swap_back("Pants_D0",.60); hold_seat()
    pk = lambda P, h, a, b: np.maximum(box2(Z_(P)+.004+.10*(Y_(P)-.83),Y_(P)-h,a,b),.10-X_(P))
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Pants_Pocket_{n}",round_shell(PB,.0075,.0020,lambda P: pk(P,.815,.052,.078),.004),s,(.08,.60,-.09),(.24,1.0,.09),.0036,900,"Pants",W=noarm,ol=.0018); one(f"Pants_Pocket_{n}_Flap",round_shell(PB,.0118,-.0040,lambda P: pk(P,.884-.20*np.abs(Z_(P)+.01),.0555,.0240),.003),s,(.08,.75,-.09),(.24,1.0,.09),.0034,600,"Pants",W=noarm,ol=.0018)
        p, ax = on((KNEE[0],KNEE[1],KNEE[2]),.0060,PB); m = np.array([s,1,1.]); mx = np.diag([s,1.,1.]); W_ = at_(p*m); hard(f"Knee_{n}",*loop_mesh([(p+(np.array([[-a,-b,0],[-a*.96,b,0],[a*.96,b,0],[a,-b,0]])+[0,0,z])@ax.T)@mx for a, b, z in ((.0440,.0620,-.016),(.0460,.0640,.0015),(.0300,.0490,.0115))]),W_,"Knee",.0020); PARTS[-1]["uv"] = np.stack([((PARTS[-1]["v"]*m-p)@ax[:,k])[PARTS[-1]["t"].reshape(-1)] for k in (0,1)],1).astype(np.float32); q = p+ax[:,2]*.0118; hard(f"Knee_{n}_Glow",*pad(q,(.0185,.074,.0050),ax,((-.5,.9),(-.47,1.),(.47,1.),(.5,.9)),8),W_,"Glow",.0010); PARTS[-1]["v"] = (PARTS[-1]["v"]*m).astype(np.float32); PARTS[-1]["t"] = PARTS[-1]["t"][:,::-1] if s < 0 else PARTS[-1]["t"]
    # brown leather apron with crossed straps on her back
    ab = both(d_apron); bib = lambda P: np.maximum(np.maximum(Y_(P)-1.410,.664+1.05*X_(P)**2-Y_(P)),np.maximum(ap_side(P),.008-Z_(P)))
    sm_part("Apron_D0",round_shell(ab,0.,.0042,bib,.003),(-.17,.60,-.02),(.17,1.45,.24),.0028,14000,"Apron",W=apron_w,sided=True,ol=.0024,nfix=lambda v, n: n)
    seg = lambda P, a, b, w: (lambda q, d_: np.linalg.norm(q-np.clip((q@d_)/(d_@d_),0,1)[...,None]*d_,axis=-1)-w)(np.stack([X_(P)-a[0],Y_(P)-a[1]],-1),np.array([b[0]-a[0],b[1]-a[1]])); w_s = .0128
    def strap(P):
        f = np.maximum(np.maximum(np.abs(np.abs(X_(P))-.0665)-w_s,1.392-Y_(P)),.000-Z_(P)); b = np.maximum(np.minimum(seg(P,(.069,1.462),(-.092,1.160),w_s),seg(P,(-.069,1.462),(.092,1.160),w_s)),Z_(P)-.004); top = np.maximum(np.abs(np.abs(X_(P))-.0675)-w_s,1.440-Y_(P)); r = np.maximum(np.abs(Y_(P)-1.160+.012*np.cos(np.clip(X_(P)/.10,-1.5,1.5)*np.pi)*(Z_(P) < 0))-.0100,np.where((absx(P) < .090)&(Z_(P) > 0),.01,-1.)); return np.minimum(np.minimum(f,b),np.minimum(top,r))
    sm_part("Apron_Straps",round_shell(ts,.0036,.0034,strap,.0035),(-.25,1.05,-.19),(.25,1.49,.22),.0028,8000,"LeatherDk",W=noarm,sided=True,ol=.0018,nfix=lambda v, n: n)
    for i, s in enumerate((1,-1)): p, ax = on((s*.0665,1.392,.16),.0004,ab); stud(f"Apron_Rivet_{'LR'[i]}_1",p,ax,at_(p),.0072,.0040)
    # belt with a square gold buckle, two pouches and her work hammer
    al_ = both(d_all); sm_part("Belt",round_shell(al_,.0058,.0010,lambda P: np.abs(Y_(P)-BELT)-.0285),(0,.90,-.22),(.26,1.16,.19),.0034,3000,"Leather",W=noarm,ol=.0024,nfix=lambda v, n: n)
    p, ax = on((0,BELT,.17),.0105,al_); ax = np.eye(3); f, pin = frame_buckle(p,ax,.066,.068,.0064); hard("Belt_Buckle",*f,at_(p),"Brass",.0020); hard("Belt_Buckle_Pin",*pin,at_(p),"Brass",.0012)
    for i, (x, h, z, w, g) in enumerate(((.148,1.032,.070,.074,.104),(.140,1.026,-.090,.068,.098))):
        p, ax = on((x,h,z),.0220,al_); W_ = at_(p); n = f"Pouch_{i+1:02d}"; hard(n,*pad(p-ax[:,1]*.006,(w,g,.044),ax,((-.5,.84),(-.40,.99),(.0,1.),(.36,.96),(.44,.90))),W_,"Leather",.0024); hard(n+"_Flap",*pad(p+ax[:,1]*g*.26+ax[:,2]*.0014,(w*1.09,g*.52,.0500),ax,((-.5,.86),(-.38,.98),(.30,1.),(.5,.82))),W_,"Leather",.0022)
        for k, e in ((-1,"A"),(1,"B")): stud(f"{n}_Stud_{e}",p+ax[:,1]*g*.12+ax[:,0]*k*w*.27+ax[:,2]*.0262,ax,W_,.0056,.0030)
        q, a2 = on((x,BELT,z*.96),.0085,al_); r = p+ax[:,1]*g*.45-ax[:,2]*.014; c = (q+r)/2; b = np.stack([a2[:,0],unit_(q-r),np.cross(a2[:,0],unit_(q-r))],1); hard(n+"_Loop",*pad(c,(.030,np.linalg.norm(q-r)+.044,.0085),b),W_,"LeatherDk",.0016)
    hx, hh = -.141, 1.098; p, ax = on((hx,hh-.02,.16),.0410,al_); d_ = unit_(np.array([ax[0,2]*.55,0,ax[2,2]])); ax = np.stack([np.cross([0,1.,0],d_),[0,1.,0],d_],1); p = np.array([p[0],hh,p[2]]); W_ = at_((hx,.960,.10)); m90 = np.stack([ax[:,1],ax[:,0],-ax[:,2]],1)          # the head lies across her hip
    hard("Hammer_Head",*pad(p,(.066,.176,.062),m90,((-.5,.90),(-.47,1.),(-.30,1.),(-.285,.86),(.285,.86),(.30,1.),(.47,1.),(.5,.90)),12,7.),W_,"Steel",.0026); V__ = PARTS[-1]["v"]; PARTS[-1]["uv"] = np.stack([(V__-p)@ax[:,0],(V__-p)@ax[:,1]+.25],1)[PARTS[-1]["t"].reshape(-1)].astype(np.float32)
    hard("Hammer_Head_Glow",*pad(p+ax[:,2]*.0268,(.070,.0145,.0050),ax,((-.5,.9),(-.3,1.),(.3,1.),(.5,.9)),8),W_,"Glow",.0010)
    e = p-ax[:,1]*.262; hard("Hammer_Handle",*tube([(*(p-ax[:,1]*.020),.0150,.0150),(*(p-ax[:,1]*.120),.0142,.0142),(*(p-ax[:,1]*.180),.0156,.0156),(*(e+ax[:,1]*.016),.0150,.0150)],10,side=ax[:,0]),W_,"LeatherDk",.0020); hard("Hammer_Ring",*tube([(*(p-ax[:,1]*.032),.0186,.0186),(*(p-ax[:,1]*.052),.0186,.0186)],10,side=ax[:,0]),W_,"Brass",.0014); hard("Hammer_Pommel",*tube([(*(e+ax[:,1]*.026),.0185,.0185),(*(e+ax[:,1]*.022),.0205,.0205),(*(e+ax[:,1]*.003),.0205,.0205),(*e,.0180,.0180)],10,side=ax[:,0]),W_,"LeatherDk",.0018)
    q, a2 = on((hx,BELT-.012,.16),.0040,al_); r = p-ax[:,1]*.078; R = np.array([[-.0190,-.0190],[-.0190,.0165],[-.0110,.0195],[.0110,.0195],[.0190,.0165],[.0190,-.0190]]); back = min(-.0190,float((q-r)@ax[:,2])-.004); R[R[:,1] < 0,1] = back; Q = np.array([[a*k,z*k if z > 0 else z+(.004 if k < 1 else 0)] for k in (1.,.84) for a, z in R])          # a leather loop, sewn to the belt, that holds the handle
    X_l = [[r+ax[:,0]*a+ax[:,2]*z+ax[:,1]*h_ for a, z, h_ in ((*Q[i],-.011),(*Q[i],.011),(*Q[i+6],.011),(*Q[i+6],-.011))] for i in range(6)]; hard("Hammer_Loop",*loop_mesh(X_l,True),W_,"Leather",.0014)
    # steel plate on her left shoulder, one gold rivet, a leather strap below it
    pc, pn = V(.1420,1.4180,-.0200), unit_(np.array([.72,.69,.0])); pd = lambda P: ell(P,pc,V(.0860,.0860,.0860)); lip = lambda P: np.maximum(.004-(P-pc)@pn.astype(np.float32)-1.6*(Z_(P)+.020)**2*ss(1.470,1.410,Y_(P)),.1010-X_(P)+.9*(Z_(P)+.020)**2); W_p = lambda v: np.tile((lambda a: a/a.sum())(.58*only("LeftShoulder",v[:1])[0]+.42*only("LeftArm",v[:1])[0]),(len(v),1)).astype(np.float32)
    sm_part("Pauldron_L_D0",lambda P: smx(np.maximum(pd(P)-.0042*ss(-.0140,-.0105,lip(P)),-(pd(P)+.0060)),lip(P),.0025),(.05,1.34,-.13),(.26,1.56,.10),.0028,5200,"Steel",W=W_p,ol=.0026,sided=True)
    p, ax = on((.178,1.485,.040),.0000,pd); stud("Pauldron_L_Stud",p,ax,W_p,.0105,.0060)
    # her boots: thick soles, steel caps, crossed straps
    a = J["Foot"]; ft = lambda P: sm(path(P,[(a+V(0,-.004,-.022),.0460),(a+V(.002,-.030,.030),.0480),(a+V(.006,-.042,.098),.0400)],.034),ell(P,a+V(.008,-.042,.132),V(.0580,.0400,.0700)),.020); top_ = .392
    lg2 = lambda P: path(P,[(a+V(0,.01,-.004),.0500),(lc(.090),.0540),(lc(.122),.0560),(lc(.147),.0610),(lc(.171),.0660),(lc(.210),.0725),(lc(.235),.0750)],.03); sl = lambda P: .0040*np.exp(-((Y_(P)-.135)/.030)**2)*np.sin((Y_(P)+.16*Z_(P))*135); bt = lambda P: sm(sm(ft(P),lg2(P),.036),d_leg(P)-.0050,.014)-sl(P); bx = lambda P: np.where(Y_(P) > .27,np.minimum(bt(P),PB(P)-.0016),bt(P)); b = lambda P: np.maximum(np.maximum(bx(P),Y_(P)-top_),.024-Y_(P)); vee = lambda P: np.where(Z_(P) > lc(.2)[2],(Y_(P)-.318)*.32-np.abs(X_(P)-lc(.2)[0]),-1.); tc = a[2]+.108
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",lambda P: np.maximum(b(P),np.minimum(vee(P),bx(P)+.0120)),s,(.02,0,-.16),(.29,top_+.02,.25),.0044,3200,"Boot",W=noarm,ol=.0026); sole(n,s,b,a); m = np.array([s,1,1.])
        one(f"Boot_{n}_Toe",lambda P: np.maximum(np.maximum(bt(P)-.0040,-(bt(P)+.0010)),np.maximum(tc+.55*np.maximum(Y_(P)-.055,0)+3.*(X_(P)-a[0])**2-Z_(P),.0290-Y_(P))),s,(.02,0,-.02),(.29,.15,.25),.0036,1400,"Steel",W=noarm,uv=lambda v: np.stack([v[:,0]-s*.13,v[:,2]+.10+v[:,1]],1),ol=.0022)
        for k, (x, h, z) in enumerate(((.105,.085,.115),(.168,.085,.115),(.137,.050,.200))): p, ax = on((x,h,z),.0040,bt); stud(f"Boot_{n}_Toe_Stud_{'ABC'[k]}",p*m,np.diag(m)@ax,lambda v: noarm(np.repeat((p*m)[None].astype(np.float32),len(v),0)),.0052,.0030,"Brass" if k < 2 else "SteelDk",.0008)
        for k, (h, sx, sz, w, o) in enumerate(((.268,.62,.0,.0130,.0052),(.268,-.62,.0,.0130,.0088),(.160,.48,.0,.0110,.0052),(.160,-.48,.0,.0110,.0088),(.327,.0,.0,.0145,.0070))): one(f"Boot_{n}_Strap_{k+1}",round_shell(bx,o,-.0002 if o < .006 else .0010 if k == 4 else -.0040,lambda P: np.abs(Y_(P)-h-sx*(X_(P)-.131)-sz*(Z_(P)+.05))/np.sqrt(1+sx*sx)-w,.003),s,(.02,.05,-.16),(.29,.42,.14),.0036,800,"LeatherDk" if k < 4 else "Leather",W=noarm,ol=.0016)
        p, ax = on((.190,.327,.0),.0070,bx); stud(f"Boot_{n}_Stud",p*m,np.diag(m)@ax,noarm,.0060,.0035)
        # gloves without fingers, with a wide shaft and a gold edge
        fl = lambda P: .0036+.0125*ss(-.050,-.118,al(P)); gs = lambda P: gl(P)-fl(P)-.0016*np.exp(-((al(P)+.034)/.016)**2)*np.sin(al(P)*420); one(f"Glove_{n}_D0",lambda P: np.maximum(np.maximum(gs(P),-(gs(P)+.0034)),np.maximum(-.122-al(P),al(P)-.0880)),s,(.24,.74,-.13),(.68,1.24,.15),.0026,6200,"Glove",W=glove_w,ol=.0018,nfix=lambda v, n: n)
        one(f"Glove_{n}_Cuff",round_shell(gs,.0040,.0050,lambda P: np.abs(al(P)+.119)-.0095,.003),s,(.22,.90,-.13),(.52,1.28,.13),.0032,900,"Brass",W=skin_arm,ol=.0020)
        o_ = unit_(np.array([.60,.50,-.10])-d2*np.dot([.60,.50,-.10],d2)); sd = unit_(np.cross(d2,o_)); one(f"Glove_{n}_Patch",round_shell(gs,.0034,.0010,lambda P: np.maximum(box2(al(P)+.080,(q_(P)-HD)@sd.astype(np.float32),.0250,.0170,.004),.002-(q_(P)-HD)@o_.astype(np.float32)),.002),s,(.22,.90,-.13),(.52,1.28,.13),.0030,500,"Leather",W=skin_arm,ol=.0012)
        for k, (u, w) in enumerate(((-.098,-.010),(-.098,.010),(-.062,-.010),(-.062,.010))): p, ax = on(HD+d2*u+sd*w+o_*.06,.0034,gs); stud(f"Glove_{n}_Stud_{'ABCD'[k]}",p*m,np.diag(m)@ax,lambda v: skin_arm(np.repeat((p*m)[None],len(v),0)),.0036,.0024,"Brass",.0008)
        # glowing bands round both upper arms: three lines with short links, one piece on each side
        import body as BD_; th = lambda P: (np.arctan2((q_(P)-A0)@BD_._RM[:,2],(q_(P)-A0)@BD_._RM[:,0])/(2*np.pi))%1; R_ = (.098,.126,.154); w = .0050
        def rings(P): t, k = th(P), al2(P); f = np.min([np.abs(k-r) for r in R_],0)-w; g = lambda o, n_, h0: np.maximum(np.abs(((t*n_+o)%1)-.5)/n_*.29-w*.9,np.abs(k-h0)-.0140); return np.minimum(f,np.minimum(g(.10,4,.112),g(.60,4,.140)))
        one(f"Enchant_{n}",round_shell(d_arm,.0030,.0012,rings,.0016),s,(.12,1.15,-.10),(.34,1.45,.09),.0024,2600,"Glow",W=skin_arm,ol=.0010)
def head_extras():
    W = {"Back_Low":back_w,"Back_Mid":back_w,"Nape":back_w,"Side_L":side_w(1),"Side_R":side_w(-1)}; ol_ = {"Hair":.0018,"HairBang":.0018,"HairTip":.0016,"HairLow":.0014}
    for name, g, V_, F_, U_, tex, col in SH_.locks(): LOCKS[name] = col; v = (V_-HC0)*HS+HC; add(name,v,F_,U_,W.get(g,HW)(v),tex,ol_[tex],False); PARTS[-1]["smooth"] = True
    def dome(P): Q = (P-HC)/HS+HC0; D = Q-EYE; r = np.linalg.norm(D,axis=-1); L_ = np.broadcast_to(Q,Q.shape); q = SH_.level(np.stack([L_[...,0],np.minimum(L_[...,1],PTOP-.0005),L_[...,2]],-1))+1; w = np.interp(L_[...,1],PROFILE[:,0],PROFILE[:,1]); return np.maximum((q-1)*np.minimum(w,.10)*HS+.0380-.0190*ss(1.690,1.745,L_[...,1])-.0060*ss(1.760,1.800,L_[...,1]),(L_[...,1]-PTOP+.0130+1.9*(L_[...,0]**2+(L_[...,2]+.030)**2))*HS).astype(np.float32)
    cov = lambda P: np.minimum(dome(P),np.maximum(d_head(P)-.0030,P[...,1]-hp((0,1.782,0))[1]))
    fn = lambda P: np.maximum(np.maximum(cov(P),-(d_head(P)+.008)),np.maximum(np.maximum(hp((0,1.800,0))[1]-np.where(P[...,0] > 0,1.55*np.maximum(P[...,0]-.034,0),2.10*np.maximum(-P[...,0]-.016,0))-1.70*np.maximum(.052-(P[...,2]-HC[2]),0),np.minimum(hp((0,1.786,0))[1]-1.10*np.maximum(np.abs(P[...,0])-.055,0)-1.70*np.maximum(.034-(P[...,2]-HC[2]),0),hp((0,1.690,0))[1])),hp((0,1.606,0))[1]+.9*np.maximum(P[...,2]-HC[2]+.040,0))-P[...,1])          # a smooth closed cap under the locks, so no gap shows skin or air
    cut = hp((0,1.700,0))[1]
    for name, f, tris, tex, ol in (("Hair_Cap",lambda P: np.maximum(fn(P),cut-.002-P[...,1]),1500,"HairCap",0),("Hair_Cap_Low",lambda P: np.maximum(fn(P),P[...,1]-cut+.0005),1000,"HairCapLow",0)): v, t = surface(f,*fit((0,1.40,-.20),(.14,1.80,.15)),.0040,tris); n = grad(cov,v); t = orient(v,t,grad(f,v)); q = (v-HC)/HS+HC0; add(name,v,t,np.stack([np.abs(np.arctan2(q[:,0],q[:,2]+.024))/np.pi*3,.40+.60*np.clip((1.730-q[:,1])/.12,0,1)],1),HW(v),tex,ol,True)
    v, t = solid(d_ear,(.05,1.48,-.08),(.13,1.70,.04),.0016,1300); n = grad(d_ear,v); t = orient(v,t,n)
    for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}_Flesh",v[u],i.reshape(-1,3),np.stack([uh(v[u])[:,2],uh(v[u])[:,1]],1),HW(v[u]),"EarIn",.0014,n=n[u])
    for s, n in ((1,"L"),(-1,"R")):                         # small horns that grow out of the hair, sweep out and curl up, each with a gold band
        K = [(*hp((s*x,h,z)),r*HS,r*HS) for x, h, z, r in HORN]; v, t, u = tube(K,14,22,side=(0,0,1)); L_ = u[:,1].max(); hard(f"Horn_{n}",v,t,u/np.array([.02*14,L_]),HW,"Horn",.0016); PARTS[-1]["smooth"] = True; C_ = cr([np.array(k) for k in K],60)
        for j, (a, b) in enumerate(((14,22),)): q = C_[a:b+1]; g = .0024*HS; e0, e1 = (q[0][:3]-q[1][:3])*.12, (q[-1][:3]-q[-2][:3])*.12; hard(f"Horn_{n}_Band_{j+1}",*tube([(*(q[0][:3]+e0),q[0][3]*.92,q[0][3]*.92),*[(*k[:3],k[3]+g,k[3]+g) for k in q],(*(q[-1][:3]+e1),q[-1][3]*.92,q[-1][3]*.92)],14,side=(0,0,1)),HW,"Brass",.0012); PARTS[-1]["smooth"] = True
def save(path_, dressed=True, hair=True):
    PARTS.clear(); body_parts(fine=True); P = dict(LOOK); h_ = next(p for p in PARTS if p["name"] == "Head_Flesh"); h_["ol"] = .0010; tidy_head_uv(h_)          # a thin line, so no ring shows round the tip of her nose
    if dressed: outfit()
    if hair: head_extras()
    if dressed and "--nocover" not in sys.argv: gone = [n for n in ("Shirt_D0","Shirt_Collar","Pants_D0","Knee_L","Knee_R","Apron_D0","Apron_Straps","Belt","Pouch_01","Pouch_02","Hammer_Head","Hammer_Handle","Pauldron_L_D0","Boot_L_D0","Boot_R_D0","Boot_L_Toe","Boot_R_Toe","Glove_L_D0","Glove_R_D0","Enchant_L","Enchant_R") if n not in {p["name"] for p in PARTS}]; assert not gone, f"missing: {gone}"
    S_ = spec(P);  used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"label":"SK_Smith","shape":SH,"locks":LOCKS,"damage":{"Shirt":{"fine":.014},"Pants":{"depth":.036},"Boot_L":{"depth":.030},"Boot_R":{"depth":.030}},"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"],"fine":True,"shades":{"EarIn":"skin:peach","Face":"face:peach","Lids":"face:peach","Iris":"face:peach","Skin":"peach",**{k: "lilac" for k in ("Hair","HairBang","HairTip","HairLow","HairCap","HairCapLow")},**{k: "soft" for k in ("Horn","Under","Shirt","Gold","Apron","Leather","LeatherDk","Glove","Boot","Sole","Steel","SteelDk","Knee","Brass")},"Glow":"glow","Pants":"soft"}}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    if dressed and "--nocover" not in sys.argv: cover.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    ink_ = ink.weights(PARTS,lining=("Apron_D0",),seams=(("Shirt_Collar","Shirt_D0"),)) if dressed else {}
    for i, p in enumerate(PARTS):
        if i in ink_: arr[f"{i}_ink"] = ink_[i]
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]; save(a[0] if a else "smith.npz","--bare" not in sys.argv and "--body" not in sys.argv,"--body" not in sys.argv)
    if not any(q in sys.argv for q in ("--bare","--body","--nocover")): import extras; extras.finish(a[0] if a else "smith.npz")          # --bare: body, underwear and hair. --body: body and underwear only
