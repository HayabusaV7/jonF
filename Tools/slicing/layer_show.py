"""Cuts a dressed character, lets her clothes fall, and draws a few moments of it. Needs bpy, numpy, scipy, numba.
  S = Show(figure, cut, slide)      S.run(seconds)      S.parts(k) gives everything as parts at saved moment k, for cut_look.mesh      S.report() prints the checks"""
import time, numpy as np, slicer as SL, layers as LY, drape as DR
from scipy.spatial import cKDTree
FPS = 60
def turn(q): w, x, y, z = q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
class Show:
    def __init__(s, F, R, cdt, motion=None):
        """motion(chunks) returns for every chunk a function of time giving (turn, shift), or None for a body that stands still."""
        s.F, s.R = F, R; w = R.w; s.cdt = cdt; bond = np.array([g == "Under" for g in F.garm]); s.chunks = []; s.under = under(F)
        for k in R.flesh:                                # body pieces, with hands, hair and underwear
            m = (R.lab == k)&~R.wear; c = LY.Part(); c.k = k; c.tri = np.where(m)[0]; c.x = R.X[np.unique(R.T[m])]; s.chunks.append(c)
        s.by = {c.k:i for i, c in enumerate(s.chunks)}; s.pieces = [i for i, c in enumerate(s.chunks) if len(c.tri) > 60]
        for I in R.islands: I.scrap = I.net.n < 4 or len(I.ix) < 12
        s.motion = motion(s) if motion else [lambda t: (np.eye(3),np.zeros(3))]*len(s.chunks)
        # what cloth can lie on: skin, underwear, and clothes further in that stay put
        body = F.flesh|bond; s.skins = {}; row = {g:F.rows[g]["layer"] for g in F.rows}
        def skin(k, layer):
            if (k,layer) in s.skins: return s.skins[k,layer]
            m = (R.lab == k)&~R.wear&body[R.tp]&~np.isin(R.tp,[i for i, n in enumerate(F.names) if n.startswith(("Eye","Hair"))]); X = [R.X[np.unique(R.T[m])]]; N = [R.N[np.unique(R.T[m])]]
            for I in R.islands:
                if I.held and I.host == k and row[I.garment] < layer and not I.scrap: a = I.net.x[I.alive[I.net.own] < .02]; X.append(a); N.append(F.WN[R.w.org[I.ix]][I.alive[I.net.own] < .02])
            s.skins[k,layer] = DR.Skin(np.concatenate(X),np.concatenate(N)) if len(X[0]) > 30 else None; return s.skins[k,layer]
        s.drapes = []; s.ms = {}
        for I in R.islands:
            I.drape = None
            if not I.simulate or I.scrap: continue
            ks = [I.host]+[c.k for c in s.chunks if c.k != I.host and not I.held]; sk = [q for q in (skin(k,row[I.garment]) for k in ks) if q is not None]; push = None if I.held else np.array([0,-25,15.])+R.normal*np.sign((I.net.x.mean(0)-R.eye)@R.normal)*20
            I.drape = DR.Drape(I,sk,0.,push); I.drape.owner = [k for k in ks if skin(k,row[I.garment]) is not None]; s.drapes.append(I)
        s.saved = []; s.t = 0.
    def at(s, k): return s.motion[s.by[k]](s.t) if k in s.by else (np.eye(3),np.zeros(3))
    def run(s, stops):
        """Runs to each of these times and keeps a picture of it."""
        for stop in stops:
            while s.t < stop-1e-6:
                s.t += 1/FPS
                for (k,_), q in s.skins.items():
                    if q is not None: q.place(*s.at(k))
                for I in s.drapes: a = time.perf_counter(); I.drape.frame(1/FPS,*s.at(I.host)); s.ms.setdefault(id(I),[]).append((time.perf_counter()-a)*1000)
            s.saved.append(s.snapshot())
        return s
    def place(s, I):
        """Where the cloth is drawn. The net is coarse, so points that dip into her between two of its points are lifted out."""
        if not I.drape: r, m = s.at(I.host); return I.net.x@r.T+m
        x = I.drape.points(); m = I.alive[I.net.own] > .02
        for k in I.drape.skins: d, p, o = k.near(x[m]); h = ((x[m]-p)*o).sum(1); q = (d < 3)&(h > -3)&(h < .25); x[np.where(m)[0][q]] += o[q]*(.25-h[q])[:,None]
        x[:,2] = np.maximum(x[:,2],.1); return x
    def snapshot(s):
        R, F = s.R, s.F; o = []
        def part(i, x, t, uv, n=None, **k): p = F.meta[i]; ok = (t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2]); t, uv = np.ascontiguousarray(t[ok]), np.ascontiguousarray(uv[ok]); assert t.max() < len(x), p["name"]; o.append(dict(p,v=x/100,t=t,uv=uv,n=n,w=np.ones((len(x),1)),**k))
        for c in s.chunks:
            r, m = s.at(c.k)
            for i in np.unique(R.tp[c.tri]):
                q = c.tri[R.tp[c.tri] == i]
                if F.body[i]: q = q[~s.under[R.W[R.T[q]]].all(1)]                     # the game never draws skin that lies under underwear
                if not len(q): continue
                u, t = np.unique(R.T[q],return_inverse=True); part(i,R.X[u]@r.T+m,t.reshape(-1,3),R.UV[q],R.N[u]@r.T)
        for n, (name, x, t, uv, nn, extra, k) in enumerate(s.caps()): r, m = s.at(k); part(name,x@r.T+m,t,uv,nn@r.T,**extra)
        for I in R.islands:
            x = s.place(I); w = R.w; tri = np.where(np.isin(R.w.T[:,0],I.ix))[0]; tri = tri[~w.lid[tri]&R.wear[tri]]; ren = np.full(len(w.x),-1); ren[I.ix] = np.arange(len(I.ix)); T = ren[w.T[tri]]; I.now = x
            for i in np.unique(R.tp[tri]):
                q = R.tp[tri] == i; u, t = np.unique(T[q],return_inverse=True); t = t.reshape(-1,3); v = x[u]; uv = R.UV[tri[q]]
                if F.solid[i]:                          # trousers made as one filled block get an inside
                    nn = LY.normals(v,t); th = np.where(I.rim[u],0,.35)[:,None]; t = np.concatenate([t,t[:,::-1]+len(v)]); v = np.concatenate([v,v-nn*th]); uv = np.concatenate([uv,uv[:,::-1]])
                part(i,v,t,uv,LY.normals(v,t) if F.meta[i]["smooth"] else None)
        for z in R.riders+R.loose_bits:
            i = z["part"]; q = z["tri"]; u, t = np.unique(R.w.T[q],return_inverse=True); x = R.w.x[u]; c, m = s.at(z["host"]) if z["on"] is None and z.get("host") is not None else (np.eye(3),np.zeros(3))
            if z["on"] is not None:
                I = R.islands[z["on"]["island"]]; c, m = I.drape.frame_of(z["on"]["nodes"]) if I.drape else s.at(I.host)
            else: h = max(0,min(490*s.t**2,x[:,2].min()-.1)); m = np.array([0,-min(s.t,.45)*40,-h])       # just drops, in the game it gets real physics
            t = t.reshape(-1,3); x = x@c.T+m; cap = lid_over(t); uv = R.UV[q]; part(i,x,np.concatenate([t,cap]),np.concatenate([uv,np.repeat(uv[:1],len(cap),0)]))
        return o
    def caps(s):
        if hasattr(s,"_caps"): return s._caps
        R, F = s.R, s.F; s._caps = []; tf = R.torn[R.seg[:,0]]&~np.array([bool(g) and g != "Under" for g in F.garm])[R.sp]; surf = np.where(F.body[R.sp],-1,R.sp); nk = len(R.torn); nw = F.nw; first = {}
        for i in np.unique(surf[tf]):
            j = tf&(surf == i); S2 = R.At[R.seg[j]]/100; lab = {}
            for side, sg in ((0,-1),(1,1)):
                hosts = R.lab[[np.where((R.w.T == nw+R.seg[a,0]+side*nk).any(1))[0][0] for a in np.where(j)[0]]]
                for h in np.unique(hosts):
                    c = SL.cap(S2[hosts == h],R.eye/100,R.normal,s.cdt,.0045 if i < 0 else 0)
                    if c is None: continue
                    P, t, depth = c; hits = SL.bones_hit(F.SK,R.eye/100,R.normal); bone = np.min([np.linalg.norm(P-q,axis=1)-r for q, r in hits],axis=0) if hits else np.full(len(P),9.); n = -R.normal*sg; name = 0 if i < 0 else i
                    s._caps.append((name,P*100,t[:,::-1] if side else t,np.tile(R.UV[np.where(R.tp == name)[0][0]].mean(0),(len(t),3,1)),np.repeat(n[None],len(P),0),dict(cap="flesh" if F.flesh[name] else "cloth",depth=depth,bone=bone,name=F.names[name]+"_Cut",src=F.names[name]),h))
        return s._caps
    def report(s):
        """Checks the last picture: stretched links, how deep cloth sinks into skin or floor, floating, and bare spots that must stay covered."""
        o = []
        for I in s.drapes:
            D = I.drape; x = I.now; l = np.linalg.norm(D.x[D.e[:,0]]-D.x[D.e[:,1]],axis=1)/D.L; deep = 0.; free = I.alive[I.net.own] > .3
            if D.skins and free.any(): d, p, n = zip(*[k.near(x[free]) for k in D.skins]); d = np.array(d); b = d.argmin(0); j = np.arange(free.sum()); h = ((x[free]-np.array(p)[b,j])*np.array(n)[b,j]).sum(1); deep = max(0,-np.percentile(h[d.min(0) < 3],1)) if (d.min(0) < 3).any() else 0
            t = np.array(s.ms[id(I)]); o.append((I.garment,"held" if I.held else "loose",int(I.net.n),int((I.alive > .02).sum()),"stretch %.2f" % np.percentile(l,99.5),"in skin %.1f mm" % (deep*10),"in floor %.1f mm" % (max(0,-x[:,2].min())*10),"moved %.0f cm" % np.linalg.norm(x-I.net.x,axis=1).max(),"%.2f ms" % np.median(t[t > .02]) if (t > .02).any() else "asleep","asleep" if D.asleep else "awake")); print("    ",*o[-1])
        return o
def lid_over(t):
    """Closes the cut face of a small hard part with a fan. Returns triangles that use its own points."""
    e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); k = {tuple(a) for a in e}; nx = {b:a for a, b in k if (b,a) not in k}; o = []
    while nx:
        a = next(iter(nx)); L = [a]; b = nx.pop(a)
        while b != a and b in nx: L.append(b); b = nx.pop(b)
        o += [(L[0],L[i],L[i+1]) for i in range(1,len(L)-1)]
    return np.array(o,int).reshape(-1,3)
def under(F, far=.9):
    """Skin that underwear covers. It is never drawn, whatever comes off."""
    u = np.where([F.garm[p] == "Under" for p in F.WP])[0]; m = np.zeros(F.nw*4+999999,bool); d, j = cKDTree(F.R0[u]).query(F.R0[:F.nw]); m[:F.nw] = d < far; return m
