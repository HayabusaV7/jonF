from kit import *
from PIL import Image
rgb = lambda h: np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
noise = lambda x, y, s=0: np.modf(np.abs(np.sin(np.floor(x)*127.1+np.floor(y)*311.7+s*17.3)*43758.5453))[0]
mixc = lambda c, col, m: c*(1-m[...,None])+col*m[...,None]
g2 = lambda dx, dy, a, b: np.exp(-(dx/a)**2-(dy/b)**2)
TONE = np.ones(3)                                         # skin tone: 1,1,1 is the first Brawler skin. Use tone() to change it
sk = lambda h: rgb(h)*TONE
SK, SD, BL, LT = rgb("f2bd97"), rgb("d98a6c"), rgb("ec7f6c"), rgb("ffe0c0")
def tone(base, blush=None, light=None, shade=None):
    """Repaints skin around a new base color."""
    global TONE, SK, SD, BL, LT
    TONE = rgb(base)/rgb("f2bd97"); SK = rgb(base); SD = rgb(shade) if shade else rgb("d98a6c")*TONE; BL = rgb(blush) if blush else rgb("ec7f6c")*TONE; LT = rgb(light) if light else np.minimum(rgb("ffe0c0")*TONE,1)
full = lambda X, c: np.ones(X.shape+(3,))*c
def skin_c(X, Y):                                         # painted light and shade for the female base
    bk = X > .62; X = np.where(bk,X-1.24,X); c = full(X,SK); A = np.abs(X); u = U(Y)               # right half of the picture is her back
    for m, s in ((g2(X,u-.742,.0050,.026),.7),(g2(X,u-.640,.0038,.022),.45),(g2(A-.052,u-(.806+.03*np.maximum(A-.05,0)),.036,.0016),.35),(g2(A-(.088-(.556-u)*1.0),u-.535,.006,.022),.40)): c = mixc(c,SD,(m > .45)*s)
    for m, s in ((g2(A-.078,u-.752,.016,.006),.7),(g2(A-.120,u-.420,.010,.034),.55),(g2(A-.108,u-.215,.007,.026),.5)): c = mixc(c,LT,(m > .5)*s)
    c = mixc(c,sk("a8553f"),(g2(X,u-.6062,.0040,.0046) > .4)*.9); c = mixc(c,BL,g2(A-.092,u-.290,.028,.015)*.5); c = mixc(c,BL,g2(A-.140,u-.795,.024,.014)*.45); c = mixc(c,BL,g2(A-.47,Y-.90,.05,.05)*.35)
    c[(u > .8385)&(A < .030)] = sk("d98f70"); b = full(X,SK); b = mixc(b,SD,(g2(X,u-.690,.0050,.080) > .45)*.55); b = mixc(b,BL,g2(A-.140,u-.795,.024,.014)*.45); b = mixc(b,BL,g2(A-.47,Y-.90,.05,.05)*.35); return np.where(bk[...,None],b,c)
w_, up_, lo_ = .0285, .0185, .0155; hx_ = lambda X: X/HS; hy_ = lambda Y: (Y-HC[1])/HS+HC0[1]; ex0, ey0 = EX/HS, 1.6680
def lids(x, y, droop):
    ex = np.abs(x)-ex0; ey = y-ey0-.16*ex; u = np.clip(ex/w_,-1,1); t = up_*np.clip(1-np.abs((u+.05)/1.05)**2.6,0,1)**.75; b = -lo_*np.clip(1-np.abs((u-.06)/1.06)**2.3,0,1)**.75
    return ex, ey, np.minimum(t,up_*(1-droop)+.05*ex), b
