"""A finished character with clothes, tail and hair on the same hips and legs as the suit test body. Reads the character's .npz only, so no rig is needed.
Tight clothes are tied to the skin under them, so they follow every fold and dent. Hard gear moves in one piece. Tail, hair and ears are springs that stay out of walls and benches.
  F = Dressed("brawler.npz", "work.npz");  F.start(pose);  F.step(pose, dt, touch=...);  F.points()   gives the points of every original part"""
import os, json, math, numpy as np
import hip_figure as hf, suit_figure as sf, jelly as JL, hips as HP
from suit_figure import R, X, Y, Z, unit, arc
import brawler_motion as mm
MORE = dict(tail=[0,0],wag=[.08])                          # tail in degrees: lifted, swung to her left. wag: how much it sways by itself
def make(**k): p = hf.make(**{a:b for a, b in k.items() if a not in MORE}); p.update({a:np.array(k.get(a,b),float) for a, b in MORE.items()}); return p
TIGHT = ("Pants_D0","Pants_Cuff","Underwear_Bottom","Belt","Pants_Pocket","Belt_Buckle","Pouch"); GROUPS = ("Pants_Pocket_L","Pants_Pocket_R","Belt_Buckle","Pouch_01","Pouch_02","Belt_Compass"); LOOSE = ("Hair","Tail","Ear")
CALM = {"Pony":(2.0,.50,.30),"Back":(2.0,.50,.45),"Side":(2.2,.45,.50),"Tail":(1.6,.45,.45)}          # she covers more ground here than in brawler_motion.py, so hair and tail need more damping
class Dressed(hf.HipFigure):
    def __init__(s, npz, work):
        D = np.load(npz); s.M0 = M = json.loads(bytes(D["meta"]).decode()); PT = M["parts"]; s.names0 = [b[0] for b in M["bones"]]; nb = len(s.names0); s.D0 = D
        s.fl = [i for i, p in enumerate(PT) if p["name"].endswith("_Flesh") and not p["name"].startswith(("Hand","Head"))]; s.oth = [i for i in range(len(PT)) if i not in s.fl]; off = np.cumsum([0]+[len(D[f"{i}_v"]) for i in s.fl]); V = np.concatenate([D[f"{i}_v"] for i in s.fl]).astype(float)
        first, inv, T = JL.weld(V,np.concatenate([D[f"{i}_t"]+o for i, o in zip(s.fl,off)])); T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2])]; s.at = {i:inv[off[k]:off[k+1]] for k, i in enumerate(s.fl)}
        B = {b[0]:(np.array(b[2]),np.array(b[3])) for b in M["bones"]}; c = B["Jiggle_Bust_L"][0]*.35+B["Jiggle_Bust_L"][1]*.65; A = {"0_v":V[first],"0_t":T,"0_wi":np.concatenate([D[f"{i}_wi"] for i in s.fl])[first],"0_ww":np.concatenate([D[f"{i}_ww"] for i in s.fl])[first]}
        for k, i in enumerate(s.oth): A.update({f"{k+1}_{a}":D[f"{i}_{a}"] for a in ("v","t","wi","ww")})
        z = np.zeros(1,int); A.update(bind_a=z,bind_b=z,bind_t=z.astype(float),bind_o=z.astype(float),hidden=np.zeros(len(first),bool)); m = dict(bones=M["bones"],parts=[{"name":"Body_Flesh"}]+[PT[i] for i in s.oth],shape=dict(M.get("shape",{}),arms=1.),bust=[float(c[0]),float(c[2]),float(-c[1]),.001]); A["meta"] = np.frombuffer(json.dumps(m).encode(),np.uint8); np.savez(work,**A); super().__init__(work,JL.HUMAN)
        x, y, z = s.X0.T; K = s.K; H = s.H; s.no = {PT[i]["name"]:k+1 for k, i in enumerate(s.oth)}; thigh = HP.ss(H[s.ix["LeftLeg"]][2]+.05*K,H[s.ix["LeftLeg"]][2]+.14*K,z)*HP.ss(H[s.ix["LeftUpLeg"]][2]+.06*K,H[s.ix["LeftUpLeg"]][2]-.02*K,z)*(s.arm < .1); s.soft = np.maximum(s.soft,.10*thigh); keep = np.where((s.arm < .3)&(z > .14*K)&(z < 1.30*K))[0]; ren = np.full(len(z),-1); ren[keep] = np.arange(len(keep)); T_ = ren[s.F[0]]; s.sub, s.Ts = keep, T_[(T_ >= 0).all(1)]; s.trunk = np.where((s.arm[keep] < .15)&(z[keep] > .60*K))[0]
        s.up_top = {}                                      # clothes and gear near a shoulder ride on its skin when the arm goes up
        for n, k in s.no.items():
            if n.startswith(TIGHT) or n.split("_")[0] in ("Hair","Ear","Tail","Head","Eye","Eyelids","Horn","Earring","Boot","Hand","Antenna","Map"): continue
            i = s.oth[k-1]; w = np.zeros((len(s.V[k]),nb)); np.add.at(w,(np.arange(len(w))[:,None],D[f"{i}_wi"]),D[f"{i}_ww"].astype(float)); q = s.sh.wear(s.V[k],w/w.sum(1,keepdims=True),s.F[k],n.split("_")[0] == "Pauldron" or any(a in n for a in ("Buckle","Stud","Rivet","Rune","Clasp")))
            if q: s.up_top[n] = q
        s.below = s.sh.under({n:(s.V[s.no[n]],s.F[s.no[n]]) for n in s.up_top if not n.startswith(("Underwear","Jacket_Cuff","Wrap","Glove","Enchant","Apron","Cape","Harness"))})
        s._bind(); s.sole_up = -min(s.V[s.no[f"Boot_{q}_Sole"]][:,2].min() for q in "LR"); s.pad = float(np.median(s.gap["Pants_D0"][(np.abs(s.V[s.no["Pants_D0"]][:,2]-H[s.ix["LeftUpLeg"]][2]) < .08*K)&(s.V[s.no["Pants_D0"]][:,1] > .05)])); s.fol = {n:JL.Follow(s.X0,s.V[k],n.split("_")[0] == "Choker") for n, k in s.no.items() if n.split("_")[0] in ("Underwear","Top","Jacket","Choker") and not n.startswith("Underwear_Bottom")}
        s.kids = [(i,next(k for k in mm.SPRING if n.startswith("Jiggle_"+k))) for i, n in enumerate(s.names) if n.startswith("Jiggle_") and not any(k in n for k in ("Bust","Glute"))]; zs = H[s.ix["LeftArm"]][2]; s.block = [("Spine2",(a*K,.010*K,zs-.045*K),.118*K) for a in (-.075,.075)]+[("Spine1",(a*K,.012*K,zs-.17*K),.125*K) for a in (-.04,.04)]+[("Head",(0,.012,1.462*K),.112*K),("Neck",(0,.020,1.300*K),.062*K)]
    def _bind(s):
        """Ties tight clothes to the skin. Below the crotch a trouser leg only looks at its own leg, except the few cm in the middle where the legs join."""
        from mathutils.kdtree import KDTree; F0 = s.hips.frames(s.X0); s.F0 = F0; ok = s.arm < .3; tr = {}; s.tie = {}; s.gap = {}
        for k, m in ((0,ok),(1,ok&(s.X0[:,0] > 0)),(-1,ok&(s.X0[:,0] < 0))):
            t = KDTree(int(m.sum())); [t.insert(s.X0[i],int(i)) for i in np.where(m)[0]]; t.balance(); tr[k] = t
        for n, k in s.no.items():
            if not n.startswith(TIGHT): continue
            v = s.V[k]; I = np.zeros((len(v),8),int); W = np.zeros((len(v),8)); g = np.zeros(len(v))
            for j, p in enumerate(v):
                if p[2] > s.hips.zc+.015*s.K: q = tr[0].find_n(p,8); w = [1/(a[2]+.004) for a in q]
                else:                                      # the middle, where the legs join, is shared by both legs, so cloth spans the gap when they part
                    h = HP.ss(-.022*s.K,.022*s.K,p[0]); A, B = tr[1].find_n(p,8), tr[-1].find_n(p,8); q = (A if h == 1 else B if h == 0 else A[:4]+B[:4]); w = np.array([1/(a[2]+.004) for a in q])
                    if 0 < h < 1: w[:4] *= h/w[:4].sum(); w[4:] *= (1-h)/w[4:].sum()
                I[j] = [a[1] for a in q]; W[j] = w; g[j] = min(a[2] for a in q)
            s.tie[n] = (I,W/W.sum(1,keepdims=True),np.einsum("nkji,nkj->nki",F0[I],v[:,None]-s.X0[I])); s.gap[n] = g
    def _under(s):
        """Ties the underwear of the chest to the nearest cloth over it, so both layers always move as one, also under narrow straps."""
        from mathutils.bvhtree import BVHTree; s.over = {}
        for n, own in (("Underwear_Top",("Shirt","Top")),):
            G = [g for g in s.no if g.split("_")[0] in own]; T = {g:BVHTree.FromPolygons(s.V[s.no[g]].tolist(),s.F[s.no[g]].tolist()) for g in G}; L = []
            for i, q in enumerate(s.V[s.no[n]]):
                h = [(T[g].find_nearest(q.tolist(),.034*s.K),g) for g in G]; h = [(x[3],x,g) for x, g in h if x[0] is not None]
                if not h: continue
                _, x, g = min(h,key=lambda e: e[0]); tr = s.F[s.no[g]][x[2]]; A = s.V[s.no[g]][tr]; w = np.linalg.lstsq(np.stack([A[1]-A[0],A[2]-A[0]],1),np.array(x[0])-A[0],rcond=None)[0]; w = np.array([1-w.sum(),*w]); L.append((i,g,tr,w,s._tri_frames(A[None])[0].T@(q-w@A)))
            s.over[n] = {g:tuple(np.array(x) for x in zip(*[(l[0],*l[2:]) for l in L if l[1] == g])) for g in G if any(l[1] == g for l in L)}
    @staticmethod
    def _tri_frames(A): m = np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); m /= np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-12); e = A[:,1]-A[:,0]; e /= np.maximum(np.linalg.norm(e,axis=1,keepdims=True),1e-12); return np.stack([e,np.cross(m,e),m],2)
    def _press(s, n, v, now):
        """Underwear stays under the clothes: the top rides on them, and below the belt every point that comes within 3 mm of the cloth is pressed back."""
        v = v.copy()
        for g, (i, tr, w, of) in s.over.get(n,{}).items(): A = now[g][tr]; v[i] = (A*w[...,None]).sum(1)+np.einsum("nij,nj->ni",s._tri_frames(A),of)
        if n == "Underwear_Bottom":
            from mathutils.bvhtree import BVHTree; k = s.no["Pants_D0"]; c, t = now["Pants_D0"], s.F[k]; tree = BVHTree.FromPolygons(c.tolist(),t.tolist()); mm_ = .001*s.K
            def out(q, gap):                               # how far a point has to move to lie that deep under the cloth, or None
                h, m, _, d = tree.find_nearest(q.tolist()); m = np.array(m or (0,0,0)); x = 0 if h is None or d > .03*s.K else gap+float((q-np.array(h))@m); return -m*x if x > 1e-6 else None
            f, inv, w = JL.weld(s.V[s.no[n]],s.F[s.no[n]]); a = v[f]; w = w[(w[:,0] != w[:,1])&(w[:,1] != w[:,2])&(w[:,0] != w[:,2])]
            for r in range(60):                            # first every point goes 3 mm under, then the middles of triangles that still stick out at a fold are worked in, half a millimeter at a time
                g = (3 if r < 2 else .3)*mm_; bad = 0
                for i, q in enumerate(a):
                    m = out(q,g)
                    if m is not None: a[i] = q+m; bad += np.linalg.norm(m) > g
                for x in w if r > 1 else ():
                    m = out(a[x].mean(0),.5*mm_)
                    if m is not None: a[x] += m*.7; bad += np.linalg.norm(m) > .4*mm_
                if r > 1 and not bad: break          # nothing is outside the cloth any more
            v = a[inv]
        return v
    def sole(s, c): return s.skin(s.no["Boot_%s_Sole" % c.upper()])
    def hand_points(s): return np.concatenate([s.skin(s.no["Hand_L_Flesh"]),s.skin(s.no["Hand_R_Flesh"])])
    # ------------------------------------------------------------ tail, hair and ears
    def chains(s, p, dt, sub=8):
        D, P = s.D.copy(), s.P.copy(); par, H, T, ix = s.par, s.H, s.T, s.ix; lift, swing = np.radians(p.get("tail",(0,0))); bl = [(P[ix[b]]+D[ix[b]]@(np.array(c)-H[ix[b]]),np.array(c),r) for b, c, r in s.block]
        for i, kind in s.kids:
            q_ = par[i]; P[i] = P[q_]+D[q_]@(H[i]-H[q_]); base = D[q_]; n = s.names[i]
            if n == "Jiggle_Tail_1": base = base@R(Z,-swing)@R(X,lift)
            if n == "Jiggle_Tail_4": base = base@R(X,-.85*lift)          # opens the curl again, so a lifted tail does not lean on her back
            if kind == "Tail": base = base@R(Z,float(p.get("wag",[.08])[0])*math.sin(s.time*2*math.pi*.45-.7*int(n[-1])))
            L = np.linalg.norm(T[i]-H[i]); rest = base@(T[i]-H[i]); tgt = P[i]+rest; hz, ze, lim = CALM.get(kind) or mm.SPRING[kind]; along = .80 if kind in CALM else .35; w = 2*math.pi*hz; st = s.spr.setdefault(i,[tgt.copy(),np.zeros(3),tgt.copy()]); q, v, last = st; tv = (tgt-last)/dt; h = dt/sub
            for k in range(sub):
                now = last+(tgt-last)*(k+1)/sub; v = v-(w*w*(q-now)+2*ze*w*(v-tv*along))*h; q = q+v*h
            r = q-P[i]; a = math.acos(np.clip(unit(r)@unit(rest),-1,1))
            if a > lim: r = R(unit(np.cross(rest,r)),lim)@rest; v = v*.6
            q = P[i]+unit(r)*L; rad = {"Tail":.034,"Pony":.050}.get(kind,.012)*s.K
            for _ in range(4):
                hit = False
                if kind in ("Pony","Back"):
                    for c, c0, r_ in bl:
                        o = q-c; l = np.linalg.norm(o); rr = min(r_,np.linalg.norm(T[i]-c0)*.98)
                        if l < rr: q = c+o*rr/max(l,1e-6); hit = True
                for b in s.slabs:
                    a_, b_ = b.lo-rad, b.hi+rad
                    if (q > a_).all() and (q < b_).all(): e = np.r_[q-a_,b_-q]; e[2] = 9; k = int(e.argmin()); q = q.copy(); q[k%3] = a_[k%3] if k < 3 else b_[k%3]; v[k%3] *= .2; hit = True
                if q[2] < rad: q = q*[1,1,0]+[0,0,rad]; hit = True
                q = P[i]+unit(q-P[i])*L
                if not hit: break
            s.spr[i] = [q,v,tgt.copy()]; D[i] = arc(rest,q-P[i])@base
        s.D, s.P = D, P
    # ------------------------------------------------------------ frame by frame
    def start(s, p, on=None):
        s.spr = {}; s.time = 0.; super().start(p,on); L = s.J.lobes; [L.__setitem__(k,(L[k][0],L[k][1]*.35,*L[k][2:])) for k in (0,1)]; s.now = p          # her top holds the chest
        for _ in range(3): s.chains(p,1/30)
        return s
    def step(s, p, dt=1/30, touch=None, sub=10, parts=1, lean=None, still=False):
        """touch(J, t): anything that presses on her, t counts through the frame. parts: how often it is asked per frame, for fast things. still: the pose did not change."""
        if not still: s.Xs = s.target(p)
        b = 0 if lean is None else np.outer(np.clip(s.Xs[:,2]/s.H[s.ix["Neck"]][2]*.82,0,1.2)**1.6,lean)
        for k in range(parts):
            s.push()
            if touch: touch(s.J,(k+1)/parts)
            s.J.step((s.Xs+b)[s.sub],dt/parts,max(4,sub//parts))
        s.lean = b; s.time += dt; s.now = p; s.chains(p,dt); return s
    def points(s):
        """Points of every original part, in the original order."""
        K = s.K; Q = s.skin_now()+s.lean if not np.isscalar(s.lean) else s.skin_now(); u = np.zeros_like(Q); u[s.sub] = s.J.u; F = s.hips.frames(Q); s.Q, s.F_ = Q, F; o = {i:Q[s.at[i]] for i in s.fl}; h = s.D[s.ix["Hips"]]; far = 0 if np.isscalar(s.lean) else s.lean[s.X0[:,2].argmax()]*1.6
        for n, k in s.no.items():
            if n in s.tie:
                I, W, of = s.tie[n]; v = (W[...,None]*(Q[I]+np.einsum("nkij,nkj->nki",F[I],of))).sum(1)
                if n in ("Pants_D0","Underwear_Bottom"): v = s._even(n,k,v); j = I[:,0]; d = ((v-Q[j])*F[j][:,:,2]).sum(1); v = v+F[j][:,:,2]*np.maximum((.004 if n[0] == "P" else .0015)-d,0)[:,None]*(d > -.03)[:,None]
                for a, b, r in s.bars: e, d = hf.round_(v,a,b); m = d < r+.0008; v[m] += e[m]*((r+.0008-d[m])/np.maximum(d[m],1e-9))[:,None]
                for b in s.slabs:
                    for pt, nn, i in b.faces(v,.09): v[i] += np.outer(np.maximum(.0008-(v[i]-pt)@nn,0),nn)
            else:
                v = s.sh.dress(s.up_top.get(n),s.skin(k))+(s.fol[n](u) if n in s.fol else 0)
                if not np.isscalar(s.lean): v = v+np.outer(np.clip(v[:,2]/s.H[s.ix["Neck"]][2]*.82,0,1.2)**1.6,s.leanv)
                if n.split("_")[0] in LOOSE:
                    for b in s.slabs:
                        for pt, nn, i in b.faces(v,.30): v[i] += np.outer(np.maximum(.002-(v[i]-pt)@nn,0),nn)
            o[s.oth[k-1]] = v
        s.Q = Q = s.sh.tuck(s.below,Q,{n:o[s.oth[s.no[n]-1]] for n in s.up_top}); o.update({i:Q[s.at[i]] for i in s.fl})          # skin stays under a sleeveless top and a shoulder plate
        if not hasattr(s,"over"): s._under()
        for n in ("Underwear_Top","Underwear_Bottom"): o[s.oth[s.no[n]-1]] = s._press(n,o[s.oth[s.no[n]-1]],{g:o[s.oth[k-1]] for g, k in s.no.items() if g.split("_")[0] in ("Shirt","Top","Pants")})
        for g in GROUPS:                                   # hard gear stays rigid: the best fitting turn of all its corners
            ks = [k for n, k in s.no.items() if n.startswith(g) and n in s.tie]
            if not ks: continue
            a, b = np.concatenate([s.V[k] for k in ks]), np.concatenate([o[s.oth[k-1]] for k in ks]); ca, cb = a.mean(0), b.mean(0); U, _, Vt = np.linalg.svd((a-ca).T@(b-cb)); E = np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); M = Vt.T@E@U.T; dn = 0.
            if g.startswith(("Pouch","Belt")):               # hangs on the belt, and the thigh swings it up when the hip bends
                M = h; ax = a[a[:,2].argmax()]*[0,0,1]+[ca[0],a[:,1].max(),0]; piv = s.P[s.ix["Hips"]]+h@(ax-s.H[s.ix["Hips"]]); side = "L" if ca[0] > 0 else "R"; dn = float(np.clip(s.hips.state[side]["bend"]-28,0,85)) if g.startswith("Pouch") else 0; M = h@R(X,-math.radians(dn))
            for k in ks: o[s.oth[k-1]] = (s.V[k]-ax)@M.T+piv if g.startswith(("Pouch","Belt")) else (s.V[k]-ca)@M.T+cb
        return [o[i] for i in range(len(s.M0["parts"]))]
    def _even(s, n, k, v, rounds=3):
        """Loose cloth does not copy every small fold of the skin: evens out how far it moved compared with plain bending."""
        if not hasattr(s,"_net"): s._net = {}
        if n not in s._net:
            f, inv, t = JL.weld(s.V[k],s.F[k]); e = np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); a, b = np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]]; s._net[n] = (f,inv,a,b,np.maximum(np.bincount(a,minlength=len(f)),1)[:,None])
        f, inv, a, b, c = s._net[n]; base = s.skin(k)[f]; d = v[f]-base
        for _ in range(rounds): d = .5*d+.5*np.stack([np.bincount(a,d[b,i],len(f)) for i in range(3)],1)/c
        return (base+d)[inv]
    def slices(s, pts):
        """The posed character as parts for slicer.py, plus the bone segments."""
        n0 = len(s.names0); out = []; TT = s.F_@np.swapaxes(s.F0,1,2)
        from character import RADIUS
        for i, p in enumerate(s.M0["parts"]):
            D = s.D0; wi, ww = D[f"{i}_wi"], D[f"{i}_ww"].astype(float); w = np.zeros((len(wi),n0)); np.add.at(w,(np.arange(len(wi))[:,None],wi),ww); w /= w.sum(1,keepdims=True); n = None
            if f"{i}_n" in D: N = D[f"{i}_n"].astype(float); n = np.einsum("nij,nj->ni",TT[s.at[i]] if i in s.fl else s.D[w.argmax(1)],N); n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
            out.append(dict(p,v=pts[i],t=D[f"{i}_t"].astype(int),uv=D[f"{i}_uv"].reshape(-1,3,2).astype(float),w=w,n=n))
        sk = [(s.P[i],s.P[i]+s.D[i]@(s.T[i]-s.H[i]),r) for i, b in enumerate(s.names) for r in [dict(RADIUS).get(b.replace("Left","").replace("Right",""))] if r]; return out, sk
