"""Decides where the ink line of a piece of clothing may be. The line is a shell pushed out along the surface, 1 to 2.5 mm in Unreal, so between two sheets that lie closer than that it shows through the front one as a black patch.
weights(parts) gives every point 1 (normal ink) or 0 (none): none where another sheet lies right on top of it, and none on the inner side of thin cloth. Hair and skin keep their ink. A builder saves it as "<number>_ink". Without it everything is inked as before."""
import numpy as np
from scipy.spatial import cKDTree
def normals(v, t):
    f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); n = np.zeros_like(v); [np.add.at(n,t[:,k],f) for k in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def folded(v, t, fade=.010):
    """0 where a closed piece of cloth crosses itself in a fold, so the wall that should be behind lies in front, 1 everywhere else, blended over fade meters. There one looks at the back of a wall, and the whole patch would turn black.
    Test: just outside a surface there must be no cloth. Rays count how often they leave and enter the piece."""
    v = np.asarray(v,float); t = np.asarray(t); a, b, c = v[t[:,0]], v[t[:,1]], v[t[:,2]]; n = normals(v,t); f = np.cross(b-a,c-a); f /= np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12); e1, e2 = b-a, c-a
    Q = np.concatenate([v+n*.0004]+[a*x+b*y+c*z+f*.0004 for x, y, z in ((1/3,1/3,1/3),(.7,.15,.15),(.15,.7,.15),(.15,.15,.7))]); votes = np.zeros(len(Q))
    for d in np.random.default_rng(3).normal(size=(5,3)):
        d /= np.linalg.norm(d); h = np.cross(d,e2); det = (e1*h).sum(1); ok = np.abs(det) > 1e-14; inv = np.where(ok,1/np.where(ok,det,1),0)
        for i in range(0,len(Q),400):
            q = Q[i:i+400,None]-a[None]; u = (q*h).sum(2)*inv; k = np.cross(q,e1[None]); w = (k@d)*inv; z = (k*e2).sum(2)*inv; votes[i:i+400] += np.where(ok&(u >= 0)&(w >= 0)&(u+w <= 1)&(z > 0),-np.sign(det),0).sum(1) < -.5
    bad = votes >= 3; m = bad[:len(v)].copy(); F = bad[len(v):].reshape(4,-1).any(0); m[t[F].ravel()] = True
    if not m.any(): return np.ones(len(v),np.float32)
    x = np.clip(cKDTree(v[m]).query(v)[0]/fade,0,1); return (x*x*(3-2*x)).astype(np.float32)
def weights(parts, room=.0065, lining=(), folds=()):
    """parts: list of dicts with name, v, t. room: how much free space the ink needs, in meters. lining: parts whose inner side never gets ink. folds: parts that may cross themselves, see folded(). Returns {number: weight per point} for clothes only."""
    P, N, O = [], [], []; own = {}
    for i, p in enumerate(parts):
        v, t = np.asarray(p["v"],float), np.asarray(p["t"]); n = normals(v,t); own[i] = (v,n); c = v[t].mean(1); f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); f /= np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12); P += [v,c]; N += [n,f]; O += [np.full(len(v)+len(c),i)]
    P, N, O = np.concatenate(P), np.concatenate(N), np.concatenate(O); T = cKDTree(P); out = {}
    for i, p in enumerate(parts):
        if p["name"].endswith("_Flesh") or p["name"].startswith(("Hair","Antenna","Eye","Underwear")): continue
        v, n = own[i]; w = np.ones(len(v),np.float32); D, K = T.query(v+n*room*.5,24,distance_upper_bound=room*.75)
        for k in range(K.shape[1]):
            ok = K[:,k] < len(P); q = np.where(ok,K[:,k],0); e = P[q]-v; up = (e*n).sum(1); side = np.linalg.norm(e-up[:,None]*n,axis=1); w[ok&(up > .0004)&(up < room)&(side < .0040)&(np.abs((N[q]*n).sum(1)) > .55)&((O[q] != i)|((N[q]*n).sum(1) < -.3))] = 0          # something lies on top of this point
        if p["name"] in lining:                              # the inner side: another face of the same thin sheet lies right behind it and looks away from her
            c = np.array([0,v[:,1].mean(),-.018]); r = v-c; r[:,1] = 0; w[(n*r).sum(1) < 0] = 0
        if p["name"] in folds: w = w*folded(*(p[k] for k in "vt"))
        out[i] = w
    return out
