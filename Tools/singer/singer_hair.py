"""Her hair as closed pieces: thick round jelly tendrils with soft tips, swept lobes over the scalp, a band, and the two fin ears. Lines come from hair_lines.json, which trace_hair.py writes. Places are in head units: x to her left, y up, z to the front."""
import json, math, pathlib, numpy as np, female_base as fb
from female_base import ss
LINES = json.load(open(pathlib.Path(__file__).resolve().parent/"hair_lines.json")); unit = lambda a: np.asarray(a,float)/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def head(P):
    """Distance to her plain head. Above the crown the outline table ends, so there it is measured from just below it."""
    P = np.asarray(P,float); Q = P.copy(); Q[...,1] = np.minimum(P[...,1],1.8105); d = fb.HEAD(Q.astype(np.float32)).astype(float); u = P[...,1]-Q[...,1]; return np.where(u > 0,np.hypot(np.maximum(d,0)*1.0,u+.0015)-.0060*(d < .012)*np.clip(1-u/.004,0,1)*0,d)
def spline(P, n):
    """Even steps along a soft curve through the points."""
    from scipy.interpolate import CubicSpline; P = np.asarray(P,float); d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)]; c = CubicSpline(d,P,bc_type="natural"); Q = c(np.linspace(0,d[-1],400)); l = np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; return np.stack([np.interp(np.linspace(0,l[-1],n),l,Q[:,k]) for k in range(3)],1), l[-1]
def sweep(P, L, R, O, m=10, cap=(3,4), squeeze=None):
    """A closed tube with round ends. P: middle line. R: [place, half width, half thickness]. O(P): the point its flat side looks away from. cap: rings in the round ends. Returns points, triangles and texture coordinates per corner: across 0 to 1 (0 and 1 on the inner side), along 0 root to 1 tip."""
    n = len(P); s = np.linspace(0,1,n); R = np.array(R,float); from scipy.interpolate import PchipInterpolator as Pc; w, t = Pc(R[:,0],R[:,1]), Pc(R[:,0],R[:,2])
    a0, a1 = float((w(0)+t(0))/2)*.9/L, float((w(1)+t(1))/2)/L; e0, e1 = [a0*(1-math.cos(q)) for q in np.linspace(.35,math.pi/2,cap[0]+1)[:-1]], [1-a1*(1-math.cos(q)) for q in np.linspace(math.pi/2,.30,cap[1]+1)[1:]]; k = np.r_[e0,np.linspace(a0,1-a1,n),e1]; g = np.where(k < a0,np.sqrt(np.clip(1-((a0-k)/a0)**2,0,1)),np.where(k > 1-a1,np.sqrt(np.clip(1-((k-1+a1)/a1)**2,0,1)),1))
    C = np.stack([np.interp(k,s,P[:,i]) for i in range(3)],1); T = unit(np.gradient(C,k,axis=0)); D = C-np.array([O(c) for c in C]); N = unit(D-T*(D*T).sum(1,keepdims=True))
    for _ in range(3): N = unit(.25*np.r_[N[:1],N[:-1]]+.5*N+.25*np.r_[N[1:],N[-1:]]); N = unit(N-T*(N*T).sum(1,keepdims=True))
    B_ = np.cross(T,N); a = -np.pi/2+np.pi*2*np.arange(m)/m; V = C[:,None]+(np.cos(a)[None,:,None]*B_[:,None]*(w(k)*g)[:,None,None]+np.sin(a)[None,:,None]*N[:,None]*(t(k)*g)[:,None,None])
    if squeeze is not None: V = squeeze(V,N,k)
    V = V.reshape(-1,3); q = len(k); F, U = [], []
    for i in range(q-1):
        for j in range(m): x, y_, z, o = i*m+j, i*m+(j+1)%m, (i+1)*m+(j+1)%m, (i+1)*m+j; u0, u1 = j/m, (j+1)/m; F += [(x,y_,z),(x,z,o)]; U += [(u0,k[i]),(u1,k[i]),(u1,k[i+1]),(u0,k[i]),(u1,k[i+1]),(u0,k[i+1])]
    A, Z = len(V), len(V)+1; V = np.concatenate([V,P[:1],P[-1:]])
    for j in range(m): F += [(A,(j+1)%m,j),(Z,(q-1)*m+j,(q-1)*m+(j+1)%m)]; U += [((j+.5)/m,0),((j+1)/m,k[0]),(j/m,k[0]),((j+.5)/m,1),(j/m,k[-1]),((j+1)/m,k[-1])]
    F, U = np.array(F), np.array(U,float); c = V-V.mean(0)
    if np.einsum("ij,ij->i",c[F[:,0]],np.cross(c[F[:,1]],c[F[:,2]])).sum() < 0: F = F[:,::-1]; U = U.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    return V, F, U
