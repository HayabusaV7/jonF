"""Shapes for the brawler's hair, all in head units (chin 1.580, head .235 high). Numbers come from hair_lines.json, which trace_hair.py writes.
leaf()   one long lock between two traced edges        pony()   the long ponytail: locks that lie on one curved bundle
outline  her whole hair without the ponytail, per height: half width, back and front"""
import json, math, pathlib, numpy as np, hair as HR
LINES = json.load(open(pathlib.Path(__file__).resolve().parent/"hair_lines.json")); PROFILE = np.array(LINES["profile"]); PTOP = float(PROFILE[-1,0])
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
EYE = np.array([0,1.690,-.024])                            # the point all locks are pushed away from
FULL = LINES["full"]                                       # how square the front of the outline is, 2 is an oval
_row = lambda h: (np.interp(h,PROFILE[:,0],PROFILE[:,i]) for i in (1,2,3))
def around(az, h):
    """A point on the outline. az: 0 face, 90 her left, 180 back. h: height."""
    a = np.radians(az); w, b, f = _row(h); c, q = np.cos(a), np.sin(a); e = np.where(c > 0,2/FULL,1.); return np.stack([np.sign(q)*np.abs(q)**e*w,np.broadcast_to(h,np.shape(a)),-.024+np.sign(c)*np.abs(c)**e*np.where(c > 0,f+.024,-b-.024)],-1)
def level(P): w, b, f = _row(P[...,1]); z = P[...,2]+.024; e = np.where(z > 0,FULL,2.); return (np.abs(P[...,0]/np.maximum(w,1e-4))**e+np.abs(z/np.maximum(np.where(z > 0,f+.024,-b-.024),1e-4))**e)**(1/e)-1+100*np.maximum(P[...,1]-PTOP,0)
def onto(P):
    """Moves points onto the outline, straight away from the middle of the head. Returns the points and that direction."""
    D = np.asarray(P,float)-EYE; D = D/np.maximum(np.linalg.norm(D,axis=-1,keepdims=True),1e-9); lo, hi = np.zeros(D.shape[:-1]), np.full(D.shape[:-1],.25)
    for _ in range(26): m = (lo+hi)/2; g = level(EYE+D*m[...,None]) > 0; hi = np.where(g,m,hi); lo = np.where(g,lo,m)
    return EYE+D*lo[...,None], D
AZ_ = np.linspace(0,360,1441)
def seen(view, u, h, z=0.):
    """view: her turn in degrees. 999: (u, h, z) is a point in space. The point of the outline that is seen at (u, h) in one drawn view, plus what reaches out past the outline."""
    if view == 999: q = np.array([u,h,z],float); K = onto(q[None])[0][0]; e = q-K; return K, (e if np.linalg.norm(e) > .0015 else e*0)
    t = math.radians(view); r = np.array([math.cos(t),0,math.sin(t)]); d = np.array([-math.sin(t),0,math.cos(t)]); K = around(AZ_,h); U = K@r; ok = (K-EYE)@d >= -1e-6; i = np.where(ok)[0][np.argmin(np.abs(U[ok]-u))]; e = u-U[i] if h < 1.79 else 0.; return K[i], (r*e if abs(e) > .0015 else r*0)
def skin_off(P, room=.0035):
    """Pushes points out of the bare head, so no lock sinks into her face."""
    import female_base as fb; q = np.asarray(P,float).copy(); f = lambda x: fb.HEAD(np.stack([np.abs(x[:,0]),x[:,1],x[:,2]],1).astype(np.float32)).astype(float)
    for _ in range(6):
        d = f(q)-room; i = np.where((d < 0)&(q[:,1] > 1.592))[0]
        if not len(i): break
        g = np.stack([f(q[i]+o)-f(q[i]-o) for o in np.eye(3)*.002],-1); g /= np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); q[i] -= g*d[i,None]
    return q
