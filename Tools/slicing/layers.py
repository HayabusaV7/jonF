"""How a character's clothes come apart when a blade passes (CHR-10). The game does the same sums in Unreal/Source/JonF/JfLayers.cpp and JfCutter.cpp. Change both or neither.
Everything here is in centimeters, Z up. Needs numpy, scipy, numba.
  F = Figure(rest_parts, posed_parts, layer rows, bones)      R = F.slash(eye, ray_a, ray_b, reach, heavy)      R.islands says for every piece of clothing: held or loose, and which points come alive
A garment is held where it still goes round the body or a limb as a closed loop, where an uncut strap holds it up, where a belt presses it on, or, for a plate, at its clips."""
import heapq, math, numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
# ---------------------------------------------------------------- numbers shared with the game, in cm
THICK, SEAM, SPOT = 4.2, 1.4, 6.0                        # how far apart the two sides of cloth may be, two sewn parts may be, and one strap root is from the next
NODE, NODE_MAX = 2.0, 520                                # distance between cloth points, and the most one garment may have
EDGE, LOST, PRESS = 6.0, 14.0, 2.2                       # how far a cut edge comes alive, how far the loss of a strap or loop reaches, how close a belt must lie to press
LIGHT_DEPTH, CLIP = 1.6, 3.0                                      # a light slash goes this far past the first skin it meets, and a blade this close to a clip breaks it
AXES = {"Torso":("Hips","Neck",26,-.45,1.1),"Neck":("Neck","Neck",13,-.3,1.4),"Arm_Upper":("Arm","Arm",11,-.15,1.15),"Arm_Fore":("ForeArm","ForeArm",10,-.15,1.25),"Hand":("ForeArm","ForeArm",11,.6,1.9),"Leg_Thigh":("UpLeg","UpLeg",17,-.1,1.1),"Leg_Shin":("Leg","Leg",16,-.1,1.1),"Head":("Neck","Neck",13,-.3,1.4)}
NEXT = {"Torso":("Neck","Arm_Upper","Leg_Thigh"),"Neck":("Torso","Head"),"Head":("Neck",),"Arm_Upper":("Torso","Arm_Fore"),"Arm_Fore":("Arm_Upper","Hand"),"Hand":("Arm_Fore",),"Leg_Thigh":("Torso","Leg_Shin"),"Leg_Shin":("Leg_Thigh",)}
smooth = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x,0,1))
def comps(n, e): return connected_components(coo_matrix((np.ones(len(e),bool),(e[:,0],e[:,1])),(n,n)),False)[1] if len(e) else np.arange(n)
@njit(cache=True)
def flood(n, at, to, le, seeds, far):
    """Walks along the cloth from the seeds. Returns the distance to, and the number of, the nearest seed."""
    d = np.full(n,1e9); own = np.full(n,-1); H = [(0.,0)]; H.pop()
    for k in range(len(seeds)):
        if d[seeds[k]] > 0: d[seeds[k]] = 0; own[seeds[k]] = k; heapq.heappush(H,(0.,int(seeds[k])))
    while H:
        q, i = heapq.heappop(H)
        if q > d[i]: continue
        for k in range(at[i],at[i+1]):
            j = to[k]; w = q+le[k]
            if w < d[j]-1e-6 and w <= far: d[j] = w; own[j] = own[i]; heapq.heappush(H,(w,int(j)))
    return d, own
@njit(cache=True)
def scatter(n, at, to, le, gap):
    """Points spread over the cloth, no closer than the gap, measured along the cloth and not through the air."""
    d = np.full(n,1e9); out = []
    for s in range(n):
        if d[s] < 1e8: continue
        out.append(s); d[s] = 0; H = [(0.,s)]
        while H:
            q, i = heapq.heappop(H)
            if q > d[i]: continue
            for k in range(at[i],at[i+1]):
                j = to[k]; w = q+le[k]
                if w < d[j]-1e-6 and w <= gap: d[j] = w; heapq.heappush(H,(w,int(j)))
    return np.array(out)
def rows(n, e, le):
    a, b, l = np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]], np.r_[le,le]; o = np.argsort(a,kind="stable"); return np.r_[0,np.cumsum(np.bincount(a,minlength=n))].astype(np.int64), b[o].astype(np.int64), l[o].astype(np.float64)
@njit(cache=True)
def loops(n, e, turn, on):
    """Which points belong to a net that goes all the way round an axis. turn: how far each link goes round, in radians. Walking a closed path that adds up to a full turn proves it, so a slit is never missed."""
    p = np.arange(n); off = np.zeros(n); full = np.zeros(n,np.bool_)
    def root(i):
        s = 0.
        while p[i] != i: s += off[i]; i = p[i]
        return i, s
    for k in range(len(e)):
        if not (on[e[k,0]] and on[e[k,1]]): continue
        a, x = root(e[k,0]); b, y = root(e[k,1])         # angle = angle of the root + what is added on the way
        if a == b:
            if abs(x+turn[k]-y) > 3.1416: full[a] = True
        else: p[b] = a; off[b] = x+turn[k]-y; full[a] |= full[b]
    return np.array([on[i] and full[root(i)[0]] for i in range(n)])