LIP = [rgb("b8434a"),rgb("d9605e"),rgb("ffb3a4")]
def mouth_c(c, mx, dy, kind):
    """The mouths used by expressions only. mx, dy: distance from the middle of the mouth."""
    ink, deep, white, tongue = rgb("6e1f28"), rgb("6b1a28"), rgb("fffdf6"), rgb("e0706a")
    if kind == "laugh":                                   # open, corners up
        hw = .0165; q = np.clip(1-(mx/hw)**2,0,1); top = 14*mx**2-.0005; low = top-.0150*q**.62; m = (np.abs(mx) < hw)&(dy < top)&(dy > low); e = (np.abs(mx) < hw+.0016)&(dy < top+.0018)&(dy > low-.0018); c[(np.abs(mx) < hw*.55)&(dy <= low-.0010)&(dy > low-.0040)] = LIP[1]; c[e] = ink; c[m] = deep; c[m&(dy > top-.0042)] = white; c[m&(np.hypot(mx/.0085,(dy+.0135)/.0050) < 1)] = tongue
    elif kind == "oh":                                    # small round mouth
        d = np.hypot(mx/.0062,(dy+.0010)/.0080); c[d < 1.55] = LIP[1]; c[d < 1.28] = ink; c[d < 1] = deep; c[(d < 1)&(dy < -.0040)] = tongue
    elif kind == "grit":                                  # teeth together, corners down
        hw = .0145; ml = dy+12*mx**2; q = np.clip(1-(mx/hw)**4,0,1); m = (np.abs(mx) < hw)&(np.abs(ml) < .0046*q**.5); c[(np.abs(mx) < hw+.0018)&(np.abs(ml) < .0046*q**.5+.0018)] = ink; c[m] = white; c[m&(np.abs(ml) < .0008)] = rgb("b9a7b0"); c[m&(np.abs((mx/.0062)%1-.5) < .14)] = rgb("d8cad2")
    elif kind == "calm":                                  # a wide, thin line that turns up a little at both ends, with quiet lips
        hw = .0250; ml = dy-5.4*mx**2; q = np.clip(1-(mx/.0125)**2,0,1); c[(ml > 0)&(ml < .0030*q**.8-.0009*np.exp(-(mx/.003)**2))] = LIP[0]; c[(ml < 0)&(ml > -.0062*q**.6)&(q > 0)] = LIP[1]; c[(np.abs(mx) < .0060)&(np.abs(ml+.0082) < .0010)] = SD; c[(np.abs(mx) < hw)&(np.abs(ml) < .0010)] = rgb("5e1a24"); c[(np.abs(mx) > hw-.0040)&(np.abs(mx) < hw)&(np.abs(ml) < .0010)] = rgb("96554f")
    else:                                                 # closed lips: soft smile, frown or flat
        k, hw = {"soft":(24,.0135),"frown":(-26,.0125),"flat":(0,.0105)}[kind]; ml = dy-k*mx**2+(.0018 if k > 0 else -.0018 if k < 0 else 0); q = np.clip(1-(mx/hw)**2,0,1)
        c[(np.abs(mx) < hw*.82)&(ml > 0)&(ml < .0042*q**.8-.0013*np.exp(-(mx/.003)**2))] = LIP[0]; c[(np.abs(mx) < hw*.76)&(ml < 0)&(ml > -.0058*q**.7)] = LIP[1]; c[(np.abs(mx+.002) < .0040)&(np.abs(ml+.0032) < .0009)] = LIP[2]; c[(np.abs(mx) < hw)&(np.abs(ml) < .0011)] = rgb("5e1a24")
    return c
