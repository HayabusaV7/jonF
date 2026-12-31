"""Smooth, drawn faces: clean ink lines and soft color instead of the 2 mm pixels of the first two women. Used when a character's LOOK has "fine", such as the Scout. (ART-7)
make(P, K) returns the same three painters as make_face() in paint.py, so expressions.py and the game need nothing new. K is the paint module. Places are in head units: x to her left, y up.
Every shape is a distance to a curve. paint.image() looks at several spots per pixel, so every edge comes out smooth."""
import numpy as np, speech
S = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def curve(x, pts):
    """Smooth line through a few points, and how steep it is."""
    from scipy.interpolate import PchipInterpolator as Pc; p = np.array(pts,float); f = Pc(p[:,0],p[:,1]); q = np.clip(x,p[0,0],p[-1,0]); return f(q), f.derivative()(q)
def near(x, y, pts): v, d = curve(x,pts); return (y-v)/np.sqrt(1+d*d)                    # signed distance to the line, above is positive
def make(P, K):
    rgb, mix, g2 = K.rgb, K.mixc, K.g2; F = P["fine"]; E = P.get("expr") or {}; ex0, ey0 = K.ex0*F.get("eyes",1.), K.ey0; ink, soft = rgb(F.get("ink","2e1a22")), rgb(F.get("line","8a5648")); skin, shade, blush, light = K.SK, rgb(F.get("shade","dfb196")), K.BL, K.LT; mint = rgb(F.get("mint","9fd9bd"))
    one = lambda x: np.ones(np.shape(x)); put = lambda c, col, m: np.where(np.asarray(m)[...,None],col,c)
    #   her left eye, seen from its middle: x outward, y up. Measured from the drawing
    TOP = [(-.0192,.0022),(-.0150,.0068),(-.0085,.0103),(-.0005,.0118),(.0080,.0110),(.0165,.0082),(.0240,.0050)]; LOW = [(-.0192,.0022),(-.0165,-.0034),(-.0105,-.0082),(-.0020,-.0103),(.0070,-.0096),(.0150,-.0060),(.0205,-.0008),(.0240,.0050)]; x0, x1 = -.0192, .0240
    hang = E.get("droop",F.get("droop",.10)); tilt, wide, up = E.get("tilt",0), E.get("wide",1), E.get("low",0); base = F.get("droop",.10)
    def shut(x): s = E.get("shut"); return np.zeros(np.shape(x),bool) if not s else np.asarray(x) < 0 if s[1] == "right" else np.asarray(x) > 0 if s[1] == "left" else np.ones(np.shape(x),bool)
    def eye(x, y):
        ex, ey = np.abs(x)-ex0, y-ey0; t, _ = curve(ex,TOP); b, _ = curve(ex,LOW); m = (t+b)/2; k = (1-hang)/(1-base); t0 = b+(t-b)*np.clip(k,0,1.12); t0 = b+(t0-b)*wide; b0 = b-(t-b)*(wide-1)*.35+(t-b)*up*.62
        if tilt: line_ = .0105*(1-hang)+tilt*ex*.62; t0 = np.minimum(t0,np.maximum(line_,b0+.0006))
        return ex, ey, np.maximum(t0,b0), b0
    def white(X, Y): x, y = K.hx_(X), K.hy_(Y); ex, ey, t, b = eye(x,y); return (ex > x0)&(ex < x1)&(ey < t)&(ey > b)&~shut(x)
    # ---------------------------------------------------------------- mouth
    def mouth(c, x, y, kind):
        my = P.get("mouth_y",1.6240); mx, dy = x-.0002, y-my; a = np.abs(mx); lip, lip2, deep, tongue, teeth = rgb(F.get("lip","dd9484")), rgb(F.get("lip2","eeb2a0")), rgb("7a2c36"), rgb("d97a78"), rgb("fffaf3"); w = .00058
        def lips(c, ln, hw, k=1.): up_ = .0026*k*(1-(a/hw)**2)-.0008*np.exp(-(mx/.0026)**2); lo_ = .0052*k*np.sqrt(np.maximum(1-(a/(hw*.86))**2,0)); d = dy-ln; c = mix(c,lip2,.62*S(.0010,-.0004,d-up_)*S(-.0004,.0002,d)*(a < hw)); c = mix(c,lip2,.85*S(.0016,-.0010,-d-lo_)*S(.0003,-.0005,d)*(a < hw*.86)); return mix(c,rgb("ffd9cc"),.7*g2(mx+.0012,d+.0027*k,.0036,.0009))
        if speech.is_speech(kind): return speech.paint(c,mx,y,kind,my,dict(ink=soft*.72,lip=lip,lip2=lip2,deep=deep,tongue=tongue,teeth=teeth,shade=shade))
        if kind in ("calm","soft","frown","flat"):
            cv, hw = {"calm":(5.4,.0245),"soft":(9.5,.0255),"frown":(-7.5,.0185),"flat":(.4,.0170)}[kind]; ln = cv*mx*mx-(.0008 if cv > 1 else 0); c = lips(c,ln,.0128); th = w*(1.15-.80*(a/hw)**2); c = put(c,soft*.72,(a < hw)&(np.abs(dy-ln) < th*np.sqrt(1+(2*cv*mx)**2)))
            c = mix(c,shade,.75*g2(mx,dy+.0112,.0046,.0010)); return c
        if kind in ("laugh","oh","grit"):
            if kind == "laugh": hw = .0225; q = np.sqrt(np.maximum(1-(a/hw)**2,0)); top = 7*mx*mx-.0010+0*q; low = top-.0175*q**1.05
            elif kind == "oh": hw = .0098; q = np.sqrt(np.maximum(1-(a/hw)**2,0)); top = .0058*q; low = -.0112*q
            else: hw = .0185; q = np.maximum(1-(a/hw)**4,0)**.5; top = -5*mx*mx+.0046*q; low = -5*mx*mx-.0044*q
            c = mix(c,lip2,.8*(a < hw+.001)*(dy < top+.0024)*(dy > low-.0034)); c = put(c,ink*.6+soft*.4,(a < hw+.0009)&(dy < top+.0008)&(dy > low-.0009)); in_ = (a < hw)&(dy < top)&(dy > low); c = put(c,deep,in_)
            if kind == "laugh": c = put(c,teeth,in_&(dy > top-.0046)&(a < hw*.94)); c = put(c,tongue,in_&(np.hypot(mx/.0125,(dy-(-.0165))/.0068) < 1))
            elif kind == "oh": c = put(c,tongue,in_&(np.hypot(mx/.0062,(dy+.0100)/.0045) < 1))
            else: c = put(c,teeth,in_); c = put(c,rgb("cbb4b2"),in_&((np.abs(dy+5*mx*mx) < .00032)|(np.abs((mx/.0062)%1-.5) < .045)))
            return mix(c,shade,.6*g2(mx,dy-np.min(low)*0+(.0265 if kind == "laugh" else .0185 if kind == "oh" else .0125),.0050,.0010))
        return c
    dots = np.random.RandomState(F.get("seed",7)); FR = [(s*(ex0+dots.normal(.004,.0125)),ey0-.0235+dots.normal(0,.0044),dots.uniform(.00045,.00085),dots.uniform()) for s in (1,-1) for _ in range(30)]+[(dots.normal(0,.0085),ey0-.0215+dots.normal(0,.0026),dots.uniform(.0004,.0007),dots.uniform()) for _ in range(9)]
    def face(X, Y):
        x, y = K.hx_(X), K.hy_(Y); A = np.abs(x); c = K.full(X,skin); hair = F.get("hairline",1.7400); c = mix(c,shade,.80*S(hair-.004,hair+.010,y-.10*A)); c = mix(c,shade,.45*S(.0600,.0800,A)*S(1.625,1.665,y))          # shade under the bangs and beside the cheeks
        c = mix(c,blush,.42*np.exp(-((A-.044)/.0190)**2-((y-ey0+.0290)/.0100)**2)); c = mix(c,shade,.42*np.exp(-((A-ex0-.002)/.0185)**2-((y-ey0-.0178)/.0052)**2))          # warm cheeks, a little depth over the eyes
        c = mix(c,light,.55*g2(x+.0004,y-ey0+.0190,.0016,.0105)); ny = ey0-.0420; c = mix(c,shade*.70+soft*.30,.85*S(1.15,.35,np.hypot(x/.0088,(y-ny+.0004+22*x*x)/.0042))); c = mix(c,light,.8*g2(x+.0006,y-ny-.0052,.0022,.0016))          # nose: light down the bridge, one soft shade under the tip
        for s in (1,-1): c = mix(c,soft,.38*S(.0024,.0007,np.hypot((x-s*.0050)/1.5,y-ny+.0016)))          # hardly any nostrils
        for fx, fy, r, k in FR:
            if E.get("shut") and fy > ey0-.0145: continue
            c = mix(c,mint if k < .82 else rgb("d6ffe8"),.80*S(r*1.25,r*.75,np.hypot(x-fx,y-fy)))
        ex, ey, t, b = eye(x,y); inn = (ex > x0)&(ex < x1)&(ey < t)&(ey > b)&~shut(x); w_ = mix(K.full(X,rgb("fffdf9")),rgb("c9b6c9"),.85*S(-.0052,-.0005,ey-t)); c = np.where(inn[...,None],w_,c); c = mouth(c,x,y,E.get("mouth",P.get("mouth"))); return P["extra"](c,x,y) if "extra" in P else c
    face.white = white
    # ---------------------------------------------------------------- lids, lashes and brows: a picture with a hard edge on top of the eye
    def lid(X, Y):
        x, y = K.hx_(X), K.hy_(Y); c = face(X,Y); ex, ey, t, b = eye(x,y); sh = shut(x); a = np.zeros(X.shape); inside = (ex > x0-.004)&(ex < x1+.006); a[inside&(((ey >= t)&(ey < t+.017))|((ey <= b)&(ey > b-.012)))&~sh] = 1; under = mix(skin*one(x)[...,None],shade,.55*one(x)); c = mix(c,shade,.50*S(x0-.002,x0+.007,ex)*S(x1+.003,x1-.006,ex)*S(.0085,.0050,ey-t)*(ey >= t)*~sh)
        u = np.clip((ex-x0)/(x1-x0),0,1); d = (ey-t)
        fat = F.get("lash",0.); lash = (ex > x0-.0012)&(ex < x1+.0010)&(d > -.0007-.0030*fat*S(0,.45,u)*(1-.35*S(.75,1,u)))&(d < .0012+.0034*S(0,.55,u)-.0006*S(.8,1,u)+.0012*fat)&~sh; wing = lambda ax, ay, bx, by, w0: (lambda s, q: (np.abs(q) < w0*(1+.35*fat)*(1-np.clip(s,0,1))**.8)&(s > 0)&(s < 1))((((ex-ax)*(bx-ax)+(ey-ay)*(by-ay))/((bx-ax)**2+(by-ay)**2)),((ex-ax)*(by-ay)-(ey-ay)*(bx-ax))/np.hypot(bx-ax,by-ay)); te = float(np.interp(x1,*zip(*TOP)))*(1-hang)/(1-base); k = (1-hang)/(1-base)
        T_ = lambda q: float(curve(np.array([q]),LOW)[0][0]+(curve(np.array([q]),TOP)[0][0]-curve(np.array([q]),LOW)[0][0])*np.clip(k,0,1.12)*wide)
        ends = wing(.0180,T_(.0180)+.0010,.0332,T_(.0240)+.0056,.0022)|wing(.0165,T_(.0165)+.0022,.0246,T_(.0165)+.0062,.0009)|wing(.0225,T_(.0225)-.0002,.0288,T_(.0240)+.0002,.0008) if not E.get("shut") else np.zeros(X.shape,bool); m = (lash|(ends&~sh)); c = put(c,ink,m); a[m] = 1
        m = (ex > -.0150)&(ex < .0235)&(np.abs(ey-b) < .00026+.00030*S(.3,.9,u))&~sh; c = put(c,soft*.72,m); a[m] = 1
        cr = [(-.0165,.0062),(-.0075,.0060),(.0040,.0060),(.0150,.0066),(.0238,.0066)]; m = (ex > -.0165)&(ex < .0238)&(np.abs(ey-t-curve(ex,cr)[0]) < .00042*(1-.6*np.abs(2*u-1)**2))&~sh; c = put(c,soft,m); a[m] = 1          # one thin fold over the eye
        if sh.any():
            kind = E["shut"][0]; pts = [(-.0190,.0010),(-.0100,.0078),(.0010,.0100),(.0120,.0080),(.0235,.0004)] if kind == "happy" else [(-.0190,.0000),(-.0100,-.0058),(.0010,-.0078),(.0120,-.0060),(.0240,.0012)]; q = near(ex,ey,pts); near_ = sh&(ex > x0-.006)&(ex < x1+.012)&(ey > -.019)&(ey < .0225); a[near_] = 1; m = sh&(ex > -.0190)&(ex < .0240)&(np.abs(q) < .0007+.0010*S(0,.7,u)); c = put(c,ink,m)
            ye = 1 if kind == "happy" else -1; w1 = wing(.0205,.0030 if ye > 0 else -.0010,.0325,-.0008 if ye > 0 else -.0042,.0016)|wing(.0145,.0072 if ye > 0 else -.0050,.0238,.0064 if ye > 0 else -.0100,.0010); c = put(c,ink,sh&w1)
        # brow: starts full near the nose, a soft arch, a thin end
        B = P["brow"] if "brow" not in E else E["brow"]; bh = B[0]+np.where(x > 0,B[1],0); bx = (ex+.0225)/.0530; mid, ds = curve(np.clip(bx,0,1),[(0,.0278),(.22,.0322),(.50,.0352),(.74,.0348),(1,.0292)]); by = ey-mid-bh-(B[2]-F.get("brow_tilt",0))*(np.clip(bx,0,1)-.35)*.9; hw = F.get("brow",.0033)*np.clip(bx/.10,0,1)**.5*(1-np.clip((bx-.30)/.70,0,1)**1.25)+.0003; m = (bx > 0)&(bx < 1)&(np.abs(by) < hw); e = (bx > -.012)&(bx < 1.01)&(np.abs(by) < hw+.00045); c = put(c,rgb(F.get("brow_line","5d4d6a")),e); c = put(c,mix(K.full(X,rgb(P["brow_color"])),rgb(F.get("brow_light","b3a2c0")),.5*S(0,.0022,by)),m); a[e] = 1
        return np.dstack([c,a])
    def iris(X, Y):
        z = E.get("iris",1); x, y = K.hx_(X), K.hy_(Y); dx, dy = (np.abs(x)-ex0-.0004)/z, (y-ey0-.0008)/z; r = np.hypot(dx/.0124,dy/.0132); lo, md, hi, dk = (rgb(k) for k in P["eye"]); c = K.full(X,md); c = mix(c,lo,S(.0010,-.0105,dy)); c = mix(c,hi,.95*S(-.0030,.0065,dy)); c = mix(c,dk,.55*S(.0035,.0110,dy)); an = np.arctan2(dy,dx); c = mix(c,dk,.22*(np.abs(np.sin(an*17)) > .90)*(r > .45)*(r < .92)); c = mix(c,np.minimum(lo*1.1,1),.8*g2(dx,dy+.0078,.0058,.0026)); c = mix(c,dk,S(.86,.93,r))
        c = mix(c,dk*.55,S(1.06,.94,np.hypot(dx/.0041,(dy-.0004)/.0056))); s = x-np.sign(x)*ex0; c = mix(c,one(x)[...,None]*np.ones(3),S(1.05,.92,np.hypot((s+.0046)/.0027,(y-ey0-.0058)/.0032))); c = mix(c,one(x)[...,None]*np.ones(3),.9*S(1.05,.9,np.hypot((s-.0050)/.0013,(y-ey0+.0050)/.0014))); return np.dstack([c,((r < 1)&~shut(x)).astype(float)])
    return face, lid, iris
