"""Damage states for clothes and armor (CHR-2): every garment gets a torn copy (_D1) and a badly torn one (_D2), cut out of the whole one (_D0). Needs bpy for the cutting.
python damage.py <character.npz>                 adds or renews the states in the file. Nothing that is already in it changes
python damage.py <character.npz> --wear 2 out.npz    writes a copy that wears that state everywhere, for check_cover.py, test_cut.py and pictures
How it works: tears are closed, jagged wedges. Taking a closed wedge out of a closed garment leaves a closed garment, so a blade can cut every state. D2 has the tears of D1, grown, plus missing pieces, so damage never jumps around.
Safety: underwear never gets a state. No tear comes closer than 4 cm to the underwear, except at a hem that lies over another garment. check_cover.py on state 2 decides.
Where the states are kept: meta "extra" and arrays that start with x. Every older tool overlooks them, export_fbx.py puts them at the end of the parts list.
A character can set her own numbers with "damage" in the npz meta: {garment: {"tears": 3, "seed": 5}}. "tears": 0 leaves only nicks in the hem, "sides": (40, 80) keeps those that many degrees away from her front, "share": 1.5 keeps that many times more triangles."""
import bpy, json, sys, os, re, numpy as np; from pathlib import Path; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from scipy.spatial import cKDTree
sys.path[:0] = [str(Path(__file__).resolve().parent.parent/d) for d in ("shared","unreal")]; import layer_data, slice_ready, extras
#   main cloth of a garment -> how it tears. tears, len, wide: number and size at D1 in meters. hem: nicks in the lower edge. dents: soft dents. marks: shallow scratches. away: how far tears stay from the underwear, more on trousers, because a bent hip pulls the cloth down. full: cloth this close to the underwear keeps every triangle, or it lets underwear through when she bends. fine: the same, but straps count as well, and tears stay 3 cm away from them. depth: how far a wedge goes in, past the cloth and below the skin
#   burns: holes with a charred ring, for leather near a forge. metal: no tears at all, only dents, scratches and cracks that run in from the edge. dent: depth and width of a dent. calm: no ink line this close to a tear, see calm(). cracks: how many at D1, one more at D2, where a chip breaks out of the edge too
KINDS = ((r"(Shirt|Top|Dress|Jacket)_D0$",dict(tears=3,len=.075,wide=.020,hem=3)),(r"Pants_D0$",dict(tears=4,len=.080,wide=.020,hem=0,away=.120,full=.055)),(r"Skirt_D0$",dict(tears=3,len=.060,wide=.016,hem=4)),(r"Cape_D0$",dict(tears=4,len=.105,wide=.022,hem=5)),(r"Apron(_D0)?$",dict(tears=3,len=.080,wide=.016,hem=2,burns=2,marks=4)),
         (r"Harness_D0$",dict(tears=5,len=.020,wide=.0080,hem=0,marks=5)),(r"Boot_[LR]_D0$",dict(tears=2,len=.045,wide=.0100,hem=0,dents=3,marks=6)),(r"Glove_[LR]_D0$",dict(tears=2,len=.034,wide=.0090,hem=0,dents=1,marks=4)),(r"Wrap_[LR]_D0$",dict(tears=3,len=.040,wide=.0120,hem=0)),
         (r"Pauldron_[LR]_D0$",dict(metal=True,tears=0,len=.040,wide=.0050,hem=0,dents=6,dent=(.0100,.0125),cracks=1,marks=4,calm=.0030,share=1.9)))