class Net:
    """One garment island as a coarse net of points. ix: which welds. The two sides of the cloth share their points, so its thickness can neither collapse nor blow up."""
    def __init__(s, x, e, zero, seam, gap):
        n = len(x); E = np.concatenate([e,zero,seam]); le = np.r_[np.linalg.norm(x[e[:,0]]-x[e[:,1]],axis=1),np.full(len(zero),.05),np.linalg.norm(x[seam[:,0]]-x[seam[:,1]],axis=1)]; s.csr = rows(n,E,le); s.x = x
        while True:
            sd = scatter(n,*s.csr,gap)
            if len(sd) <= NODE_MAX: break
            gap *= math.sqrt(len(sd)/NODE_MAX)*1.03
        s.gap = gap; _, s.own = flood(n,*s.csr,sd,1e8); k = len(sd); c = np.maximum(np.bincount(s.own,minlength=k),1); s.h = np.stack([np.bincount(s.own,x[:,a],k)/c for a in range(3)],1)
        q = np.sort(s.own[E],1); q = np.unique(q[q[:,0] != q[:,1]],axis=0); s.e = q; s.n = k; s.near = s.mean(np.r_[0:n],np.minimum.at)
        b = rows(k,q,np.zeros(len(q))); two = {(min(i,j),max(i,j)) for m in range(k) for i in b[1][b[0][m]:b[0][m+1]] for j in b[1][b[0][m]:b[0][m+1]] if i < j}-set(map(tuple,q)); s.b = np.array(sorted(two),int).reshape(-1,2); s.at = b
    def mean(s, a, how=None):
        if how is None: return np.bincount(s.own,a,s.n)/np.maximum(np.bincount(s.own,minlength=s.n),1)
        o = np.full(s.n,1e9); how(o,s.own,a); return o
    def any(s, m): return np.bincount(s.own,m,s.n) > 0
    def walk(s, seeds): return flood(s.n,*rows(s.n,s.e,np.linalg.norm(s.h[s.e[:,0]]-s.h[s.e[:,1]],axis=1)),np.where(seeds)[0],1e8)[0] if seeds.any() else np.full(s.n,1e8)
    def bind(s):
        """Every weld hangs on up to four nearby points of the net."""
        at, to, _ = s.at; I = np.zeros((len(s.x),4),int); W = np.zeros((len(s.x),4))
        for i, o in enumerate(s.own):
            c = np.r_[o,to[at[o]:at[o+1]]]; d = np.linalg.norm(s.h[c]-s.x[i],axis=1); k = np.argsort(d)[:4]; w = np.maximum(1-d[k]/(2.1*s.gap),0)**2; w = w if w.sum() > 1e-6 else (np.arange(len(k)) == 0)*1.; I[i,:len(k)] = c[k]; W[i,:len(k)] = w/w.sum()
        return I, W
def around(net, group, bones):
    """Which points of the net are held by a closed loop round the body, checked slice by slice along every bone."""
    tight = np.zeros(net.n,bool)
    for (g, sd) in {(a.rsplit("_",1)[0],a[-1]) if a[-2:] in ("_L","_R") else (a,"") for a in set(group)}:
        if g not in AXES: continue
        a, b, wide, lo, hi = AXES[g]; pre = {"L":"Left","R":"Right","":""}[sd]
        if pre+a not in bones: continue
        A = bones[pre+a][0]; B = bones[pre+b][0] if g == "Torso" else bones[pre+b][1]; L = np.linalg.norm(B-A); ax = (B-A)/L; r = net.h-A; h = r@ax; f = r-np.outer(h,ax); ok = np.array([q == g+("_"+sd if sd else "") or (q[:-2] if q[-2:] in ("_L","_R") else q) in NEXT[g] and (q[-2:] == "_"+sd or not sd or q[-2:] not in ("_L","_R")) for q in group])&(np.linalg.norm(f,axis=1) < wide)&(h > lo*L)&(h < hi*L)
        if ok.sum() < 5: continue
        x = np.eye(3)[np.abs(ax).argmin()]; x = np.cross(ax,x); x /= np.linalg.norm(x); y = np.cross(ax,x); th = np.arctan2(f@y,f@x); t = th[net.e[:,1]]-th[net.e[:,0]]; t = (t+math.pi)%(2*math.pi)-math.pi; half = 1.5*net.gap
        for c in np.arange(h[ok].min(),h[ok].max()+net.gap,net.gap): m = ok&(np.abs(h-c) < half); tight |= loops(net.n,net.e.astype(np.int64),t,m) if m.sum() > 4 else False
    return tight
