"""Body-physics test for any woman on the shared base: idle, two hops, a twist, and an arm stretch. Springs drive bust, glutes, ears, hair and tail. Tune SPRING and re-run."""
import bpy, math, os, sys, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","shared")); import shoulder as SH, hands as HN
FPS, SUB = 30, 8
#            speed (Hz), damping (0 = bounces forever, 1 = none), furthest travel (m or radians)
SPRING = {"Bust":(3.0,.24,.034),"Glute":(4.0,.34,.013),"Ear":(3.8,.22,.55),"Antenna":(2.6,.26,.40),"Side":(2.0,.30,.70),"Back":(1.9,.32,.60),"Tail":(1.5,.30,.60),"Pony":(1.9,.30,.42),"Hang":(1.7,.34,.50)}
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
OWN_SPRING = {"Scout":{"Bust":(3.6,.30,.015),"Glute":(4.4,.38,.008)},"Brawler":{"Side":(2.6,.40,.34),"Pony":(2.0,.38,.27),"Ear":(4.2,.28,.30)},"Singer":{"Side":(2.4,.40,.26),"Pony":(1.9,.36,.28),"Ear":(4.4,.30,.22)}}          # a character whose soft parts move less, or more, than the usual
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
POSE = {      # wrist target, elbow direction, hand direction, palm direction, finger curl; left then right (x counts outward on both sides). hands.py keeps every wrist inside what a real one can do
 "Thief":(((.200,-.010,.960),(1,.65,.1),(-.30,-.85,-.45),(-.95,.25,.20),.35),((.300,-.060,.935),(.6,.9,-.1),(.02,-.22,-1.),(-1.,.25,0),.32)),
 "Brawler":(((.200,-.014,1.005),(1,.70,.15),(-.45,-1.03,-.26),(-.55,.29,-.26),.60),((.262,-.170,1.135),(.8,.35,-.9),(-.30,-.42,.95),(-.80,.55,-.02),1.52)),
 "Tester":(((.335,-.020,.905),(.7,.9,0),(.06,-.15,-1.),(-1.,.15,0),.30),((.335,-.020,.905),(.7,.9,0),(.06,-.15,-1.),(-1.,.15,0),.30)),
 "Smith":(((.247,-.020,1.033),(1,.70,.15),(-.35,-.87,-.30),(-1.02,.10,.20),.40),((.345,-.040,.930),(.7,1.,-.1),(.09,-.17,-1.),(-1.,.30,0),.42)),
 "Scout":(((.268,-.055,.880),(.7,1.,0),(.04,-.18,-1.),(-1.,.28,0),.32),((.249,-.017,.975),(1,.70,.1),(-.49,-1.06,-.47),(-1.21,.23,-.14),.36)),
 "Seer":(((.252,-.020,.985),(1,.70,.1),(-.49,-1.06,-.47),(-1.21,.23,-.14),.36),((.335,-.050,.900),(.7,1.,0),(.04,-.18,-1.),(-1.,.28,0),.30)),
 "Singer":(((.252,-.014,.985),(1,.70,.1),(-.49,-1.06,-.47),(-1.21,.23,-.14),.36),((.292,-.060,.872),(.7,1.,0),(.04,-.18,-1.),(-1.,.28,0),.30)),
 "Ranger":(((.300,-.045,.915),(.5,1.,0),(.04,-.18,-1.),(-1.,.28,0),.35),((.215,-.010,.955),(1,.70,.1),(-.30,-.85,-.42),(-.93,.30,.05),.40))}
