"""Cuts any model along any plane: people, creatures, weapons, furniture, buildings. Plain numpy, no Blender, so the same steps can be ported to the game engine.
A part is a dict: name, v (n,3), t (m,3), uv (m,3,2), w (n,bones) weights, n (n,3) normals or None, plus anything else you want carried along.
Steps: 1 split every triangle the plane crosses, 2 find which chunks came loose, 3 close every hole, 4 hand each chunk to physics."""
import math, re, numpy as np
_BODY = re.compile(r"(^|_)(Torso|Neck|Arm|Leg)(_\w+)?_Flesh$")
SURFACES = lambda name: "Body" if _BODY.search(name) else name     # these flesh parts were cut from one skin, so they close as one
surf = lambda p: p.get("surf") or SURFACES(p["name"])      # a cap remembers which skin it closed, so a chunk can be cut again
FAILED = []                                              # holes that could not be closed, for the tests
class Dsu:
    def __init__(s, n): s.p = np.arange(n)
    def find(s, a):
        while s.p[a] != a: s.p[a] = s.p[s.p[a]]; a = s.p[a]
        return a
    def join(s, a, b): a, b = s.find(a), s.find(b); s.p[max(a,b)] = min(a,b)
def islands(t, n):
    """Connected chunks of a mesh. Returns a chunk number per triangle."""
    if len(t) == 0: return np.zeros(0,int)
    lab = np.arange(n)
    while True:                                          # spread the lowest label along the triangles until nothing changes
        m = lab[t].min(1); new = lab.copy(); np.minimum.at(new,t.ravel(),np.repeat(m,3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    return np.unique(lab[t[:,0]],return_inverse=True)[1]
def split(p, co, no):
    """One part, one plane. Returns the part with extra vertices on the plane, a side per triangle and the rim segments (behind, in front)."""
    v, t, uv = p["v"], p["t"], p["uv"]; d = (v-co)@no; d = np.where(np.abs(d) < 1e-7,1e-7,d); s = d > 0; c = s[t].sum(1); x = np.where((c == 1)|(c == 2))[0]
    if len(x) == 0: return dict(p,side=s[t[:,0]] if len(t) else s[:0],rim=np.zeros((0,2),int))
    T, U = t[x], uv[x]; lone = s[T] == (c[x] == 1)[:,None]; k = lone.argmax(1); r = np.arange(len(x))[:,None]; o = (k[:,None]+np.arange(3))%3; T, U = T[r,o], U[r,o]    # the lone corner goes first
    E = np.concatenate([T[:,[0,1]],T[:,[0,2]]]); key = np.sort(E,1); u, inv = np.unique(key,axis=0,return_inverse=True); inv = inv.reshape(-1); f = d[u[:,0]]/(d[u[:,0]]-d[u[:,1]]); n = len(v); mix = lambda a: a[u[:,0]]*(1-f)[:,None]+a[u[:,1]]*f[:,None]
    q = dict(p); q["v"] = np.concatenate([v,mix(v)]); q["w"] = np.concatenate([p["w"],mix(p["w"])]); q["n"] = None if p.get("n") is None else np.concatenate([p["n"],mix(p["n"])])
    for k_ in ("depth","bone"):
        if p.get(k_) is not None: q[k_] = np.concatenate([p[k_],mix(p[k_][:,None])[:,0]])
    a, b = n+inv[:len(x)], n+inv[len(x):]; g = lambda i: (d[T[:,0]]/(d[T[:,0]]-d[T[:,i]]))[:,None]; ua, ub = U[:,0]*(1-g(1))+U[:,1]*g(1), U[:,0]*(1-g(2))+U[:,2]*g(2); keep = (c == 0)|(c == 3); S = s[T[:,0]]
    q["t"] = np.concatenate([t[keep],np.stack([T[:,0],a,b],1),np.stack([a,T[:,1],T[:,2]],1),np.stack([a,T[:,2],b],1)]); q["uv"] = np.concatenate([uv[keep],np.stack([U[:,0],ua,ub],1),np.stack([ua,U[:,1],U[:,2]],1),np.stack([ua,U[:,2],ub],1)])
    q["side"] = np.concatenate([s[t[keep][:,0]],S,~S,~S]); q["rim"] = np.where(S[:,None],np.stack([a,b],1),np.stack([b,a],1)); return q      # every segment runs the same way round
def basis(no): a = np.eye(3)[np.abs(no).argmin()]; x = np.cross(no,a); x /= np.linalg.norm(x); return x, np.cross(no,x)
def inside(pts, A, B):
    """Which 2D points are inside the outline made of segments A to B. Counts how often the outline winds around each point, so small gaps, overlaps and doubled surfaces do not matter."""
    o = np.zeros(len(pts))
    for i in range(0,len(A),64):
        a, b = A[i:i+64][None]-pts[:,None], B[i:i+64][None]-pts[:,None]; o += np.arctan2(a[...,0]*b[...,1]-a[...,1]*b[...,0],a[...,0]*b[...,0]+a[...,1]*b[...,1]).sum(1)
    return np.abs(o) > math.pi
def edge_dist(pts, A, B):
    o = np.full(len(pts),9.); ab = B-A; l = np.maximum((ab**2).sum(1),1e-14)
    for i in range(0,len(A),256): a, d = A[i:i+256], ab[i:i+256]; h = np.clip(((pts[:,None]-a)*d).sum(2)/l[i:i+256],0,1); o = np.minimum(o,np.linalg.norm(pts[:,None]-a-h[...,None]*d,axis=2).min(1))
    return o
def zip_up(fs, E):
    """Where folded skin crosses itself, such as in an armpit, the filling and the rim do not share every edge. Whatever is left unpaired always forms closed loops, so each loop gets its own flat patch."""
    u, c = np.unique(np.sort(E,1),axis=0,return_counts=True); u = u[c%2 == 1]
    if len(u) == 0: return fs
    G = {}; o = []
    for a, b in u.tolist(): G.setdefault(a,set()).add(b); G.setdefault(b,set()).add(a)
    for s in list(G):
        while G[s]:
            path = [s]
            while G[path[-1]]:                           # walk until a corner comes back, then cut that loop off
                a = path[-1]; b = G[a].pop(); G[b].discard(a)
                if b in path: k = path.index(b); L = path[k:]; o += [(L[0],L[i],L[i+1]) for i in range(1,len(L)-1)]; path = path[:k+1]
                else: path.append(b)
    return np.concatenate([fs,np.array(o,int).reshape(-1,3)])
def cap(seg, co, no, cdt, step=.0045):
    """Fills the hole. seg: (k,2,3) rim segments. cdt: a constrained triangulator (Blender: mathutils.geometry.delaunay_2d_cdt).
    Returns points, triangles facing +no, and each point's distance to the skin, used to paint skin, flesh and bone rings."""
    x, y = basis(no); P2 = np.stack([(seg-co)@x,(seg-co)@y],-1); q = np.round(P2.reshape(-1,2)/2e-6).astype(np.int64); _, first, inv = np.unique(q,axis=0,return_index=True,return_inverse=True); e = inv.reshape(-1,2); e = e[e[:,0] != e[:,1]]; pts = P2.reshape(-1,2)[first]
    if len(e) < 3: return None
    A, B = pts[e[:,0]], pts[e[:,1]]; lo, hi = pts.min(0), pts.max(0); mid, size = (lo+hi)/2, float(max(hi-lo))
    if step is None: step = max(.0045,size/36)
    g = np.zeros((0,2))
    if step and min(hi-lo) > step*3:
        gx, gy = np.meshgrid(np.arange(lo[0]+step/2,hi[0],step),np.arange(lo[1]+step/2,hi[1],step)); g = np.stack([gx.ravel(),gy.ravel()],1); g = g[inside(g,A,B)]
        if len(g): g = g[edge_dist(g,A,B) > step*.45]
    true = np.concatenate([pts,g])                       # the triangulator works in single precision, so give it numbers around 1
    near = ((true-mid)/size*2+np.random.default_rng(7).uniform(-3e-6,3e-6,true.shape)).astype(np.float32)      # a hair of noise keeps points along a straight edge, which would otherwise leave a crack
    vs, _, fs, orig, *_ = cdt(near.tolist(),e.tolist(),[],0,1e-9); fs = np.array([f for f in fs if len(f) == 3],int).reshape(-1,3)
    if len(fs) == 0: return None
    flat = np.array([tuple(a) for a in vs],float); V = np.array([true[o[0]] if len(o) else f*size/2+mid for o, f in zip(orig,flat)])
    NA, NB = near[e[:,0]].astype(float), near[e[:,1]].astype(float); fs = fs[inside(flat[fs].mean(1),NA,NB)]; a = flat[fs]; ar = (a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); fs[ar < 0] = fs[ar < 0][:,::-1]
    at = {i:j for j, o in enumerate(orig) for i in o}; E = np.concatenate([[(at.get(a,-1),at.get(b,-1)) for a, b in e.tolist()],fs[:,[0,1]],fs[:,[1,2]],fs[:,[2,0]]]); E = E[(E[:,0] != E[:,1])&(E.min(1) >= 0)]; fs = zip_up(fs,E)
    return co+V[:,:1]*x+V[:,1:]*y, fs, edge_dist(V,A,B)
def bones_hit(segs, co, no):
    """Where the plane crosses the skeleton: (point, radius) for every bone it goes through."""
    o = []
    for a, b, r in segs:
        da, db = (a-co)@no, (b-co)@no
        if (da > 0) != (db > 0): o.append((a+(b-a)*da/(da-db),r/max(abs((b-a)@no)/max(np.linalg.norm(b-a),1e-9),.45)))
    return o
def cut(parts, co, no, skeleton, cdt, only=None, touch=.012, parents=None):
    """parts: the whole character, posed. only: bone numbers, to take off just one limb. touch: how close two pieces must be to count as joined, for models without a shared skin. parents: parent bone numbers. Without it, everything the plane touches is cut.
    Returns chunks, biggest first. Each is a list of parts; caps are parts too, named <Part>_Cut."""
    co, no = np.asarray(co,float), np.asarray(no,float)/np.linalg.norm(no); Q = [split(p,co,no) for p in parts]; nodes = []; where = []
    for i, p in enumerate(Q):                            # chunks of each part, on each side
        l = np.zeros(len(p["t"]),int); k = 0
        for s in (False,True):
            m = p["side"] == s
            if m.any(): j = islands(p["t"][m],len(p["v"])); l[m] = j+k; k += j.max()+1
        p["chunk"] = l+len(nodes)
        for c in range(k): m = l == c; vi = np.unique(p["t"][m]); nodes.append([i,bool(p["side"][m][0]),False]); where.append(vi)
    body = [k for k in range(len(nodes)) if surf(Q[nodes[k][0]]) == "Body"]; K = {}; G = Dsu(len(nodes)); pairs = []
    for k in body:                                       # body flesh parts share their border vertices
        for key in map(tuple,np.unique(np.round(Q[nodes[k][0]]["v"][where[k]]/1e-5).astype(np.int64),axis=0)): K.setdefault(key,[]).append(k)
    for l in K.values():
        for o in l[1:]: pairs.append((l[0],o))
        for o in l[2:]: pairs.append((l[1],o))
    pairs = set(pairs)
    for a, b in pairs:
        if nodes[a][1] == nodes[b][1]: G.join(a,b)
    share = {}                                           # a chunk comes loose if most of its skin belongs to the limb being cut
    for k in range(len(nodes)): i, f, _ = nodes[k]; w = Q[i]["w"][where[k]]; q = share.setdefault(G.find(k),[0,0]); q[0] += w[:,only].sum() if only is not None else len(w); q[1] += len(w)
    for k in range(len(nodes)): q = share[G.find(k)]; nodes[k][2] = nodes[k][1] and q[0] > .5*q[1]
    D = Dsu(len(nodes)); side = lambda k: nodes[k][2]
    for a, b in pairs:
        if side(a) == side(b): D.join(a,b)
    if not body: return _finish(Q,nodes,where,D,side,touching(Q,nodes,where,side,touch,parents),skeleton,co,no,cdt)
    big = [k for k in body if len(where[k]) > 25] or body
    for s_ in (False,True):                              # a side without body skin, such as a cut through the head, is held together by its largest skin piece
        c_ = [k for k in range(len(nodes)) if side(k) == s_]
        if c_ and not any(side(k) == s_ for k in big): f_ = [k for k in c_ if Q[nodes[k][0]]["name"].endswith("_Flesh")] or c_; big = big+[max(f_,key=lambda k: len(where[k]))]
    F = [(k,Q[nodes[k][0]]["v"][where[k]]) for k in big]
    cut_up = {i for i, p in enumerate(Q) if len(p["rim"])}
    for k in range(len(nodes)):                          # a cut-off tail tip or hair end touches no skin, so it becomes its own piece
        if only is not None or k in big or nodes[k][0] not in cut_up or len(where[k]) < 12: continue
        P = Q[nodes[k][0]]["v"][where[k]]; P = P[::max(1,len(P)//60)]; near = min((np.sqrt(((P[:,None]-Vf[None,::3])**2).sum(2)).min() for f, Vf in F if side(f) == side(k)),default=0)
        if near > .045: big = big+[k]; F.append((k,Q[nodes[k][0]]["v"][where[k]]))
    for k in range(len(nodes)):                          # hands, head, hair, clothes and gear go with the flesh they sit on
        if k in big: continue
        P = Q[nodes[k][0]]["v"][where[k]]; P = P[::max(1,len(P)//40)]; W = Q[nodes[k][0]]["w"][where[k]].sum(0); best = None
        for f, Vf in F:
            if side(f) != side(k): continue
            wf = Q[nodes[f][0]]["w"][where[f]].sum(0); d = np.sqrt(((P[:,None]-Vf[None,::3])**2).sum(2)).min(1).mean()-.05*float(np.minimum(W/W.sum(),wf/wf.sum()).sum())
            if best is None or d < best[0]: best = (d,f)
        if best: D.join(best[1],k)
    return _finish(Q,nodes,where,D,side,(),skeleton,co,no,cdt)
def surface_points(v, t, gap):
    """Points spread over the triangles, no further apart than the gap."""
    a = v[t]; n = np.ceil(np.max([np.linalg.norm(a[:,1]-a[:,0],axis=1),np.linalg.norm(a[:,2]-a[:,1],axis=1),np.linalg.norm(a[:,0]-a[:,2],axis=1)],axis=0)/gap).astype(int); n = np.clip(n,1,160); o = [v]; ix = [np.arange(len(v))]
    for k in np.unique(n[n > 1]): i, j = np.meshgrid(np.arange(k+1),np.arange(k+1),indexing="ij"); m = i+j <= k; w = np.stack([i[m],j[m],k-i[m]-j[m]],1)/k; q = np.where(n == k)[0]; o.append(np.einsum("wc,qcx->qwx",w,a[q]).reshape(-1,3)); ix.append(np.repeat(t[q,0],len(w)))
    return np.concatenate(o), np.concatenate(ix)
def touching(Q, nodes, where, side, touch, parents):
    """Pairs of chunks that touch, for models without a shared skin. On a skeleton, only neighboring bones may touch, so a hand resting on a hip stays separate."""
    P = []; N = []; W = []; near = None
    if parents is not None:
        n = len(parents); A = np.eye(n,dtype=bool)
        for c, p in enumerate(parents):
            if p >= 0: A[c,p] = A[p,c] = True
        near = (A.astype(int)@A.astype(int)) > 0
    for k, (i,_,_) in enumerate(nodes):
        p = Q[i]; m = p["chunk"] == k; x, ix = surface_points(p["v"],p["t"][m],touch*.8); x = x if len(p["t"][m]) and len(x) == len(ix) else x
        use = np.zeros(len(p["v"]),bool); use[where[k]] = True; keep = use[ix]; P.append(x[keep]); N.append(np.full(keep.sum(),k)); W.append(p["w"][ix[keep]].argmax(1) if near is not None else np.zeros(keep.sum(),int))
    P, N, W = np.concatenate(P), np.concatenate(N), np.concatenate(W); out = set()
    for off in (0,.5):
        q = np.floor(P/touch+off).astype(np.int64); q -= q.min(0); s = q.max(0)+1; key = q[:,0]*s[1]*s[2]+q[:,1]*s[2]+q[:,2]; row = np.unique(np.stack([key,N,W],1),axis=0); st = np.flatnonzero(np.r_[True,np.diff(row[:,0]) > 0,True])
        many = np.flatnonzero(np.diff(st) > 1)
        for c in many:
            g = row[st[c]:st[c+1]]
            for a in range(len(g)):
                for b in range(a+1,len(g)):
                    if g[a,1] != g[b,1] and side(g[a,1]) == side(g[b,1]) and (near is None or near[g[a,2],g[b,2]]): out.add((int(g[a,1]),int(g[b,1])))
    return out
def _finish(Q, nodes, where, D, side, pairs, skeleton, co, no, cdt):
    for a, b in pairs: D.join(a,b)
    root = np.array([D.find(k) for k in range(len(nodes))]); out = {}; hits = bones_hit(skeleton,co,no)
    for i, p in enumerate(Q):
        r = root[p["chunk"]] if len(p["t"]) else p["chunk"]
        for g in np.unique(r): m = r == g; u, j = np.unique(p["t"][m],return_inverse=True); out.setdefault(g,[]).append(dict(p,**{k_:p[k_][u] for k_ in ("depth","bone") if p.get(k_) is not None},v=p["v"][u],t=j.reshape(-1,3),uv=p["uv"][m],w=p["w"][u],n=None if p["n"] is None else p["n"][u],side=None,rim=None,chunk=None))
    rims = {}                                            # close the holes, one surface at a time
    for i, p in enumerate(Q):
        if len(p["rim"]) == 0: continue
        T = p["t"]; n_x = len(p["rim"]); lone = np.arange(len(T)-3*n_x,len(T)-2*n_x); other = lone+n_x; ga, gb = root[p["chunk"][lone]], root[p["chunk"][other]]; ok = ga != gb
        for j in np.where(ok)[0]: rims.setdefault((surf(p),int(ga[j]),int(gb[j])) if p["side"][lone[j]] else (surf(p),int(gb[j]),int(ga[j])),[]).append((i,p["v"][p["rim"][j]]))
    for (name,f,back), L in rims.items():
        seg = np.array([a[1] for a in L]); src = Q[L[0][0]]; c = cap(seg,co,no,cdt,.0045 if name in ("Body",) or name.endswith("_Flesh") else None if src.get("inner") else 0)
        if c is None: FAILED.append((name,len(seg))); continue
        P, t, depth = c; bone = np.min([np.linalg.norm(P-h,axis=1)-r for h, r in hits],axis=0) if hits else np.full(len(P),9.); is_f = name == "Body" or name.endswith("_Flesh"); base = dict(src,name=name.replace("_Flesh","")+"_Cut",w=np.repeat(src["w"][:1],len(P),0),cap="flesh" if is_f else src.get("inner") or "cloth",depth=depth,bone=bone,src=src.get("src",src["name"]),surf=name,side=None,rim=None,chunk=None)
        for g, tt, nn in ((f,t[:,::-1],-no),(back,t,no)): out[g].append(dict(base,v=P.copy(),t=tt.copy(),n=np.repeat(nn[None],len(P),0),uv=np.tile(src["uv"][0].mean(0),(len(t),3,1))))
    return sorted(out.values(),key=lambda c: -sum(len(p["t"]) for p in c))
def detach(parts, head, tail, skeleton, cdt, only, fracs=(.45,.52,.60,.68,.38)):
    """Takes off one limb. head, tail: the bone to cut through. Tries a few heights until it comes off as one clean piece."""
    head, tail = np.asarray(head,float), np.asarray(tail,float); best = None
    for f in fracs:
        o = cut(parts,head+(tail-head)*f,tail-head,skeleton,cdt,only)
        if len(o) == 2 and all(open_edges(c)[0] <= 6 and any(p["name"].endswith("_Flesh") for p in c) for c in o): return o
        best = best or o
    return best
def open_edges(parts, surface="Body"):
    """How many edges of the flesh are still open. 0 means the chunk is sealed."""
    V = []; T = []; n = 0
    for p in parts:
        if surf(p) == surface: V.append(p["v"]); T.append(p["t"]+n); n += len(p["v"])
    if not V: return 0, 0
    V, T0 = np.concatenate(V), np.concatenate(T); best = None
    for off in (0,.13,.29,.41,.53,.67,.79,.91):          # points that only differ by rounding must not count as a gap, so try several grids
        _, i = np.unique(np.round(V/1e-5+off).astype(np.int64),axis=0,return_inverse=True); T = i.reshape(-1)[T0]; T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2])]
        e = np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); _, c = np.unique(e,axis=0,return_counts=True); k = int((c%2).sum())
        if best is None or k < best[0]: best = (k,len(c))
        if k == 0: break
    return best
