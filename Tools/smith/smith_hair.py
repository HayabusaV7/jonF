"""Her hair as closed pieces. Every lock comes from hair_lines.json, which trace_hair.py writes from her hair sheet and lock map. Places are in head units: x to her left, y up, z to the front."""
import json, math, pathlib, numpy as np, hair as HR
from female_base import ss
LINES = json.load(open(pathlib.Path(__file__).resolve().parent/"hair_lines.json")); PROFILE = np.array(LINES["profile"]); PTOP = float(PROFILE[-1,0])          # the outline of the hair per height: half width, back, front
EYE = np.array([0,1.690,-.024])                            # the point all locks are pushed away from
EF, EG, EB, WL = LINES.get("round",[2.,2.,2.,1.])          # how square the outline is in front (her left, her right) and behind (2 is an oval), and how much narrower her left side is near the top
def size_(h, right): return np.interp(h,PROFILE[:,0],PROFILE[:,1])*np.where(right,1.,1-(1-WL)*ss(1.70,1.76,h))
def around(az, h):
    """A point on the outline of the drawn hair. az: 0 face, 90 her left, 180 back."""
    a = np.radians(az); s, c = np.sin(a), np.cos(a); b, f = (np.interp(h,PROFILE[:,0],PROFILE[:,i]) for i in (2,3)); e = 2/np.where(c > 0,np.where(s < 0,EG,EF),EB); return np.stack([np.sign(s)*np.abs(s)**e*size_(h,s < 0),np.broadcast_to(h,np.shape(a)),-.024+np.sign(c)*np.abs(c)**e*np.where(c > 0,f+.024,-b-.024)],-1)
def level(P): b, f = (np.interp(P[...,1],PROFILE[:,0],PROFILE[:,i]) for i in (2,3)); z = P[...,2]+.024; e = np.where(z > 0,np.where(P[...,0] < 0,EG,EF),EB); return ((np.abs(P[...,0])/size_(P[...,1],P[...,0] < 0))**e+(np.abs(z)/np.where(z > 0,f+.024,-b-.024))**e+1e-12)**(1/e)-1+100*np.maximum(P[...,1]-PTOP,0)
def onto(P):
    """Moves points onto the outline, straight away from the middle of the head. Returns the points and that direction."""
    D = P-EYE; D = D/np.maximum(np.linalg.norm(D,axis=-1,keepdims=True),1e-9); lo, hi = np.zeros(D.shape[:-1]), np.full(D.shape[:-1],.25)
    for _ in range(26): m = (lo+hi)/2; g = level(EYE+D*m[...,None]) > 0; hi = np.where(g,m,hi); lo = np.where(g,lo,m)
    return EYE+D*lo[...,None], D
