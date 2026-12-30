"""Shared hair builder for every Jon F character. Hair is built in groups, from the skull out, the way the owner's hair sheets show:
1 Cap (dark under-layer)  2 Nape  3 Back  4 Sides  5 Crown  6 Bangs, from the part line  7 Loose strands  8 Add-ons: bun, tails, braid.
Every clump is its own closed, labeled mesh: narrow at the root, widest near the middle, sharp at the tip, with a ridge down the center.
Places on the head are given as (around, up): around 0 = face, 90 = her left, 180 = back, -90 = her right; up 90 = top of the head, 0 = temples. Degrees.
Sizes are in head units: the head is .235 tall."""
import math, random, numpy as np
C0 = np.array([0,1.705,-.016])                            # middle of the skull
def skull(d):
    """Distance from the middle of the skull to the scalp in direction d."""
    lo, hi = np.zeros(len(d)), np.full(len(d),.16)
    def f(r):
        P = C0+d*r[:,None]; e = lambda c, s: (np.linalg.norm((P-c)/s,axis=1)-1)*min(s); a, b = e(np.array([0,1.712,-.0135]),np.array([.0880,.1050,.0985])), e(np.array([0,1.690,-.030]),np.array([.0860,.0800,.0830])); return np.minimum(a,b)
    for _ in range(26): m = (lo+hi)/2; g = f(m) < 0; lo, hi = np.where(g,m,lo), np.where(g,hi,m)
    return lo
def at(az, el, lift=0.):
    """A point above the scalp."""
    az, el, lift = np.broadcast_arrays(np.radians(np.atleast_1d(az).astype(float)),np.radians(np.atleast_1d(el).astype(float)),np.atleast_1d(lift).astype(float)); d = np.stack([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)],1); return C0+d*(skull(d)+lift)[:,None]
# cross-section of a clump: ridge outside, nearly flat inside (sideways, outward)
SECTION = np.array([(-1,0),(-.52,.66),(0,1),(.52,.66),(1,0),(0,-.30)],float)
FINE = np.array([(math.cos(a),abs(math.sin(a))**.8) for a in np.linspace(math.pi,0,11)]+[(.55,-.22),(0,-.30),(-.55,-.22)],float)          # the same, round: for smooth, drawn hair without facets
def clump(P, w, t, wide=.42, root=.45, twist=0., sharp=.80, section=None, wrap=0.):
    """P: center line, root to tip. w: half width, t: thickness. Returns points, triangles and texture coordinates (across, along 0 to 1)."""
    P = np.asarray(P,float); n = len(P); s = np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; s /= s[-1]
    k = np.where(s < wide,root+(1-root)*np.sin(np.pi/2*s/wide),np.cos(np.pi/2*np.clip((s-wide)/(1-wide),0,1))**sharp); T = np.gradient(P,axis=0); T /= np.linalg.norm(T,axis=1,keepdims=True)
    O = P-np.array([0,min(1.700,1e9),-.016]); O[:,1] *= np.where(P[:,1] > 1.700,1,.15); N = O-T*(O*T).sum(1,keepdims=True); N /= np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    for i in range(1,n): N[i] = N[i]*.55+N[i-1]*.45; N[i] -= T[i]*N[i].dot(T[i]); N[i] /= np.linalg.norm(N[i])
    if twist: a = twist*s; B = np.cross(T,N); N = N*np.cos(a)[:,None]+B*np.sin(a)[:,None]
    SEC = SECTION if section is None else section; B = np.cross(T,N); m = len(SEC); V = [P[i]+np.outer(SEC[:,0]*w*k[i],B[i])+np.outer(SEC[:,1]*t*(k[i]*.75+.25*(1-s[i])),N[i]) for i in range(n-1)]; V = [q-np.outer((SEC[:,0]*w*k[i])**2*wrap*.5,N[i]) for i, q in enumerate(V)] if wrap else V; V = np.concatenate(V+[P[-1:],P[:1]]); tip, rt = len(V)-2, len(V)-1; F = []; U = []
    across = np.r_[np.arange(m)/m,1.]
    for i in range(n-2):
        for j in range(m): a, b, c, d = i*m+j, i*m+(j+1)%m, (i+1)*m+(j+1)%m, (i+1)*m+j; u0, u1 = across[j], across[j+1]; F += [(a,b,c),(a,c,d)]; U += [(u0,s[i]),(u1,s[i]),(u1,s[i+1]),(u0,s[i]),(u1,s[i+1]),(u0,s[i+1])]
    for j in range(m): e = (n-2)*m; F += [(e+j,e+(j+1)%m,tip),((j+1)%m,j,rt)]; U += [(across[j],s[-2]),(across[j+1],s[-2]),(across[j]+.5/m,1),(across[j+1],0),(across[j],0),(.5,0)]
    F = np.array(F); c = V-V.mean(0)
    if np.einsum('ij,ij->i',V[F[:,0]],np.cross(V[F[:,1]],V[F[:,2]])).sum() < 0: F = F[:,::-1]; U = np.array(U).reshape(-1,3,2)[:,::-1].reshape(-1,2)
    return V, F, np.array(U)