def close(outer, inner, tip, s, m, ii):
    V = np.concatenate([np.concatenate([o,q[ii]]) for o, q in zip(outer,inner)]+[[tip]]); W = m+1+len(ii); n = len(outer); k = np.linspace(0,1,m+1); ku = np.r_[.05+.64*k,.90,.84][:W]; F, U = [], []
    for i in range(n-1):
        for j in range(W): p, q, r, o = i*W+j, i*W+(j+1)%W, (i+1)*W+(j+1)%W, (i+1)*W+j; u0, u1 = ku[j], ku[(j+1)%W]; F += [(p,q,r),(p,r,o)]; U += [(u0,s[i]),(u1,s[i]),(u1,s[i+1]),(u0,s[i]),(u1,s[i+1]),(u0,s[i+1])]
    e = (n-1)*W
    for j in range(W): F.append((e+j,e+(j+1)%W,W*n)); U += [(ku[j],s[n-1]),(ku[(j+1)%W],s[n-1]),((ku[j]+ku[(j+1)%W])/2,1)]
    for j in range(1,W-1): F.append((0,j+1,j)); U += [(ku[0],0),(ku[j+1],0),(ku[j],0)]
    F = np.array(F); U = np.array(U)
    if np.einsum('ij,ij->i',V[F[:,0]]-V.mean(0),np.cross(V[F[:,1]]-V.mean(0),V[F[:,2]]-V.mean(0))).sum() < 0: F = F[:,::-1]; U = U.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    return V, F, U
def leaf(A, B_, up=0., lift=0., t=.010, m=6, deep=0., end=None, tilt=0., bend=.62, dip=0., taper=0., fat=0., face=False, slim=1., sink=.0085):
    """One long lock between two traced edges. A, B_: points (view, across, height) or (999, x, height, z) from the root to the shared tip.
    up: which layer it lies in. lift: how far the end swings away from the head. t: thickness. deep: filled toward the head near the root. end: the point in space its tip swings to, bend: where that swing begins. tilt: one edge higher than the other, like a roof tile. dip: the root half lies this much deeper.
    taper: 0 keeps the traced width, 1 is one long flame, widest at 40 %. fat: how round the swinging end is. sink: how deep the root starts. slim: how wide the root is, so locks can meet in one point. face: never closer than 3.5 mm to her skin. Lens shaped with a sharp edge, closed."""
    def curve(K, n): Q = [seen(*k) for k in K]; return HR.spline([q[0] for q in Q],n), HR.spline([q[1] for q in Q],n)
    (a, _), (b, _) = curve(A,20), curve(B_,20); n = int(np.clip(round(float(np.linalg.norm(np.diff((a+b)/2,axis=0),axis=1).sum())/.0125),11,24)); (a, ea), (b, eb) = curve(A,n), curve(B_,n); s = np.linspace(0,1,n+1); k = np.linspace(0,1,m+1); bow = np.clip(1-(2*k-1)**2,0,1); fade = np.minimum(1,.45+s*3)*np.minimum(1,(1-s)*3.2+.05)
    def row(i, off): c = a[i]*(1-k[:,None])+b[i]*k[:,None]; e = ea[i]*(1-k[:,None])+eb[i]*k[:,None]; P, D = onto(c); q = max((s[i]-.45)/.55,0)**2.2; return P+e+D*(up+lift*q+off)[:,None]+D*(tilt*(.5-k)*np.minimum(1,(1-s[i])*3))[:,None]-D*(sink*(1-ss(0,.16,s[i]))+dip*(1-ss(.38,.66,s[i])))
    outer = [row(i,t*fade[i]*bow**.60-.0035) for i in range(n)]; inner = [row(i,-(.30*t*fade[i]+deep*(1-ss(.50,.90,s[i])))*bow-.0035) for i in range(n)]; tip = row(n,0*k-.0035).mean(0); ii = [2*m//3,m//3]
    if end is not None:                                    # the last part moves over to the point where its tip stands, and keeps the traced width
        d = np.asarray(end,float)-tip
        for j in range(n): q = max((s[j]-bend)/(1-bend),0)**1.7; c = (outer[j][0]+outer[j][-1])/2; wd = np.linalg.norm(outer[j][0]-outer[j][-1]); nn = c-EYE; nn /= np.linalg.norm(nn); puff = fat*wd*.5*(bow[:,None]**.7)*nn*ss(0,.4,q); outer[j], inner[j] = outer[j]+d*q+puff, inner[j]+d*q-puff
        tip = np.asarray(end,float)
    for j in range(1,n): f = slim+(1-slim)*ss(0,.17,s[j]); C = (outer[j][0]+outer[j][-1])/2; outer[j], inner[j] = C+(outer[j]-C)*f, C+(inner[j]-C)*f
    C = (outer[0][0]+outer[0][-1])/2; outer[0], inner[0] = C+(outer[0]-C)*slim, C+(inner[0]-C)*slim
    if taper:
        w_ = np.array([np.linalg.norm(o[0]-o[-1]) for o in outer]); top = np.percentile(w_[:n//2+1],85)
        for j in range(n): f = (.62+.38*ss(0,.38,s[j])) if s[j] < .38 else 1-((s[j]-.38)/.62)**1.18; f = 1+(np.clip(top*f/max(w_[j],1e-6),0,1.45)-1)*taper; C = (outer[j][0]+outer[j][-1])/2; outer[j], inner[j] = C+(outer[j]-C)*f, C+(inner[j]-C)*f
    if face: outer, inner = [skin_off(o,.0040+t*bow*.6) for o in outer], [skin_off(q,.0030) for q in inner]; tip = skin_off(tip[None],.0035)[0]
    def flat(q):                                            # on top of the head no lock stands more than 3 mm over the outline, or the parting gets spikes
        k_, D = onto(q); e = ((q-k_)*D).sum(1); return q-D*(np.maximum(e-.0030,0)*ss(1.785,1.800,q[:,1]))[:,None]
    inner = [q+(flat(o)-o) for q, o in zip(inner,outer)]; outer = [flat(o) for o in outer]
    return close(outer,inner,tip,s,m,ii)
def frames(C):
    """Direction and two sides for every point of the middle line. The first side stays level, so the bundle never twists."""
    T = np.gradient(C,axis=0); T /= np.linalg.norm(T,axis=1,keepdims=True); X = np.array([1.,0,0])-T*T[:,:1]; X /= np.linalg.norm(X,axis=1,keepdims=True); return T, X, np.cross(T,X)*1.
class Pony:
    """The bundle: middle line, half width and half depth from tie to tip."""
    def __init__(s): R = np.array(LINES["pony"],float); s.n = 48; q = HR.spline(R,s.n); s.C, s.w, s.d = q[:,:3], np.maximum(q[:,3],.002), np.maximum(q[:,4],.002); L = np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.C,axis=0),axis=1))]; s.L = L/L[-1]; s.T, s.X, s.Y = frames(s.C)
    def at(s, t, a, r=1., off=0.):
        """t: 0 tie, 1 tip. a: degrees round the bundle, 0 the outer side, 90 her left, 180 toward the neck."""
        f = lambda A: np.stack([np.interp(t,s.L,A[:,i]) for i in range(3)],-1); a = np.radians(a); w, d = np.interp(t,s.L,s.w), np.interp(t,s.L,s.d); X, Y = f(s.X), f(s.Y); c, q = np.cos(a), np.sin(a); e = X*(q*np.maximum(w*r+off,.0012))[...,None]+Y*(c*np.maximum(d*r+off,.0012))[...,None]; return f(s.C)+e
