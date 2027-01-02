"""The skeleton of a finished character, posed with the same numbers as the floor poses, and turned into keys for a game clip. Plain numpy, no Blender, so a clip takes seconds.
  A = Actor("brawler");  A.solve(pose)          turns and places of every bone. pose: see make(), meters for a 1.57 m woman, she faces -Y, her left is +X
  A.run(act, seconds)                           plays pose numbers over time, with hair, ears and tail on their springs, and returns frames for export_clips.py and preview.py
The chest and backside stay at rest here: the game moves them live."""
import os, sys, math, json, types, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE,".."); sys.path[:0] = [os.path.join(TOOLS,d) for d in ("shared","brawler","mouse","slicing")]
try: import bpy
except ImportError: sys.modules.setdefault("bpy",types.ModuleType("bpy"))
import hands as HN, shoulder as SH, brawler_motion as mm
X, Y, Z = np.eye(3); FPS = 30; rad = np.radians
unit = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-9); R = HN.turn; arc = HN.arc
fr = lambda d, n: (lambda e, q: np.stack([e,q,np.cross(e,q)],1))(unit(d),unit(n-unit(d)*(n@unit(d))))
def ik(a, tgt, l1, l2, pole): v = tgt-a; d = min(max(np.linalg.norm(v),abs(l1-l2)*1.02),(l1+l2)*.9985); u = unit(v); p = unit(pole-u*(pole@u)); c = np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1); return a+u*l1*c+p*l1*math.sqrt(1-c*c), a+u*d
# ---------------------------------------------------------------- a pose
#   hip: shift x, y, z.  turn: body pitch (+ leans forward), yaw (+ to her left), tilt.  spine, head: the same on top.  breath: 0 to 1
#   l/r: wrist, elbow direction, hand direction, palm direction (x counted outward), finger curl in degrees, in the chest's frame. lw/rw 1: in the room instead, -1: in the head's frame (a hand on her face)
#   lf/rf: ankle x, y, z (x outward), toe-out, foot pitch. toe: pitch of the toes, left, right. froll: both feet tipped to her left, in degrees. knee: where knees point, lk/rk added per leg
side = lambda x, y, z, e, h, p, c: [x,y,z,*e,*h,*p,c]
HANG = lambda f=0., o=.300, c=22, b=.25: side(o-max(f,0)*.25,-.050-f,.905+abs(f)*.10+max(f,0)*b,(.6,.9,-.1),(.03-max(f,0)*.5,-.20-f*.9,-1),(-1,.25,0),c)          # an arm at her side, swung f meters to the front
BASE = dict(hip=[0,0,-.006],turn=[0,0,0],spine=[0,0,0],head=[0,0,0],l=HANG(),r=HANG(),lw=[0],rw=[0],lf=[.105,.012,.0785,7,0],rf=[.105,.012,.0785,7,0],toe=[0,0],knee=[0,-1,0],lk=[0,0,0],rk=[0,0,0],froll=[0,0],tail=[0,0],wag=[.10],breath=[0])
def make(base=None, **k): b = {a:np.array(v,float) for a, v in (base or BASE).items()}; b.update({a:np.array(v,float).ravel() for a, v in k.items()}); return b
def mix(a, b, t): return {k:a[k]*(1-t)+b[k]*t for k in a}
CALM = {"Pony":(1.9,.42,.30),"Back":(1.9,.42,.35),"Side":(2.2,.42,.34),"Tail":(1.5,.42,.42),"Hang":(1.7,.40,.40)}
class Actor:
    def __init__(s, who):
        s.path = who if who.endswith(".npz") else next((p for p in (os.path.join(d,who+".npz") for d in (os.environ.get("JONF_MODELS",""),os.path.join(TOOLS,who),os.path.join(TOOLS,"..","Animations","Models"),os.path.join(os.environ.get("JONF_ANIM",""),"Models")) if d) if os.path.exists(p)),os.path.join(TOOLS,who,who+".npz")); D = s.D0 = dict(np.load(s.path)); s.M = json.loads(bytes(D["meta"]).decode()); s.name = s.M["name"]; B = s.M["bones"]; s.names = [b[0] for b in B]; s.ix = {n:i for i, n in enumerate(s.names)}; s.par = [s.ix[b[1]] if b[1] else -1 for b in B]; s.H, s.T = (np.array([b[k] for b in B],float) for k in (2,3)); s.n = len(B); H, ix = s.H, s.ix; s.K = H[ix["Neck"]][2]/1.2905; s.hand = {S:HN.Hand(ix,H,s.T,S) for S in ("Left","Right")}; s.ankle = H[ix["LeftFoot"]][2]/.0785; s.step = s.K/s.ankle if s.ankle > 1.35*s.K else 1.          # step: in heels the ankle starts higher, but a lifted foot does not go up further than in flat shoes
        s.kids = [(i,next(k for k in mm.SPRING if n.startswith("Jiggle_"+k))) for i, n in enumerate(s.names) if n.startswith("Jiggle_") and not any(k in n for k in ("Bust","Glute"))]; K = s.K; zs = H[ix["LeftArm"]][2]; s.block = [("Spine2",(a*K,.010*K,zs-.045*K),.118*K) for a in (-.075,.075)]+[("Spine1",(a*K,.012*K,zs-.17*K),.125*K) for a in (-.04,.04)]+[("Head",(0,.012,1.462*K),.112*K),("Neck",(0,.020,1.300*K),.062*K)]
        for S in ("Left","Right"): a, e = H[ix[S+"Arm"]], H[ix[S+"ForeArm"]]; s.block += [(S+"Shoulder",tuple(a*.72+np.array([0,.012,a[2]*.28-.012])),.074*K)]+[(S+"Arm",tuple(a+(e-a)*q),.064*K) for q in (.05,.35,.7)]
        s.spr = {}; s.time = 0.; s.own = mm.OWN_SPRING.get(s.name,{})
        s.parts = [p["name"] for p in s.M["parts"]]
    # ------------------------------------------------------------ bones
    def solve(s, p):
        H, T, K, ix, n = s.H, s.T, s.K, s.ix, s.n; D = np.zeros((n,3,3)); P = np.zeros((n,3)); st = {}; a, b, c = rad(p["turn"]); Dh = R(Z,b)@R(X,a)@R(Y,c); sp, sy, sl = rad(p["spine"]); hp, hy, hl = rad(p["head"]); br = float(p["breath"][0]); part = lambda k, f, x=0.: R(Z,sy*k)@R(X,sp*f+x)@R(Y,sl*k); s.reach = {}
        loc = {"Spine":part(.30,.36),"Spine1":part(.35,.36,-.020*br),"Spine2":part(.35,.28,-.022*br),"Neck":R(Z,hy*.45)@R(X,hp*.45+.03*br)@R(Y,hl*.45),"Head":R(Z,hy*.55)@R(X,hp*.55)@R(Y,hl*.55)}; az = np.array([K,K,s.ankle])
        for i, bn in enumerate(s.names):
            q = s.par[i]
            if q < 0: P[i] = H[i]+p["hip"]*K; D[i] = Dh; continue
            P[i] = P[q]+D[q]@(H[i]-H[q]); D[i] = D[q]@loc.get(bn,np.eye(3))
            for sg, S, h, k in ((1,"Left","l",0),(-1,"Right","r",1)):
                m = np.array([sg,1,1.])
                if bn == S+"UpLeg":                       # the knee is a true hinge: thigh and shin bend in one plane
                    l, f = ix[S+"Leg"], ix[S+"Foot"]; F = p[h+"f"] if s.step == 1 else s.heeled(p[h+"f"]); yaw = R(Z,sg*rad(F[3])); pole = R(Z,.8*sg*rad(F[3])+.6*b)@(p["knee"]+p[h+"k"]*m); tg = F[:3]*m*az; l1, l2 = np.linalg.norm(H[l]-H[i]), np.linalg.norm(H[f]-H[l]); s.reach[h] = np.linalg.norm(tg-P[i])/(l1+l2); Kn, An = ik(P[i],tg,l1,l2,pole); N = unit(np.cross(unit(An-P[i]),pole)); n0 = lambda d: unit(np.cross(unit(d),-Y)); A_, E_ = H[l]-H[i], H[f]-H[l]
                    D[i] = fr(Kn-P[i],N)@fr(A_,n0(A_)).T; st[S+"Leg"] = fr(An-Kn,N)@fr(E_,n0(E_)).T; roll = R(Y,rad(p["froll"][k])); st[S+"Foot"] = roll@yaw@R(X,rad(F[4])); st[S+"ToeBase"] = roll@yaw@R(X,rad(p["toe"][k]))
                elif bn == S+"Shoulder":
                    c_ = ix["Spine2"]; A, E, W = ix[S+"Arm"], ix[S+"ForeArm"], ix[S+"Hand"]; q_ = p[h]; w = float(p[h+"w"][0]); hd_ = w < 0; w = abs(w); hh = ix["Head"]; C2 = s.look_at(D,P,loc,c_) if hd_ else None; l1, l2 = np.linalg.norm(H[E]-H[A]), np.linalg.norm(H[W]-H[E]); C = D[c_]; way = lambda v: (C@(v*m))*(1-w)+((C2[0]@(v*m)) if hd_ else v*m)*w; pole = C@(unit(q_[3:6])*m); tg = (P[c_]+C@(q_[:3]*m*K-H[c_]))*(1-w)+((C2[1]+C2[0]@(q_[:3]*m*K-H[hh])) if hd_ else q_[:3]*m*K)*w; tg = tg+(p["nudge"][k] if "nudge" in p else 0); A0 = P[c_]+C@(H[A]-H[c_]); el, wr = ik(A0,tg,l1,l2,pole); D[i] = C@SH.collar(C.T@unit(el-A0)*m,sg,True); A1 = P[i]+D[i]@(H[A]-H[i]); el, wr = ik(A1,tg,l1,l2,pole); up = H[E]-H[A]; fm = lambda d, u: HN.frame(d,u)
                    u_ = unit(wr-A1); d_ = unit(el-A1); p_ = unit(pole-u_*(pole@u_)); pl = p_*(d_@u_)-u_*(d_@p_); Da = fm(el-A1,pl)@fm(up,np.array([sg*.3,1.,0.])).T; Df = arc(Da@(H[W]-H[E]),wr-el)@Da; Dw, tw, ask = s.hand[S].aim(Df,way(unit(q_[6:9])),way(unit(q_[9:12]))); st.update({S+"Arm":Da,S+"ForeArm":Df,S+"Hand":Dw,S+"ForeArmTwist1":s.hand[S].twist(Df,tw,1),S+"ForeArmTwist2":s.hand[S].twist(Df,tw,2)}); s.reach[h+"a"] = np.linalg.norm(tg-A1)/(l1+l2); s.ask = dict(getattr(s,"ask",{}),**{h:ask})
                elif bn in st: D[i] = st[bn]
                elif bn.startswith(S+"Hand"): D[i] = D[q]@s.hand[S].finger(bn,rad(p[h][12]))
        s.D, s.P = D, P; return D, P
    def heeled(s, F): F = np.array(F,float); F[2] = .0785+(F[2]-.0785)*s.step; return F
    def pose_z(s, z):
        """The number in a pose that puts the ankle z meters over the floor."""
        return z/s.ankle if s.step == 1 else .0785+(z/s.ankle-.0785)/s.step
    def look_at(s, D, P, loc, c):
        """Where the head will be: the arms come before it in the list of bones."""
        n, h = s.ix["Neck"], s.ix["Head"]; Dn = D[c]@loc["Neck"]; Pn = P[c]+D[c]@(s.H[n]-s.H[c]); return Dn@loc["Head"], Pn+Dn@(s.H[h]-s.H[n])
    def springs(s, p, dt, sub=8):
        D, P, H, T, ix = s.D, s.P, s.H, s.T, s.ix; lift, swing = rad(p["tail"]); bl = [(P[ix[b]]+D[ix[b]]@(np.array(c)-H[ix[b]]),np.array(c),r) for b, c, r in s.block]
        for i, kind in s.kids:
            q_ = s.par[i]; P[i] = P[q_]+D[q_]@(H[i]-H[q_]); base = D[q_]; n = s.names[i]
            if n == "Jiggle_Tail_1": base = base@R(Z,-swing)@R(X,lift)
            if n == "Jiggle_Tail_4": base = base@R(X,-.85*lift)
            if kind == "Tail": base = base@R(Z,float(p["wag"][0])*math.sin(s.time*2*math.pi*.45-.7*int(n[-1])))
            L = np.linalg.norm(T[i]-H[i]); rest = base@(T[i]-H[i]); tgt = P[i]+rest; hz, ze, lim = CALM.get(kind) or s.own.get(kind) or mm.SPRING[kind]; lim = min(lim,s.own[kind][2]) if kind in s.own else lim; al = .80 if kind in CALM else .35; w = 2*math.pi*hz; q, v, last = s.spr.setdefault(i,[tgt.copy(),np.zeros(3),tgt.copy()]); tv = (tgt-last)/dt; h = dt/sub
            for k in range(sub): now = last+(tgt-last)*(k+1)/sub; v = v-(w*w*(q-now)+2*ze*w*(v-tv*al))*h; q = q+v*h
            r = q-P[i]; a = math.acos(np.clip(unit(r)@unit(rest),-1,1))
            if a > lim: r = R(unit(np.cross(rest,r)),lim)@rest; v = v*.6
            q = P[i]+unit(r)*L; rd = {"Tail":.034,"Pony":.050}.get(kind,.012)*s.K
            for _ in range(4):
                hit = False
                if kind in ("Pony","Back","Side"):
                    for c, c0, r_ in bl:
                        o = q-c; l = np.linalg.norm(o); rr = min(r_,np.linalg.norm(T[i]-c0)*.98)
                        if l < rr: q = c+o*rr/max(l,1e-6); hit = True
                if q[2] < rd: q = q*[1,1,0]+[0,0,rd]; hit = True
                q = P[i]+unit(q-P[i])*L
                if not hit: break
            s.spr[i] = [q,v,tgt.copy()]; D[i] = arc(rest,q-P[i])@base
        for i in range(s.n):
            if "Bust" in s.names[i] or "Glute" in s.names[i]: q = s.par[i]; P[i] = P[q]+D[q]@(H[i]-H[q]); D[i] = D[q]
    def run(s, act, seconds, loop=False, fix=None):
        """Frames of (turns, places). act(t): the pose at t seconds. loop: the last frame equals the first, and the springs have settled into it."""
        n = round(seconds*FPS); s.spr = {}; out = []; s.time = 0.; warm = n*(1+(60+n-1)//n) if loop else 24
        for f in range(-warm,n+1):
            t = f%n/FPS if loop else max(f,0)/FPS; p = act(t); p = fix(s,p) if fix else p; s.time = t if loop else f/FPS; s.solve(p); s.springs(p,1/FPS)
            if f >= 0: out.append((s.D.copy(),s.P.copy()))
        return out
    def local(s, D, P):
        """Turn of every bone in its parent, and the shift of the hips: what a clip stores."""
        q = np.array([D[i] if p < 0 else D[p].T@D[i] for i, p in enumerate(s.par)]); return q, P[0]-s.H[0]
    def world(s, q, h):
        D, P = np.zeros((s.n,3,3)), np.zeros((s.n,3))
        for i, p in enumerate(s.par): D[i], P[i] = (q[i],s.H[i]+h) if p < 0 else (D[p]@q[i],P[p]+D[p]@(s.H[i]-s.H[p]))
        return D, P
    # ------------------------------------------------------------ her surface, plainly skinned like Unreal does
    def points(s, i, D=None, P=None, move=None):
        D = s.D if D is None else D; P = s.P if P is None else P; v = s.D0[f"{i}_v"].astype(float); wi = s.D0[f"{i}_wi"].astype(int); ww = s.D0[f"{i}_ww"].astype(float); ww = ww/ww.sum(1,keepdims=True); v = v if move is None else v+move; o = np.zeros_like(v)
        for k in range(wi.shape[1]): w = ww[:,k:k+1]; o += w*(np.einsum("nij,nj->ni",D[wi[:,k]],v-s.H[wi[:,k]])+P[wi[:,k]])
        return o
    SHELL = ("Torso","Neck","Top_D0","Shirt_D0","Apron_D0","Pants_D0","Belt")
    def shell(s, tree=True):
        """Her body and the clothes close to it, as points with normals, to see what goes through."""
        def normals(v, t): fn = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn = np.stack([sum(np.bincount(t[:,k],fn[:,a],len(v)) for k in range(3)) for a in range(3)],1); return vn/np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
        if not hasattr(s,"outer"):                         # only the outside of thick clothes counts: where the surface looks away from the bone inside it
            s.outer = []
            for i, n in enumerate(s.parts):
                if not n.startswith(s.SHELL): continue
                v = s.D0[f"{i}_v"].astype(float); t = s.D0[f"{i}_t"].astype(int); N = normals(v,t); b = s.D0[f"{i}_wi"][np.arange(len(v)),s.D0[f"{i}_ww"].argmax(1)].astype(int); b = np.array([s.par[j] if "Jiggle" in s.names[j] else j for j in range(s.n)])[b]; a_, e_ = s.H[b], s.T[b]; d = e_-a_; u = np.clip(((v-a_)*d).sum(1)/np.maximum((d*d).sum(1),1e-9),0,1); o = v-(a_+d*u[:,None]); o /= np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-9); m = (o*N).sum(1) > .25; s.outer.append((i,t,np.flatnonzero(m)))
        S, N = [], []
        for i, t, m in s.outer: v = s.points(i); S.append(v[m]); N.append(normals(v,t)[m])
        S, N = np.concatenate(S), np.concatenate(N); 
        if not tree: return S, N, None
        from scipy.spatial import cKDTree
        return S, N, cKDTree(S)
    def low(s, *starts): return min(s.points(i)[:,2].min() for i, n in enumerate(s.parts) if n.startswith(starts))
    def soles(s, p, free=()):
        """Lifts a foot that would reach into the floor."""
        for _ in range(2):
            s.solve(p)
            for c, k in (("l","L"),("r","R")): z = s.low(f"Boot_{k}"); p[c+"f"][2] += max(.0005-z,0)/s.ankle/s.step
        return p