def spline(K, n):
    K = np.asarray(K,float); Q = np.concatenate([[2*K[0]-K[1]],K,[2*K[-1]-K[-2]]]); m = len(K)-1; o = []
    for i in range(n+1): t = i/n*m; k = min(int(t),m-1); f = t-k; a, b, c, d = Q[k:k+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return np.array(o)
class Hair:
    """Collects clumps. style: numbers from STYLES. Every random choice comes from the seed, so the same seed gives the same hair."""
    def __init__(s, style, seed=1): s.k = style; s.r = random.Random(f"jonf-hair-{seed}"); s.out = []
    def j(s, a): return s.r.uniform(-a,a)*s.k["mess"]
    def strand(s, group, start, end, lift=(.010,.026,.018), hang=0., flick=0., w=.022, t=.011, swirl=0., rings=9, split=None, tuck=0., drift=(0,0)):
        """start, end: (around, up) on the scalp. lift: height above the scalp at root, middle and end. hang: how far it falls free after that. flick: how far the tip kicks outward. swirl: sideways curve in degrees. split: extra smaller tips."""
        (a0,e0), (a1,e1) = start, end; q = np.linspace(0,1,5); vol = s.k["volume"]; L = np.interp(q,[0,.5,1],lift)*np.array([1,vol,vol,vol,1+(vol-1)*.6]); K = at(a0+(a1-a0)*q+swirl*np.sin(np.pi*q),e0+(e1-e0)*q,L)
        if hang > 0:
            p, d = K[-1], K[-1]-K[-2]; d /= np.linalg.norm(d); o = p-C0; o[1] = 0; o /= max(np.linalg.norm(o),1e-9); dn = np.array([0,-1.,0]); F = []
            for u in (.33,.66,1.): F.append(p+dn*hang*(u*.55+u*u*.45)+d*hang*.45*u*(1-u*.55)+o*(flick*u**2.6-tuck*math.sin(math.pi*u*.5))+np.array([drift[0]*u,0,drift[1]*u]))
            K = np.concatenate([K,F])
        elif flick: K[-1] += (K[-1]-C0)/np.linalg.norm(K[-1]-C0)*flick
        P = spline(K,rings+(3 if hang > .06 else 0)); s.put(group,P,w,t)
        for x, u in (split or ()):                       # a smaller tip that peels off the side of the clump
            i = int(len(P)*u); T = P[-1]-P[i]; o = P[i]-C0; o /= np.linalg.norm(o); b = np.cross(T/np.linalg.norm(T),o); g = P[i:]+b*np.linspace(0,1,len(P)-i)[:,None]**1.3*abs(x)*np.sign(x)+o*.003; g = np.concatenate([P[max(i-2,0):i]+o*.001,g[:-1],[g[-1]+(P[-1]-P[-2])*-.6]]); s.put(group,g,w*.52,t*.80)
    def put(s, group, P, w, t, **k): V, F, U = clump(P,w,t,**k); s.out.append((group,V,F,U))
    def named(s):
        n = {}; o = []
        for g, V, F, U in s.out: n[g] = n.get(g,0)+1; o.append((f"Hair_{g}_{n[g]:02d}",g,V,F,U))
        return o
#   volume: height over the skull. mess: how uneven. part: where the part sits (around). length: how far the back hangs. side: how far the side locks hang. fringe: up-angle where bangs end.
STYLES = {
 "shag":  dict(volume=1.25,mess=1.0,part=24,length=.105,side=.085,fringe=-6,flick=.026,bangs="sweep",nape=1.0,loose=9),
 "bob":   dict(volume=1.00,mess=.35,part=0, length=.085,side=.095,fringe=-10,flick=-.012,bangs="blunt",nape=.6,loose=3),
 "crop":  dict(volume=1.30,mess=1.2,part=20,length=.020,side=.015,fringe=2, flick=.016,bangs="sweep",nape=.75,loose=10),
 "long":  dict(volume=1.05,mess=.55,part=-14,length=.340,side=.250,fringe=-4,flick=.020,bangs="curtain",nape=1.6,loose=5),
}
def build(name="shag", seed=1, **own):
    k = dict(STYLES[name],**own); h = Hair(k,seed); j = h.j; part = k["part"]; f = k["flick"]; L = k["length"]
    # nape: short points that hug the neck
    for i, a in enumerate(np.linspace(-62,62,7)): h.strand("Nape",(180+a*.8+j(4),6),(180+a+j(5),-34),(.004,.010,.009),(.040+.018*(1-abs(a)/62)+j(.008))*k["nape"],f*.35,.019,.0085,0,8,tuck=.012)
    # back: a lower row, then an upper row from the crown over it
    for i, a in enumerate(np.linspace(-78,78,8)): h.strand("Back_Low",(180+a*.75+j(5),42),(180+a+j(5),-16),(.006,.020,.018),L*(.80+.20*math.cos(math.radians(a)))+.012+j(.012),f*(.9+j(.4)),.0255,.0125,j(9),10,((.016*(1 if i%2 else -1),.62),) if k["mess"] > .3 else None,tuck=.006,drift=(-math.sin(math.radians(a))*L*.10,0))
    for i, a in enumerate(np.linspace(-84,84,7)): h.strand("Back_Top",(180+a*.60+j(6),86),(180+a+j(6),4+j(6)),(.024,.031,.026),L*.52+.014+j(.014),f*(1.0+j(.5)),.0275,.0140,j(12),10,((.018*(-1 if i%2 else 1),.60),) if k["mess"] > .3 else None,tuck=.004)
    # sides: a long lock in front of the ear, two behind it that cover the top half of the ear
    for s in (1,-1):
        S = k["side"]; h.strand("Side_L" if s > 0 else "Side_R",(s*52+j(3),58),(s*66+j(3),-10),(.008,.019,.016),S*1.00+.020+j(.010),f*.55,.0170,.0105,s*4,10,((s*.012,.66),),tuck=.008)
        h.strand("Side_L" if s > 0 else "Side_R",(s*78+j(4),60),(s*88+j(4),0),(.009,.026,.024),S*.55+.010+j(.010),f*.9,.0235,.0125,s*6,9,((-s*.014,.62),) if k["mess"] > .3 else None)
        h.strand("Side_L" if s > 0 else "Side_R",(s*104+j(4),62),(s*110+j(4),0),(.009,.026,.024),S*.75+.012+j(.010),f*1.0,.0240,.0125,s*8,9)
    # crown: big clumps from the part, over the top and down the sides
    for i, (a, e, w) in enumerate(((-128,30,.030),(-92,26,.031),(-58,22,.028),(62,20,.027),(96,26,.030),(132,30,.030))): h.strand("Crown",(part*.9+a*.55,86),(a+j(6),e+j(5)),(.027,.034 if abs(a) > 70 else .030,.024),.022+j(.010),f*(.75+j(.5)),w,.0150,(10 if a > 0 else -10)+j(6),9,((.016*(1 if a > 0 else -1),.58),) if k["mess"] > .3 else None)
    # bangs: from the part line, big side first
    fr = k["fringe"]
    if k["bangs"] == "sweep": B = ((-76,fr-20,.0190,-14),(-57,fr-6,.0300,-20),(-36,fr-15,.0215,-22),(-19,fr+1,.0310,-20),(-2,fr-19,.0170,-16),(14,fr-7,.0165,-9),(40,fr-3,.0265,12),(66,fr-18,.0185,10))
    elif k["bangs"] == "blunt": B = ((-58,fr-6,.0200,0),(-36,fr,.0230,0),(-13,fr+1,.0235,0),(11,fr+1,.0235,0),(35,fr,.0230,0),(57,fr-6,.0200,0))
    else: B = ((-70,fr-26,.0210,-9),(-48,fr-12,.0240,-12),(-28,fr+8,.0200,-12),(26,fr+8,.0200,12),(47,fr-12,.0240,12),(69,fr-26,.0210,9))
    for i, (a, e, w, sw) in enumerate(B): h.strand("Bang",(part+(a-part)*.10,74-abs(i-len(B)/2+.5)*2),(a+j(3),e+j(3)),(.025,.037 if w > .02 else .030,.014),0,.005+j(.007),w,.0125,sw*(1 if k["bangs"] != "blunt" else .3),9,((.010*(1 if a > part else -1),.60),) if i%2 == 0 and k["mess"] > .3 else None)
    # loose strands: thin, few, near the part and the crown
    for i in range(k["loose"]): a = (50+(i+.5)/k["loose"]*260+j(10)); a = a-360 if a > 180 else a; e = h.r.uniform(6,40); h.strand("Loose",(part*.5+a*.72,e+h.r.uniform(26,38)),(a,e),(.006,.032+h.r.uniform(0,.006),.034),h.r.uniform(.006,.022),.012+h.r.uniform(0,.014),.0046,.0042,h.r.uniform(-12,12),8)
    return h
# ---------------------------------------------------------------- add-ons
def bun(h, az=180, el=8, r=.036):
    """A wound bun with a few loose ends."""
    c = at(az,el,r*.75)[0]; o = c-C0; o /= np.linalg.norm(o); u = np.array([0,1.,0]); u -= o*u.dot(o); u /= np.linalg.norm(u); b = np.cross(o,u)
    for q in range(5): a0 = q*2*math.pi/5; h.put("Bun",[c+(u*math.cos(a0+x*2.2)+b*math.sin(a0+x*2.2))*r*(.62+.30*math.sin(x*math.pi))+o*r*(-.30+.95*x) for x in np.linspace(0,1,8)],r*.46,r*.40)
    h.put("Bun",[c-u*r*.62+o*r*.1,c-u*r*.3+o*r*.62,c+u*r*.25+o*r*.70,c+u*r*.66+o*r*.12],r*.52,r*.36)
    for q in (-1,0,1): h.put("Bun_End",[c-u*r*.6+b*q*r*.4,c-u*r*1.25+b*q*r*.8+o*.010,c-u*r*2.0+b*q*r*1.35+o*.004],r*.22,r*.16)
def tail(h, az, el, length=.42, w=.030, group="Tail", sway=.03):
    """A tied tail. Use one for a ponytail, two for twin tails."""
    p = at(az,el,.020)[0]; o = p-C0; o /= np.linalg.norm(o); side = np.cross(o,[0,1,0]); side /= max(np.linalg.norm(side),1e-9)
    for i, (x, k) in enumerate(((0,1.0),(-.9,.86),(.9,.90),(-.3,.74),(.4,.95))): h.put(group,spline([p-o*.012,p+o*.040+np.array([0,.014,0])+side*x*w*.4,p+o*.066-np.array([0,length*.26*k,0])+side*x*w*.9,p+o*.052-np.array([0,length*.62*k,0])+side*(x*w*1.0+sway*.5),p+o*(.040+.02*(i%2))-np.array([0,length*k,0])+side*(x*w*1.3+sway)],13),w*(.92 if i == 0 else .62),w*(.62 if i == 0 else .42))
def braid(h, pts, w=.017, n=9, group="Braid"):
    """A plait along a line of points."""
    P = spline(pts,n*2)
    for i in range(n): a, b = P[i*2], P[min(i*2+3,n*2)]; d = b-a; s = np.cross(d/np.linalg.norm(d),a-C0); s /= max(np.linalg.norm(s),1e-9); q = 1 if i%2 else -1; k = 1-.045*i; h.put(group,[a-s*q*w*.5*k,(a+b)/2+s*q*w*.55*k,b+s*q*w*.05*k],w*k*.80,w*k*.62)
    h.put(group+"_End",[P[-1],P[-1]+(P[-1]-P[-2])*1.6,P[-1]+(P[-1]-P[-2])*4],w*.55,w*.45)
def paint(cols, rgb, mixc, noise):
    """Pixel paint for clumps. Across 0 to 1, along 0 (root) to 1 (tip): dark root, zigzag shine, fine strand lines, tip color."""
    b, l, d, tip = (rgb(c) for c in cols)
    def f(X, Y):
        z = .36+.050*np.abs(((X*7)%2)-1); c = np.ones(X.shape+(3,))*b; c = mixc(c,d,np.clip(1-Y/.20,0,1)*.75); c = mixc(c,tip,np.clip((Y-.62)/.20,0,1)); line = noise(X/.045,0*Y,5); c = mixc(c,d,(line > .72)*(.30+.35*(Y > .45))); c = mixc(c,l,((np.abs(Y-z) < .050)&(line < .80))*1.); return mixc(c,np.minimum(l*1.18+.06,1),((np.abs(Y-z-.004) < .018)&(line < .55))*.9)
    return f