FACE_PX, FACE_SS = .0020, 1                              # size of a painted pixel on the face in meters, and how many spots per pixel are looked at. A character with a drawn face sets both, see shared/fine_face.py
def face_spec(f): return (f,FR,FACE_PX) if FACE_SS == 1 else (f,FR,FACE_PX,FACE_SS)
def make_face(P):
    if P.get("fine"): import sys, fine_face, drawn_face; return (drawn_face if "lines" in P["fine"] else fine_face).make(P,sys.modules[__name__])          # lines: traced from her own face sheet
    dr, mouth, acc = P["droop"], P["mouth"], rgb(P["lash"]); E = P.get("expr") or {}; brow = E.get("brow",P["brow"]); dr = E.get("droop",dr); mouth = E.get("mouth",mouth)          # expr: see Tools/shared/expressions.py. Without it nothing changes
    def shut(x): s = E.get("shut"); return np.zeros(np.shape(x),bool) if not s else np.asarray(x) < 0 if s[1] == "right" else np.asarray(x) > 0 if s[1] == "left" else np.ones(np.shape(x),bool)
    def eye(x, y):
        ex, ey, t, b = lids(x,y,dr)
        if "tilt" in E: t = np.minimum(t,np.maximum(up_*(1-dr)+E["tilt"]*ex,b))
        return ex, ey, t*E.get("wide",1), b*E.get("wide",1)*(1-E.get("low",0))
    up_n, up_c = P.get("nose_up",0), P.get("cheek_up",0)   # a character with her own outline moves nose and cheeks along
    def face(X, Y):
        x, y = hx_(X), hy_(Y); c = full(X,SK); A = np.abs(x); sh = rgb(P["shadow"]) if "shadow" in P else sk("dc9878")
        c[y-P.get("shadow_up",0) > 1.7030+.004*np.abs(((x/.030)%2)-1)*2-.10*A] = sh; c[(A > .076)&(y > 1.640)] = sh
        c = mixc(c,BL,np.minimum(g2(A-.047,y-1.6400-up_c,.0150,.0062)*.75,1)); c[P.get("hatch",True)&(np.abs(((x-y*.6)/.0052)%1-.5) < .16)&(g2(A-.047,y-1.6405-up_c,.0100,.0050) > .42)] = sk("d9604f")
        f = noise(x/.0060,y/.0060,4); c[(P.get("freckles",True))&(f > .80)&(noise(x/.0030,y/.0030,9) > .70)&(A < .060)&(A > .008)&(np.abs(y-1.6465) < .0090)&~(shut(x)&(np.abs(A-ex0) < w_)&(y > ey0-lo_-.0020))] = sk("c9805e")
        c[(np.abs(x-.0008) < .0017)&(np.abs(y-1.6372-up_n) < .0010)] = sk("cc7c62"); c[(np.abs(x+.0010) < .0016)&(np.abs(y-1.6425-up_n) < .0016)] = LT
        ex, ey, t, b = eye(x,y); ins = (np.abs(ex) < w_)&(ey < t)&(ey > b)&~shut(x); c[ins] = rgb("fffaf4"); c[ins&(ey > t-.0050)] = rgb("cdbfe0")
        mx = x-.0008; my = P.get("mouth_y",1.6200)
        if str(mouth).startswith("say_"): import speech; c = speech.paint(c,mx,y,mouth,my,dict(ink=rgb("6e1f28"),lip=LIP[0],lip2=LIP[1],deep=rgb("6b1a28"),tongue=rgb("e0706a"),teeth=rgb("fffdf6"),shade=SD),.0010)
        elif mouth == "calm" or E and mouth in ("laugh","oh","grit","soft","frown","flat"): c = mouth_c(c,mx,y-my,mouth)
        elif mouth == "grin":
            hw = .0138; q = np.clip(1-(mx/hw)**2,0,1); ml = y-my-16*mx**2-.08*mx*(mx > 0); up = ml < .0022*q**.4; lo = ml > -.0074*q**.6; m = (np.abs(mx) < hw)&up&lo; edge = (np.abs(mx) < hw+.0012)&(ml < .0022*q**.4+.0015)&(ml > -.0074*q**.6-.0015)
            lip = (np.abs(mx) < hw+.0004)&(((ml > .0022*q**.4+.0010)&(ml < .0022*q**.4+.0040*q**.7-.0011*np.exp(-(mx/.0026)**2)))|((ml < -.0074*q**.6-.0010)&(ml > -.0074*q**.6-.0044*q**.8))); c[lip] = rgb("d9584f"); c[lip&(ml < 0)&(np.abs(mx+.001) < .0034)&(ml < -.0100)] = rgb("f59a88"); c[edge] = rgb("6e1f28"); c[m] = rgb("fffdf6"); c[m&(np.abs(ml+.0028) < .0005)] = rgb("d8cad2"); c = c
        else:
            k = 26 if mouth == "smirk" else 0; hw = .0125; ml = y-my-np.where(mx > 0,k*mx**2,4*mx**2); q = np.clip(1-(mx/hw)**2,0,1)
            c[(np.abs(mx) < hw*.82)&(ml > 0)&(ml < .0042*q**.8-.0013*np.exp(-(mx/.003)**2))] = LIP[0]; c[(np.abs(mx) < hw*.76)&(ml < 0)&(ml > -.0058*q**.7)] = LIP[1]; c[(np.abs(mx+.002) < .0040)&(np.abs(ml+.0032) < .0009)] = LIP[2]; c[(np.abs(mx) < hw)&(np.abs(ml) < .0010)] = rgb("5e1a24")
        if P.get("mole",True): c[np.hypot(x-.0215,y-1.6270) < .0013] = rgb("5a2a22")
        return P["extra"](c,x,y) if "extra" in P else c
    def lid(X, Y):
        x, y = hx_(X), hy_(Y); c = face(X,Y); ex, ey, t, b = eye(x,y); a = np.zeros(X.shape); S = shut(x); u = ex/w_; ink = rgb("1d0f1c"); a[(np.abs(ex) < w_+.004)&(((ey >= t)&(ey < t+.018))|((ey <= b)&(ey > b-.012)))] = 1
        m = (np.abs(ex) < w_)&(ey >= t)&(ey < t+.0105); c[m] = mixc(c,acc,full(X,1.)[...,0]*.75)[m]
        th = .0040+.0036*np.clip((u+1)/2,0,1)**1.4; m = (np.abs(u) < 1.03)&(ey >= t-.0012)&(ey < t+th); c[m] = ink; a[m] = 1
        for k0, sl, ln in ((.80,.75,.0200),(.45,1.6,.0125)): q = ex-w_*k0; m = (q > 0)&(q < ln*(1 if k0 > .5 else .5))&(np.abs(ey-(np.interp(k0,[0,1],[up_*(1-dr)*E.get("wide",1),.002])+sl*q)) < .0030*(1-q/ln)+.0006); c[m] = ink; a[m] = 1
        m = (np.abs(u) < .95)&(np.abs(ey-b) < .0011); c[m] = rgb("5e2a34"); a[m] = 1; m = (u > .35)&(u < .85)&(np.abs(ey-b+.0030) < .0016); c[m] = ink; a[m] = 1
        if S.any():                                       # a closed eye: skin, a band of lid color and one curved lash line
            k = E["shut"][0]; arch = .0125 if k == "happy" else -.0085; mid = -.0060 if k == "happy" else .0010; ln = mid+arch*(1-u**2)*np.where(np.abs(u) < 1.2,1,0); near = (np.abs(ex) < w_+.018)&(np.abs(ey) < .036); f0 = face(X,Y); c[S&near] = f0[S&near]; a[S] = 0; a[S&(np.abs(ex) < w_+.004)&(ey < up_+.012)&(ey > -lo_-.010)] = 1
            m = S&(np.abs(u) < .96)&(ey > ln)&(ey < ln+.0075); c[m] = mixc(c,acc,full(X,1.)[...,0]*.55)[m]; m = S&(np.abs(u) < 1.02)&(np.abs(ey-ln) < .0017+.0013*np.clip((u+1)/2,0,1)); c[m] = ink; a[m] = 1
            for k0, sl in ((.92,-.35 if k == "happy" else .55),(.60,-.9 if k == "happy" else -.55)): q = ex-w_*k0; m = S&(q > 0)&(q < .0125)&(np.abs(ey-(mid+arch*(1-k0**2)+sl*q)) < .0024*(1-q/.0125)+.0006); c[m] = ink; a[m] = 1
        bx = (ex+.026)/.054; by = y-ey0-.0325-brow[0]-np.where(x > 0,brow[1],0)-brow[2]*np.clip(bx,0,.70)+.012*np.clip(bx-.70,0,1)-P.get("brow_arch",0)*np.sin(np.pi*np.clip(bx,0,1)); m = (bx > 0)&(bx < 1)&(np.abs(by) < .0024*P.get("brow_thick",1)*(1.2-bx*.8)); c[m] = rgb(P["brow_color"]) if "brow_color" in P else rgb(P["hair"][2])*.62; a[m] = 1
        return np.dstack([c,a])
    def iris(X, Y):
        z = E.get("iris",1)*P.get("iris_size",1); x, y = (np.abs(hx_(X))-ex0+.0010)/z, (hy_(Y)-ey0+.0004)/z; r = np.hypot(x/.0152,y/.0182); lo, md, hi, dk = (rgb(k) for k in P["eye"]); g = np.clip((y+.0182)/.0364,0,1)[...,None]; c = np.where(g < .5,lo*(1-2*g)+md*2*g,md*(2-2*g)+hi*(2*g-1)); c[r > .84] = dk; c[(np.abs(np.modf((np.arctan2(y,x)/np.pi+1)*8)[0]-.5) < .10)&(r > .55)&(r < .84)&(y < 0)] = lo
        c[np.hypot(x/.0062,(y-.0010)/.0086) < 1] = dk*.6; s = hx_(X)-np.sign(X)*ex0; c[(np.abs(s+.0062)/.0052+np.abs(y-.0066)/.0066) < 1] = 1; c[np.hypot((s-.0066)/.0026,(y+.0080)/.0026) < 1] = 1; return np.dstack([c,((r < 1)&~shut(hx_(X))).astype(float)])
    def white(X, Y):                                       # where the eye is open. The game uses it so a moving iris never slides onto the skin
        x, y = hx_(X), hy_(Y); ex, ey, t, b = eye(x,y); return (np.abs(ex) < w_)&(ey < t)&(ey > b)&~shut(x)
    face.white = white
    return face, lid, iris
