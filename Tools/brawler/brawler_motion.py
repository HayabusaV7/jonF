"""Body-physics test for any woman on the shared base: idle, two hops, a twist. Springs drive bust, glutes, ears, hair and tail. Tune SPRING and re-run."""
import bpy, math, numpy as np
FPS, SUB = 30, 8
#            speed (Hz), damping (0 = bounces forever, 1 = none), furthest travel (m or radians)
SPRING = {"Bust":(3.0,.24,.034),"Glute":(4.0,.34,.013),"Ear":(3.8,.22,.55),"Side":(2.0,.30,.70),"Back":(1.9,.32,.60),"Tail":(1.5,.30,.60),"Pony":(1.9,.30,.42),"Hang":(1.7,.34,.50)}
# round blockers that hair may not pass through: bone, center, radius
BLOCK = (("Head",(0,.012,1.462),.112),("Neck",(0,.020,1.300),.062),("Spine2",(0,.012,1.180),.112),("Jiggle_Bust_L",(.061,-.068,1.130),.072),("Jiggle_Bust_R",(-.061,-.068,1.130),.072))
R = lambda ax, a: (lambda k: np.eye(3)+math.sin(a)*k+(1-math.cos(a))*k@k)(np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]],float))
X, Y, Z = np.eye(3)
unit = lambda v: v/max(np.linalg.norm(v),1e-9)
def arc(a, b):
    a, b = unit(a), unit(b); c = np.cross(a,b); s = np.linalg.norm(c); d = a@b
    return np.eye(3) if s < 1e-8 else R(c/s,math.atan2(s,d))
def frame(d, pole): d = unit(d); s = unit(np.cross(d,pole)); return np.stack([d,s,np.cross(d,s)],1)
def ik(a, tgt, l1, l2, pole):
    v = tgt-a; d = min(np.linalg.norm(v),(l1+l2)*.9985); u = unit(v); p = unit(pole-u*(pole@u)); c = (l1*l1+d*d-l2*l2)/(2*l1*d); c = np.clip(c,-1,1); return a+u*l1*c+p*l1*math.sqrt(1-c*c), a+u*d
ease = lambda t: t*t*(3-2*t)
def track(f, keys):
    if f <= keys[0][0]: return np.array(keys[0][1],float)
    for (a, x), (b, y) in zip(keys,keys[1:]):
        if f <= b: t = ease((f-a)/(b-a)); return np.array(x,float)*(1-t)+np.array(y,float)*t
    return np.array(keys[-1][1],float)
HOPS = (66, 108); END = 240
def body_state(f):   # hips up/down, sideways, turn, lean, spine turn, height off the ground
    z = .006*math.sin(f/30*2*math.pi*.5)-.012; x = .022*math.sin(f/60*2*math.pi*.5+.6); yaw = .06*math.sin(f/60*2*math.pi*.5); lean = .02; tw = 0.; air = 0.; arms = 0.
    k = ease(np.clip((f-54)/10,0,1))*(1-ease(np.clip((f-206)/20,0,1))); x *= 1-k; yaw *= 1-k
    for h in HOPS:
        q = f-h; z += track(q,[(0,[0]),(8,[-.105]),(13,[.012]),(20,[.0]),(26,[-.01]),(31,[-.125]),(40,[0])])[0] if 0 < q < 40 else 0; lean += track(q,[(0,[0]),(8,[.24]),(14,[-.03]),(24,[.04]),(31,[.26]),(40,[0])])[0] if 0 < q < 40 else 0
        if 12 < q < 26: t = (q-12)/14; air = 4*.23*t*(1-t)
        arms = max(arms,track(q,[(0,[0]),(8,[-.5]),(16,[1]),(24,[.8]),(32,[-.2]),(42,[0])])[0],key=abs) if 0 < q < 42 else arms
    if 154 < f < 206: tw = .62*math.sin((f-154)/52*4*math.pi)*math.sin((f-154)/52*math.pi); x += .035*math.sin((f-154)/52*4*math.pi)
    return z, x, yaw, lean, tw, air, arms