SHARE = {1:.45,2:.35}; AWAY = .040; GROW = 1.55
def normals(v, t): f = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); n = np.zeros_like(v); [np.add.at(n,t[:,k],f) for k in range(3)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12), f/np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-12)
def weld(v, t): _, a, i = np.unique(np.round(v/2e-6).astype(np.int64),axis=0,return_index=True,return_inverse=True); t = i.reshape(-1)[t]; return v[a], t[(t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2])]
def tree(v, t): return BVHTree.FromPolygons(v.tolist(),t.tolist())
def wedge(c, n, d, poly, out, deep, taper=.80):
    """A closed prism. poly: outline in the plane of the cloth (along d, across it). It gets narrower toward the body, so its walls can be seen."""
    n = n/np.linalg.norm(n); a = d-n*(d@n); a /= np.linalg.norm(a); b = np.cross(n,a); P = np.asarray(poly,float); m = len(P); mid = P.mean(0); top, low = (c+n*h+(mid+(P-mid)*k)@np.stack([a,b]) for h, k in ((out,1+.10*out/.01),(-deep,taper))); V = np.concatenate([top,low]); r = np.arange(m); q = np.roll(r,-1)
    from mathutils.geometry import tessellate_polygon
    cap = np.array(tessellate_polygon([[Vector((*p,0)) for p in P]])); area = lambda T: sum((P[t[1]][0]-P[t[0]][0])*(P[t[2]][1]-P[t[0]][1])-(P[t[1]][1]-P[t[0]][1])*(P[t[2]][0]-P[t[0]][0]) for t in T); cap = cap if area(cap) > 0 else cap[:,::-1]; ccw = np.sum(P[r,0]*P[q,1]-P[q,0]*P[r,1]) > 0
    side = np.concatenate([np.stack([r,q+m,q],1),np.stack([r,r+m,q+m],1)]); F = np.concatenate([cap,cap[:,::-1]+m,side if ccw else side[:,::-1]]); return V, F
def tear(L, W, rng, n=5):
    """A jagged slit with loose threads: narrow at both ends, teeth of uneven length."""
    s = np.linspace(-1,1,n+2)[1:-1]+rng.uniform(-.12,.12,n)*(2/n); w = lambda x: W/2*np.clip(1-x*x,0,1)**.55; up = [(x*L/2,w(x)*rng.uniform(.55,1.25)*(1 if i%2 else .55)) for i, x in enumerate(s)]; dn = [(x*L/2,-w(x)*rng.uniform(.55,1.25)*(.55 if i%2 else 1)) for i, x in enumerate(s+rng.uniform(-.06,.06,n))]
    return [(-L/2,0)]+dn+[(L/2,0)]+up[::-1]
def notch(L, W, rng):                                      # along d: from below the hem up into the cloth
    return [(-.03,-W*.62),(L*.30,-W*.42),(L*.42,-W*.16),(L*.72,-W*.20),(L,W*.04),(L*.66,W*.13),(L*.55,W*.32),(L*.18,W*.40),(-.03,W*.62)]
def crack(L, W, rng, n=6):
    """A crack in metal: open at the edge, hard corners, ending in a hairline."""
    x = np.linspace(-.12,1,n+1); y = np.r_[0,np.cumsum(rng.choice([-1,1])*np.where(np.arange(n)%2,-1,1)*rng.uniform(.07,.16,n))]*L*.8; w = W*np.clip(1-x,0,1)**.7; return [(a*L,b-c/2) for a, b, c in zip(x[:-1],y[:-1],w[:-1])]+[(L,y[-1])]+[(a*L,b+c/2) for a, b, c in zip(x[:-1],y[:-1],w[:-1])][::-1]
def wider(poly, by):
    """The same outline, by meters further out on every side."""
    P = np.asarray(poly,float); Q = np.roll(P,-1,0); s = np.sign((P[:,0]*Q[:,1]-Q[:,0]*P[:,1]).sum()); e = Q-P; e /= np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-9); n = np.stack([e[:,1],-e[:,0]],1)*s; m = n+np.roll(n,1,0); return P+by*m/np.maximum((m*m).sum(1,keepdims=True)/2,.5)
