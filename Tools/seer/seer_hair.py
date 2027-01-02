"""Her hair as closed pieces. Every lock comes from hair_lines.json, which trace_hair.py writes from her hair sheet, lock map and design sheet.
A lock is a path over the outline of the whole hair, given as (degrees around her, height): 0 face, 90 her left, 180 back, heights in head units (chin 1.580, head .235 high). The outline goes on below the chin as one mantle behind her shoulders, so long locks stay one surface from the crown to the tip."""
import json, pathlib, numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator as Pc
LINES = json.load(open(pathlib.Path(__file__).resolve().parent/"hair_lines.json")); PROFILE = np.array(LINES["profile"]); PTOP = float(PROFILE[-1,0])          # per height: half width, back, front, and where the widest place lies
EF, EB = LINES["round"]                                    # how square the outline is in front and behind, 2 is an oval
_f = [Pc(PROFILE[:,0],PROFILE[:,i]) for i in range(1,5)]
def _row(h): h = np.clip(h,PROFILE[0,0],PTOP); return [f(h) for f in _f]
def around(az, h, out=0.):
    """A point on the outline. out: meters outside of it."""
    a = np.radians(az); w, b, f, c = _row(h); s, q = np.sin(a), np.cos(a); e = 2/np.where(q > 0,EF,EB); w, r = np.maximum(w+out,.002), np.maximum(np.where(q > 0,f-c,c-b)+out,.002); return np.stack([np.sign(s)*np.abs(s)**e*w,np.broadcast_to(h,np.shape(a))+0.,c+np.sign(q)*np.abs(q)**e*r],-1)
def level(P):
    """Under 0 inside the outline, in shares of its size."""
    w, b, f, c = _row(P[...,1]); z = P[...,2]-c; e = np.where(z > 0,EF,EB); return (np.abs(P[...,0]/w)**e+np.abs(z/np.where(z > 0,f-c,c-b))**e+1e-12)**(1/e)-1+60*np.maximum(P[...,1]-PTOP,0)
def normal(az, h):
    a, b = around(az+.5,h)-around(az-.5,h), around(az,h+.002)-around(az,h-.002); n = np.cross(a,b); n = -n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-12); m = np.linalg.norm(a,axis=-1); up = np.array([0,.0,0])+[0,1.,0]; k = np.clip((np.asarray(h)-PTOP+.030)/.030,0,1)[...,None]; k = k*k*(3-2*k); n = n*(1-k)+up*k; return n/np.linalg.norm(n,axis=-1,keepdims=True)