def blade(L, n=19, m=8):
    """One lock: a thin leaf that runs along a middle line and tapers into one sharp tip.
    pts: its middle line, from the root to the tip, measured on the sheet. hold: up to which share of its length it lies on the outline of the hair, after that it swings free to its tip. up: how high it lies over that outline, like a roof tile: crown over middle layer over nape. root: how much deeper it starts. hw: half its greatest width. shape: own width curve [[place, share], ...]. tilt: how far its back edge stands up, so the next lock behind it slides under, like a tile. That also turns its broad side to the front. t: how thick it bulges outward. deep: how far its hidden keel reaches in, which gives it body when one looks at its edge. Closed."""
    C = HR.spline(np.array(L["pts"],float),60); d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; d /= d[-1]; s = 1-(1-np.linspace(0,1,n+1))**1.12; C = np.stack([np.interp(s,d,C[:,k]) for k in range(3)],1); hold, up, t = L.get("hold",.60), L["up"], L.get("t",.0070); H_, D = onto(C); g = (1-ss(hold,1.,s))[:,None] if hold > 0 else 0*s[:,None]; rise = L.get("rise",0.)*ss(.45,1.,s)
    P = C+(H_-C)*g+D*(up*(1-ss(hold,1.,s))-L.get("root",.008)*(1-ss(0,.30,s))+rise)[:,None]; T = np.gradient(P,axis=0); T /= np.linalg.norm(T,axis=1,keepdims=True); N = D-T*(D*T).sum(1,keepdims=True); N0 = N.copy(); N[0] /= np.linalg.norm(N[0])
    for i in range(1,n+1): q = N[i-1]-T[i]*(N[i-1]@T[i]); q = q/np.linalg.norm(q)*.55+N0[i]*(.45 if N0[i]@q > 0 else 0); N[i] = q/np.linalg.norm(q)          # carried along the line, so the leaf never flips where a tip points straight out
    S = np.cross(T,N); S *= np.sign((S*[0,0,1]).sum(1).mean() or 1)          # S points toward her face
    if "shape" in L: f = np.interp(s,*np.array(L["shape"],float).T)
    else: pk = L.get("peak",.38); f = np.where(s < pk,L.get("start",.42)+(1-L.get("start",.42))*np.sin(np.pi/2*np.clip(s/pk,0,1)),1-np.clip((s-pk)/(1-pk),0,1)**L.get("taper",1.45))
    k = np.linspace(-1,1,m+1); bow = 1-k*k; V, U = [], []; ku = .05+.64*(k+1)/2; inner = [2*m//3,m//3]
    for i in range(n):
        w = L["hw"]*max(f[i],.012); Q = P[i]+np.outer(k*w,S[i]); flat = Q+0.; h_, _ = onto(Q); hc = onto(P[i][None])[0][0]; Q = Q+(((h_-hc)*N[i]).sum(1)[:,None]*N[i])*(g[i] if hold > 0 else 0)+N[i]*(L.get("tilt",0.)*(1-k)/2*min(1,(1-s[i])*3)*min(1,s[i]*4+.15))[:,None]          # the leaf bends around her head
        if hold <= 0: Q = Q-N[i]*(L.get("wrap",.35)*w*k*k)[:,None]
        th = t*min(1,.35+2.2*s[i])*min(1,(1-s[i])*3+.10); O = Q+N[i]*(th*bow**.75)[:,None]; I = Q-N[i]*((.28*th+L.get('deep',.0)*min(1,f[i]*1.25)*min(1,s[i]*3+.2))*bow**.6)[:,None]; V += [O,I[inner]]; U.append(s[i])
    V = np.concatenate(V+[P[-1:]]); W = m+1+len(inner); kv = np.r_[ku,.90,.84]; F, UV = [], []; s_ = np.r_[U,1.]
    for i in range(n-1):
        for j in range(W): a, b, c, e = i*W+j, i*W+(j+1)%W, (i+1)*W+(j+1)%W, (i+1)*W+j; u0, u1 = kv[j], kv[(j+1)%W]; F += [(a,b,c),(a,c,e)]; UV += [(u0,s_[i]),(u1,s_[i]),(u1,s_[i+1]),(u0,s_[i]),(u1,s_[i+1]),(u0,s_[i+1])]
    e = (n-1)*W
    for j in range(W): F.append((e+j,e+(j+1)%W,W*n)); UV += [(kv[j],s_[n-1]),(kv[(j+1)%W],s_[n-1]),((kv[j]+kv[(j+1)%W])/2,1)]
    for j in range(1,W-1): F.append((0,j+1,j)); UV += [(kv[0],0),(kv[j+1],0),(kv[j],0)]
    F, UV = np.array(F), np.array(UV); c = V-V.mean(0)
    if np.einsum("ij,ij->i",c[F[:,0]],np.cross(c[F[:,1]],c[F[:,2]])).sum() < 0: F = F[:,::-1]; UV = UV.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    return V, F, UV
def locks():
    """[(name, group, points, triangles, texture coordinates, texture, color on the lock map)]"""
    o = []; seen_ = {}
    for L in LINES["locks"]: n = seen_[L["name"]] = seen_.get(L["name"],0)+1; o.append((f"Hair_{L['name']}_{n:02d}",L["name"],*blade(L),L["tex"],L["color"]))
    return o
