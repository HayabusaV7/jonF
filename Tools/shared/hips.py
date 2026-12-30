"""How hips, backside and legs change shape when a leg moves. Plain numpy, so the steps can be ported to the game.
Nothing here is a fixed measurement: it reads the joints, the Jiggle_Glute weights and the surface from the body it is given, so it also fits other body sizes and later versions of the shape.
  h = Hips(skin, triangles, weights, bone names, heads, tails)
  W = h.weights                   leg weights that spread a hip bend over the whole backside, and keep it tight at the groin
  h.read(D, P); X = h.shape(X, D, P)   leg forward: the backside stretches flatter and rounder and the fold under it goes away. Leg back: it lifts and the fold deepens
                                       weight on one leg (load): that side is higher and firmer, the other relaxes. Calf on thigh and thigh on belly meet in one flat line
SoftBody is the soft layer from jelly.py with a middle line between the two sides of the backside, flat supports such as a bench, and muscles that tighten."""
import math, numpy as np, jelly as JL
AMOUNT = dict(fill=1.0,     # how much of the fold is gone with the hip fully bent. 1 is all of it
              flat=.11,     # how much flatter the backside gets then, as a share of its depth
              deepen=.55,   # how much deeper the fold gets with the leg back
              lift=.009,    # how far the backside lifts with the leg back, in meters for a 1.57 m woman
              bunch=.10,    # and how much rounder it gets, as a share of its depth
              firm=.0055,   # how far the side that carries her weight sits higher, in meters
              relax=.0045,  # how far the other side sinks
              roll=.012)    # how far calf and thigh are pressed out sideways when the knee is fully bent
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
unit = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-9)
SIDES = ((1,"Left","L"),(-1,"Right","R"))
class Hips:
    def __init__(s, X0, T, W, names, H, Tl, **amount):
        s.k = dict(AMOUNT,**amount); s.X0 = X0; s.T = T; s.ix = {n:i for i, n in enumerate(names)}; s.H = H; s.Tl = Tl; s.K = K = H[s.ix["Neck"]][2]/1.2905; s.n = len(X0); g = lambda k: W[:,s.ix[k]]
        e = np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); s.a, s.b = np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]]; s.deg = np.maximum(np.bincount(s.a,minlength=s.n),1); s.nb = np.zeros(s.n,int); s.nb[s.a] = s.b
        x, y, z = X0.T; s.arm = W[:,[i for n, i in s.ix.items() if ("Arm" in n or "Hand" in n or "Shoulder" in n) and i < W.shape[1]]].sum(1); s.zc = float(z[(np.abs(x) < .007*K)&(z > .3*H[s.ix["Neck"]][2])].min()); s.glute = {k:g("Jiggle_Glute_"+k)/max(float(g("Jiggle_Glute_"+k).max()),1e-6) for _, _, k in SIDES}
        s.weights = s._blend(W); s.N0 = s.frames(X0)[:,:,2]; s.even = max(3,round(9*s.n/35000)); s._fold(); s.load = {"L":.5,"R":.5}; s.state = {}
    # ------------------------------------------------------------ small helpers
    def mean(s, q): return np.stack([np.bincount(s.a,q[s.b,i],s.n) for i in range(q.shape[1])],1)/s.deg[:,None]
    def smooth(s, q, k, w=.6):
        one = q.ndim == 1; q = q[:,None] if one else q
        for _ in range(k): q = (1-w)*q+w*s.mean(q)
        return q[:,0] if one else q
    def frames(s, p):
        T = s.T; a, b, c = (p[T[:,i]] for i in range(3)); f = np.cross(b-a,c-a); N = np.stack([sum(np.bincount(T[:,i],f[:,k],len(p)) for i in range(3)) for k in range(3)],1); N /= np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); t = p[s.nb]-p; t -= N*(t*N).sum(1,keepdims=True); t /= np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); return np.stack([t,np.cross(N,t),N],2)
    # ------------------------------------------------------------ weights
    def _blend(s, W):
        """Behind the joint a bend is spread from the top of the backside to the upper thigh. In front it stays close to the groin line, which is where a hip really folds."""
        K = s.K; x, y, z = s.X0.T; W = np.array(W,float); ix = s.ix; legs = {S:[ix[S+q] for q in ("UpLeg","Leg","Foot","ToeBase")] for _, S, _ in SIDES}; body = 1-s.arm; near = ss(1.0*s.H[ix["LeftUpLeg"]][2]+.17*K,s.H[ix["LeftUpLeg"]][2]+.10*K,z); left = ss(-.016*K,.016*K,x); new = np.zeros(s.n)
        J = s.H[ix["LeftUpLeg"]]; ax = np.abs(x); back = ss(-.045*K,.060*K,y-J[1]); down = J[2]-z; lo = (-.012-.30*np.clip(ax/K-.055,0,.09))*(1-back)*K-.088*back*K; hi = lo+(.078*(1-back)+.205*back)*K; new = ss(lo,hi,down); m = ss(s.zc-.012*K,s.zc+.022*K,z); new *= (1-m)+m*ss(0,.040*K,ax); new = s.smooth(new,10)
        for _, S, _ in SIDES:
            old = W[:,legs[S]].sum(1); sd = left if S == "Left" else 1-left; far = W[:,legs[S][1:]].sum(1); want = np.maximum(new*sd*near*body,far); W[:,legs[S][0]] = np.where(z < s.H[ix["LeftLeg"]][2]+.10*K,W[:,legs[S][0]],want-far)
        rest = [i for i in range(W.shape[1]) if i not in legs["Left"]+legs["Right"]]; have = W[:,rest].sum(1); room = np.clip(1-W[:,legs["Left"]+legs["Right"]].sum(1),0,None); lone = (have < 1e-6)&(room > 1e-6); W[lone,ix["Hips"]] = 1; have = np.where(lone,1,have); W[:,rest] *= np.where(have > 1e-9,room/np.maximum(have,1e-9),0)[:,None]; return W/W.sum(1,keepdims=True)
    # ------------------------------------------------------------ where the fold is, found from the surface itself
    def _fold(s):
        """The fold is wherever the skin behind the hip sinks below its own evened-out shape."""
        K = s.K; x, y, z = s.X0.T; J = s.H[s.ix["LeftUpLeg"]]; ax = np.abs(x); m = ss(J[1]-.010*K,J[1]+.030*K,y)*ss(J[2]-.215*K,J[2]-.155*K,z)*ss(J[2]+.045*K,J[2]-.010*K,z)*ss(.014*K,.034*K,ax)*(1-s.arm); n = int(90*(s.n/35000)); B = s.smooth(s.X0,max(n,12),.7); f = ((B-s.X0)*s.N0).sum(1); s.fill = s.smooth(np.clip(f,0,None)*m,round(16*s.n/35000)+3); s.depth = np.clip(y-J[1],0,None)
        L = np.median(np.linalg.norm(s.X0[s.a[::7]]-s.X0[s.b[::7]],axis=1)); r = int(np.clip((.042*K/L)**2*1.5,8,100)); s.rise = {k:s.smooth(s.glute[k],r)*ss(-.010*K,.020*K,x*sg) for sg, _, k in SIDES}      # lifting the backside moves the skin around it too, in a long slope, so it never stands out as a ball
        mid = {}; s.low = {}
        for sg, S, k in SIDES: w = s.glute[k]; c = (s.X0*w[:,None]).sum(0)/max(w.sum(),1e-9); mid[k] = c; s.low[k] = w*ss(c[2]+.05*K,c[2]-.05*K,z)
        s.center = s.smooth(ss(.066*K,.034*K,ax)*ss(J[1]-.052*K,J[1]-.022*K,y)*ss(s.zc-.060*K,s.zc-.025*K,z)*ss(J[2]+.075*K,J[2]+.015*K,z)*(1-s.arm),6)
        s.mid = mid; s.stretch = {k:s.smooth(ss(J[1]-.005*K,J[1]+.045*K,y)*ss(J[2]-.27*K,J[2]-.19*K,z)*ss(J[2]+.10*K,J[2]+.02*K,z)*ss(.016*K,.045*K,x*sg)*(1-s.arm),4) for sg, _, k in SIDES}
    # ------------------------------------------------------------ pose
    def read(s, D, P):
        """Works out how far each hip and knee is bent, from the skeleton alone."""
        ix = s.ix; h = ix["Hips"]
        for sg, S, k in SIDES:
            u, l, f = ix[S+"UpLeg"], ix[S+"Leg"], ix[S+"Foot"]; v = D[h].T@unit(P[l]-P[u]); v0 = unit(s.H[l]-s.H[u]); a = math.atan2(-v[1],-v[2])-math.atan2(-v0[1],-v0[2]); c = float(np.clip(unit(P[l]-P[u])@unit(P[f]-P[l]),-1,1)); a = a+2*math.pi if a < -2 else a
            s.state[k] = dict(bend=math.degrees(a),out=math.degrees(math.asin(np.clip(sg*v[0],-1,1))-math.asin(np.clip(sg*v0[0],-1,1))),knee=math.degrees(math.acos(c)))
        return s.state
    def _meet(s, X, w, J, up, dn, start, out, roll):
        """Two parts folding onto each other meet in the plane halfway between them, and what is pressed away comes out at the sides."""
        b = up+dn; l = np.linalg.norm(b)
        if l < 1e-6: return X
        bend = math.degrees(math.acos(np.clip(-(up@dn),-1,1))); k = float(ss(start,start+25,bend))
        if k <= 0: return X
        b = b/l; n = unit(dn-b*(dn@b)); r = X-J; inn = r@b; d = r@n; front = ss(0,.030*s.K,inn); part = np.where(w > .5,1.,-1.); g = d*part; soft = .010*s.K; pen = np.where(g < soft,(soft-g)**2/(4*soft),0); pen = np.where(g < -soft,-g,pen); use = np.abs(w-.5)*2; q = pen*front*k*ss(.0,.35,use)*(inn > 0)*s.reach
        q = np.minimum(q,.06*s.K); q = s.smooth(q,s.even); X = X+n*(q*part)[:,None]
        if roll: ax = np.cross(b,n); e = r@ax; X = X+np.outer(np.tanh(e/(.03*s.K))*np.exp(-((g-.018*s.K)/(.035*s.K))**2)*front*k*roll*(np.abs(w-.5) < .51)*s.reach,ax)
        m = np.clip(s.smooth((q > .0008*s.K).astype(float),s.even)*1.6,0,1)[:,None]; Y = s.smooth(X,s.even); return X+(Y-X)*m                                      # and the edge of the fold is rounded off
    def shape(s, X, D, P):
        """X: the bent skin. Returns it with the backside, folds and joints in the right shape."""
        ix, k_, K = s.ix, s.k, s.K; h = ix["Hips"]; W = s.weights; F = s.frames(X); N = F[:,:,2]; o = np.zeros_like(X)
        for sg, S, k in SIDES:
            q = s.state[k]; fwd = float(ss(8,88,q["bend"])); back = float(ss(3,28,-q["bend"])); load = float(np.clip((s.load[k]-.5)*2,-1,1)); own = (s.X0[:,0]*sg > 0); g = s.glute[k]; w = s.rise[k]; side = np.where(own,1.,0.); up = D[h][:,2]
            o += N*((s.fill*side)*(k_["fill"]*fwd-k_["deepen"]*back-(.35*load if load > 0 else .20*load)*(1-fwd))-g*s.depth*k_["flat"]*fwd+w*s.depth*(k_["bunch"]*back+.03*max(load,0)*(1-fwd)*(1-back)))[:,None]
            o += np.outer(w*K*(k_["lift"]*back+(k_["firm"]*load*(1-back) if load > 0 else k_["relax"]*load)*(1-fwd)),up)
        X = X+o; both = float(ss(35,95,max(s.state[k]["bend"] for _, _, k in SIDES)))
        if both > 0: X = X+(s.smooth(X,s.even*14)-X)*(s.center*both)[:,None]                                     # between the two sides everything is drawn into one plain, taut surface
        soft = np.clip(sum((s.stretch[k]*float(ss(20,80,s.state[k]["bend"])) for _, _, k in SIDES)),0,1); Y = s.smooth(X,s.even*6); X = X+(Y-X)*(.85*soft)[:,None]                  # stretched skin is smooth, without small dimples
        for sg, S, k in SIDES:
            u, l, f, t = (ix[S+q] for q in ("UpLeg","Leg","Foot","ToeBase")); hu, hd = P[u]-P[l], P[f]-P[l]; own = s.X0[:,0]*sg > 0; shin = W[:,[l,f,t]].sum(1); s.reach = (own&(s.arm < .1)&(s.X0[:,2] < s.H[u][2]+.02*K)).astype(float); q = s.state[k]
            if q["knee"] > 60: X = s._meet(X,shin,P[l],unit(hu),unit(hd),72,0,k_["roll"]*K*float(ss(90,140,q["knee"])))
            if q["bend"] > 50: s.reach = ((s.arm < .1)*(shin < .5)*ss(-.012*K,.012*K,s.X0[:,0]*sg)*ss(s.H[u][2]+.30*K,s.H[u][2]+.18*K,s.X0[:,2])); X = s._meet(X,W[:,u]+shin+s.weights_extra(k),P[u],unit(D[h][:,2]),unit(P[l]-P[u]),58,0,0)
        return X
    def weights_extra(s, k): return 0.