def chip(L, W, rng): return [(-L*.4,-W*.55),(L*.35,-W*.42),(L*.62,-W*.08),(L*.95,W*.05),(L*.50,W*.24),(L*.28,W*.48),(-L*.4,W*.60)]
def burn(R, rng, n=11): a = np.arange(n)/n*2*np.pi; q = R*rng.uniform(.74,1.18,n); return [(c*np.cos(b)*1.15,c*np.sin(b)*.9) for b, c in zip(a,q)]
def cut(v, t, wedges):
    """Takes the wedges out of a closed mesh. Returns points, triangles and which triangles are new walls: 1 frayed, 2 dark. A wedge may name its color as a third value."""
    def ob(n, v, t, mat): m = bpy.data.meshes.new(n); m.from_pydata(v.tolist(),[],t.tolist()); [m.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k)) for k in ("Old","New","Dark")]; m.polygons.foreach_set("material_index",[mat]*len(m.polygons)); o = bpy.data.objects.new(n,m); bpy.context.scene.collection.objects.link(o); return o
    new = np.zeros(len(t),np.int32); lost = 0
    for w in wedges:
        a, b = ob("a",v,t,0), ob("b",*w[:2],w[2] if len(w) > 2 else 1); a.data.polygons.foreach_set("material_index",new.astype(np.int32)); done = False
        for solver in ("MANIFOLD","EXACT"):
            m = a.modifiers.new("x","BOOLEAN"); m.operation, m.object, m.solver = "DIFFERENCE", b, solver
            try: m.material_mode = "INDEX"
            except Exception: pass
            e = a.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); q.calc_loop_triangles(); V = np.zeros(len(q.vertices)*3); q.vertices.foreach_get("co",V); T = np.zeros(len(q.loop_triangles)*3,np.int32); q.loop_triangles.foreach_get("vertices",T); P = np.zeros(len(q.loop_triangles),np.int32); q.loop_triangles.foreach_get("polygon_index",P); I = np.zeros(len(q.polygons),np.int32); q.polygons.foreach_get("material_index",I); e.to_mesh_clear(); a.modifiers.clear(); V, T = V.reshape(-1,3), T.reshape(-1,3); N = I[P]
            _, i = np.unique(np.round(V/2e-6).astype(np.int64),axis=0,return_inverse=True); i = i.reshape(-1)[T]; ok = (i[:,0] != i[:,1])&(i[:,1] != i[:,2])&(i[:,0] != i[:,2]); T, N = T[ok], N[ok]
            if len(T) > len(t)*.5 and N.any() and ((N > 0).sum() > (new > 0).sum() or len(T) != len(t)) and not slice_ready.open_edges(V,T): v, t, new, done = V, T, N, True; break
        lost += not done; [bpy.data.objects.remove(o) for o in (a,b)]
    return v, t, new, lost
def thin(v, t, goal, keep=None):
    """Fewer triangles. keep: points that must stay as they are, because the cloth there lies close to the underwear."""
    if keep is None or not keep.any(): import fast_simplification as fs; a, b = fs.simplify(v.astype(np.float32),t.astype(np.int32),target_count=goal,agg=3); return weld(a.astype(float),b.astype(int))
    m = bpy.data.meshes.new("thin"); m.from_pydata(v.tolist(),[],t.tolist()); o = bpy.data.objects.new("thin",m); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name="free"); g.add(np.where(~keep)[0].tolist(),1.,"REPLACE"); d = o.modifiers.new("d","DECIMATE"); d.vertex_group, d.vertex_group_factor, d.use_collapse_triangulate = "free", 1000., True; stay = int(keep[t].all(1).sum()); d.ratio = min(1.,(stay+max(goal-stay,int(.30*(len(t)-stay))))/len(t))
    q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q.calc_loop_triangles(); V = np.zeros(len(q.vertices)*3); q.vertices.foreach_get("co",V); T = np.zeros(len(q.loop_triangles)*3,np.int32); q.loop_triangles.foreach_get("vertices",T); bpy.data.objects.remove(o); return weld(V.reshape(-1,3).astype(float),T.reshape(-1,3).astype(int))
def snap(v, t, new):
    """Puts every point on a grid of a hundredth of a millimeter, so points that belong together are exactly the same in every tool."""
    for g in (1e-5,2e-5,1.5e-5,3e-5,5e-5):
        q, i = np.unique(np.round(v/g).astype(np.int64),axis=0,return_inverse=True); T = i.reshape(-1)[t]; ok = (T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2]); T = T[ok]; e = np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); _, c = np.unique(e,axis=0,return_counts=True)
        if not (c%2).any(): return q*g, T, new[ok]
    raise SystemExit("a torn garment would not close")