POSE = {      # wrist target, elbow direction, hand direction, finger curl; left then right (x is mirrored for right)
 "Thief":(((.212,-.050,.945),(1,.55,.1),(-.35,-.75,-.55),.45),((.330,-.120,.935),(.6,.8,-.1),(.25,-.55,-.8),.30)),
 "Brawler":(((.158,-.030,.905),(1,.55,.15),(-.35,-.70,-.60),1.25),((.262,-.170,1.135),(.8,.35,-.9),(-.10,-.25,1.),1.35)),
 "Tester":(((.335,-.020,.905),(.7,.9,0),(.06,-.15,-1.),.30),((.335,-.020,.905),(.7,.9,0),(.06,-.15,-1.),.30)),
 "Smith":(((.215,-.035,1.045),(1,.55,.15),(-.40,-.62,-.62),1.15),((.372,-.030,.960),(.7,.9,-.1),(.02,-.30,-1.),.70)),
 "Ranger":(((.318,-.045,.915),(.5,1.,0),(.12,-.25,-1.),.35),((.236,-.050,.945),(1,.55,.1),(-.35,-.75,-.55),.45))}
def simulate(rig, name, frames=None):
    bones = [b for b in rig.data.bones]; idx = {b.name:i for i, b in enumerate(bones)}; par = [idx[b.parent.name] if b.parent else -1 for b in bones]; H = np.array([b.head_local for b in bones],float); T = np.array([b.tail_local for b in bones],float); REST = np.array([b.matrix_local.to_3x3() for b in bones],float)
    kind = {i:next(k for k in SPRING if n.startswith("Jiggle_"+k)) for n, i in idx.items() if n.startswith("Jiggle_")}; n = len(bones); D = np.zeros((n,3,3)); P = np.zeros((n,3)); st = {}; out = []; frames = frames or range(-30,END+1); (ltw, lp, lh, lc), (rtw, rp, rh, rc) = POSE[name]; kz = H[idx["Neck"]][2]/1.2905; kz = 1. if abs(kz-1) < .01 else kz
    if name in OWN_SIZE: kz = 1.
    BL_ = [(b,tuple(np.array(c)*kz) if "Bust" not in b or kz == 1 else tuple(H[idx[b]]*.35+T[idx[b]]*.65),r*kz) for b, c, r in BLOCK]; ltw, rtw = tuple(np.array(ltw)*kz), tuple(np.array(rtw)*kz)
    zs = H[idx["LeftArm"]][2]; BL_ += [("Spine2",(x*kz,.010*kz,zs-.045*kz),.118*kz) for x in (-.075,.075)]+[("Spine1",(x*kz,.012*kz,zs-.17*kz),.125*kz) for x in (-.04,.04)]          # upper back and ribs
    for S in ("Left","Right"):                            # shoulders and arms, measured from her own bones
        a, e, w = H[idx[S+"Arm"]], H[idx[S+"ForeArm"]], H[idx[S+"Hand"]]; BL_ += [(S+"Shoulder",tuple(a*.72+np.array([0,.012,a[2]*.28-.012])),.074*kz)]+[(S+"Arm",tuple(a+(e-a)*q),.066*kz) for q in (.05,.30,.55,.80)]+[(S+"ForeArm",tuple(e+(w-e)*q),.060*kz) for q in (.1,.5)]
    def pose(f, dt):
        z, x, yaw, lean, tw, air, arms = body_state(f % END if f >= 0 else f+END); loc = {}
        at = ATT*(1-ease(np.clip((f%END-52)/12,0,1))*(1-ease(np.clip((f%END-208)/20,0,1)))); hp = H[idx["Hips"]]+np.array([x+.040*at,-lean*.05,z+air-.004*at]); Dh = R(Z,yaw+.10*at)@R(X,lean*.55)@R(Y,-x*1.6-.095*at)
        loc["Spine"] = R(X,lean*.35)@R(Z,tw*.25-.05*at)@R(Y,x*1.2+.075*at); loc["Spine1"] = R(X,.010*math.sin(f/30*math.pi))@R(Z,tw*.35); loc["Spine2"] = R(X,-.06)@R(Z,tw*.45-.05*at)@R(Y,x*1.4+.085*at); loc["Neck"] = R(X,.04-lean*.45)@R(Z,-tw*.4); loc["Head"] = R(X,-lean*.35+.03*at)@R(Y,-.10*at)@R(Z,-tw*.35)@R(Y,-x*1.2)
        for i in range(n):
            b = bones[i].name; p = par[i]
            if p < 0: P[i], D[i] = hp, Dh; continue
            P[i] = P[p]+D[p]@(H[i]-H[p]); D[i] = D[p]@loc.get(b,np.eye(3))
            for s, S, w, pl, hd, cu in ((1,"Left",ltw,lp,lh,lc),(-1,"Right",rtw,rp,rh,rc)):
                m = np.array([s,1,1.])
                if b == S+"UpLeg":
                    K, A = idx[S+"Leg"], idx[S+"Foot"]; foot = H[A]+np.array([0,0,air*1.0+(.05*min(air/.1,1))]); kn, an = ik(P[i],foot,np.linalg.norm(H[K]-H[i]),np.linalg.norm(H[A]-H[K]),np.array([s*.18,-1,0.])); pole = np.array([s*.18,-1,0.])
                    D[i] = frame(kn-P[i],pole)@frame(H[K]-H[i],pole).T; st[S+"shin"] = frame(an-kn,pole)@frame(H[A]-H[K],pole).T; st[S+"ft"] = R(X,.75*min(air/.12,1))
                elif b == S+"Leg": D[i] = st[S+"shin"]
                elif b == S+"Foot": D[i] = st[S+"ft"]
                elif b == S+"Arm":
                    E, W = idx[S+"ForeArm"], idx[S+"Hand"]; c = idx["Spine2"]; tg = np.array(w)*m+np.array([s*(.10*max(arms,0)),.10*min(arms,0)*-1,.16*max(arms,0)]); tg = P[c]+D[c]@(tg-H[c]); pole = D[c]@(np.array(pl,float)*m); el, wr = ik(P[i],tg,np.linalg.norm(H[E]-H[i]),np.linalg.norm(H[W]-H[E]),pole); rp0 = np.array([s*.3,1.,0.])
                    D[i] = frame(el-P[i],pole)@frame(H[E]-H[i],rp0).T; st[S+"fa"] = arc(D[i]@(H[W]-H[E]),wr-el)@D[i]; st[S+"h"] = arc(st[S+"fa"]@(T[W]-H[W]),D[c]@(np.array(hd,float)*m))@st[S+"fa"]
                elif b == S+"ForeArm": D[i] = st[S+"fa"]
                elif b == S+"Hand": D[i] = st[S+"h"]
                elif b.startswith(S+"Hand"):
                    h = idx[S+"Hand"]; al = unit(T[h]-H[h]); th = unit(H[idx[S+"HandIndex1"]]-H[idx[S+"HandPinky1"]]); nrm = unit(np.cross(al,th)*s); ax = unit(np.cross(al,-nrm)); D[i] = D[p]@R(ax,(cu*(.35 if "Thumb" in b else .85))*(1 if f is not None else 0)*CURL)
            if i in kind:
                hz, ze, lim = SPRING[kind[i]]; w = 2*math.pi*hz; rest = D[p]@(T[i]-H[i]); base = D[p]
                if kind[i] == "Tail": base = base@R(Z,.10*math.sin(f/30*2*math.pi*.45-.7*int(b[-1]))); rest = base@(T[i]-H[i])
                tgt = P[i]+rest
                if i not in st: st[i] = [tgt.copy(),np.zeros(3),tgt.copy()]
                q, v, last = st[i]; tv = (tgt-last)/dt if dt else np.zeros(3); st[i][2] = tgt.copy()
                if dt:
                    v = v+(-w*w*(q-tgt)-2*ze*w*(v-tv*.35))*dt; q = q+v*dt
                if kind[i] in ("Bust","Glute"):
                    o = q-tgt; l = np.linalg.norm(o); o = o*(lim*math.tanh(l/lim)/max(l,1e-9)); fw = unit(rest); back = o@fw; o = o-fw*min(0,back+.010)
                    st[i][0], st[i][1] = q, v; D[i] = arc(rest,rest+o*.75)@base; P[i] = P[i]+o*.55; st[(i,"o")] = o*.55
                else:
                    r = q-P[i]; a = math.acos(np.clip(unit(r)@unit(rest),-1,1))
                    if a > lim: r = arc(rest,r) if False else (R(unit(np.cross(rest,r)),lim)@rest); v = v*.6
                    q = P[i]+unit(r)*np.linalg.norm(rest)
                    if kind[i] in ('Pony','Back','Side'):
                        for bn, c0, rad in BL_*2:
                            j = idx[bn]; c = P[j]+D[j]@(np.array(c0)-H[j]); g = np.linalg.norm(T[i]-np.array(c0)); rr = min(rad,g*.98); o = q-c; l = np.linalg.norm(o)
                            if l < rr: q = c+o*(rr/max(l,1e-6)); v = v-unit(o)*min(0,v@unit(o)); q = P[i]+unit(q-P[i])*np.linalg.norm(rest)
                            o = (P[i]+q)/2-c; l = np.linalg.norm(o); rr = min(rad,np.linalg.norm((H[i]+T[i])/2-np.array(c0))*.98)       # and halfway along the strand
                            if l < rr: q = q+unit(o)*(rr-l)*1.6; v = v-unit(o)*min(0,v@unit(o)); q = P[i]+unit(q-P[i])*np.linalg.norm(rest)
                    st[i][0], st[i][1] = q, v; D[i] = arc(rest,q-P[i])@base
    for f in frames:
        for k in range(SUB): pose(f-1+(k+1)/SUB,1/(FPS*SUB))
        rot = np.array([REST[i].T@((D[par[i]].T if par[i] >= 0 else np.eye(3))@D[i])@REST[i] for i in range(n)]); loc = np.zeros((n,3))
        i = idx["Hips"]; loc[i] = REST[i].T@(P[i]-H[i])
        for i in kind:
            if (i,"o") in st: loc[i] = REST[i].T@D[par[i]].T@st[(i,"o")]
        if f >= 0: out.append((f,rot,loc))
    return bones, out
CURL = 1.0
OWN_SIZE = ("Smith",)                                      # poses already written for that character's own height
ATT = 1.0                                                # hip-out attitude while idle, 0 to 1
BC = {b:np.array(c,float) for b, c, _ in BLOCK}
def apply(rig, name, frames=None, only_last=False):
    from mathutils import Matrix
    bones, out = simulate(rig,name,frames); act = bpy.data.actions.new(f"AN_{name}_PhysicsTest"); rig.animation_data_create(); rig.animation_data.action = act; pbs = [rig.pose.bones[b.name] for b in bones]; prev = {}
    if only_last: out = out[-1:]
    for f, rot, loc in out:
        for i, pb in enumerate(pbs):
            q = Matrix(rot[i].tolist()).to_quaternion()
            if i in prev and prev[i].dot(q) < 0: q.negate()
            prev[i] = q; pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion",frame=f)
            if pb.name == "Hips" or "Bust" in pb.name or "Glute" in pb.name: pb.location = loc[i].tolist(); pb.keyframe_insert("location",frame=f)
    return act
