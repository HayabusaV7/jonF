"""Paints a face from traced lines: every shape is a point list taken from the character's approved face sheet (Tools/<name>/face_lines.json). Used when LOOK["fine"] has "lines". (ART-7)
make(P, K) returns the same three painters as make_face() in paint.py: the face, the lids with lashes and brows, and the iris. K is the paint module. Places are in head units: x to her left, y up. Both halves mirror.
Lids, brows and mouth can move for the moods in expressions.py. With nothing set, she looks exactly as drawn.
Optional in the lines, first used by the Brawler: a mouth with "draw" is a list of filled shapes and lines that need not be the same left and right, "brows" holds a brow of its own for a mood (EYES: shape="Angry"), "shut" a traced closed eye, "knit" the fold between angry brows.
Optional in "fine", first used by the Smith: shine and lip_shine, the light on the nose and the lower lip, for darker skin."""
import numpy as np, speech
S = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def smooth(P, n=6):
    """More points on a soft curve through the given ones."""
    P = np.asarray(P,float); Q = np.concatenate([[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]); t = np.arange(n)/n; o = [.5*(2*b+np.outer(t,c-a)+np.outer(t*t,2*a-5*b+4*c-d)+np.outer(t**3,3*b-a-3*c+d)) for a, b, c, d in zip(Q,Q[1:],Q[2:],Q[3:])]; return np.concatenate(o+[P[-1:]])
def fill(x, y, P):
    """True inside the closed shape P."""
    P = np.asarray(P,float); m = (x >= P[:,0].min())&(x <= P[:,0].max())&(y >= P[:,1].min())&(y <= P[:,1].max()); o = np.zeros(x.shape,bool)
    if m.any():
        X, Y = x[m], y[m]; r = np.zeros(X.shape,bool)
        for (a, b), (c, d) in zip(P,np.roll(P,-1,0)):
            if b != d: r ^= ((b > Y) != (d > Y))&(X < (c-a)*(Y-b)/(d-b)+a)
        o[m] = r
    return o
def stroke(x, y, P, w0, w1=None, tip=0.):
    """True on a line along P. w0, w1: half width at both ends. tip: a round end this much thicker."""
    P = np.asarray(P,float); w1 = w0 if w1 is None else w1; r = max(w0,w1)*(1+tip)*1.1; m = (x > P[:,0].min()-r)&(x < P[:,0].max()+r)&(y > P[:,1].min()-r)&(y < P[:,1].max()+r); o = np.zeros(x.shape,bool)
    if m.any():
        X, Y = x[m], y[m]; q = np.zeros(X.shape,bool); L = np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; L = L/L[-1]
        for i in range(len(P)-1): d = P[i+1]-P[i]; t = np.clip(((X-P[i,0])*d[0]+(Y-P[i,1])*d[1])/max(d@d,1e-12),0,1); s = L[i]+(L[i+1]-L[i])*t; q |= np.hypot(X-P[i,0]-t*d[0],Y-P[i,1]-t*d[1]) < w0+(w1-w0)*s
        if tip: q |= np.hypot(X-P[-1,0],Y-P[-1,1]) < w1*(1+tip)
        o[m] = q
    return o
def make(P, K):
    rgb, mix, g2 = K.rgb, K.mixc, K.g2; F = P["fine"]; D = F["lines"]; E = P.get("expr") or {}; one = lambda x: np.ones(np.shape(x)); put = lambda c, col, m: np.where(np.asarray(m)[...,None],col,c); col = lambda k, d: rgb(F.get(k,d))
    ink, soft, skin, shade, mint = col("ink","241a26"), col("line","4a3036"), K.SK, col("shade","d3a68f"), col("mint","a3d8b4"); lip, lip2, deep, tongue, teeth = col("lip","d59f8c"), col("lip2","f0b39f"), col("deep","6a3137"), col("tongue","d58784"), rgb("fbfaf8"); gx, gy = F.get("gaze_scale",(1,1))
    sx = F.get("spread",1.); top, low = (np.array(sorted(D[k])) for k in ("lid_top","low")); xi, xo = top[0,0], top[-1,0]; T0, L0 = (lambda k: (lambda x: np.interp(x,k[:,0],k[:,1])))(smooth(top)), (lambda k: (lambda x: np.interp(x,k[:,0],k[:,1])))(smooth(low)); mid = (xi+xo)/2; half = (xo-xi)/2
    lash, crease, brow, socket = smooth(D["lash"],3), smooth(D["crease"]), smooth(D["brow"],5), smooth(D["socket"]); base = F.get("droop",.27)
    def side(x): s = E.get("shut"); return np.zeros(np.shape(x),bool) if not s else np.asarray(x) < 0 if s[1] == "right" else np.asarray(x) > 0 if s[1] == "left" else np.ones(np.shape(x),bool)
    def lids(x):
        """how far the upper and the lower lid are from their drawn place, and where both are now"""
        ex = np.abs(x)/sx; q = np.clip(ex,xi,xo); t, l = T0(q), L0(q); k = np.clip((1-E.get("droop",base))/(1-base),0,1.12)*E.get("wide",1); h = np.maximum(t-l,0); tilt = E.get("tilt",0); u = (q-mid)/half; n = l+h*k
        if tilt: n = n-abs(tilt)*.016*np.clip(.45-u*np.sign(tilt),0,1.4)*(h > 0)
        b = l+h*E.get("low",0)*.55; n = np.maximum(n,b); s = side(x)
        if s.any():
            c = l+.10*h if E["shut"][0] == "blink" else l+(h.max() if np.ndim(h) else h)*.10+.0075*np.clip(1-u*u,0,1)+.0015*u; n, b = np.where(s,c,n), np.where(s,c,b)
        return ex, n-t, b-l, n, b, s
    M_ = D["mouths"]; both = lambda q: np.concatenate([np.asarray(q)*[-1,1],np.asarray(q)[::-1]]) if abs(q[0][0]) > abs(q[-1][0]) else np.concatenate([(np.asarray(q)*[-1,1])[::-1],np.asarray(q)[1:]])
    def mouth(c, x, y, kind):
        if speech.is_speech(kind): return speech.paint(c,x,y,kind,M_["calm"]["line"][0][1],dict(ink=ink,lip=lip,lip2=lip2,deep=deep,tongue=tongue,teeth=teeth,shade=shade))
        m = M_[kind] if kind in M_ else M_["calm"]; s = lambda k: both(smooth(m[k])); w = .00062
        if "draw" in m:                                     # a mouth traced whole, left and right may differ: filled shapes and lines, one after the other
            for o in m["draw"]:
                k = o.get("c","ink"); k = dict(ink=ink,lip=lip,lip2=lip2,deep=deep,tongue=tongue,teeth=teeth,shade=shade).get(k) if k in ("ink","lip","lip2","deep","tongue","teeth","shade") else rgb(k); c = put(c,k,fill(x,y,o["fill"]) if "fill" in o else stroke(x,y,smooth(o["line"],3),*o["w"]))
            return c
        if "line" in m:
            ln = s("line"); f = np.concatenate([s("up"),ln[::-1]]); c = put(c,lip,fill(x,y,f)&(np.abs(x) < abs(m["up"][-1][0]))); c = put(c,lip2,fill(x,y,np.concatenate([ln,s("low")[::-1]]))&(np.abs(x) < abs(m["low"][-1][0]))); lx = m["low"][0][1]
            c = mix(c,rgb(F.get("lip_shine","ffe3d6")),.55*S(1.,.55,np.hypot(x/.0062,(y-lx-(m["line"][0][1]-lx)*.55)/.0011))); half_ = smooth(m["line"]); c = put(c,ink,stroke(np.abs(x),y,half_,w*.95,w*1.0,m.get("tip",0)*.7))
        else:
            o = s("open"); c = put(c,lip,fill(x,y,s("up"))); c = put(c,lip2,fill(x,y,np.concatenate([s("low"),[[0,m["open"][3][1]]]]))); c = put(c,deep,fill(x,y,o)); inside = fill(x,y,o)
            if "tongue" in m: c = put(c,tongue,inside&fill(x,y,s("tongue"))); c = put(c,teeth,inside&fill(x,y,s("teeth"))); c = put(c,rgb("d9d3d4"),inside&fill(x,y,s("teeth"))&(y < m["teeth"][-1][1]+.0011))
            if "white" in m:
                wh = fill(x,y,s("white")); c = put(c,teeth,wh); c = put(c,rgb("d3cdd2"),wh&(np.abs(x) > .0175)); gap = stroke(np.abs(x),y,smooth(m["gap"]),.00030)
                for b in m["bars"]: gap |= stroke(np.abs(x),y,b,.00020)
                c = put(c,rgb("7d6f78"),gap&wh)
            c = put(c,ink,stroke(np.abs(x),y,smooth(m["open"]),w*1.05))
        return put(c,shade,fill(x,y,s("shade")))
    dots = np.random.RandomState(F.get("seed",7)); fc = F.get("freckles",(.0520,1.6715)); FR = [(np.clip(dots.normal(fc[0],.0098),.03,.0675),np.clip(dots.normal(fc[1],.0052),1.655,1.6805),dots.uniform(.00035,.00095),dots.uniform()) for _ in range(F.get("dots",46))]
    tb, jw = smooth(D["temple"]), np.asarray(D["jaw"]); neck = shade; bh = lambda x: (E["brow"] if "brow" in E else P["brow"]); by0, by1 = brow[:,0].min(), brow[:,0].max()
    def face(X, Y):
        x, y = K.hx_(X), K.hy_(Y); A = np.abs(x); c = K.full(X,skin); c = mix(c,K.BL,.30*np.exp(-((A-.050)/.018)**2-((y-1.664)/.010)**2)); c = put(c,shade,A > np.interp(y,tb[:,1],tb[:,0])); c = put(c,neck,y < np.interp(A,jw[:,0],jw[:,1])); c = mix(c,rgb(F.get("shine","ffe9da")),.55*np.exp(-((x)/.0011)**2-((y-D["bridge"][1])/.0036)**2))
        c = put(c,shade,fill(A/sx,y,socket)) if E.get("socket",True) else c; c = put(c,shade,fill(x,y,both(smooth(D["nose"])))); c = put(c,soft,stroke(A,y,smooth(D["nostril"]),.00020,.00042))
        for fx, fy, r, k in FR:
            for s in (1,-1): c = mix(c,mint if k < .85 else rgb("c9f0d6"),.80*S(r*1.2,r*.7,np.hypot(x-s*fx,y-fy)))
        ex, dt, db, t, b, sh = lids(x); inn = (ex > xi)&(ex < xo)&(y < t)&(y > b)&~sh; w_ = put(K.full(X,rgb("fcf7f2")),rgb("cdbfc0"),y > t-.0044*S(xi,xo,ex)-.0012); c = np.where(inn[...,None],w_,c); c = mouth(c,x,y,E.get("mouth",P.get("mouth"))); return P["extra"](c,x,y) if "extra" in P else c
    face.white = lambda X, Y: (lambda x, y: (lambda q: (q[0] > xi)&(q[0] < xo)&(y < q[3])&(y > q[4])&~q[5])(lids(x)))(K.hx_(X),K.hy_(Y))
    # ---------------------------------------------------------------- lids, lashes and brows: a picture with a hard edge on top of the eye
    def lid(X, Y):
        x, y = K.hx_(X), K.hy_(Y); c = face(X,Y); a = np.zeros(X.shape); ex, dt, db, t, b, sh = lids(x); near = (ex > xi-.004)&(ex < xo+.004); a[near&(((y >= t)&(y < t+.022))|((y <= b)&(y > b-.012)))] = 1; m = sh&near&(y > 1.670)&(y < 1.712); a[m] = 1
        yl = y-dt; m = fill(ex,yl,lash)&~sh; c = put(c,ink,m); a[m] = 1                                       # the lash line with its wing, moved along with the lid
        if sh.any() and E["shut"][0] in D.get("shut",{}):   # a closed eye traced from her drawing
            m = sh&fill(ex,y,D["shut"][E["shut"][0]]); c = put(c,ink,m); a[m] = 1
        elif sh.any():                                      # a closed eye has a line of its own: thin inside, full outside, one wing and two small points
            q = np.linspace(xi+.0015,xo,24); s_ = -1. if E["shut"][1] == "right" else 1.; n = lids(q*sx*s_)[3]; e_ = [xo,n[-1]]; m = np.zeros(x.shape,bool); n = np.convolve(np.pad(n,3,mode="edge"),np.ones(7)/7,"valid")
            for i in range(23): m |= stroke(ex,y,[(q[i],n[i]),(q[i+1],n[i+1])],.0003+.0013*S(0,16,i),.0003+.0013*S(0,16,i+1))
            e_ = np.array([xo,n[-1]]); m |= stroke(ex,y,[e_,e_+[.0080,.0022],e_+[.0150,.0062]],.0016,.00015)
            for f, d in ((.78,(.0040,-.0032)),(.62,(.0026,-.0030)),(.92,(.0062,-.0012))): p0 = np.array([np.interp(f,np.linspace(0,1,24),q),np.interp(f,np.linspace(0,1,24),n)]); m |= stroke(ex,y,[p0,p0+d],.0009,.00012)
            m &= sh; c = put(c,ink,m); a[m] = 1
        yo = y-db; m = stroke(ex,yo,smooth(np.array(sorted(D["low"]))[2:9]),.00024,.00046)&~sh; c = put(c,soft,m); a[m] = 1
        for k in D["low_lashes"]: m = stroke(ex,yo,k,.00036,.00012)&~sh; c = put(c,soft,m); a[m] = 1
        m = stroke(ex,y-np.where(sh,0,dt*.35),crease,.00022,.00034)|stroke(ex,y-np.where(sh,0,dt*.35),crease[len(crease)//4:-6],.00046,.00020); m &= (y > t+.0062)&bool(E.get("socket",True)); c = put(c,soft,m); a[m] = 1          # the fold over the lid
        B = bh(x); q = np.clip((ex-by0)/(by1-by0),0,1); yb = y-B[0]-np.where(x > 0,B[1],0)-B[2]*(q-.42)*.95; brow_ = np.array(D["brows"][E["shape"]]) if E.get("shape") in D.get("brows",{}) else brow; m = fill(ex,yb,brow_); c = put(c,rgb(P["brow_color"]),m); a[m] = 1; c = put(c,ink,e := stroke(ex,yb,np.concatenate([brow_,brow_[:1]]),.00042)); a[e] = 1
        if B[2] > .012 or E.get("knit"): z = stroke(np.abs(x),y-B[0],D.get("knit",[(.0055,1.7182),(.0063,1.7130),(.0085,1.7080),(.0118,1.7046)]),.00035,.00085); c = put(c,ink,z); a[z] = 1          # one fold beside each angry brow, traced from her drawing
        return np.dstack([c,a])
    I = D["iris"]; (cx, cy), (rx, ry) = I["c"], I["r"]
    def iris(X, Y):
        z = E.get("iris",1); x, y = K.hx_(X), K.hy_(Y); ex = np.abs(x)/sx; dx, dy = (ex-cx)/z, (y-cy-F.get("iris_drop",0))/z; r = np.hypot(dx/rx,dy/ry); g, am, br, dk = (rgb(k) for k in P["eye"]); v = dy/ry; c = K.full(X,am); an = np.arctan2(dy*rx/ry,dx)
        c = mix(c,g,S(-.24,-.36,v+.12*np.abs(dx/rx))); c = mix(c,col("iris_glow","fbdc8a"),.75*S(1.,.45,np.hypot(dx/(rx*.62),(dy+ry*.66)/(ry*.26)))); c = mix(c,am,.35*(np.abs(np.sin(an*11)) > .93)*(v < -.1)*(r > .42)); c = mix(c,br,S(-.17,-.07,v)); c = mix(c,dk,S(.00,.13,v)); c = put(c,ink,r > .875)
        (px, py), (qx, qy) = I["pupil"]; c = mix(c,ink,S(1.05,.95,np.hypot((dx-(px-cx))/qx,(dy-(py-cy))/qy))); s = np.sign(x)
        for (hx, hy), (ax, ay), tl in I["light"]:                                                       # two lights, on the same side of both eyes
            u, w = x/sx-s*cx-(hx-cx), y-hy-F.get("iris_drop",0); u, w = u*np.cos(tl)+w*np.sin(tl), w*np.cos(tl)-u*np.sin(tl); c = mix(c,rgb("ffffff"),S(1.06,.94,np.hypot(u/ax,w/ay)))
        return np.dstack([c,((r < 1)&~side(x)).astype(float)])
    return face, lid, iris
def ear(D, K, skin, mid, deep, ink):
    """Paints the folds of a drawn ear on its side view. X: z, Y: height, both in head units."""
    M, Q = [smooth(k,4) for k in D["mid"]], [smooth(k,4) for k in D["deep"]]; L = [(smooth(p),a,b) for p, a, b in D["lines"]]; put = lambda c, col, m: np.where(m[...,None],col,c)
    def f(X, Y):
        c = K.full(X,skin)
        for k in M: c = put(c,mid,fill(X,Y,k))
        for k in Q: c = put(c,deep,fill(X,Y,k))
        for p, a, b in L: c = put(c,ink,stroke(X,Y,p,a,b))
        return c
    return f