class Stretch:
    """Arms out to the side, up overhead, hold, down in front, back to idle. 150 frames, and it ends exactly where it starts. Put one in MOVE before calling simulate.
    top: raise of the upper arm at the highest point, left and right. As high as her hair, ears and shoulder armor allow. turn: how far the arms point to the front on the way up, at the top and on the way down, in degrees. rise: how far the forearms turn from there to straight up, 0 to 1.
    lean: how far the head tips to her right, forward and turns, in degrees, while the arms are up. block: extra round blockers for the hair, such as shoulder armor: bone, center, radius."""
    LAST = 150
    def __init__(s, top=(145,145), turn=((6,6),(6,6),(84,84)), rise=.6, lean=(0,0,0), block=()): s.top, s.turn, s.rise, s.lean, s.block = top, turn, rise, lean, block
    def body(s, f): t = f*.8; return .006*math.sin(t/30*2*math.pi*.5)-.012,.022*math.sin(t/60*2*math.pi*.5+.6),.06*math.sin(t/60*2*math.pi*.5),.02,0.,0.,0.      # the idle sway, slowed so 150 frames hold one full round
    def on(s, f): return track(f,[(0,[0]),(24,[1]),(122,[1]),(148,[0])])[0]                                                      # 0 idle arms, 1 stretch arms
    def arm(s, f, k):
        """Raise and turn of the upper arm, bend of the elbow, rise of the forearm, curl of the fingers. k: 0 left, 1 right."""
        a = track(f,[(0,[36]),(30,[90]),(40,[90]),(66,[s.top[k]]),(88,[s.top[k]]),(112,[90]),(122,[90]),(146,[40])])[0]; z = track(f,[(40,[s.turn[0][k]]),(62,[s.turn[1][k]]),(78,[s.turn[1][k]]),(108,[s.turn[2][k]])])[0]; bend = track(f,[(0,[25]),(28,[8]),(44,[8]),(110,[8]),(122,[8]),(146,[30])])[0]; return math.radians(a), math.radians(z), math.radians(bend), track(f,[(44,[0]),(66,[s.rise]),(86,[s.rise]),(106,[0])])[0], .22
    def head(s, f): h = track(f,[(8,[0]),(34,[.8]),(62,[1]),(92,[1]),(118,[0])])[0]; a, b, c = np.radians(s.lean)*h; return R(Z,c)@R(X,b)@R(Y,-a)
STRETCH = {"Brawler":dict(top=(136,134),turn=((6,6),(-6,-6),(84,84))),                                                    # her big ears and side hair stop the arms here
           "Smith":dict(top=(120,140),turn=((12,6),(60,6),(84,84)),rise=.75,lean=(14,0,0),block=(("LeftArm",(.17,.02,1.44),.125),))}       # the left shoulder armor would push into her hair, so that arm goes up more in front and her head tips away