def scraps(v, t, new, keep=.04):
    """Loose bits that a tear cut off fall away."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, i = np.unique(np.round(v/2e-6).astype(np.int64),axis=0,return_inverse=True); T = i.reshape(-1)[t]; n = T.max()+1; r = np.concatenate([T[:,0],T[:,1]]); c = np.concatenate([T[:,1],T[:,2]]); _, l = connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(n,n)),False); l = l[T[:,0]]; size = np.bincount(l); m = size[l] >= keep*len(t); return t[m], new[m]
class Source:
    """The whole garment: where paint, weights, normals and ink of a new point come from."""
    def __init__(s, D, M, i):
        p = M["parts"][i]; s.v, s.t = D[f"{i}_v"].astype(float), D[f"{i}_t"].astype(int); s.uv = D[f"{i}_uv"].reshape(-1,3,2).astype(float); nb = len(M["bones"]); s.w = np.zeros((len(s.v),nb)); np.add.at(s.w,(np.arange(len(s.v))[:,None],D[f"{i}_wi"].astype(int)),D[f"{i}_ww"].astype(float)); s.n, s.f = normals(s.v,s.t); s.n = D[f"{i}_n"].astype(float) if f"{i}_n" in D else s.n; s.ink = D[f"{i}_ink"].astype(float) if f"{i}_ink" in D else np.ones(len(s.v)); s.tree = tree(s.v,s.t); s.smooth = p["smooth"]
    def find(s, p, n):
        """The triangle under a point that looks the same way."""
        best = min((h for h in s.tree.find_nearest_range(Vector(p),.020) if s.f[h[2]]@n > .2),key=lambda h: h[3],default=None) or s.tree.find_nearest(Vector(p)); return best[2], np.array(best[0])
    def bary(s, k, p):
        a, b, c = s.v[s.t[k]]; e, f, g = b-a, c-a, p-a; d00, d01, d11, d20, d21 = e@e, e@f, f@f, g@e, g@f; d = d00*d11-d01*d01
        if d < 1e-18: return np.array([1.,0,0])
        y, z = (d11*d20-d01*d21)/d, (d00*d21-d01*d20)/d; return np.array([1-y-z,y,z])
def dress(src, v, t, new, column):
    """Paint, weights and normals for a torn garment. New walls look into the small frayed cell."""
    n, f = normals(v,t); V, N, W, K, UV, T = [], [], [], [], np.zeros((len(t),3,2)), np.zeros_like(t); seen = {}
    for k, tri in enumerate(t):
        if new[k]: UV[k] = column if new[k] == 1 else column*[1,1/3]
        else:
            c = v[tri].mean(0); j, _ = src.find(c,f[k])
            for q in range(3): b = np.clip(src.bary(j,v[tri[q]]),-3,4); UV[k,q] = (b/b.sum())@src.uv[j]
        for q in range(3):
            key = (int(tri[q]),bool(new[k]),k if new[k] or not src.smooth else -1)
            if key not in seen:
                p = v[tri[q]]; j, hit = src.find(p,f[k]); b = np.clip(src.bary(j,hit),0,1); b /= b.sum(); g = src.t[j]; w = b@src.w[g]; i = np.argsort(-w)[:4]; m = f[k] if new[k] or not src.smooth else b@src.n[g]; seen[key] = len(V); V.append(p); N.append(m/max(np.linalg.norm(m),1e-9)); W.append((i,w[i]/w[i].sum())); K.append(0. if new[k] else b@src.ink[g])
            T[k,q] = seen[key]
    return dict(v=np.array(V,np.float32),t=T.astype(np.int32),n=np.array(N,np.float32),wi=np.array([w[0] for w in W],np.int16),ww=np.array([w[1] for w in W],np.float32),ink=np.array(K,np.float32),uv=UV.reshape(-1,2).astype(np.float32),tx=(new > 0).astype(np.uint8))
def traced(c, m, d, poly, skin, whole, by=.0012):
    """A thin dark line round a crack, only .9 mm deep. It is laid in short pieces, so it follows a round plate."""
    d = d/np.linalg.norm(d); b = np.cross(m,d); P = np.asarray(poly,float); n = len(P)//2; o = []
    for q in ([P] if whole else [P[[i,i+1,-1-(i+1),-1-i]] if i < n-1 else P[[i,i+1,-1-i]] for i in range(n)]):
        x = q.mean(0); h, k, _, _ = skin.ray_cast(Vector(c+d*x[0]+b*x[1]+m*.02),Vector(-m),.06)
        if h is not None: o.append((*wedge(np.array(h),np.array(k),d,wider(q-x,by),.006,.0009,1.),2))
    return o
def calm(E, r):
    """No ink line close to a tear: there the line, which is a shell pushed out along the surface, would show through as a black patch. 0 up to r meters from a new wall, then it comes back softly. Folds that cross themselves are left out as well."""
    import ink; t = E["t"]; w = E["v"][t[E["tx"] > 0]].reshape(-1,3); d = cKDTree(w).query(E["v"])[0] if len(w) else np.full(len(E["v"]),1.); x = np.clip((d-r)/r,0,1); return (x*x*(3-2*x)*ink.folded(E["v"],t,.004)).astype(np.float32)
def spots(v, n, ok, count, gap, rng, pull):
    """Places spread over the allowed area: the first by pull, then always the one furthest from the others."""
    c = np.where(ok)[0]; o = []
    if not len(c): return o
    d = np.full(len(c),1e9)
    for _ in range(count):
        k = np.argmax(np.minimum(d,.45)*(.75+.5*rng.uniform(size=len(c)))*pull[c])
        if d[k] < gap: break
        o.append(c[k]); d = np.minimum(d,np.linalg.norm(v[c]-v[c[k]],axis=1))
    return o
def states(D, M):
    P = M["parts"]; names = [p["name"] for p in P]; worn, _ = layer_data.layers(P,M.get("layers")); g3 = lambda i: (D[f"{i}_v"].astype(float),D[f"{i}_t"].astype(int)); cat = lambda I: (lambda L: (np.concatenate([v for v, _ in L]),np.concatenate([t+o for (_, t), o in zip(L,np.cumsum([0]+[len(v) for v, _ in L]))])))([g3(i) for i in I])
    under = [i for i, n in enumerate(names) if n.startswith("Underwear")]; skin = [i for i, n in enumerate(names) if n.endswith("_Flesh")]; UV_, UT = cat(under); UV_ = np.concatenate([UV_,UV_[UT].mean(1)]); ustrap = (UV_[:,2] > np.percentile(UV_[:,2],99)-.10)&(UV_[:,2] > 1.0); KU = cKDTree(UV_[~ustrap]); BS = tree(*cat(skin)); out = []; fray = []
    todo = [(i,next(dict(k) for pat, k in KINDS if re.match(pat,names[i]))) for i in range(len(P)) if any(re.match(pat,names[i]) for pat, _ in KINDS)]
    for q, (i, k) in enumerate(todo):
        name = names[i]; g = worn[i]["garment"]; k.update((M.get("damage") or {}).get(g,{})); rng = np.random.default_rng(k.get("seed",11+q)); src = Source(D,M,i); v, t = weld(src.v,src.t); n, f = normals(v,t); src0, src1 = src.v, src.n.copy(); half = k["len"]/2*GROW
        rides = [j for j in range(len(P)) if worn[j]["garment"] == g and worn[j]["role"] == "ride"]; KR = cKDTree(cat(rides)[0]) if rides else None; other = [j for j in range(len(P)) if worn[j]["garment"] and worn[j]["garment"] != g and names[j] not in ("Underwear_Top","Underwear_Bottom")]; BO = tree(*cat(other)); own = tree(v,t)
        out_ = np.array([own.ray_cast(Vector(p+m*.0006),Vector(m),.30)[0] is None for p, m in zip(v,n)]); free = np.array([BO.ray_cast(Vector(p+m*.0006),Vector(m),.05)[0] is None for p, m in zip(v,n)]); far = KU.query(v)[0]; far = np.minimum(far,cKDTree(UV_).query(v)[0]+k.get("away",AWAY)-.030) if "fine" in k else far; e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); 
        flat = np.ones(len(v)); np.minimum.at(flat,t.ravel(),np.repeat((f*n[t].mean(1)).sum(1),3)); ok = out_&free&(far > k.get("away",AWAY)+half)&(flat > .6); ok &= (KR.query(v)[0] > .022) if KR is not None else True; hold = np.array([BS.find_nearest(Vector(p))[3] for p in v])
        lowz = v[:,2] < v[:,2].min()+.012; ok &= ~lowz; pull = 1+.6*(v[:,1] < 0); at = spots(v,n,ok,k["tears"]+2,k["len"]*.9,rng,pull) if k["tears"] else []; axis = lambda p, m: (lambda d: d-m*(d@m))(np.array([rng.uniform(-.45,.45),rng.uniform(-.2,.2),1.]))
        if g.startswith(("Wrap","Glove","Boot")): c0 = np.linalg.svd(v-v.mean(0),full_matrices=False)[2][0]; axis = lambda p, m: (lambda d: d-m*(d@m))(c0+rng.normal(size=3)*.35)
        plan = [(v[a],n[a],axis(v[a],n[a]),k["len"]*rng.uniform(.75,1.1),k["wide"]*rng.uniform(.8,1.15),int(rng.integers(1<<30))) for a in at]; hem = []
        if k.get("hem"):                                    # nicks along the lower edge, spread around her
            az = np.arctan2(v[:,0],-v[:,1]); bins = np.floor((az+np.pi)/(2*np.pi)*36).astype(int); low = np.array([min(np.where((bins == b)&out_&(free if "sides" not in k else v[:,2] < v[:,2].min()+.012))[0],key=lambda j: v[j,2],default=-1) for b in range(36)]); low = low[low >= 0]; low = low[(lambda a: (a >= k["sides"][0])&(a <= k["sides"][1]))(np.degrees(np.abs(az[low])))] if "sides" in k else low; low = low[(KR.query(v[low])[0] > .03) if KR is not None else np.ones(len(low),bool)]; pick = spots(v,n,np.isin(np.arange(len(v)),low),k["hem"]+2,.07,rng,np.ones(len(v)))
            for a in pick: m = n[a]*[1,1,0]; m = m/max(np.linalg.norm(m),1e-6) if np.linalg.norm(m) > .2 else np.array([v[a,0],v[a,1],0])/max(np.hypot(*v[a,:2]),1e-6); hem.append((v[a],m,np.array([rng.uniform(-.25,.25),0,1.]),k["len"]*rng.uniform(.45,.85),k["wide"]*rng.uniform(1.3,2.0),int(rng.integers(1<<30))))
        dents = spots(v,n,out_&(hold > .0045),k.get("dents",0),.04,rng,np.ones(len(v))); marks = [(v[a],n[a],axis(v[a],n[a])+rng.normal(size=3)*.5,rng.uniform(.018,.040)) for a in spots(v,n,out_&free&(flat > .75),k.get("marks",0)*2,.018,rng,pull)]
        scorch = [(v[a],n[a],axis(v[a],n[a]),rng.uniform(.012,.019),int(rng.integers(1<<30))) for a in spots(v,n,ok,k["burns"]+2,.08,rng,1+.8*(v[:,2] < np.percentile(v[:,2],55)))] if k.get("burns") else []
        if k.get("cracks"):                                 # places along the edge of a plate, and the way in from there
            up = n[out_].mean(0); up /= np.linalg.norm(up); h = v@up; face = out_&(flat > .90); rim = out_&(flat < .80)&(h < np.percentile(h,45))&(KR.query(v)[0] > .035 if KR is not None else True)
            def way(a):                                     # its outer face beside this spot, and the way from the edge to the middle of the plate
                m = n[face&(np.linalg.norm(v-v[a],axis=1) < .030)]; m = m.mean(0) if len(m) else n[a]; m = m/np.linalg.norm(m); d = v[face].mean(0)-v[a]; d = d-m*(d@m); d /= np.linalg.norm(d); return m, d+np.cross(m,d)*rng.uniform(-.35,.35)
            split = [(v[a],*way(a),rng.uniform(.95,1.15),int(rng.integers(1<<30))) for a in spots(v,n,rim,k["cracks"]+2,.05,rng,1+.6*(v[:,1] < 0))]
        else: split = []
        if k.get("metal"):                                  # the corner along the edge takes its light from the outer face, or coarse triangles make dark teeth there
            q = cKDTree(v).query(src0)[1]; fc = out_&(flat > .90); near = n[np.where(fc)[0][cKDTree(v[fc]).query(v)[1]]]; e_ = np.where((out_&~fc)[q][:,None],.45*near[q]+.55*src1,src1); src1 = e_/np.linalg.norm(e_,axis=1,keepdims=True)
        avg = D["T_"+P[i]["tex"]][...,:3].reshape(-1,3).mean(0); fray.append((avg*.55+255*np.array([.98,.94,.88])*.45,avg*.45)); parts = []
        for st in (1,2):
            G = GROW if st == 2 else 1.; vv = v.copy()
            for a in dents: dp, dw = k.get("dent",(.0045,.016)); w = np.exp(-(np.linalg.norm(v-v[a],axis=1)/(dw*G))**2); vv -= n*(w*np.minimum(dp*G,np.maximum(hold-.0030,0)))[:,None] if not k.get("metal") else n[a]*(w*(lambda room: np.where(n@n[a] > 0,min(dp*G,room+.0042),min(dp*G,room)))(max(hold[np.linalg.norm(v-v[a],axis=1) < dw*G].min()-.0020,0)))[:,None]          # both walls of a thin plate move the same way, or they would run through each other. The inner one stops before her skin, the outer one before the inner one
            if k.get("metal"): q = cKDTree(v).query(src0)[1]; e_ = src1+normals(vv,t)[0][q]-n[q]; src.n = e_/np.maximum(np.linalg.norm(e_,axis=1,keepdims=True),1e-9)          # light and shadow show the dents
            T = [x for x in (plan[:k["tears"]] if st == 1 else [] if k.get("metal") else plan)]; H = hem[:k.get("hem",0)] if st == 1 else hem; W = []
            for j, (c, m, d, L, w, sd) in enumerate(T): r = np.random.default_rng(sd); W.append(wedge(c,m,d,tear(L*G*(.62 if st == 2 and j >= k["tears"] else 1),w*G*(1.35 if st == 2 else 1),r),.014,k.get("depth",.012)))
            for j, (c, m, d, L, w, sd) in enumerate(H): r = np.random.default_rng(sd); W.append(wedge(c,m,d,notch(L*G,w*G,r),.030,.022,1.))
            for c, m, d, R, sd in scorch[:k.get("burns",0)+(2 if st == 2 else 0)]: r = np.random.default_rng(sd); W += [(*wedge(c,m,d,burn(R*G*1.45,r),.012,.0010,1.),2),(*wedge(c,m,d,burn(R*G*.80,r),.014,k.get("depth",.012)),2)]
            for j, (c, m, d, q, sd) in enumerate(split[:k.get("cracks",0)+(2 if st == 2 else 0)]): r = np.random.default_rng(sd); big = st == 2 and j == k["cracks"]+1; line = lambda r: chip(.026,.036,r) if big else crack(k["len"]*G*q,k["wide"]*G,r); W += traced(c,m,d,line(np.random.default_rng(sd)),tree(vv,t),big); W.append((*wedge(c,m,d,line(r),.012,.026,1.),2))          # first a thin dark line round it, then the crack itself
            for c, m, d, L in marks[:k.get("marks",0)*st]: W.append(wedge(c,m,d,[(-L/2,0),(-L*.1,-.0011),(L/2,.0002),(L*.05,.0010)],.004,.0011,.55))
            goal = int(len(t)*min(SHARE[st]*k.get("share",1),1))
            x = None
            for f_ in (.86,.70,.55):
                a, b, new, lost = cut(*thin(vv,t,int(goal*f_),far < k["full"] if "full" in k else cKDTree(UV_).query(v)[0] < k["fine"] if "fine" in k else None),W); b, new = scraps(a,b,new); a, b, new = snap(a,b,new); x = (a,b,new,lost)
                if len(b) <= goal*1.06: break
            a, b, new, lost = x; u = np.array([(q+.5)/len(todo),.75]); E = dress(src,a,b,new,u); E["ink"] = E["ink"]*calm(E,k["calm"]) if "calm" in k else E["ink"]; E["meta"] = dict(name=re.sub("_D0$","",name)+f"_D{st}",of=name,state=st,tex=P[i]["tex"],ol=P[i]["ol"],smooth=bool(P[i]["smooth"])); out.append(E); print(f"{E['meta']['name']:12s} {len(b):5d} of {len(t):5d} triangles, {len(W)-lost} of {len(W)} cuts, open edges {slice_ready.open_edges(E['v'],E['t'])}",flush=True)
    cell = np.zeros((16,len(todo)*8,3),np.uint8)
    for q, (a, b) in enumerate(fray): cell[:8,q*8:q*8+8] = np.clip(a,0,255); cell[8:,q*8:q*8+8] = np.clip(b,0,255)
    return out, cell
def wear(path, st, out):
    """A copy of the character in which every garment that has this state wears it."""
    D = dict(np.load(path)); M = json.loads(bytes(D["meta"]).decode()); names = [p["name"] for p in M["parts"]]; cell = D["T_Fray"][::-1] if "T_Fray" in D else None
    for i, m in enumerate(M["extra"]):
        if m.get("state") != st: continue
        k = names.index(m["of"]); p = M["parts"][k]; img = D["T_"+m["tex"]]; key = m["tex"]+"_Torn"; h, w = img.shape[:2]
        if "T_"+key not in D: c = D["T_Fray"][...,:3]; s = np.zeros((h+16,w,img.shape[2]),np.uint8)+(255 if img.shape[2] == 4 else 0); s[:h] = img; r = np.repeat(c,max(1,w//c.shape[1]),1)[:,:w]; s[h:,:,:3] = 0; s[h:,:r.shape[1],:3] = r; D["T_"+key] = s.astype(np.uint8); M["tex"].append(key)
        c = D["T_Fray"]; uv = D[f"x{i}_uv"].reshape(-1,3,2).astype(float); tx = D[f"x{i}_tx"] > 0; r = max(1,w//c.shape[1])*c.shape[1]/w; uv[~tx] -= np.floor(uv[~tx].mean(1,keepdims=True)); a = uv.copy(); a[~tx,:,1] = np.clip(uv[~tx,:,1],0,1)*h/(h+16)+16/(h+16); a[~tx,:,0] = np.clip(uv[~tx,:,0],0,1); a[tx,:,0] = uv[tx,:,0]*r; a[tx,:,1] = uv[tx,:,1]*16/(h+16)
        for q in ("v","t","n","wi","ww","ink"): D[f"{k}_{q}"] = D[f"x{i}_{q}"]
        D[f"{k}_uv"] = a.reshape(-1,2).astype(np.float32); p["tex"] = key
        if key not in M.get("shades",{}) and m["tex"] in M.get("shades",{}): M["shades"][key] = M["shades"][m["tex"]]
    D["meta"] = np.frombuffer(json.dumps(M).encode(),np.uint8); np.savez_compressed(out,**D)
if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if not q.startswith("--")]
    if "--wear" in sys.argv: wear(a[0],int(a[1]),a[2])
    else:
        D = np.load(a[0]); M = json.loads(bytes(D["meta"]).decode()); X, cell = states(D,M); extras.store(a[0],X,lambda m: "state" not in m,{"T_Fray":cell}); print("damage states:",len(X),"parts,",sum(len(x["t"]) for x in X),"triangles")
