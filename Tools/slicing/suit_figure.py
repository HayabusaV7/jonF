"""Poses the suit test body and lets gravity, her own arms, walls and the floor shape the soft parts. Plain numpy, no rig needed, so the steps can be ported to the game.
  F = Figure("suit_body.npz");  F.start(POSES["standing"]);  F.step(pose, 1/30, walls=[...]);  F.parts()  gives every part's points
A pose is a dict of numbers (see STAND), so two poses can be mixed with mix(a, b, t)."""
import json, math, os, sys, numpy as np
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path += [os.path.join(H_,"..",d) for d in ("shared","mouse","brawler")]
import jelly as JL, shoulder as SH, hands as HN
X, Y, Z = np.eye(3); unit = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-9)
def R(ax, a): k = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]],float); return np.eye(3)+math.sin(a)*k+(1-math.cos(a))*k@k
def arc(a, b): a, b = unit(a), unit(b); c = np.cross(a,b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else R(c/s,math.atan2(s,a@b))
def frame(d, pole): d = unit(d); s = unit(np.cross(d,pole)); return np.stack([d,s,np.cross(d,s)],1)
def ik(a, tgt, l1, l2, pole): v = tgt-a; d = min(np.linalg.norm(v),(l1+l2)*.9985); u = unit(v); p = unit(pole-u*(pole@u)); c = np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1); return a+u*l1*c+p*l1*math.sqrt(1-c*c), a+u*d
def quat(M):
    """Unit quaternions (w, x, y, z) of a stack of turns."""
    q = np.empty((len(M),4))
    for i, m in enumerate(M): K = np.array([[m[0,0]-m[1,1]-m[2,2],0,0,0],[m[0,1]+m[1,0],m[1,1]-m[0,0]-m[2,2],0,0],[m[0,2]+m[2,0],m[1,2]+m[2,1],m[2,2]-m[0,0]-m[1,1],0],[m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],m[0,0]+m[1,1]+m[2,2]]])/3; w, V = np.linalg.eigh(K); v = V[:,-1]; q[i] = [v[3],*v[:3]]
    return q
def qmul(a, b): w, x, y, z = np.moveaxis(a,-1,0); W, X_, Y_, Z_ = np.moveaxis(b,-1,0); return np.stack([w*W-x*X_-y*Y_-z*Z_,w*X_+x*W+y*Z_-z*Y_,w*Y_-x*Z_+y*W+z*X_,w*Z_+x*Y_-y*X_+z*W],-1)
# ---------------------------------------------------------------- poses. Meters for a 1.57 m woman, Z up, facing -Y, her left is +X. Angles in degrees
#   hip: shift x, y, z.  turn: whole body pitch (+ leans forward), turn (+ to her left), tilt.  spine, head: pitch, turn, tilt on top of that.
#   l/r: wrist target, elbow direction, hand direction, palm direction, finger curl, all in the chest's frame with x counted outward. lw/rw: 1 = target, hand and palm are in the world instead
#   lf/rf: ankle x, y, z (x outward), toe-out, foot pitch.  knee: which way the knees point
ARM_DOWN = [.225,.015,.835, .5,1,.0, .10,-.12,-1, -1,.15,-.1, 20]; FOOT = [.105,.012,.0785, 6,0]
STAND = dict(hip=[0,0,-.004],turn=[0,0,0],spine=[0,0,0],head=[0,0,0],l=ARM_DOWN,r=ARM_DOWN,lw=[0],rw=[0],lf=FOOT,rf=FOOT,knee=[0,-1,0])
def make(**k): return {a:np.array(k.get(a,b),float) for a, b in STAND.items()}
side = lambda x, y, z, e, h, p, c: [x,y,z,*e,*h,*p,c]
POSES = {
 "standing": make(hip=[.012,0,-.005],turn=[0,0,-1.5],spine=[0,0,2.5],head=[2,0,-1],rf=[.120,-.020,.0785,14,0]),
 "crossed":  make(hip=[.010,0,-.005],spine=[-3,0,0],head=[4,0,0],l=side(-.010,-.114,1.056,(.8,.05,-.65),(-1,0,-.34),(0,1,-.10),4),r=side(.010,-.160,1.060,(.8,.05,-.65),(-1,.12,-.32),(0,1,-.05),9)),
 "overhead": make(spine=[-4,0,0],head=[-3,0,0],l=side(.085,.010,1.665,(1,.15,-.1),(-.22,-.05,1),(-.5,-1,0),14),r=side(.085,.010,1.665,(1,.15,-.1),(-.22,-.05,1),(-.5,-1,0),14)),
 "leaning":  make(hip=[0,.150,-.085],turn=[42,0,0],spine=[14,0,0],head=[-34,0,0],lf=[.115,.012,.0785,8,0],rf=[.115,.012,.0785,8,0],l=side(.150,-.080,.560,(1,.55,.1),(-.15,-.45,-1),(-.25,1,-.3),26),r=side(.150,-.080,.560,(1,.55,.1),(-.15,-.45,-1),(-.25,1,-.3),26),lw=[1],rw=[1]),
 "lying":    make(hip=[0,0,-.752],turn=[-97,0,0],spine=[7,0,0],head=[7,0,0],lf=[.080,-.728,.054,6,-66],rf=[.080,-.728,.054,6,-66],knee=[0,-.2,1],l=side(.270,.030,.040,(1,.2,.35),(.10,-1,.02),(0,0,-1),10),r=side(.270,.030,.040,(1,.2,.35),(.10,-1,.02),(0,0,-1),10),lw=[1],rw=[1]),
 "back":     make(spine=[-6,0,0],head=[3,0,0],l=side(.150,.215,.965,(.35,1,.2),(-.15,-.05,-1),(-1,.1,0),20),r=side(.150,.215,.965,(.35,1,.2),(-.15,-.05,-1),(-1,.1,0),20)),
 "turned":   make(hip=[.022,0,-.006],turn=[0,0,-4],spine=[-2,22,6],head=[2,50,-2],rf=[.120,-.045,.0785,16,0])}