STRETCH["Scout"] = dict(top=(138,138),turn=((6,6),(0,0),(84,84)))                                                            # side locks and hood edge stop the arms here
STRETCH["Seer"] = dict(top=(128,128),turn=((6,6),(0,0),(84,84)))                                                             # horns and ears stop the arms here
OWN_SPRING["Seer"] = {"Bust":(2.6,.28,.030),"Back":(1.7,.42,.30),"Side":(2.2,.42,.28),"Tail":(1.5,.40,.40)}              # a full chest moves slower, and long hair needs more damping
STRETCH["Singer"] = dict(top=(138,126),turn=((6,6),(0,14),(84,84)),lean=(4,0,0))                                         # long fin ears and the shell plate on her right shoulder stop the arms here
MOVE = None                                                # a Stretch, or None for the hops
def mix(A, B, k):
    """Part of the way from one turn to another."""
    q, p = SH.quats([A,B]); p = p if q@p > 0 else -p; w = math.acos(min(q@p,1)); q = q if w < 1e-5 else (math.sin((1-k)*w)*q+math.sin(k*w)*p)/math.sin(w); w, x, y, z = q/np.linalg.norm(q); return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def simulate(rig, name, frames=None):

    bones = [b for b in rig.data.bones]; idx = {b.name:i for i, b in enumerate(bones)}; par = [idx[b.parent.name] if b.parent else -1 for b in bones]; H = np.array([b.head_local for b in bones],float); T = np.array([b.tail_local for b in bones],float); REST = np.array([b.matrix_local.to_3x3() for b in bones],float)
    kind = {i:next(k for k in SPRING if n.startswith("Jiggle_"+k)) for n, i in idx.items() if n.startswith("Jiggle_")}; n = len(bones); D = np.zeros((n,3,3)); P = np.zeros((n,3)); st = {}; out = []; frames = frames or range(-30,END+1); (ltw, lp, lh, lpa, lc), (rtw, rp, rh, rpa, rc) = POSE[name]; HAND = {S:HN.Hand(idx,H,T,S) for S in ("Left","Right")}; kz = H[idx["Neck"]][2]/1.2905; kz = 1. if abs(kz-1) < .01 else kz
    if name in OWN_SIZE: kz = 1.
    BL_ = [(b,tuple(np.array(c)*kz) if "Bust" not in b or kz == 1 else tuple(H[idx[b]]*.35+T[idx[b]]*.65),r*kz) for b, c, r in BLOCK]; ltw, rtw = tuple(np.array(ltw)*kz), tuple(np.array(rtw)*kz)
    zs = H[idx["LeftArm"]][2]; BL_ += [("Spine2",(x*kz,.010*kz,zs-.045*kz),.118*kz) for x in (-.075,.075)]+[("Spine1",(x*kz,.012*kz,zs-.17*kz),.125*kz) for x in (-.04,.04)]          # upper back and ribs
    for S in ("Left","Right"):                            # shoulders and arms, measured from her own bones
        a, e, w = H[idx[S+"Arm"]], H[idx[S+"ForeArm"]], H[idx[S+"Hand"]]; BL_ += [(S+"Shoulder",tuple(a*.72+np.array([0,.012,a[2]*.28-.012])),.074*kz)]+[(S+"Arm",tuple(a+(e-a)*q),.066*kz) for q in (.05,.30,.55,.80)]+[(S+"ForeArm",tuple(e+(w-e)*q),.060*kz) for q in (.1,.5)]
    if MOVE: BL_ += list(MOVE.block)
    def pose(f, dt):
        z, x, yaw, lean, tw, air, arms = MOVE.body(f) if MOVE else body_state(f % END if f >= 0 else f+END); loc = {}
        at = ATT if MOVE else ATT*(1-ease(np.clip((f%END-52)/12,0,1))*(1-ease(np.clip((f%END-208)/20,0,1)))); hp = H[idx["Hips"]]+np.array([x+.040*at,-lean*.05,z+air-.004*at]); Dh = R(Z,yaw+.10*at)@R(X,lean*.55)@R(Y,-x*1.6-.095*at)
        loc["Spine"] = R(X,lean*.35)@R(Z,tw*.25-.05*at)@R(Y,x*1.2+.075*at); loc["Spine1"] = R(X,.010*math.sin(f/30*math.pi))@R(Z,tw*.35); loc["Spine2"] = R(X,-.06)@R(Z,tw*.45-.05*at)@R(Y,x*1.4+.085*at); loc["Neck"] = R(X,.04-lean*.45)@R(Z,-tw*.4); loc["Head"] = R(X,-lean*.35+.03*at)@R(Y,-.10*at)@R(Z,-tw*.35)@R(Y,-x*1.2)
        if MOVE: loc["Head"] = MOVE.head(f)@loc["Head"]
        for i in range(n):
            b = bones[i].name; p = par[i]
            if p < 0: P[i], D[i] = hp, Dh; continue
            P[i] = P[p]+D[p]@(H[i]-H[p]); D[i] = D[p]@loc.get(b,np.eye(3))
            for s, S, w, pl, hd, pm, cu in ((1,"Left",ltw,lp,lh,lpa,lc),(-1,"Right",rtw,rp,rh,rpa,rc)):
                m = np.array([s,1,1.])
                if b == S+"UpLeg":
                    K, A = idx[S+"Leg"], idx[S+"Foot"]; foot = H[A]+np.array([0,0,air*1.0+(.05*min(air/.1,1))]); kn, an = ik(P[i],foot,np.linalg.norm(H[K]-H[i]),np.linalg.norm(H[A]-H[K]),np.array([s*.18,-1,0.])); pole = np.array([s*.18,-1,0.])
                    D[i] = frame(kn-P[i],pole)@frame(H[K]-H[i],pole).T; st[S+"shin"] = frame(an-kn,pole)@frame(H[A]-H[K],pole).T; st[S+"ft"] = R(X,.75*min(air/.12,1))
                elif b == S+"Leg": D[i] = st[S+"shin"]
                elif b == S+"Foot": D[i] = st[S+"ft"]
                elif b in (S+"Shoulder",S+"Arm"):
                    A, E, W = idx[S+"Arm"], idx[S+"ForeArm"], idx[S+"Hand"]; c = idx["Spine2"]; tg = np.array(w)*m+np.array([s*(.10*max(arms,0)),.10*min(arms,0)*-1,.16*max(arms,0)]); tg = P[c]+D[c]@(tg-H[c]); pole = D[c]@(np.array(pl,float)*m); A0 = P[i]+D[i]@(H[A]-H[i]) if b != S+"Arm" else P[i]; el, wr = ik(A0,tg,np.linalg.norm(H[E]-H[A]),np.linalg.norm(H[W]-H[E]),pole)
                    if MOVE:                              # the arm is a mix of the idle one and the stretched one, seen from the chest
                        if b == S+"Shoulder":
                            up, fo, ha = H[E]-H[A], H[W]-H[E], T[W]-H[W]; q = frame(el-A0,pole)@frame(up,np.array([s*.3,1.,0.])).T; fa = arc(q@fo,wr-el)@q; h = HAND[S].aim(fa,D[c]@(np.array(hd,float)*m),D[c]@(np.array(pm,float)*m))[0]; k = MOVE.on(f); ra, az, be, ri, st[S+"curl"] = MOVE.arm(f,0 if s > 0 else 1); st[S+"curl"] = cu+(st[S+"curl"]-cu)*k
                            u = np.array([math.sin(ra)*math.cos(az),-math.sin(ra)*math.sin(az),-math.cos(ra)]); C0 = SH.collar(u,s); q1 = arc(C0@up,u*m)@C0; hinge = unit(np.cross(up,fo)); fo1 = R(hinge,be)@unit(up); fo1 = mix(np.eye(3),arc(fo1,q1.T@Z),ri)@fo1       # the elbow keeps its own hinge
                            st[S+"q"] = mix(D[c].T@q,q1,k); st[S+"f"] = mix(q.T@fa,arc(fo,fo1),k); st[S+"p"] = mix(fa.T@h,arc(ha,fo),k); D[i] = D[c]@SH.collar(unit(st[S+"q"]@up)*m,s); continue
                        D[i] = D[c]@st[S+"q"]; st[S+"fa"] = D[i]@st[S+"f"]; st[S+"h"] = st[S+"fa"]@st[S+"p"]; continue
                    if b == S+"Shoulder": D[i] = D[c]@SH.collar(unit(D[c].T@(el-A0))*m,s); continue                  # a raised arm lifts its shoulder
                    rp0 = np.array([s*.3,1.,0.])
                    D[i] = frame(el-P[i],pole)@frame(H[E]-H[i],rp0).T; st[S+"fa"] = arc(D[i]@(H[W]-H[E]),wr-el)@D[i]; st[S+"h"] = HAND[S].aim(st[S+"fa"],D[c]@(np.array(hd,float)*m),D[c]@(np.array(pm,float)*m))[0]
                elif b == S+"ForeArm": D[i] = st[S+"fa"]
                elif b == S+"Hand": D[i] = st[S+"h"]
                elif b.startswith(S+"ForeArmTwist"): D[i] = HAND[S].twist(st[S+"fa"],HAND[S].read(st[S+"fa"],st[S+"h"])[1],int(b[-1]))
                elif b.startswith(S+"Hand"):
                    D[i] = D[p]@HAND[S].finger(b,(st[S+"curl"] if MOVE else cu)*CURL)
            if i in kind:
                hz, ze, lim = OWN_SPRING.get(name,{}).get(kind[i],SPRING[kind[i]]); w = 2*math.pi*hz; rest = D[p]@(T[i]-H[i]); base = D[p]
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