class Part: pass
class Figure:
    def __init__(s, rest, posed, info, garments, bones, rest_bones):
        """rest, posed: parts as in character.py, in meters. info: garment, role, on for every part. bones: name -> (head, tail) in cm, posed. rest_bones: the same at rest."""
        s.rest_bones = rest_bones
        s.parts, s.info, s.rows, s.bones = rest, info, {r["name"]:r for r in garments}, bones; s.names = [p["name"] for p in rest]; body = [p["name"].endswith("_Flesh") and not p["name"].startswith(("Hand","Head","Ear")) for p in rest]; s.body = np.array(body); s.flesh = np.array([n.endswith("_Flesh") for n in s.names]); s.garm = [i["garment"] for i in info]
        off = np.cumsum([0]+[len(p["v"]) for p in rest]); V = np.concatenate([p["v"] for p in rest])*100; s.X = np.concatenate([p["v"] for p in posed])*100; s.P = np.repeat(np.arange(len(rest)),np.diff(off)); s.T = np.concatenate([p["t"]+o for p, o in zip(rest,off)]); s.UV = np.concatenate([p["uv"] for p in rest]); s.N = np.concatenate([p["n"] if p["n"] is not None else normals(p["v"],p["t"]) for p in posed])
        key = np.concatenate([np.where(s.body[s.P],-1,s.P)[:,None],np.round(V*2000/100).astype(np.int64)],1); _, first, s.W = np.unique(key,axis=0,return_index=True,return_inverse=True); s.W = s.W.reshape(-1); s.first = first; s.nw = len(first); s.R0 = V[first]; s.WP = s.P[first]
        wn = np.zeros((s.nw,3)); fn = np.cross(V[s.T[:,1]]-V[s.T[:,0]],V[s.T[:,2]]-V[s.T[:,0]]); [np.add.at(wn,s.W[s.T[:,c]],fn) for c in range(3)]; s.WN = wn/np.maximum(np.linalg.norm(wn,axis=1,keepdims=True),1e-9)
        fl = np.where(s.flesh[s.WP])[0]; k = cKDTree(s.R0[fl]); s.refd, q = k.query(s.R0); s.ref = fl[q]; bd = np.where(s.body[s.WP])[0]; m = s.flesh[s.WP]&~s.body[s.WP]; s.ref[m] = bd[cKDTree(s.R0[bd]).query(s.R0[m])[1]]
        s.garment_static()
    def garment_static(s):
        n = s.nw; s.solid = np.zeros(len(s.parts),bool); s.pressed = np.zeros(n,bool); s.thick = np.full(n,-1); s.seam = np.full(n,-1); s.spot = np.zeros(n,int); s.D0 = np.full(n,1e8); s.T0 = np.zeros(n,bool); s.ride = {}
        for g in s.rows:
            ps = [i for i, q in enumerate(s.garm) if q == g and s.info[i]["role"] != "ride"]
            for i in ps:
                a = np.where(s.WP == i)[0]; s.thick[a] = other_side(s.R0[a],s.WN[a],a); s.solid[i] = s.rows[g]["stuff"] != "plate" and (s.thick[a] >= 0).mean() < .4        # a solid part is a filled block, like trousers without an inside. It gets hollowed out below
                b = np.where(np.isin(s.WP,[q for q in ps if q != i]))[0]
                if len(b): d, j = cKDTree(s.R0[b]).query(s.R0[a]); s.seam[a] = np.where(d < SEAM,b[j],-1)
            if g == "Under": continue
            for i in ps:                                 # where a strap is fixed: at the garment, and at its far end
                if s.info[i]["role"] != "strap": continue
                e = np.sort(s.W[s.T[s.P[s.T[:,0]] == i]][:,[0,1,1,2,2,0]].reshape(-1,2),1); a = np.where(s.WP == i)[0]; ren = np.full(n,-1); ren[a] = np.arange(len(a)); e = ren[np.unique(e,axis=0)]; c = comps(len(a),e); le = np.linalg.norm(s.R0[a[e[:,0]]]-s.R0[a[e[:,1]]],axis=1); csr = rows(len(a),e,le); num = 1
                for k in range(c.max()+1):
                    m = c == k; roots = np.where(m&(s.seam[a] >= 0))[0]; left = roots; n0 = num
                    while len(left): z = left[0]; near = np.linalg.norm(s.R0[a[left]]-s.R0[a[z]],axis=1) < SPOT; s.spot[a[left[near]]] = num; num += 1; left = left[~near]
                    if num-n0 < 2 and len(roots): d = flood(len(a),*csr,roots,1e8)[0]; d[~m] = -1; d[d > 1e7] = -1; z = d.argmax(); s.spot[a[m&(d > d[z]-3)]] = -num; num += 1       # below zero: this end is fixed to what lies under it
        mid = s.R0[s.W[s.T]].mean(1); fl = np.where(s.flesh[s.WP])[0]; q = fl[cKDTree(s.R0[fl]).query(mid)[1]]; s.lid = s.solid[s.P[s.T[:,0]]]&(((mid-s.R0[q])*s.WN[q]).sum(1) < -.2)        # the ends of a solid part, inside her body
        s.main = {g:max((i for i, q in enumerate(s.garm) if q == g and s.info[i]["role"] == "cloth"),key=lambda i: (s.WP == i).sum()) for g in s.rows if g != "Under"}
        up = [i for i, f in enumerate(s.info) if f["role"] == "ride"]
        for i in up: s.ride[i] = s.touch(i,s.info[i]["on"])
        W = Part(); W.x = s.R0.copy(); W.T = s.W[s.T[~s.lid]]; W.P = s.P[s.T[~s.lid][:,0]]; W.side = np.zeros(n,bool); W.org = np.arange(n); W.rim = np.zeros(n,bool); W.b = s.rest_bones; W.lid = np.zeros(len(W.T),bool)
        for I in s.judge(W):
            s.T0[I.ix] = I.net_tight; s.D0[I.ix] = I.net_d
            if s.rows[I.garment]["under"]: s.pressed[I.ix] = I.belt[I.net.own]
    def touch(s, i, on):
        """The spot where a small hard part meets the part it is fixed to: which corners of a triangle on each, and in what mix."""
        def cloud(k):
            t = s.W[s.T[s.P[s.T[:,0]] == k]]; a = s.R0[t]; m = 7 if len(t) < 120 else 1; o = []; w = []
            for u in range(m+1):
                for v in range(m+1-u): b = np.array([u,v,m-u-v])/m; o.append(np.einsum("c,tck->tk",b,a)); w.append(np.tile(b,(len(t),1)))
            return np.concatenate(o), np.concatenate(w), np.tile(t,(len(o),1))
        A, B = cloud(i), cloud(on); d, j = cKDTree(B[0]).query(A[0]); low = d < d.min()+.8; c = A[0][low].mean(0); k = np.where(low)[0][np.linalg.norm(A[0][low]-c,axis=1).argmin()]; return (on,A[2][k],A[1][k],B[2][j[k]],B[1][j[k]])
    # ------------------------------------------------------------ what is still held
    def judge(s, W):
        """W: a cut or whole figure as welds. x places, T triangles, P part per triangle, org: the weld a point came from (or nearest to), side, rim: on a cut edge."""
        out = []; order = sorted((g for g in s.rows if g != "Under"),key=lambda g: -s.rows[g]["layer"]); order = [g for g in order if not s.rows[g]["under"]]+[g for g in order if s.rows[g]["under"]]; belts = {}
        for g in order:
            row = s.rows[g]; role = np.array([f["role"] if q == g else "" for q, f in zip(s.garm,s.info)]); m = np.isin(role[W.P],("cloth","strap"))&~W.lid; T = W.T[m]
            if not len(T): continue
            ix, t = np.unique(T,return_inverse=True); t = t.reshape(-1,3); x = W.x[ix]; ren = np.full(len(W.x),-1); ren[ix] = np.arange(len(ix)); part = np.zeros(len(ix),int); part[t[:,0]] = part[t[:,1]] = part[t[:,2]] = W.P[m]; e = np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0)
            back = np.full((s.nw,2),-1); orig = W.org[ix]; real = ix < s.nw; back[ix[real],W.side[ix[real]]*1] = np.where(real)[0]
            def link(L): j = np.where(real,L[orig],-1); i = np.where(j >= 0)[0]; k = back[j[i],W.side[ix[i]]*1]; i, k = i[k >= 0], k[k >= 0]; return np.stack([i,k],1)
            zero, seam = link(s.thick), link(s.seam); rim = W.rim[ix]
            if rim.any(): zero = np.concatenate([zero,pinch(x,rim,part*2+W.side[ix],orig,s)])
            seam = seam[np.linalg.norm(x[seam[:,0]]-x[seam[:,1]],axis=1) < SEAM*2]; c = comps(len(ix),np.concatenate([e,zero,seam]))
            for k in range(c.max()+1):
                a = np.where(c == k)[0]; q = np.full(len(ix),-1); q[a] = np.arange(len(a)); sub = lambda E: q[E[q[E[:,0]] >= 0]]; I = Part(); I.garment = g; I.stuff = row["stuff"]; I.ix = ix[a]; I.rim = rim[a]; I.zero = sub(zero); I.t = q[t[q[t[:,0]] >= 0]]; I.part = part[a]
                net = I.net = Net(x[a],sub(e),I.zero,sub(seam),NODE); org = orig[a]; fp = s.WP[s.ref[org]]; names = np.array([nm.replace("_Flesh","") for nm in s.names]); vote = np.zeros((net.n,len(s.names))); np.add.at(vote,(net.own,fp),1); group = names[vote.argmax(1)]; I.group = group
                I.ends = None; I.untied = None; I.belt = np.zeros(net.n,bool); why = []; tight = np.zeros(net.n,bool) if len(a) < 12 else around(net,group,W.b)
                if tight.any(): why.append("goes round")
                st = np.where([s.info[p]["role"] == "strap" for p in I.part])[0]
                if len(st):
                    r2 = np.full(len(a),-1); r2[st] = np.arange(len(st)); ee = r2[sub(e)]; ee = ee[(ee >= 0).all(1)]; cs = comps(len(st),np.concatenate([ee,r2[I.zero][(r2[I.zero] >= 0).all(1)]])); free = ~np.array([s.info[p]["role"] == "strap" for p in I.part])
                    for z in range(cs.max()+1):
                        w = st[cs == z]; sp = s.spot[org[w]]*(ix[a[w]] < s.nw); u = np.unique(sp[sp != 0])
                        if len(u) >= 2: tight |= net.any(np.isin(np.arange(len(a)),w)); why.append("strap")
                        elif len(u) == 1 and u[0] < 0: tight |= net.any(np.isin(np.arange(len(a)),w[sp == u[0]])); I.ends = net.any(np.isin(np.arange(len(a)),w[sp == u[0]])); why.append("strap end")
                if row["under"] in belts:
                    bx = belts[row["under"]]; was = net.any(s.pressed[org]) if g in s.main else np.zeros(net.n,bool)
                    if bx is not None and len(bx): d, _ = cKDTree(bx).query(net.h); m2 = d < PRESS; tight |= m2; I.belt = m2; m2.any() and why.append("belt"); was &= ~m2
                    if was.any(): I.untied = was
                if row["clips"]:
                    I.clips = s.clip_spots(g,W); hit = x[rim]; pts = [p for p in I.clips if p is not None and (not len(hit) or np.linalg.norm(hit-p,axis=1).min() > CLIP)]; near = np.zeros(net.n,bool)
                    for p in pts:
                        d = np.linalg.norm(x[a]-p,axis=1)
                        if d.min() < .05: near[net.own[d.argmin()]] = True
                    tight = near; why = ["%d clips" % near.sum()] if near.any() else []
                I.tight, I.why = tight, why; d = net.walk(tight); I.d = d; I.net_tight = tight[net.own]; I.net_d = d[net.own]; out.append(I)
            belts[g] = np.concatenate([I.net.h[I.tight] for I in out if I.garment == g]+[np.zeros((0,3))])
        return out
    def clip_spots(s, g, W):
        """A plate is fixed at two corners of its lower edge, front and back, or left and right."""
        main = s.main[g]; w = np.where(s.WP == main)[0]; o = []; b = s.rest_bones; left = b["LeftArm"][0]-b["RightArm"][0]; left = left*[1,1,0]/np.linalg.norm(left[:2]); front = np.cross(left,[0,0,1.])
        for k in s.rows[g]["clips"]:
            d = {"front":front,"back":-front,"left":left,"right":-left}[k]-np.array([0,0,.35]); i = w[(s.R0[w]@d).argmax()]; j = np.where((W.org == i)&(np.linalg.norm(W.x-W.x[i],axis=1) < .01)&(np.arange(len(W.x)) < s.nw))[0] if len(W.x) > i else []; o.append(W.x[i] if len(j) else None)
        return o
    def at(s, name, x):
        """Where a point of a part is now, by its place at rest, in cm."""
        w = np.where(s.WP == s.names.index(name))[0]; return s.X[s.first[w[np.linalg.norm(s.R0[w]-x,axis=1).argmin()]]]
    # ------------------------------------------------------------ the blade
    def slash(s, eye, ra, rb, reach, heavy):
        """The same fan as in the game: from the eye between two directions. heavy: through everything. A light one only cuts clothes and gear, and stops at the skin."""
        eye, ra, rb = [np.asarray(q,float) for q in (eye,ra,rb)]; ra, rb = ra/np.linalg.norm(ra), rb/np.linalg.norm(rb); no = np.cross(ra,rb); FL = np.linalg.norm(no); no = no/FL; X, P, W, T = s.X, s.P, s.W, s.T; d = ((X-eye)@no)[s.first]; d = np.where(np.abs(d) < 1e-4,1e-4,d); up = d[W[T]] > 0; c = up.sum(1); cr = np.where((c == 1)|(c == 2))[0]
        if len(cr) == 0: return None
        t, u = T[cr], up[cr]; lone = (u == (c[cr] == 1)[:,None]).argmax(1); r = np.arange(len(cr))[:,None]; o = (lone[:,None]+np.arange(3))%3; t = t[r,o]; uv = s.UV[cr][r,o]; E = np.concatenate([t[:,[0,1]],t[:,[0,2]]]); E.sort(1); ve, inv = np.unique(E,axis=0,return_inverse=True); inv = inv.reshape(-1); we = np.sort(W[ve],1); kw, wi = np.unique(we,axis=0,return_inverse=True); wi = wi.reshape(-1); da, db = d[W[ve[:,0]]], d[W[ve[:,1]]]; f = (da/(da-db))[:,None]
        nv, nw, nm, nk = len(X), s.nw, len(ve), len(kw); fw = (d[kw[:,0]]/(d[kw[:,0]]-d[kw[:,1]]))[:,None]; At = X[s.first][kw[:,0]]*(1-fw)+X[s.first][kw[:,1]]*fw; a, b = nv+inv[:len(cr)], nv+inv[len(cr):]; S = d[W[t[:,0]]] > 0; g = lambda i: (d[W[t[:,0]]]/(d[W[t[:,0]]]-d[W[t[:,i]]]))[:,None]; ua, ub = uv[:,0]*(1-g(1))+uv[:,1]*g(1), uv[:,0]*(1-g(2))+uv[:,2]*g(2); keep = (c == 0)|(c == 3)
        N_ = s.N[ve[:,0]]*(1-f)+s.N[ve[:,1]]*f; N_ /= np.maximum(np.linalg.norm(N_,axis=1,keepdims=True),1e-9); X2 = np.concatenate([X,At[wi]]); N2 = np.concatenate([s.N,N_]); P2 = np.r_[P,P[ve[:,0]]]; W2 = np.r_[W,nw+wi]; T2 = np.concatenate([T[keep],np.stack([t[:,0],a,b],1),np.stack([a,t[:,1],t[:,2]],1),np.stack([a,t[:,2],b],1)]); UV2 = np.concatenate([s.UV[keep],np.stack([uv[:,0],ua,ub],1),np.stack([ua,uv[:,1],uv[:,2]],1),np.stack([ua,uv[:,2],ub],1)]); side = np.r_[up[keep][:,0],S,~S,~S]; lid = np.r_[s.lid[keep],np.tile(s.lid[cr],3)]; TP = P2[T2[:,0]]
        seg = np.where(S[:,None],np.stack([wi[a-nv],wi[b-nv]],1),np.stack([wi[b-nv],wi[a-nv]],1)); sp = P[t[:,0]]                                   # outline pieces on the cut
        q = At-eye; l = np.linalg.norm(q,axis=1); near = (l < reach)&(np.cross(ra,q)@no > -.03*l*FL)&(np.cross(q,rb)@no > -.03*l*FL); wp = np.zeros(nk,int); wp[seg[:,0]] = sp; wear = np.array([bool(g_) and g_ != "Under" for g_ in s.garm]); bond = np.array([g_ == "Under" for g_ in s.garm]); lp = comps(nk,seg); share = np.bincount(lp[seg[:,0]],near[seg[:,0]],lp.max()+1)/np.maximum(np.bincount(lp[seg[:,0]],minlength=lp.max()+1),1); most = share[lp] > .5; torn = np.zeros(nk,bool)
        if heavy: torn = np.where(wear[wp],most|near,most&~bond[wp])
        else:                                            # the first skin or underwear along every line of sight stops the blade
            y = np.cross(no,ra); ang = np.arctan2(q@y,q@ra); bins = 400; lo, hi = ang.min(), ang.max()+1e-6; z = lambda v: ((v-lo)/(hi-lo)*bins).astype(int); stop = np.full(bins+1,1e9); fl = seg[(s.flesh|bond)[sp]]
            for h in np.linspace(0,1,9): v = q[fl[:,0]]*(1-h)+q[fl[:,1]]*h; np.minimum.at(stop,z(np.clip(np.arctan2(v@y,v@ra),lo,hi)),np.linalg.norm(v,axis=1))
            torn = near&wear[wp]&(l < stop[z(ang)]+LIGHT_DEPTH)
        # chunks of flesh
        n2 = nw+nk; J = lambda e: comps(2*n2,e); te = np.concatenate([W2[T2[:,[0,1]]]*2+side[:,None],W2[T2[:,[1,2]]]*2+side[:,None]]); un = lambda m: np.stack([(nw+np.where(m)[0])*2,(nw+np.where(m)[0])*2+1],1); lab = J(np.concatenate([te,un(~torn&~bond[wp])])); half = lambda w: lab[w*2+(d[w] > 0)]
        if heavy and bond[wp].any():                     # underwear is only cut where the body under it comes apart
            bw = np.where(bond[wp])[0]; lo_, hi_ = kw[bw,0], kw[bw,1]; fr = [s.ref[lo_],s.ref[hi_]]; sf = [np.where(d[lo_] > 0,1,0),np.where(d[hi_] > 0,1,0)]; differ = np.zeros(nk,bool); differ[bw] = lab[fr[0]*2]*(sf[0] == 0)+lab[fr[0]*2+1]*(sf[0] == 1) != lab[fr[1]*2]*(sf[1] == 0)+lab[fr[1]*2+1]*(sf[1] == 1)
            both = np.zeros(lp.max()+1); np.add.at(both,lp[bw],differ[bw]); torn |= bond[wp]&(both[lp]*2 > np.bincount(lp[bw],minlength=lp.max()+1)[lp]); lab = J(np.concatenate([te,un(~torn)]))
        else: lab = J(np.concatenate([te,un(~torn)]))
        R = Part(); R.normal = no; R.eye = eye; R.d = d; tl = lab[W2[T2[:,0]]*2+side]; J_ = {}; top = lambda k: top(J_[k]) if k in J_ else k; fw_ = np.where(s.flesh[s.WP])[0]
        for i in np.unique(TP):                          # hands, head, hair and underwear stay with the skin they sit on. Clothes are judged further down
            if s.body[i] or wear[i]: continue
            for k in np.unique(tl[TP == i]):
                w = np.unique(W2[T2[(TP == i)&(tl == k)]]); w = w[w < nw]
                if not len(w): w = np.unique(kw[np.unique(W2[T2[(TP == i)&(tl == k)]])-nw])
                rr = s.ref[w]; h = lab[rr*2+(d[rr] > 0)]; ok = (s.refd[w] <= 4.5)&((d[rr] > 0) == (d[w] > 0)); isl = tl[TP == i]; cut_up = torn[wp == i].any()
                if not ok.any() and cut_up and not bond[i] and not s.flesh[i]: continue
                v, n_ = np.unique(h[ok] if ok.any() else h,return_counts=True); v = top(v[n_.argmax()])
                if v != k and top(k) != v: J_[top(k)] = v
        root = np.array([top(k) for k in range(lab.max()+1)]); R.flesh = np.unique(root[tl[~wear[TP]]]); size = [(-(root[tl[~wear[TP]]] == k).sum(),k) for k in R.flesh]; R.flesh = [k for _, k in sorted(size)]
        # a point on a cut edge exists once on each side
        tw = np.r_[np.zeros(nw,bool),torn]; tv = np.where(tw[W2])[0]; new = np.full(len(X2),-1); new[tv] = len(X2)+np.arange(len(tv)); T3 = T2.copy(); m = side[:,None]&tw[W2[T2]]; T3[m] = new[T2[m]]; X3 = np.concatenate([X2,X2[tv]]); N3 = np.concatenate([N2,N2[tv]]); W3 = np.r_[W2,W2[tv]+nk]; P3 = np.r_[P2,P2[tv]]
        w = Part(); nn = nw+2*nk; w.x = np.zeros((nn,3)); w.x[W3] = X3; w.T = W3[T3]; w.P = TP; w.org = np.r_[np.arange(nw),np.tile(np.where(fw[:,0] < .5,kw[:,0],kw[:,1]),2)]; w.side = np.r_[d > 0,np.zeros(nk,bool),np.ones(nk,bool)]; w.rim = np.r_[np.zeros(nw,bool),torn,torn]; w.b = s.bones; w.lid = lid
        D0 = np.r_[s.D0,np.tile(s.D0[kw[:,0]]*(1-fw[:,0])+s.D0[kw[:,1]]*fw[:,0],2)]; T0 = np.r_[s.T0,np.tile(s.T0[kw[:,0]]&s.T0[kw[:,1]],2)]
        R.X, R.N, R.W, R.P, R.T, R.UV, R.side, R.tp, R.lab, R.wear = X3, N3, W3, P3, T3, UV2, side, TP, root[tl], wear[TP]; R.w = w; R.islands = s.judge(w); R.torn = torn; R.At = At; R.seg, R.sp = seg, sp; R.wp = wp; R.whole = len([k for k in R.flesh if (s.body[TP]&(R.lab == k)).any()]) < 2
        host = root[lab[s.ref[w.org]*2+(d[s.ref[w.org]] > 0)]]; R.host = host
        for I in R.islands:
            net = I.net; I.held = bool(I.tight.any()); q = host[I.ix][I.tight[net.own]] if I.held else host[I.ix]; v, n_ = np.unique(q,return_counts=True); I.host = v[n_.argmax()] if len(v) else R.flesh[0]; I.touched = bool(I.rim.any()); t0 = net.mean(T0[I.ix]*1.) > .5; d0 = net.mean(np.minimum(D0[I.ix],1e4)); de = net.walk(net.any(I.rim)); lost = t0&~I.tight
            if lost.any():                               # only where the blade was, or where a strap or a belt let go. Anything else is rounding
                ee = net.e[lost[net.e].all(1)]; c = comps(net.n,ee); why = de < 3
                if I.untied is not None: why = why|I.untied
                lost &= np.isin(c,np.unique(c[lost&why]))
            dl = net.walk(lost); d1 = net.walk(I.tight|(t0&~lost)); a = 1-smooth((de/EDGE-.12)/.88); a = np.maximum(a,1-smooth(dl/LOST)); a = np.maximum(a,smooth((d1-d0-2)/6)); a[lost] = 1
            if I.ends is not None: a[I.ends] = 0
            if I.stuff == "plate": a[:] = 0 if I.held and not s.rows[I.garment]["clips"] else 1
            if not I.held: a[:] = 1
            I.alive = a; I.simulate = (I.touched or I.untied is not None or not I.held) and bool((a > .02).any()) and not (I.stuff == "plate" and I.held and not s.rows[I.garment]["clips"])
            if s.rows[I.garment]["clips"] and I.held: k = int(I.tight.sum()); I.simulate = k < 2; a[:] = 1; a[I.tight] = 0
        s.rides(R); return R
    def rides(s, R):
        """Buckles, pockets, rivets and tools: each half stays only if it still holds the spot where it was fixed."""
        w = R.w; R.loose_bits = []; R.riders = []
        done = {}
        def place(ids, mix): return (w.x[ids]*mix[:,None]).sum(0)
        def find(i):
            if i in done: return done[i]
            on, ia, ma, ib, mb_ = s.ride[i]; m = np.where(w.P == i)[0]; T = w.T[m]; ix, t = np.unique(T,return_inverse=True); c = comps(len(ix),t.reshape(-1,3)[:,[0,1,1,2]].reshape(-1,2)); tc = c[t.reshape(-1,3)[:,0]]; p = place(ia,ma); best = min(((tri_dist(p,w.x[T[tc == k]]),k) for k in np.unique(tc)))[1]; out = []; b = place(ib,mb_)
            if s.info[on]["role"] == "ride": par = find(on); q = min((tri_dist(b,w.x[w.T[z["tri"]]]),j) for j, z in enumerate(par))[1]; hold = par[q]["on"]
            else:
                cand = [(np.linalg.norm(I.net.x-b,axis=1).min()+(0 if len(np.unique(w.side[I.ix])) > 1 or (w.side[I.ix][0]) == ((R.d[ia] > 0)@ma > .5) else .5),n) for n, I in enumerate(R.islands) if I.garment == s.garm[i]]; dd, n = min(cand); I = R.islands[n]; k = np.linalg.norm(I.net.h-b,axis=1).argsort()[:3]; hold = dict(island=n,nodes=k) if dd < 3 else None
            for k in np.unique(tc): out.append(dict(part=i,tri=m[tc == k],on=hold if k == best else None))
            done[i] = out; return out
        for i in s.ride:
            for z in find(i): (R.riders if z["on"] is not None else R.loose_bits).append(z)