def clear(V, by, steps=12):
    """Pushes points out of her head until they are this far outside."""
    V = np.asarray(V,float).copy()
    for _ in range(steps):
        d = head(V); i = np.where(d < by)[0]
        if not len(i): break
        g = np.stack([head(V[i]+o)-head(V[i]-o) for o in np.eye(3)*.002],-1); V[i] += unit(g)*np.minimum(by-d[i],.01)[:,None]
    return V
def tendrils():
    """[(name, group, points, triangles, texture coordinates, texture, color for the test picture, where the pink begins)]"""
    o = []; n = {}
    for L in LINES["tendrils"]:
        b = L["name"]; n[b] = n.get(b,0)+1; name = f"Hair_{b}" if b.startswith("Front") else f"Hair_{b}_{n[b]:02d}"; P, l = spline(L["pts"],9); k = int(np.clip(round(l/(.0135 if b != "Inner" else .0200)),12,34)); P, l = spline(L["pts"],k); front = b.startswith("Front")
        if front:                                           # it rests on her shoulder and chest, never in them
            P = clear(P,.0085); X = (P-fb.HC0)*fb.HS+fb.HC
            for _ in range(25): d = fb.d_body(np.concatenate([np.abs(X[:,:1]),X[:,1:]],1).astype(np.float32)); X[:,2] += np.clip(.0205-d,0,.006)*(X[:,1] < 1.50)
            X[3:-1] = .25*X[2:-2]+.5*X[3:-1]+.25*X[4:]; P = (X-fb.HC)/fb.HS+fb.HC0; O = lambda c: np.array([0,min(c[1],1.725),-.020])
        else: O = lambda c: np.array([0,min(c[1],1.770),-.112])
        if L.get("wave") and not front:                      # a slow corkscrew in the hanging part, so no two lie parallel from any side, and a hook at the tip
            a, c, f = L["wave"]; q = np.linspace(0,1,k); T = unit(np.gradient(P,axis=0)); N = unit(P-np.array([O(p) for p in P])); B_ = unit(np.cross(T,N)); g = ss(.28,.62,q)*a; x = 2*np.pi*(c*q+f); hook = .0120*np.clip((q-.84)/.16,0,1)**2; P = P+B_*(np.sin(x)*g+hook*np.sign(math.cos(7*f)+.01))[:,None]+N*(np.cos(x)*g*.55+hook*.45)[:,None]
        V, F, U = sweep(P,l,L["r"],O,12 if b == "Bundle" or front else 7); o.append((name,L.get("group","Pony"),V,F,U,L["tex"],L["color"],L["tip"]))
    return o