def cloth(b, l, d, seam=None, s=1):
    b, l, d = rgb(b), rgb(l), rgb(d)
    def f(X, Y):
        c = full(X,b); m = .5+.5*np.sin(X*49.1+1.8*np.sin(Y*49.1+s)); c = mixc(c,l,(m > .82)*.6); c = mixc(c,d,(m < .16)*.6)
        if seam: c[(np.abs((Y%.128)-.064) < .0026)&(np.floor(X/.005)%3 > 0)] = rgb(seam)
        return c
    return f
def stripes(a, b, w=.032): return lambda X, Y: np.where(((Y/w)%2 < 1)[...,None],rgb(a),rgb(b))
def hair_c(cols):
    b, l, d, tip = (rgb(k) for k in cols)
    def f(X, Y):
        z = .118+.016*np.abs(((X/.024)%2)-1); c = full(X,b); c = mixc(c,d,np.clip(1-Y/.060,0,1)*.7); c = mixc(c,l,(np.abs(Y-z) < .0135)*1.); c = mixc(c,rgb("fffbe0"),(np.abs(Y-z-.002) < .0050)*.8); c = mixc(c,d,(noise(X/.006,0*Y,3) > .80)*.55); return mixc(c,tip,np.clip((Y-.290)/.045,0,1))
    return f