def spline(t, v, x): return CubicSpline(t,v,bc_type="natural")(x) if len(t) > 2 else np.interp(x,t,v)
def blade(L, m=6):
    """One lock: a leaf that runs along its path and tapers into one sharp tip. at: [[degrees, height, out], ...], out is how far over (or under) the outline it runs there. Or xyz: [[x, height, z], ...] for a lock that leaves the outline, such as the long ones beside her face.
    hw: half its greatest width, peak: where that is, start: width at the root as a share, taper: how late it narrows. tilt: its front edge lies higher than the back one, like a roof tile. t: how thick it bulges, deep: how far its hidden keel reaches in. Closed."""
    K = np.array(L["xyz"] if "xyz" in L else L["at"],float); free = "xyz" in L; C0 = K[:,:3] if free else around(K[:,0],K[:,1],K[:,2]); d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(C0,axis=0),axis=1))]; n = int(np.clip(round(d[-1]/.021),10,26)) if "n" not in L else L["n"]; s = 1-(1-np.linspace(0,1,n+1))**1.10; tt = d/d[-1]
    Q = np.stack([spline(tt,K[:,i],s) for i in range(3)],1)
    if free: P = Q; c = np.stack([0*Q[:,0],Q[:,1],np.full(len(Q),L.get("axis",-.045))],1); N0 = P-c; N0[:,1] *= 0; N0 /= np.maximum(np.linalg.norm(N0,axis=1,keepdims=True),1e-9)
    else: P = around(Q[:,0],Q[:,1],Q[:,2]); N0 = normal(Q[:,0],Q[:,1])
    T = np.gradient(P,axis=0); T /= np.linalg.norm(T,axis=1,keepdims=True); N = N0-T*(N0*T).sum(1,keepdims=True); N /= np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); S = np.cross(T,N)
    if L.get("turn"): a = np.radians(L["turn"])*np.clip((s-.15)/.5,0,1); N, S = N*np.cos(a)[:,None]+S*np.sin(a)[:,None], S*np.cos(a)[:,None]-N*np.sin(a)[:,None]
    pk, st = L.get("peak",.42), L.get("start",.40); f = np.where(s < pk,st+(1-st)*np.sin(np.pi/2*np.clip(s/pk,0,1)),1-np.clip((s-pk)/(1-pk),0,1)**L.get("taper",1.6)); f = np.interp(s,*np.array(L["shape"],float).T) if "shape" in L else f
    k = np.linspace(-1,1,m+1); bow = 1-k*k; kv = np.r_[.05+.64*(k+1)/2,.90,.84]; inner = [2*m//3,m//3]; V, U = [], []; t, tl, hw = L.get("t",.0085), L.get("tilt",0.), L["hw"]; face = np.sign(S[:,2].mean()) or 1.
    e1 = around(Q[:,0]+.5,Q[:,1],Q[:,2])-around(Q[:,0]-.5,Q[:,1],Q[:,2]) if not free else None; e2 = (around(Q[:,0],Q[:,1]+.002,Q[:,2])-around(Q[:,0],Q[:,1]-.002,Q[:,2]))/.004 if not free else None
    for i in range(n):
        w = hw*max(f[i],.02); E = P[i]+np.outer(k*w,S[i])
        if not free:                                        # the leaf bends around the outline instead of standing off it like a board
            A = np.stack([e1[i],e2[i]],1); q = np.linalg.lstsq(A,np.outer(S[i],k*w),rcond=None)[0]; lim = 34*np.tanh(q[0]/34); G = around(Q[i,0]+lim,np.minimum(Q[i,1]+q[1],PTOP-.0004),Q[i,2]); g = min(1,s[i]*9+.25)*(1-.55*max(s[i]-.72,0)/.28)*np.clip(np.linalg.norm(e1[i])/.0012,0,1); E = E*(1-g)+G*g
        fade = min(1,.40+2.4*s[i])*min(1,(1-s[i])*3.2+.06); E = E+N[i]*(tl*face*k*.5*min(1,(1-s[i])*3)*min(1,s[i]*5+.1))[:,None]; th = t*fade; O = E+N[i]*(th*bow**.70)[:,None]; I = E-N[i]*((.30*th+L.get("deep",.004)*min(1,f[i]*1.2)*min(1,s[i]*4+.2))*bow**.7)[:,None]; V += [O,I[inner]]; U.append(s[i])
    V = np.concatenate(V+[P[-1:]]); W = m+3; s_ = np.r_[U,1.]; F, UV = [], []
    for i in range(n-1):
        for j in range(W): a, b, c, e = i*W+j, i*W+(j+1)%W, (i+1)*W+(j+1)%W, (i+1)*W+j; u0, u1 = kv[j], kv[(j+1)%W]; F += [(a,b,c),(a,c,e)]; UV += [(u0,s_[i]),(u1,s_[i]),(u1,s_[i+1]),(u0,s_[i]),(u1,s_[i+1]),(u0,s_[i+1])]
    e = (n-1)*W
    for j in range(W): F.append((e+j,e+(j+1)%W,W*n)); UV += [(kv[j],s_[n-1]),(kv[(j+1)%W],s_[n-1]),((kv[j]+kv[(j+1)%W])/2,1)]
    for j in range(1,W-1): F.append((0,j+1,j)); UV += [(kv[0],0),(kv[j+1],0),(kv[j],0)]
    F, UV = np.array(F), np.array(UV); c = V-V.mean(0)
    if np.einsum("ij,ij->i",c[F[:,0]],np.cross(c[F[:,1]],c[F[:,2]])).sum() < 0: F = F[:,::-1]; UV = UV.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    if "fire" in L:                                         # where the color starts, where it is full magenta and where it is orange, as heights. They land on fixed rows of the picture
        h = P[:,1]; mono = np.minimum.accumulate(h)-np.arange(len(h))*1e-6; row = lambda q: float(np.interp(-q,-mono,s)); a = [row(q) for q in L["fire"]]; x = [0]; y_ = [0]
        for u, v in zip(a,(.50,.64,.80)):
            if u > x[-1]+.01 and u < .985: x.append(u); y_.append(v)
        UV[:,1] = np.interp(UV[:,1],x+[1.],y_+[1. if a[2] < .97 else .80+.1*max(0,(1-a[1])*3) if a[1] < .97 else .62])
    return V, F, UV
def locks():
    """[(name, group, points, triangles, texture coordinates, texture, color on the lock map)]"""
    o = []; seen_ = {}
    for L in LINES["locks"]: n = seen_[L["name"]] = seen_.get(L["name"],0)+1; o.append((f"Hair_{L['name']}_{n:02d}",L["name"],*blade(L),L["tex"],L["color"]))
    return o