BAND = LINES["band"]; BC_, BN = np.array(BAND["c"]), unit(BAND["n"])
def scalp():
    """Swept lobes from the hairline to the band, like the flutes of a shell. Each is a closed flat tube that lies on her head."""
    o = []; S = LINES["scalp"]; X = [(s,i) for i in range(len(S)) for s in ((1,) if i == 0 else (1,-1))]; e1 = np.array([1,0,0.]); e2 = unit(np.cross(BN,e1)); e2 = e2*np.sign(e2[1])
    for s, i in X:
        a = np.array([S[i][0]*s,S[i][1],S[i][2]]); f = math.radians(90-i*180/(len(S)-.5)); end = BC_+(e1*s*math.cos(f)+e2*math.sin(f))*BAND["r"]*.66+BN*.004; q = np.linspace(0,1,12); mid = (a+end)/2; out = unit(mid-np.array([0,1.700,-.030])); P = a+(end-a)*q[:,None]+out*(.030*np.sin(np.pi*q))[:,None]
        for _ in range(40):                                 # lay the line on her head
            d = head(P); g = unit(np.stack([head(P+h)-head(P-h) for h in np.eye(3)*.002],-1)); want = .0020+(.0130 if i < 5 else .0075)*ss(0,.35,q)-.0030*ss(.80,1,q)+.0060*ss(1.755,1.812,P[:,1])*np.clip(1-((P[:,0]/.085)**2+((P[:,2]+.030)/.105)**2),0,1)*ss(0,.25,q)*ss(1.,.80,q); hold = (q < .97)[:,None]; P = P-g*(np.clip(d-want,-.01,.01)*.8)[:,None]*hold; P[1:-1] = .2*P[:-2]+.6*P[1:-1]+.2*P[2:]; P[0] = a if i else a; P[-1] = end
        P[0] = clear(P[:1],.0015)[0]; l = np.linalg.norm(np.diff(P,axis=0),axis=1).sum(); w = S[i][3]; R = [[0,w*(.30 if i == 0 else .80),.0070],[.16,w*(.80 if i == 0 else 1),.0100],[.42,w*1.05,.0118],[.75,w*.78,.0112],[.90,.0115,.0090],[1,.0085,.0070]]
        V, F, U = sweep(P,l,R,lambda c: np.array([0,1.700,-.030]),8,(3,2)); o.append((f"Hair_Scalp_{'M' if i == 0 else ('L' if s > 0 else 'R')}_{i:02d}","Head",V,F,U,"HairTop","2060ff" if i%2 else "30a0ff",9.))
    return o
def band(m=26, k=8):
    """The soft ring that ties the bundle."""
    e1 = np.array([1,0,0.]); e2 = unit(np.cross(BN,e1)); a = np.arange(m)/m*2*np.pi; b = np.arange(k)/k*2*np.pi; return np.stack([BC_+(e1*math.cos(q)*1.02+e2*math.sin(q))*(BAND["r"]+np.cos(b)[:,None]*BAND["t"])+BN*(np.sin(b)[:,None]*BAND["w"]) for q in a])
# ---------------------------------------------------------------- fin ears: four spines and the skin between them
#   her left ear, mirrored for the right: root and tip of every spine, from the top one to the lowest, measured on the side, front and back of the design sheet
SPINES = (((.0770,1.6960,-.0300),(.1790,1.7510,-.1400)),((.0790,1.6770,-.0340),(.1480,1.6950,-.1080)),((.0780,1.6620,-.0340),(.1200,1.6570,-.0820)),((.0740,1.6440,-.0320),(.0990,1.6340,-.0600)))
def fin(nr=10, per=7):
    """The net of the ear: points [along the edge, root to edge, 3], how deep each point lies between two spines (0 on a spine, 1 in the middle) and how far out it is."""
    A = np.array([s[0] for s in SPINES],float); E = np.array([s[1] for s in SPINES],float); T_ = np.linspace(0,3,3*per+1); r = np.linspace(0,1,nr)**.9; P = np.zeros((len(T_),nr,3)); G = np.zeros((len(T_),nr)); from scipy.interpolate import PchipInterpolator as Pc; a_, e_ = Pc([0,1,2,3],A), Pc([0,1,2,3],E); n = unit(np.cross(E[0]-A[0],E[3]-A[0])); n *= np.sign(n[2])
    for i, q in enumerate(T_):
        k = min(int(q),2); f = q-k; c = math.sin(math.pi*f) if 0 < f < 1 else 0.; e = E[k]*(1-f)+E[k+1]*f; root = a_(q); dip = (.30,.26,.24)[k]*c**.75; tip = e+(root-e)*dip
        for j, u in enumerate(r): bow = .0100*math.sin(math.pi*min(u*1.05,1))*(1-.5*q/3); P[i,j] = root+(tip-root)*u+n*(-bow+.0045*c*u)+np.array([0,-.0035*math.sin(math.pi*u)*(1-q/3)**2,0]); G[i,j] = c
    return P, G, np.broadcast_to(r,G.shape), n