def fur_c(b, e): return lambda X, Y: mixc(full(X,rgb(b)),rgb(e),(noise(X/.006,Y/.010,3) > .80)*.7)
def earin(X, Y):
    r = np.hypot(X,Y)/.095; c = mixc(full(X,rgb("f08f86")),rgb("c95f66"),np.clip(1.1-r*1.3,0,1)); c = mixc(c,rgb("ffc3ae"),((r > .72)&(noise(X/.006,Y/.006,1) > .35))*.8); c[(Y < -.035-.010*np.abs(((X/.014)%2)-1)*2)] = rgb("ffe9b0"); return c
flatc = lambda b, l: (lambda X, Y: np.where((noise(X/.005,Y/.005,7) > .92)[...,None],rgb(l),rgb(b)))
UP = float(CHIN_Y-(1-1/6.5)*T)                          # how far longer or shorter legs move the head
BIG, TILE, FR = (2.48,1.62+max(UP,0),-.62,-.05), (.128,.128,0,0), (.240,.340,-.120,1.410+UP)
BASE = {"Skin":(skin_c,BIG,.0050),"Under":(cloth("efe6d8","ffffff","cbbfae"),TILE,.005),"EarIn":(earin,(.24,.24,-.12,-.12),.0055),"Brass":(flatc("e5a93a","ffe79a"),TILE,.005),"Steel":(cloth("a9b6c9","dfe8f5","8795ad"),TILE,.005),"Wrap":(cloth("e9dcc2","fff6df","bfae8f"),TILE,.005)}
def spec(P):
    f, l, i = make_face(P); S_ = dict(BASE); S_.update({"Face":face_spec(f),"Lids":face_spec(l),"Iris":face_spec(i),"Hair":(hair_c(P["hair"]),(.192,.640,0,0),.0050)}); S_.update({"Fur":(fur_c(*P["fur"]),TILE,.005)} if "fur" in P else {}); S_.update(P["tex"]); return S_
def image(e, wide=None):                                  # wide: this many pixels across instead of the usual number
    if len(e) == 4:                                       # smooth edges: the mean of several spots inside every pixel. See-through stays yes or no
        f, (w, h, x0, y0), px, n = e; W_, H_ = wide or int(round(w/px)), int(round(h/px)); q = [(k+.5)/n for k in range(n)]; c = 0
        for a in q:
            for b in q: X, Y = np.meshgrid((np.arange(W_)+a)/W_*w+x0,(np.arange(H_)+b)/H_*h+y0); c = c+np.clip(f(X,Y),0,1)
        c = c/n/n; c = c if c.shape[2] == 3 else np.dstack([c[...,:3],c[...,3] >= .5]); return Image.fromarray((c[::-1]*255+.5).astype(np.uint8))
    f, (w, h, x0, y0), px = e; W_, H_ = wide or int(round(w/px)), int(round(h/px)); X, Y = np.meshgrid((np.arange(W_)+.5)/W_*w+x0,(np.arange(H_)+.5)/H_*h+y0); c = np.clip(f(X,Y),0,1); return Image.fromarray((c[::-1]*255+.5).astype(np.uint8))