VIA = {"crossed":make(l=side(.06,-.24,.93,(.8,0,-.7),(-1,0,.10),(0,1,-.15),25),r=side(.06,-.29,.95,(.8,0,-.7),(-1,0,.22),(0,1,-.2),28))}         # hands come round the front first, not through the chest
def mix(a, b, t): return {k:a[k]*(1-t)+b[k]*t for k in a}
class Figure:
    def __init__(s, npz, tune=None, **extra):
        D = np.load(npz); s.M = json.loads(bytes(D["meta"]).decode()); s.names = [b[0] for b in s.M["bones"]]; s.ix = {n:i for i, n in enumerate(s.names)}; s.par = [s.ix[b[1]] if b[1] else -1 for b in s.M["bones"]]; s.H = np.array([b[2] for b in s.M["bones"]],float); s.T = np.array([b[3] for b in s.M["bones"]],float); n = s.nb = len(s.names)
        s.V, s.F, s.W, s.pn = [], [], [], [p["name"] for p in s.M["parts"]]; s.K = s.H[s.ix["Neck"]][2]/1.2905
        for i in range(len(s.pn)):                                # two helper bones per arm spread a twist along the limb, so shoulders and wrists never wring like a towel
            v = D[f"{i}_v"].astype(float); W = np.zeros((len(v),n+4)); np.add.at(W,(np.arange(len(v))[:,None],D[f"{i}_wi"]),D[f"{i}_ww"].astype(float)); W /= W.sum(1,keepdims=True)
            for S in ("Left","Right"):                                  # the game's own forearm helpers go back into the forearm, this script spreads the turn by itself
                for h in (1,2):
                    if f"{S}ForeArmTwist{h}" in s.ix: q = s.ix[f"{S}ForeArmTwist{h}"]; W[:,s.ix[S+"ForeArm"]] += W[:,q]; W[:,q] = 0
            for k, S in enumerate(("Left","Right")):
                for h, (bn, sw) in enumerate(((S+"Arm",1),(S+"ForeArm",0))): b = s.ix[bn]; ax = s.T[b]-s.H[b]; t = np.clip((v-s.H[b])@ax/(ax@ax),0,1); t = t*t*(3-2*t); q = 1-t if sw else t; W[:,n+2*k+h] = W[:,b]*q; W[:,b] *= 1-q
            for S in ("L","R"): W[:,s.ix["Spine2"]] += W[:,s.ix["Jiggle_Bust_"+S]]; W[:,s.ix["Hips"]] += W[:,s.ix["Jiggle_Glute_"+S]]
            if i == 0: W0 = W.copy()
            for S in ("Bust_L","Bust_R","Glute_L","Glute_R"): W[:,s.ix["Jiggle_"+S]] = 0
            s.V.append(v); s.F.append(D[f"{i}_t"].astype(int)); s.W.append(W)
        s.bind = [D["bind_"+k] for k in "abto"]; s.bind[2] = s.bind[2][:,None].astype(float); s.bind[3] = s.bind[3][:,None].astype(float); s.hidden = D["hidden"]; s.X0 = s.V[0]; T = s.F[0]
        J = np.zeros((len(s.X0),n)); np.add.at(J,(np.arange(len(J))[:,None],D["0_wi"]),D["0_ww"]); g = lambda k: J[:,s.ix[k]]; s.soft = JL.human_softness(J,s.names); s.arm = s.W[0][:,[i for i, b in enumerate(s.names) if "Arm" in b or "Hand" in b]+list(range(n,n+4))].sum(1); s.leg = s.W[0][:,[i for i, b in enumerate(s.names) if "Leg" in b or "Foot" in b]].sum(1)
        s.tune = dict(tune or JL.LOOSE,**extra); s.big = JL.body_size(J,s.names,s.M.get("shape")); s.J = s.net = JL.Jelly(s.X0,T,s.soft,**s.tune); s.bust = {k:np.clip(g("Jiggle_Bust_"+k)/.80,0,1) for k in "LR"}; s.glute = {k:np.clip(g("Jiggle_Glute_"+k)/.55,0,1) for k in "LR"}; s.chest = s.bust["L"]+s.bust["R"]; near = (s.soft > .01).astype(float)
        for _ in range(8): near = np.maximum(near,s.J.mean(near[:,None])[:,0] > 1e-9)
        s.sub = np.where(near > 0)[0]; ren = np.full(len(near),-1); ren[s.sub] = np.arange(len(s.sub)); T_ = ren[s.F[0]]; s.Ts = T_[(T_ >= 0).all(1)]; s.trunk = np.where((s.arm[s.sub] < .15)&(s.X0[s.sub][:,2] > .60*s.K))[0]            # the soft layer runs on the soft skin plus 8 rings around it. The rest is pure skeleton
        s._mush0(); s.hand = {S:HN.Hand(s.ix,s.H,s.T,S) for S in ("Left","Right")}; s.sh = SH.Shoulders(s.names,s.H,s.T,s.X0,J,T)
    # ------------------------------------------------------------ joints keep their shape: smooth the bent skin, then put the fine shape back on top
    def _smooth(s, p, k=8):
        for _ in range(k): p = .4*p+.6*s.net.mean(p)
        return p
    def _tri(s, B):
        T = s.F[0]; a, b, c = (B[T[:,i]] for i in range(3)); f = np.cross(b-a,c-a); N = np.stack([sum(np.bincount(T[:,i],f[:,k],len(B)) for i in range(3)) for k in range(3)],1); N /= np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); t = B[s.nb1]-B; t -= N*(t*N).sum(1,keepdims=True); t /= np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); return np.stack([t,np.cross(N,t),N],2)
    def _mush0(s): s.nb1 = np.zeros(len(s.X0),int); s.nb1[s.net.a] = s.net.b; B = s._smooth(s.X0); s.fine = np.einsum("nji,nj->ni",s._tri(B),s.X0-B)
    def _mush(s, p): B = s._smooth(p); return B+np.einsum("nij,nj->ni",s._tri(B),s.fine)
    # ------------------------------------------------------------ skeleton
    def solve(s, p):
        n, H, T, K, ix = s.nb, s.H, s.T, s.K, s.ix; D = np.zeros((n+4,3,3)); P = np.zeros((n+4,3)); HH = np.concatenate([H,np.zeros((4,3))]); st = {}; rad = np.radians
        a, b, c = rad(p["turn"]); Dh = R(Z,b)@R(X,a)@R(Y,c); sp, st_, sl = rad(p["spine"]); hp, ht, hl = rad(p["head"]); part = lambda k, f: R(Z,st_*k)@R(X,sp*f)@R(Y,sl*k); s.info = {}
        loc = {"Spine":part(.30,.36),"Spine1":part(.35,.36),"Spine2":part(.35,.28),"Neck":R(Z,ht*.45)@R(X,hp*.45)@R(Y,hl*.45),"Head":R(Z,ht*.55)@R(X,hp*.55)@R(Y,hl*.55)}
        for i, bn in enumerate(s.names):
            q = s.par[i]
            if q < 0: P[i] = H[i]+p["hip"]*K; D[i] = Dh; continue
            P[i] = P[q]+D[q]@(H[i]-H[q]); D[i] = D[q]@loc.get(bn,np.eye(3))
            for sg, S, h in ((1,"Left","l"),(-1,"Right","r")):
                m = np.array([sg,1,1.])
                if bn == S+"UpLeg":
                    kn, an = ix[S+"Leg"], ix[S+"Foot"]; f = p[h+"f"]; pole = R(Z,sg*rad(f[3])+.6*b)@p["knee"]; Kn, An = ik(P[i],f[:3]*m*[K,K,1 if K < 1.02 else H[an][2]/.0785],np.linalg.norm(H[kn]-H[i]),np.linalg.norm(H[an]-H[kn]),pole); r0 = np.array([0,-1,0.]); D[i] = frame(Kn-P[i],pole)@frame(H[kn]-H[i],r0).T; st[S+"Leg"] = frame(An-Kn,pole)@frame(H[an]-H[kn],r0).T; st[S+"Foot"] = R(Z,sg*rad(f[3]))@R(X,rad(f[4]))
                elif bn == S+"Shoulder":
                    c_ = ix["Spine2"]; A, E, W_ = ix[S+"Arm"], ix[S+"ForeArm"], ix[S+"Hand"]; q_ = p[h]; w = float(p[h+"w"][0]); l1, l2 = np.linalg.norm(H[E]-H[A]), np.linalg.norm(H[W_]-H[E]); C = D[c_]; pole = C@(q_[3:6]*m)
                    tg = (P[c_]+C@(q_[:3]*m*K-H[c_]))*(1-w)+q_[:3]*m*K*w; turn = lambda v: (C@(v*m))*(1-w)+(v*m)*w; hd, pa = unit(turn(q_[6:9])), turn(q_[9:12]); A0 = P[c_]+C@(H[A]-H[c_]); el, wr = ik(A0,tg,l1,l2,pole); u = C.T@unit(el-A0)*m                       # upper arm direction seen from the chest
                    D[i] = C@SH.collar(u,sg,True); s.info[S] = u; A1 = P[i]+D[i]@(H[A]-H[i]); el, wr = ik(A1,tg,l1,l2,pole); r0 = np.array([sg*.3,1.,0.]); up0 = H[E]-H[A]
                    Da = frame(el-A1,pole)@frame(up0,r0).T; swing = arc(D[i]@up0,el-A1)@D[i]; Df = arc(Da@(H[W_]-H[E]),wr-el)@Da; al = unit(T[W_]-H[W_]); th = unit(H[ix[S+"HandIndex1"]]-H[ix[S+"HandPinky1"]]); pn = unit(np.cross(al,th)*sg); st["pn"+S] = pn; Dw = frame(hd,pa)@frame(al,pn).T
                    ax = unit(wr-el); Q = Dw@Df.T; q4 = quat(Q[None])[0]; tw = 2*math.atan2(q4[1:]@ax,q4[0]); tw = (tw+math.pi)%(2*math.pi)-math.pi; st.update({S+"Arm":Da,S+"ForeArm":Df,S+"Hand":Dw}); k = 0 if sg > 0 else 2; D[n+k], P[n+k], HH[n+k] = swing, A1, H[A]; D[n+k+1], P[n+k+1], HH[n+k+1] = R(ax,tw*.9)@Df, el, H[E]; s.info[S+"twist"] = math.degrees(tw)
                elif bn in (S+"Leg",S+"Foot",S+"Arm",S+"ForeArm",S+"Hand"): D[i] = st[bn]
                elif bn.startswith(S+"Hand"):
                    al = unit(T[ix[S+"Hand"]]-H[ix[S+"Hand"]]); D[i] = D[q]@s.hand[S].finger(bn,rad(p[h][12]))
        s.D, s.P, s.HH = D, P, HH; return D, P
    def skin(s, i):
        """Dual quaternion skinning, so bent elbows and raised shoulders do not collapse."""
        if not hasattr(s,"_dq") or s._dq[0] is not s.D: r = quat(s.D); t = s.P-np.einsum("nij,nj->ni",s.D,s.HH); s._dq = (s.D,r,.5*qmul(np.concatenate([np.zeros((len(t),1)),t],1),r))
        _, r, d = s._dq; W = s.W[i]; top = W.argmax(1); sg = np.where(r[top]@r.T < 0,-1.,1.); w = W*sg; q = w@r; e = w@d; l = np.linalg.norm(q,axis=1,keepdims=True); q /= l; e /= l; v = s.V[i]; w0, x = q[:,:1], q[:,1:]; p = v+2*np.cross(x,np.cross(x,v)+w0*v); return p+2*(w0*e[:,1:]-e[:,:1]*x+np.cross(x,e[:,1:]))
    def tug(s):
        """The skin over the chest is tied to the arms: arms up lifts and flattens it, arms back opens it, arms across pulls it in. Offsets in the chest's own frame."""
        o = np.zeros_like(s.X0); x, y, z = s.X0.T; bx, by, bz, size = s.M["bust"]; front = -bz; depth = np.clip(front+.035-y,0,.2)
        for sg, S, k in ((1,"Left","L"),(-1,"Right","R")):
            u = s.info[S]; up = float(np.clip((u[2]+.35)/1.25,0,1)); up = up*up*(3-2*up); back = float(np.clip((u[1]-.10)/.60,0,1)); cross = float(np.clip((-u[1]-.25)/.7,0,1)); w = s.bust[k]**.8; high = np.clip((z-by)/(.07*size)+.5,0,1)
            o[:,2] += w*up*.026*size*(1-.25*high); o[:,1] += w*up*(.20*depth+.10*depth*high); o[:,0] += sg*w*(back*.013-cross*.004+up*.003)*size; o[:,1] += w*back*.05*depth
        return o
    def target(s, p): s.solve(p); s.shift = s.tug(); return s.sh.pose(s.D,s.P).skin(s._mush(s.skin(0)))+s.shift@s.D[s.ix["Spine2"]].T
    # ------------------------------------------------------------ soft layer
    def limbs(s):
        """Her arms as tapered capsules: upper arm, forearm, hand. The first part of the upper arm is left out, that is her armpit."""
        o = []; k = s.M["shape"]["arms"]; K = s.K; pad = .0035                                          # pad: the suit
        for S in ("Left","Right"): A, E, W = (s.P[s.ix[S+q]] for q in ("Arm","ForeArm","Hand")); h = s.D[s.ix[S+"Hand"]]; al = s.T[s.ix[S+"Hand"]]-s.H[s.ix[S+"Hand"]]; ac = h@unit(s.H[s.ix[S+"HandIndex1"]]-s.H[s.ix[S+"HandPinky1"]])*.017*K; tip = h@al*1.75; o += [(A+(E-A)*.35,E,.0285*K*k+pad,.0215*K*k+pad),(E,W,.0228*K*k+pad,.0150*K*k+pad),(W+ac,W+ac+tip,.0150*K+pad,.0125*K+pad),(W-ac,W-ac+tip,.0150*K+pad,.0125*K+pad)]
        return o
    def push(s, walls=(), arms=True):
        J = s.J; c, h = s.ix["Spine2"], s.ix["Hips"]; J.gravity([s.D[c],s.D[c],s.D[h],s.D[h]]) if s.on["gravity"] else J.gravity(None)
        if arms and s.on["arms"]:
            for a, b, ra, rb in s.limbs(): J.press_limb(a,b,ra,rb,s.trunk)
        for p, n in walls: J.press_wall(np.asarray(p,float)+np.asarray(n)*.0035,n)
        n = s.D[c]@X; J.middle(s.P[c]+s.D[c]@(np.array([0,0,s.H[c][2]])-s.H[c]),n,s.side["L"],s.side["R"],.0036)
    def sized(s, q): return dict(s.tune,size=s.big[q]) if "size" in s.tune else s.tune                # bigger parts wobble slower
    def start(s, p, on=None):
        s.on = dict(gravity=True,arms=True,**{}); s.on.update(on or {}); q = s.sub; x = s.X0[q][:,0]; ch = s.chest[q]; s.side = {"L":np.where((ch > .02)&(x > 0))[0],"R":np.where((ch > .02)&(x < 0))[0]}
        s.J = J = JL.Jelly(s.X0[q],s.Ts,s.soft[q],**s.sized(q)); bx, by, bz, _ = s.M["bust"]; gl = (s.T-s.H)[s.ix["Jiggle_Glute_L"]]
        for sg, k in ((1,"L"),(-1,"R")): J.lobe(s.bust[k][q],np.array([sg*bx,-bz+.035,by]),-Y,sg*X)
        for sg, k in ((1,"L"),(-1,"R")): J.lobe(s.glute[k][q]*.5,np.array([sg*s.H[s.ix["Jiggle_Glute_L"]][0],.050,.50*s.H[s.ix["Neck"]][2]/.822]),Y,sg*X)
        s.Xs = s.target(p); J.X = s.Xs[q]; J.last = J.X.copy(); J.normals(); J.keep_volume([s.bust["L"][q],s.bust["R"][q],s.glute["L"][q],s.glute["R"][q]]); return s
    def step(s, p, dt=1/30, walls=(), sub=10): s.Xs = s.target(p); s.push(walls); s.J.step(s.Xs[s.sub],dt,sub); return s
    def settle(s, p, t=1.6, walls=()):
        for _ in range(int(t*30)): s.step(p,walls=walls)
        return s
    def run(s, name, settle=1.6, on=None):
        """From relaxed standing into a pose, then time to settle."""
        a, b = POSES["standing"], POSES[name]; way = [a]+([VIA[name]] if name in VIA else [])+[b]; s.start(a,on); fl = [((0,0,0),Z)] if name == "lying" else []; e = lambda t: t*t*(3-2*t)
        for q, r in zip(way,way[1:]):
            for i in range(24): s.step(mix(q,r,e((i+1)/24)),walls=fl if i > 20 else [])
        return s.settle(b,settle,fl)
    def skin_now(s): Q = s.Xs.copy(); Q[s.sub] += s.J.u; return Q
    def parts(s):
        """Points of every part: skin, suit, hands, head, ears."""
        Q = s.skin_now(); N = s._tri(Q)[:,:,2]; a, b, t, o = s.bind; n = N[a]*(1-t)+N[b]*t; n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); return [Q,Q[a]*(1-t)+Q[b]*t+n*o]+[s.skin(i) for i in range(2,len(s.V))]
    def moved(s): m = np.linalg.norm(s.J.u,axis=1)*1000; return dict(soft=float(m[s.J.soft > .5].max()),firm=float(m[s.J.soft < .05].max()))
    def through(s):
        """Counts arm and hand points that ended up inside the body, and how deep the worst one is in mm. Points near the armpit are left out."""
        import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
        Q = s.skin_now(); T = s.F[0]; t = T[(s.arm[T] < .02).all(1)]; B = BVHTree.FromPolygons(Q.tolist(),t.tolist()); far = {}; u = [(s.V[0][:,None]-s.H[s.ix[k+"Arm"]])[:,0]@(lambda d: d/(d@d))(s.H[s.ix[k+"ForeArm"]]-s.H[s.ix[k+"Arm"]]) for k in ("Left","Right")]; pts = np.concatenate([Q[(s.arm > .98)&(np.where(s.X0[:,0] > 0,u[0],u[1]) > .40)],s.skin(2)]); n = 0; deep = 0.
        for p in pts:
            c, nr, _, d = B.find_nearest(Vector(p),.05)
            if c is not None and (Vector(p)-c).dot(nr) < 0 and d > .0005: n += 1; s.worst = p if d > deep else getattr(s,'worst',p); deep = max(deep,d)
        return n, round(deep*1000,1)
    def volume(s):
        """How much each side of the chest changed in volume, in percent of itself."""
        T = s.F[0]; vol = lambda p, m: float(np.einsum("ij,ij->i",p[T[m][:,0]]-p.mean(0),np.cross(p[T[m][:,1]]-p.mean(0),p[T[m][:,2]]-p.mean(0))).sum()/6); r = s.M["bust"][3]; o = []
        for k in "LR": m = (s.bust[k][T] > .02).any(1); d = vol(s.skin_now(),m)-vol(s.Xs,m); o.append(100*d/(4.19*(.0735*r*1.0)*(.0730*r)*(.0740*r)*.55*s.K**3))
        return o