def strand(P, a0, a1, b0, b1, t1, up=0., t=.012, m=6, n=32, tip=None, r=1., t0=0.):
    """One lock of the ponytail. a0, a1: its two edges at the tie, b0, b1: where they are near its end, degrees round the bundle. t1: where its tip is, 1 is the end of the bundle. r: 1 on the surface, below 1 further inside."""
    s = np.linspace(0,1,n+1); k = np.linspace(0,1,m+1); bow = np.clip(1-(2*k-1)**2,0,1); outer, inner = [], []; mid = (b0+b1)/2; q = s**1.25
    for i in range(n):
        T = t0+(t1-t0)*s[i]**1.3; e0, e1 = a0+(b0-a0)*q[i], a1+(b1-a1)*q[i]; c, h = (e0+e1)/2, (e1-e0)/2; f = (.72+.28*ss(0,.25,s[i]))*np.clip((1.-s[i])/(.40 if r > .95 else .30),0,1)**.85; a = c+(2*k-1)*h*f; th = t*np.minimum(1,.55+s[i]*3)*min(1,(1-s[i])*3+.05); outer.append(P.at(np.full(m+1,T),a,r,up+th*bow**.6-.004)); inner.append(P.at(np.full(m+1,T),a,r,up-.35*th*bow-.004))
    e = P.at(np.array([t1]),np.array([mid]),r*.92,up-.004)[0] if tip is None else np.array(tip,float); return close(outer,inner,e,s,m,[2*m//3,m//3])