def other_side(x, n, name, k=90):
    """For every point of a thick cloth, the nearest point on its other side: behind it, facing the other way."""
    D, J = cKDTree(x).query(x,min(k,len(x)),distance_upper_bound=THICK); J = np.where(D < THICK,J,0); ok = (D < THICK)&(np.einsum("ic,ikc->ik",n,n[J]) < -.3)&(np.einsum("ic,ikc->ik",n,x[J]-x[:,None]) < 0); return np.where(ok.any(1),name[J[np.arange(len(x)),ok.argmax(1)]],-1)
def tri_dist(p, a):
    """Distance from a point to the nearest of some triangles, close enough for small parts."""
    m = 6; o = [np.einsum("c,tck->tk",np.array([u,v,m-u-v])/m,a) for u in range(m+1) for v in range(m+1-u)]; return np.linalg.norm(np.concatenate(o)-p,axis=1).min()
def pinch(x, rim, part, orig, s):
    """Closes a cut edge: the two sides of the cloth meet in the middle, so nobody can look inside it. Moves x, and returns the pairs."""
    y = x.copy(); o = []
    for p in np.unique(part[rim]): r = np.where(rim&(part == p))[0]; j = other_side(x[r],s.WN[orig[r]],r); ok = j >= 0; y[r[ok]] = (x[r[ok]]+x[j[ok]])/2; o.append(np.stack([r[ok],j[ok]],1))
    x[:] = y; return np.concatenate(o)
def normals(v, t):
    n = np.zeros((len(v),3)); f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); [np.add.at(n,t[:,c],f) for c in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
