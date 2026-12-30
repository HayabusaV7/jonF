"""The suit test body with good-looking hips and legs: poses for standing, stepping, squatting, sitting, kneeling and running. Same use as suit_figure.py.
  F = HipFigure("suit_body.npz");  F.pose("lunge");  F.parts()
Extra pose numbers on top of suit_figure.make: toe (how far the toes point down, left, right), load (share of her weight on each leg), plant (height of the floor under each foot, -1 is in the air), seat and knees (see fit)."""
import os, sys, math, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H_,os.path.join(H_,"..","shared")]
import suit_figure as sf, jelly as JL, hips as HP
from suit_figure import R, X, Y, Z, unit, arc, ik, mix
MORE = dict(rest=[0,0],toe=[0,0],load=[.5,.5],plant=[0,0],kneel=[0,0],lk=[0,0,0],rk=[0,0,0])
def make(**k): p = sf.make(**{a:b for a, b in k.items() if a in sf.STAND}); p.update({a:np.array(k.get(a,b),float) for a, b in MORE.items()}); return p
side = sf.side; EASY = lambda f=0., o=.225: side(o,.015+f,.840,(.6,1,.0),(.06,-.14,-1),(-1,.15,-.1),22)
BENCH, BLOCK = HP.Slab((-.62,.02,0),(.62,.46,.42)), HP.Slab((-.05,-.50,0),(.33,-.16,.22))
POSES = {
 "standing": make(hip=[.012,0,-.005],turn=[0,0,-1.5],spine=[0,0,2.5],head=[2,0,-1],lf=[.100,.012,.0785,8,0],rf=[.116,-.020,.0785,14,0],l=EASY(),r=EASY(),load=[.60,.40]),
 "one_leg":  make(hip=[.058,.004,-.014],turn=[1,-3,-7],spine=[-1,3,11],head=[3,6,-5],lf=[.078,.012,.0785,6,0],rf=[.150,-.075,.0785,24,0],l=EASY(.01,.272),r=side(.222,-.028,.900,(1,.75,.1),(-.22,-.62,-.72),(-1,-.10,.2),24),load=[1,0]),
 "step_up":  make(hip=[.030,-.090,-.018],turn=[15,0,-1],spine=[4,-6,2],head=[-8,0,0],lf=[.100,-.300,.2985,4,0],rf=[.095,.170,.12,6,38],toe=[0,0],plant=[.22,0],l=side(.235,.110,.900,(.6,1,0),(.05,.10,-1),(-1,.1,0),30),r=side(.215,-.160,.940,(.7,1,-.2),(-.15,-.8,-.35),(-1,.1,0),40),load=[.75,.25]),
 "lunge":    make(hip=[0,-.020,-.272],turn=[4,0,0],spine=[-2,0,0],head=[0,0,0],lf=[.095,-.400,.0785,3,0],rf=[.085,.430,.150,3,52],toe=[0,0],l=side(.205,-.055,.925,(1,.7,.1),(-.10,-.60,-.70),(-1,.0,.1),30),r=side(.205,-.055,.925,(1,.7,.1),(-.10,-.60,-.70),(-1,.0,.1),30),load=[.62,.38]),
 "squat":    make(hip=[0,.180,-.455],turn=[34,0,0],spine=[2,0,0],head=[-28,0,0],lf=[.150,-.030,.0785,20,0],rf=[.150,-.030,.0785,20,0],l=side(.075,-.400,.640,(1,.1,-.9),(-.30,-.80,.35),(-1,-.1,0),18),r=side(.075,-.400,.640,(1,.1,-.9),(-.30,-.80,.35),(-1,-.1,0),18),lw=[1],rw=[1]),
 "sitting":  make(hip=[0,.180,-.330],turn=[4,0,0],spine=[2,0,0],head=[2,0,0],lf=[.098,-.235,.0785,6,0],rf=[.098,-.235,.0785,6,0],l=side(.160,-.085,.592,(1,.45,.1),(-.22,-1,-.20),(0,.1,-1),14),r=side(.160,-.085,.592,(1,.45,.1),(-.22,-1,-.20),(0,.1,-1),14),lw=[1],rw=[1],rest=[1,1]),
 "kneeling": make(hip=[0,.040,-.405],turn=[2,0,0],spine=[1,0,0],head=[2,0,0],lf=[.105,-.320,.0785,4,0],rf=[.085,.400,.085,2,72],toe=[0,0],l=side(.120,-.240,.545,(1,.8,.2),(-.20,-1,-.05),(0,.1,-1),16),r=EASY(-.02,.215),lw=[1],load=[.5,.5],kneel=[0,1],rest=[1,0]),
 "running":  make(hip=[0,-.036,-.082],turn=[13,0,0],spine=[2,-12,0],head=[-8,8,0],lf=[.075,-.110,.420,0,10],rf=[.070,.400,.180,0,50],toe=[0,0],plant=[-1,0],l=side(.190,.130,1.075,(.45,1,.25),(.10,-.75,.45),(-1,0,0),70),r=side(.125,-.235,1.110,(.8,.7,-.5),(-.15,-.45,.9),(-1,.2,0),70),load=[0,1]),
 "shoulder": make(hip=[.030,0,-.008],turn=[1,0,-4],spine=[-2,30,6],head=[2,56,-2],lf=[.092,.012,.0785,8,0],rf=[.125,-.050,.0785,18,0],l=EASY(.02,.235),r=EASY(-.02,.225),load=[.85,.15])}