def ears():
    """[(name, points, triangles, texture coordinates, part)] for her left ear: the fin itself, thick along its spines, and the glowing skin on its inner side."""
    P, G, r, n = fin(); m, k = G.shape; top = ss(1.,0.,np.linspace(0,3,m))[:,None]; rib = np.exp(-(np.linspace(0,3,m)[:,None]-np.round(np.linspace(0,3,m))[:,None])**2/.012); h = (.0010+(.0016+.0034*top*rib)*rib*(1-.80*r)+.0030*(1-r)**3); N = unit(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1))); N *= np.sign((N@n).mean())
    uv = np.stack([np.broadcast_to(np.linspace(0,1,m)[:,None],G.shape),r],-1)
    def shut(f, b, U, flip):
        V = np.concatenate([f.reshape(-1,3),b.reshape(-1,3)]); K = f.shape[0]*f.shape[1]; a_, b_ = f.shape[:2]; i, j = np.meshgrid(np.arange(a_-1),np.arange(b_-1),indexing="ij"); i, j = i.ravel(), j.ravel(); q = [i*b_+j,(i+1)*b_+j,(i+1)*b_+j+1,i*b_+j+1]; O = np.concatenate([np.stack([q[0],q[1],q[2]],1),np.stack([q[0],q[2],q[3]],1)]); E = np.concatenate([O[:,[0,1]],O[:,[1,2]],O[:,[2,0]]]); have = set(map(tuple,E)); E = np.array([e for e in E if (e[1],e[0]) not in have]); T = np.concatenate([O,O[:,::-1]+K,np.stack([E[:,1],E[:,0],E[:,0]+K],1),np.stack([E[:,1],E[:,0]+K,E[:,1]+K],1)]); u = np.concatenate([U.reshape(-1,2),U.reshape(-1,2)+[1.02,0]]); t_ = np.concatenate([u[O].reshape(-1,2),u[O[:,::-1]+K].reshape(-1,2),np.clip(u[np.concatenate([np.stack([E[:,1],E[:,0],E[:,0]],1),np.stack([E[:,1],E[:,0],E[:,1]],1)])].reshape(-1,2)*[1,1]+[1.02,0],0,2.03)])
        c = V-V.mean(0); g = np.einsum("ij,ij->i",c[T[:,0]],np.cross(c[T[:,1]],c[T[:,2]])).sum(); return (V,T,t_) if g > 0 else (V,T[:,::-1],t_.reshape(-1,3,2)[:,::-1].reshape(-1,2))
    o = [("Flesh",*shut(P+N*h[...,None],P-N*h[...,None],uv,False))]
    for s in range(3):                                      # one piece of glowing skin per gap, a little proud of the fin
        per = (m-1)//3; I = slice(s*per+1,(s+1)*per); J = slice(1,k-1); q = P[I,J]+N[I,J]*(h[I,J]+.0007)[...,None]; o.append((f"Membrane_{s+1}",*shut(q,P[I,J]+N[I,J]*(h[I,J]-.0006)[...,None],uv[I,J],False)))
    return o
