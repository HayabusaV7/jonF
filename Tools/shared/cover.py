"""Clothes always cover underwear fully. (SAFE-2, PHY-6)
seen(parts) looks from every side at points on the underwear and returns the ones that can be seen. Plain numpy, so every character build can run it. Tools/shared/check_cover.py does the same in poses."""
import numpy as np
UNDER = "Underwear"
def sides(n=60):
    """Directions spread evenly over a ball, so she is also seen from above and below."""
    i = np.arange(n)+.5; z = 1-2*i/n; a = np.pi*(1+5**.5)*i; r = np.sqrt(1-z*z); return np.stack([r*np.cos(a),r*np.sin(a),z],1)
def blocked(p, d, tri, start=.00002):
    """For every point: is there a triangle between it and an eye far away in direction d?"""
    a = np.eye(3)[np.abs(d).argmin()]; e = np.cross(d,a); e /= np.linalg.norm(e); f = np.cross(d,e); M = np.stack([e,f,d],1); q, T = p@M, tri@M; o = np.zeros(len(p),bool); lo, hi = T.min(1), T.max(1); T_ = (hi[:,2] > q[:,2].min())&(hi[:,:2] > q[:,:2].min(0)).all(1)&(lo[:,:2] < q[:,:2].max(0)).all(1); T, lo, hi = T[T_], lo[T_], hi[T_]
    s = np.argsort(q[:,0])
    for k in np.array_split(s,max(1,len(p)//60)):          # strips, so only nearby triangles are compared
        m = np.where((hi[:,0] >= q[k,0].min())&(lo[:,0] <= q[k,0].max())&(hi[:,2] > q[k,2].min()))[0]; x = q[k]
        i, j = np.where((lo[m,0] <= x[:,None,0])&(hi[m,0] >= x[:,None,0])&(lo[m,1] <= x[:,None,1])&(hi[m,1] >= x[:,None,1])&(hi[m,2] > x[:,None,2])); A, B, C = (T[m[j],c] for c in range(3)); X = x[i]; u = B-A; v = C-A; w = X-A
        det = u[:,0]*v[:,1]-u[:,1]*v[:,0]; ok = np.abs(det) > 1e-14; det = np.where(ok,det,1); b = (w[:,0]*v[:,1]-w[:,1]*v[:,0])/det; c = (u[:,0]*w[:,1]-u[:,1]*w[:,0])/det; h = ok&(b >= -1e-6)&(c >= -1e-6)&(b+c <= 1+1e-6)&(A[:,2]+b*u[:,2]+c*v[:,2]-X[:,2] > start); o[k[np.unique(i[h])]] = True
    return o
def spots(v, t, most=1500):
    """Triangle centers with the direction they face."""
    v = np.asarray(v,float); T = v[t]; n = np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); l = np.linalg.norm(n,axis=1); k = np.where(l > 1e-12)[0]; k = k[::max(1,int(np.ceil(len(k)/most)))]; return T[k].mean(1), n[k]/l[k,None]
def seen(parts, dirs=60, most=1500):
    """parts: list of (name, points, triangles) of the dressed character. Returns {underwear part: points that can be seen from outside}."""
    tri = np.concatenate([np.asarray(v,float)[t] for n, v, t in parts if len(t)]); o = {}
    for n, v, t in parts:
        if not n.startswith(UNDER): continue
        p, f = spots(v,t,most); m = np.zeros(len(p),bool)
        for d in sides(dirs): k = np.where((f@d > .05)&~m)[0]; m[k] = ~blocked(p[k],d,tri) if len(k) else m[k]
        o[n] = p[m]
    return o
def stamp(parts):
    """Run by every build. Stops it if underwear can be seen on the standing character."""
    bad = [f"{n} ({len(p)} spots, first at {np.round(p[0],3).tolist()})" for n, p in seen(parts).items() if len(p)]
    if bad: raise SystemExit("UNDERWEAR SHOWS, fix the clothes over: "+", ".join(bad))