SEAT = {"sitting":(BENCH,.016)}; STAGE = {"sitting":[BENCH],"step_up":[BLOCK]}
def round_(X, a, b): ab = b-a; t = np.clip((X-a)@ab/max(ab@ab,1e-12),0,1)[:,None]; o = X-a-t*ab; return o, np.linalg.norm(o,axis=1)
class HipFigure(sf.Figure):
    flattened = 0.
    bars = ()                                              # balls and rounded bars that touch her this frame: (end, end, radius)
    pad = .0035                                            # how thick the clothes are, in meters
    old = False                                            # True: the shape without any of the new corrections, for before and after pictures
    def __init__(s, npz, tune=None, **extra):
        super().__init__(npz,tune,**extra); D = np.load(npz); n = s.nb; J = np.zeros((len(s.X0),n)); np.add.at(J,(np.arange(len(J))[:,None],D["0_wi"]),D["0_ww"]); s.W_old = s.W[0].copy(); s.hips = HP.Hips(s.X0,s.F[0],J/J.sum(1,keepdims=True),s.names,s.H,s.T); B = s.hips.weights; s.slabs = []; a, b = s.bind[:2]; k = a[a == b]
        if len(k) > 1: s.hidden = s.hidden.copy(); s.hidden[k] = True          # skin under the suit is never drawn right up to the hem, so it cannot show in a tight fold
        W = s.W[0].copy()
        legs = [s.ix[S+q] for S in ("Left","Right") for q in ("UpLeg","Leg","Foot","ToeBase")]; rest = [i for i in range(W.shape[1]) if i not in legs]; r = W[:,rest].sum(1); lone = r < 1e-6; W[lone,s.ix["Hips"]] = 1; r[lone] = 1; W[:,rest] *= ((1-B[:,legs].sum(1))/r)[:,None]; W[:,legs] = B[:,legs]; s.W[0] = s.spread(W,s.X0); s.W[1:] = [s.spread(w,v) for w, v in zip(s.W[1:],s.V[1:])]; s.W_old = np.concatenate([s.W_old,np.zeros((len(s.W_old),2))],1); s.W_new = s.W[0]
        s.leg = s.W[0][:,legs+[n+4,n+5]].sum(1)
    def spread(s, W, v):
        """A helper bone per thigh spreads a turned-out leg along the whole thigh, so the hip never wrings."""
        W = np.concatenate([W,np.zeros((len(W),2))],1)
        for k, S in enumerate(("Left","Right")): b = s.ix[S+"UpLeg"]; ax = s.T[b]-s.H[b]; t = np.clip((v-s.H[b])@ax/(ax@ax),0,1); q = 1-t*t*(3-2*t); W[:,s.nb+4+k] = W[:,b]*q; W[:,b] *= 1-q
        return W
    def solve(s, p):
        """Legs again, with the knee as a true hinge: thigh and shin always bend in one plane, also with the shin flat on the floor. Toes stay flat when the heel lifts."""
        super().solve(p); ix, H, T, K = s.ix, s.H, s.T, s.K; D, P, HH = (np.concatenate([a,np.zeros((2,*a.shape[1:]))]) for a in (s.D,s.P,s.HH)); h = ix["Hips"]; b = math.radians(p["turn"][1]); fr = lambda d, n: (lambda e: np.stack([e,unit(n-e*(n@e)),np.cross(e,unit(n-e*(n@e)))],1))(unit(d))
        for k, (sg, S, c) in enumerate(((1,"Left","l"),(-1,"Right","r"))):
            u, l, f, t = (ix[S+q] for q in ("UpLeg","Leg","Foot","ToeBase")); q = p[c+"f"]; m = np.array([sg,1,1.]); yaw = R(Z,sg*math.radians(q[3])); pole = R(Z,.8*sg*math.radians(q[3])+.6*b)@(p["knee"]+p.get(c+"k",np.zeros(3))*m); az = H[f][2]/.0785 if K >= 1.02 or K <= .98 else 1.; tg = q[:3]*m*[K,K,az]; P[u] = P[h]+D[h]@(H[u]-H[h]); l1, l2 = np.linalg.norm(H[l]-H[u]), np.linalg.norm(H[f]-H[l]); Kn, An = ik(P[u],tg,l1,l2,pole); n = unit(np.cross(unit(An-P[u]),pole)); r0 = np.array([0,-1,0.]); n0 = lambda d: unit(np.cross(unit(d),r0))
            a, e = H[l]-H[u], H[f]-H[l]; D[u] = fr(Kn-P[u],n)@fr(a,n0(a)).T; D[l] = fr(An-Kn,n)@fr(e,n0(e)).T; P[l], P[f] = Kn, An; D[f] = yaw@R(X,math.radians(q[4])); P[t] = P[f]+D[f]@(H[t]-H[f]); D[t] = yaw@R(X,math.radians(p["toe"][k])) if "toe" in p else D[f]; D[s.nb+4+k] = D[h]@arc(a,D[h].T@(Kn-P[u])); P[s.nb+4+k], HH[s.nb+4+k] = P[u], H[u]
        s.D, s.P, s.HH = D, P, HH; s.hips.read(D,P); return D, P
    def target(s, p):
        s.W[0] = s.W_old if s.old else s.W_new; s.solve(p); s.hips.load = dict(zip("LR",p.get("load",(.5,.5)))); s.shift = s.tug(); Q = s.sh.pose(s.D,s.P).skin(s._mush(s.skin(0))); Q = Q if s.old else s.hips.shape(Q,s.D,s.P); return Q+s.shift@s.D[s.ix["Spine2"]].T
    # ------------------------------------------------------------ standing on things
    def sole(s, c): F = s.skin(0); S = "Left" if c == "l" else "Right"; return F[s.W_new[:,[s.ix[S+"Foot"],s.ix[S+"ToeBase"]]].sum(1) > .6]
    def hand_points(s): return s.skin(2)
    def fit(s, p, seat=None):
        """Moves her until feet, knees and seat really touch: every planted foot onto its floor, and her backside onto the seat. Works for any body size."""
        p = {k:v.copy() for k, v in p.items()}; x = s.X0; K = s.K; body = s.arm < .1
        for _ in range(4):
            if seat: Q = s.target(p); b, sink = seat; m = body&(Q[:,0] > b.lo[0])&(Q[:,0] < b.hi[0])&(Q[:,1] > b.lo[1]+.03)&(Q[:,1] < b.hi[1])&(s.hips.X0[:,2] > s.H[s.ix["LeftLeg"]][2]+.12*K); p["hip"][2] += (b.hi[2]-sink-Q[m][:,2].min())/K
            s.solve(p)
            for k, c in enumerate("lr"):
                if p["plant"][k] >= 0: p[c+"f"][2] += (p["plant"][k]+.0005-s.sole(c)[:,2].min())/K
            if p["kneel"].any(): Q = s.target(p); m = (np.abs(s.X0[:,2]-s.H[s.ix["LeftLeg"]][2]) < .09*K); p["hip"][2] += (.0005-Q[m][:,2].min())/K          # the lowest point of the knee rests on the floor
        if p["rest"].any():                               # hands that rest on a thigh are lowered or lifted until they just touch it
            for _ in range(3):
                Q = s.target(p); h = s.hand_points(); th = Q[(s.leg > .6)&(s.X0[:,2] > s.H[s.ix["LeftLeg"]][2]-.05*K)]
                for k, sg in enumerate((1,-1)):
                    a = h[(h[:,0]-s.P[s.ix["Hips"]][0])*sg > 0]; a = a[::4]; b = th[(th[:,0]-s.P[s.ix["Hips"]][0])*sg > 0]; d = np.hypot(a[:,None,0]-b[None,:,0],a[:,None,1]-b[None,:,1]); top = np.where(d < .007,b[None,:,2],-9).max(1); m = top > 0
                    if p["rest"][k] and m.any(): p["lr"[k]][2] += float((top[m]+.0015-a[m][:,2]).max())/K
        return p
    # ------------------------------------------------------------ soft layer
    def start(s, p, on=None):
        super().start(p,on); q = s.sub; J = s.J; s.J = HP.SoftBody(s.X0[q],s.Ts,s.soft[q],**s.sized(q)); s.J.lobes = J.lobes; s.J.X, s.J.last, s.J.vol = J.X, J.last, J.vol; s.J.normals(); x = s.X0[q][:,0]; g = s.glute["L"][q]+s.glute["R"][q]; near = (g > .02)|((s.soft[q] < .5)&(np.abs(x) < .05*s.K)&(s.X0[q][:,1] > .03)&(s.X0[q][:,2] < s.H[s.ix["LeftUpLeg"]][2]+.08*s.K)); s.cheek = {"L":np.where(near&(x > 1e-4))[0],"R":np.where(near&(x < -1e-4))[0]}; return s
    def calves(s):
        """Her own calves and heels as capsules, for squatting and kneeling."""
        o = []; K = s.K
        for S in ("Left","Right"): l, f = s.ix[S+"Leg"], s.ix[S+"Foot"]; a, b = s.P[l], s.P[f]; o += [(a+(b-a)*.30,b,.047*K,.030*K),(b,b+s.D[f]@np.array([0,.035*K,-.030*K]),.030*K,.026*K)]
        return o
    def push(s, walls=(), arms=True):
        super().push(walls,arms); J = s.J; h = s.ix["Hips"]; c = s.P[h]+s.D[h]@(np.array([0,.06,s.H[h][2]])-s.H[h]); J.also_middle(c,s.D[h]@X,s.cheek["L"],s.cheek["R"],s.pad+.0012*s.K); J.tighten(np.clip(sum(s.glute[k][s.sub]*max(s.hips.load[k]*2-1,0) for k in "LR"),0,1)); G = np.where((s.glute["L"]+s.glute["R"])[s.sub] > .05)[0]
        for a, b, ra, rb in s.calves(): J.press_limb(a,b,ra,rb,G)
        for b in s.slabs:
            for pt, n, i in b.faces(J.points(),near=.025): J.press_wall(pt+n*s.pad,n,i)
    def skin_now(s):
        """Whatever still reaches into a bench, block, wall or the floor is flattened onto it. Firm skin only ever needs a few mm of this."""
        Q = super().skin_now(); s.flattened = 0.
        for a, b, r in s.bars:
            o, d = round_(Q,a,b); m = d < r+.5*s.pad; Q[m] += o[m]*(np.minimum(r+.5*s.pad-d[m],.025)/np.maximum(d[m],1e-9))[:,None]
        for b in s.slabs:
            for pt, n, i in b.faces(Q,.05,s.pad): d = (Q[i]-pt)@n; Q[i] += np.outer(np.maximum(s.pad-.0001-d,0),n); s.flattened = max(s.flattened,float((s.pad-d).max()))
        return Q
    def pose(s, name, settle=1.0, steps=14):
        """Settles straight into a pose, from standing."""
        s.slabs = STAGE.get(name,[]); p = s.fit(POSES[name],SEAT.get(name)); s.now = p; s.start(p); return s.settle(p,settle)