class SoftBody(JL.Jelly):
    """The soft layer plus: more than one middle line, flat supports with edges, and muscles that tighten. Everything else is jelly.py unchanged."""
    def __init__(s, *a, **k): super().__init__(*a,**k); s.mids = []; s.w2_0, s.damp0 = s.w2.copy(), s.damp.copy(); s.fresh = {}
    def also_middle(s, p, n, left, right, gap=.002): s.mids.append((np.asarray(p,float),np.asarray(n,float),left,right,gap))
    def tighten(s, w): s.w2 = s.w2_0*(1+1.6*w); s.damp = s.damp0*(1+.35*w)                           # w: 0 to 1 per point
    def _squeeze(s, t):
        super()._squeeze(t)
        for q, (p0, n, L, R, gap) in enumerate(s.mids):
            o = s.fresh.get(q); p0, n = (p0,n) if o is None else (o[0]+(p0-o[0])*t,o[1]+(n-o[1])*t)
            for i, sg in ((L,1),(R,-1)): d = ((s.X[i]+s.u[i]-p0)@n)*sg; low = np.minimum(((s.X[i]-p0)@n)*sg,gap); m = d < low; s._out(i[m],np.repeat(n[None]*sg,int(m.sum()),0),(low-d)[m])
    def step(s, X, dt, sub=10): super().step(X,dt,sub); s.fresh = {q:(m[0],m[1]) for q, m in enumerate(s.mids)}; s.mids = []
class Slab:
    """A box standing on the floor: bench, block or wall. lo, hi: corners in meters. Knows which skin points are over its top or against its sides."""
    def __init__(s, lo, hi): s.lo, s.hi = np.asarray(lo,float), np.asarray(hi,float)
    def faces(s, X, deep=.07, near=0.):
        """(point, normal, skin points) for every face that is touched. A point belongs to the face it went in through, which is the nearest one. near: also counts points this close outside, so a resting touch never flickers on and off."""
        inn = ((X > s.lo-near-1e-9)&(X < s.hi+near+1e-9)).all(1); i = np.where(inn)[0]
        if len(i) == 0: return []
        d = np.concatenate([X[i]-s.lo,s.hi-X[i]],1); d[:,2] = 9.; k = d.argmin(1); o = []
        for a in range(6):
            m = (k == a)&(d[:,a] < deep)
            if m.any(): n = np.zeros(3); n[a%3] = -1. if a < 3 else 1.; o.append(((s.lo if a < 3 else s.hi).copy(),n,i[m]))
        return o
    def mesh(s): a, b = s.lo, s.hi; V = [(x,y,z) for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]; return V, [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)]
