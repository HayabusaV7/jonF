"""What the characters can do on their own: walk, yawn, look around, wave, sit down and more. Every clip is a few key poses, so a change takes a minute.
  python acts.py                         lists every clip
  C = clips(Actor("brawler"))            {"Yawn": Clip, ...}; C["Yawn"].frames() gives the finished motion, hair and tail included
Every clip starts and ends in her idle pose, so the game can play any of them after any other. Sitting and kneeling have a middle part that can go round for as long as the game wants (loop).
Meters are for a 1.57 m woman and grow with her. x counts outward, -y is to the front."""
import os, sys, math, json, numpy as np
import rig; from rig import Actor, make, side, HANG, FPS
deg = math.degrees; sm = lambda t: (lambda u: u*u*(3-2*u))(min(max(t,0.),1.)); TAU = 2*math.pi
def pchip(t, y, x):
    """A smooth curve through the keys that never shoots past them, so a planted foot stays planted."""
    t, y = np.asarray(t,float), np.asarray(y,float)
    if len(t) == 1: return y[0]
    h = np.diff(t); d = np.diff(y,axis=0)/h[:,None]; m = np.zeros_like(y)
    for i in range(1,len(t)-1):
        a, b = d[i-1], d[i]; w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; ok = a*b > 0; m[i] = np.where(ok,(w1+w2)/np.where(ok,w1/np.where(ok,a,1)+w2/np.where(ok,b,1),1),0)
    x = np.clip(x,t[0],t[-1]); i = min(np.searchsorted(t,x,"right")-1,len(t)-2); u = (x-t[i])/h[i]; return y[i]*(1+2*u)*(1-u)**2+m[i]*h[i]*u*(1-u)**2+y[i+1]*u*u*(3-2*u)+m[i+1]*h[i]*u*u*(u-1)
def stand(A):
    """Her own idle pose, as in the game: weight on one leg, hands where they always are."""
    mm = rig.mm; L, R = mm.POSE[A.name]; at = 1. if A.name == "Brawler" else -1.; k = A.K if A.name in mm.OWN_SIZE else 1.; hand = lambda q: side(*(np.array(q[0])/k),q[1],q[2],q[3],deg(q[4])); f = A.H[A.ix["LeftFoot"]]; ft = [f[0]/A.K,f[1]/A.K,f[2]/A.ankle,0,0]
    return make(hip=[.040*at,0,-.012-.004*at],turn=[.6,deg(.10*at),deg(-.095*at)],spine=[-3,deg(-.10*at),deg(.16*at)],head=[1.7,0,deg(-.10*at)],l=hand(L),r=hand(R),lf=ft,rf=ft,wag=[.10])
class Clip:
    """Keys on single things: hip, turn, spine, head, l, r (hands), lf, rf (feet). What has no keys stays as in idle. faces: (second, mood). loop: (from, to) in seconds, the part that can repeat."""
    def __init__(s, A, name, seconds, faces=(), loop=None, speed=0., cat="world", tip="", walk=None, near=.6):
        s.A, s.name, s.sec, s.faces, s.loop, s.speed, s.cat, s.tip, s.walk, s.near = A, name, seconds, list(faces), loop, speed, cat, tip, walk, near; s.base = stand(A); s.k = {}; s.sway = 1.; s.floor = False; s.done = False; s.seat = None; s.push = None; s.stay = False
    def key(s, t, **v):
        for k, x in v.items(): s.k.setdefault(k,{})[round(t,4)] = np.array(x,float).ravel()
        return s
    def last(s, k, t): q = [a for a in s.k.get(k,{}) if a <= t+1e-6]; return s.k[k][max(q)] if q else s.base[k]
    def hand(s, c, t0, t1, to, w=0., out=(.05,-.09,0)):
        """Moves a hand (c: l, r or lr) from where it is at t0 to a new place at t1, in a bow around the body. w: see lw in rig.py."""
        for h in c:
            a, wa = s.last(h,t0), s.last(h+"w",t0); b = np.array(s.base[h] if to is None else to,float); s.key(t0,**{h:a,h+"w":wa})
            if wa[0] == w: q = (a+b)/2; q[:3] += out; s.key((t0+t1)/2,**{h:q})
            s.key(t1,**{h:b,h+"w":[w]})
        return s
    def feet_step(s, c, t0, t1, to, lift=.075, soft=1.):
        """One real step: heel first, swing through, land on the heel. to: x, y, toe-out."""
        a = s.last(c+"f",t0); s.key(t0,**{c+"f":a,"toe_"+c:[0]}); b = np.array([to[0],to[1],s.base["lf"][2],to[2],0.]); d = t1-t0; m = lambda q, z, p: [*(a[:2]+(b[:2]-a[:2])*q),b[2]+z,a[3]+(b[3]-a[3])*q,p]; u = min(1.,abs(b[1]-a[1])/.3)*soft
        s.key(t0+.20*d,**{c+"f":m(.10,.030+.02*u,16+16*u),"toe_"+c:[4+10*u]}); s.key(t0+.55*d,**{c+"f":m(.58,lift,8+6*u),"toe_"+c:[0]}); s.key(t0+.88*d,**{c+"f":m(.985,.006+.010*u,-12*u),"toe_"+c:[-7*u]}); return s.key(t1,**{c+"f":b,"toe_"+c:[0]})
    def finish(s):
        for k, v in s.k.items():
            b = np.zeros(1) if k.startswith("toe_") else s.base[k]
            if min(v) > 0: v[0.] = b
            if max(v) < s.sec-1e-6: v[s.sec] = v[max(v)] if s.stay else b                       # the dead do not get up again
            s.k[k] = {t:v[t] for t in sorted(v)}
        for h in "lr":                                     # a hand that turns far around does so in a bow, never straight through itself
            if h not in s.k: continue
            v = s.k[h]; T = list(v)
            for a, b in zip(T,T[1:]):
                m, big = pchip(T,[v[t] for t in T],(a+b)/2), False
                for i in (slice(3,6),slice(6,9),slice(9,12)):
                    x, y = rig.unit(v[a][i]), rig.unit(v[b][i]); ang = math.acos(np.clip(x@y,-1,1))
                    if ang > 1.5: q = x+y+np.array([.0,-.9,0] if i.start == 6 else [.3,-.2,.1] if i.start == 3 else [-.5,0,-.2])*max(0,ang-1.9); m[i] = rig.unit(q)*.9; big = True
                if big and (a+b)/2 not in v: v[(a+b)/2] = m
            s.k[h] = {t:v[t] for t in sorted(v)}
        s.done = True
    def at(s, t):
        if s.walk: return s.walk(t)
        if not s.done: s.finish()
        p = {k:v.copy() for k, v in s.base.items()}
        for k, v in s.k.items():
            q = pchip(list(v),list(v.values()),t)
            if k.startswith("toe_"): p["toe"][0 if k[-1] == "l" else 1] = q[0]
            else: p[k] = q
        b = .5-.5*math.cos(TAU*t*max(round(s.sec/3.4),1)/s.sec); p["breath"] = np.array([b]); w = min(1.,t/.6,(s.sec-t)/.6)*s.sway; p["head"] = p["head"]+w*np.array([.8*math.sin(t*1.9),1.3*math.sin(t*1.13+.5),.9*math.sin(t*1.47+2)]); p["spine"] = p["spine"]+w*np.array([.5*math.sin(t*1.7+1),.8*math.sin(t*1.01),.5*math.sin(t*1.3)]); return p          # nobody stands like a statue
    def frames(s):
        """The finished motion. Hands that would go through the body or the clothes are found first and led around them."""
        A = s.A; n = round(s.sec*FPS); s.push = None
        if s.walk: return A.run(s.at,s.sec,True,s.fix)
        W = np.zeros((n+1,2,3))
        for f in range(0,n+1,2): W[f] = s.around(s.fix(A,s.at(f/FPS)))
        W[1:-1:2] = (W[0:-2:2]+W[2::2])/2; L = np.linalg.norm(W,axis=2)
        if L.max() > .002:
            g = np.exp(-.5*(np.arange(-9,10)/3.5)**2); g /= g.sum(); pad = np.pad(W,((9,9),(0,0),(0,0)),"edge"); S = np.stack([[np.convolve(pad[:,h,k],g,"valid") for k in range(3)] for h in (0,1)]).transpose(2,0,1); l = np.linalg.norm(S,axis=2)
            big = np.array([[L[max(0,f-3):f+4,h].max() for h in (0,1)] for f in range(n+1)]); big = np.stack([np.convolve(np.pad(big[:,h],9,"edge"),g,"valid") for h in (0,1)],1); s.push = S/np.maximum(l,1e-6)[...,None]*np.maximum(l,np.minimum(big,l*2.5))[...,None]
        s.worst = float(L.max()); t_ = [0]; at = lambda t: s.moved(s.at(t),t); return s.soft(A.run(at,s.sec,False,s.fix))
    def soft(s, F, width=1.3):
        """Takes the last snaps out of the arms: every turn is spread over a few pictures."""
        A = s.A; Q, h = zip(*(A.local(*f) for f in F)); Q = np.array(Q); n = len(F); g = np.exp(-.5*(np.arange(-4,5)/width)**2); g /= g.sum()
        for i, b in enumerate(A.names):
            if not any(k in b for k in ("Arm","Hand","Shoulder")) or "Jiggle" in b: continue
            q = rig.SH.quats(Q[:,i]); q = q*np.cumprod(np.r_[1,np.where((q[1:]*q[:-1]).sum(1) < 0,-1,1)])[:,None]; p = np.pad(q,((4,4),(0,0)),"edge"); k = np.stack([np.convolve(p[:,c],g,"valid") for c in range(4)],1); k[0], k[-1] = q[0], q[-1]; k /= np.linalg.norm(k,axis=1,keepdims=True); w, x, y, z = k.T; Q[:,i] = np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],1).reshape(-1,3,3)
        return [A.world(a,b) for a, b in zip(Q,h)]
    def moved(s, p, t):
        if s.push is not None: o = s.push[min(round(t*FPS),len(s.push)-1)]; p["nudge"] = o.copy()
        return p
    def around(s, p):
        """How far each hand has to move, in the room, so that no point of it is inside her."""
        A = s.A; out = np.zeros((2,3)); p = dict(p)
        for _ in range(8):
            p["nudge"] = out; A.solve(p); S, N, tr = A.shell(); hit = False
            for j, k in enumerate("LR"):
                V = np.concatenate([A.points(i)[::3] for i, n in enumerate(A.parts) if n.startswith((f"Hand_{k}",f"Glove_{k}_D0"))]); d, i = tr.query(V,distance_upper_bound=.08); ok = d < .08; i = np.minimum(i,len(S)-1); h = -((V-S[i])*N[i]).sum(1); h = np.where(ok&(h > d*.6),h,0); m = h.argmax()
                if h[m] > .002: w = (N[i]*h[:,None]**2).sum(0); out[j] += rig.unit(w)*(h[m]+.002); l = np.linalg.norm(out[j]); out[j] *= min(1,.14/max(l,1e-9)); hit = True
            if not hit: break
        return out
    def fix(s, A, p):
        """Whatever would reach into the floor is lifted onto it. Legs never stretch."""
        A.solve(p)
        if s.walk: p["lf"][2] += max(.001-A.low("Boot_L"),0)/A.ankle/A.step; p["rf"][2] += max(.001-A.low("Boot_R"),0)/A.ankle/A.step; A.solve(p)
        if s.floor:
            for _ in range(2):
                for c, k in (("l","L"),("r","R")): p[c+"f"][2] += max(.001-A.low(f"Boot_{k}"),0)/A.ankle/A.step; p[c][2] += max(.001-A.low(f"Hand_{k}",f"Glove_{k}"),0)/A.K if p[c+"w"][0] > .5 else 0
                p["hip"][2] += max(-.016-A.low("Pants_D0"),0)/A.K; A.solve(p)
        for _ in range(3):
            m = max(A.reach["l"],A.reach["r"])
            if m < .9935: break
            p["hip"][2] -= (m-.9935)*.80; A.solve(p)
        return p
# ------------------------------------------------------------------------------------------------ walking
# Both walks follow real footage: trace_walk.py read thigh, knee, arm and elbow out of reference videos into gaits.json. What a video cannot know is here: how big it is played and what makes each woman herself.
#   T: seconds for two steps. v: meters per second for her size. d: share of the time a foot stands. sway: hips to the side, in meters. roll, yaw: of the hips, in degrees. x: how far each foot lands from the middle line. toe: toes out. land, push: foot pitch at heel strike and toe-off. arm, elbow: times the video. out: wrist from the middle. knee: times the video, in the swing. chest: leans back below 0. turn: how much the shoulders go against the hips
GAIT = {"Walk":dict(ref="normal",T=1.04,v=1.08,d=.61,sway=.017,roll=4.2,yaw=6.,x=.040,toe=6,land=17,push=48,arm=1.35,elbow=1.,out=.285,curl=26,lean=1.5,chest=-2.,turn=1.8,tilt=1.10,bob=1.2,head=.9,knee=1.10,wag=.14),
        "Strut":dict(ref="runway",T=1.08,v=1.04,d=.60,sway=.030,roll=8.5,yaw=11.,x=.008,toe=3,land=10,push=54,arm=.95,elbow=.62,out=.290,curl=16,lean=-.5,chest=-5.,turn=1.75,tilt=1.32,bob=.6,head=.75,knee=1.06,wag=.30),
        "Limp":dict(ref="normal",T=1.36,v=.50,d=.66,sway=.030,roll=4.,yaw=4.,x=.058,toe=8,land=8,push=30,arm=.5,elbow=1.,out=.29,curl=34,lean=7.,chest=4.,turn=1.2,tilt=.8,bob=1.5,head=.9,knee=.8,wag=.05)}
OWN_GAIT = {"Brawler":dict(Walk=dict(T=.98,sway=.020,roll=5.5,yaw=7.5,curl=56,chest=-3.5,elbow=1.5,arm=1.5,x=.050,toe=9,wag=.30),Strut=dict(curl=46,sway=.032,x=.014,out=.318)),           # fists half closed, never quite without a strut
            "Smith":dict(Walk=dict(T=1.14,v=1.04,sway=.022,roll=3.2,yaw=4.5,x=.066,toe=10,lean=2.6,out=.322,arm=1.15),Strut=dict(T=1.16,out=.325,roll=7.5,x=.022,sway=.032)),                  # heavy and steady, wide feet
            "Seer":dict(Walk=dict(T=1.06,v=1.0,sway=.024,roll=6.5,yaw=8.,x=.022,toe=4,arm=1.15,land=9,push=34,lean=.5,chest=-3.5,wag=.22,out=.300),Strut=dict(T=1.10,sway=.032,x=.008,land=7,push=36,out=.305)),          # heels: short landings, hips that sway, one foot nearly before the other
            "Singer":dict(Walk=dict(T=1.02,v=1.04,sway=.026,roll=6.,yaw=8.5,x=.022,toe=5,arm=1.2,lean=.6,chest=-3.5,out=.296),Strut=dict(T=1.08,sway=.034,x=.006,out=.304)),          # a stage walk: slow hips, one foot nearly before the other
            "Scout":dict(Walk=dict(T=.94,sway=.014,yaw=6.5,x=.036,toe=4,arm=1.45,lean=2.2),Strut=dict(T=1.02,sway=.027))}                                                                      # light and quick
def gaits():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"gaits.json"),encoding="utf-8") as q: return json.load(q)
def curve(w, f): return w[0]+sum(w[2*k-1]*math.cos(TAU*k*f)+w[2*k]*math.sin(TAU*k*f) for k in range(1,(len(w)+1)//2))
def walk(A, name="Walk"):
    """One cycle on the spot. Phase 0: that foot touches down in front of her."""
    g = {**GAIT[name],**OWN_GAIT.get(A.name,{}).get(name,{}),"when":.33}; V = gaits()[g["ref"]]; T = round(g["T"]*FPS)/FPS; d = g["d"]; K = A.K; ix = A.ix; an = A.H[ix["LeftFoot"]]; ball = (A.H[ix["LeftToeBase"]]-an)[1:]; ball = np.array([ball[0],-an[2]+.004]); heel = np.array([.045*K,-an[2]+.004]); lift = [.34]; tr = g["v"]*K*T*d; y0 = -tr*.53; st = stand(A); hipz = A.H[ix["Hips"]][2]
    rot = lambda q, a: np.array([q[0]*math.cos(a)-q[1]*math.sin(a),q[0]*math.sin(a)+q[1]*math.cos(a)]); P1, P2 = g["land"], g["push"]; L1, L2 = (float(np.linalg.norm(A.H[ix[b]]-A.H[ix[a]])) for a, b in (("LeftUpLeg","LeftLeg"),("LeftLeg","LeftFoot")))
    def seen(f):
        """Where the video has the ankle, from the hip: how far in front, how high."""
        th = math.radians(curve(V["thigh"],f)); kn = math.radians(max(curve(V["knee"],f),0)*(1+(g["knee"]-1)*sm((f-d)/.12)*sm((1-f)/.12))); return np.array([L1*math.sin(th)+L2*math.sin(th-kn),-L1*math.cos(th)-L2*math.cos(th-kn)])
    U = np.linspace(d,1,25); S = np.array([seen(f) for f in U]); far = (S[:,0]-S[0,0])/(S[-1,0]-S[0,0]); up = S[:,1]-np.interp(U,[d,1],[S[0,1],S[-1,1]]); up = np.maximum(up,0)
    def foot(f):
        """Ankle y, z in meters, pitch of the foot, pitch of the toes."""
        def planted(f):
            y = y0+tr*f/d; c = np.array([y,an[2]])
            if f < .10: a = -P1*(1-sm(f/.10)); o = c+heel; q = o-rot(heel,math.radians(a)); return q[0],q[1],a,a*.9
            if f > lift[0]: a = P2*((f-lift[0])/(d-lift[0]))**1.8; o = c+ball; q = o-rot(ball,math.radians(a)); return q[0],q[1],a,0.
            return c[0],c[1],0.,0.
        if f <= d: return planted(f)
        u = (f-d)/(1-d); e = .004; a, a0, b, b1 = (np.array(planted(x)) for x in (d,d-e,0,e)); va, vb = (a-a0)/e*(1-d), (b1-b)/e*(1-d); va[1] = min(va[1],.35)
        k = lambda i: a[i]*(1+2*u)*(1-u)**2+va[i]*u*(1-u)**2+b[i]*u*u*(3-2*u)+vb[i]*u*u*(u-1); y = a[0]+(b[0]-a[0])*np.interp(f,U,far); w = sm(u/.3)*sm((1-u)/.3); y = k(0)*(1-w)+y*w                                  # leaves and meets the floor at walking speed, and in between it goes as in the video
        z = a[1]+(b[1]-a[1])*sm(u)+np.interp(f,U,up)*.55+.020*K*math.sin(math.pi*u)**2; pi = pchip([0,.16,.52,.84,1],[[P2],[P2+10],[10],[-P1],[-P1]],u)[0]; return y,z,pi,pchip([0,.22,.6,1],[[0],[26],[2],[-P1*.9]],u)[0]
    SH, EL, WR = (A.H[ix["Left"+n]]/K for n in ("Arm","ForeArm","Hand")); a1, a2 = np.linalg.norm(EL-SH), np.linalg.norm(WR-EL); m = (V["arm"][0],V["elbow"][0]); ab = math.asin(min(.6,max(0.,(g["out"]-SH[0])/(a1+a2))))
    def arm(f):
        """The hand hangs from the shoulder and swings like in the video, always against the leg of its side."""
        p = math.radians(3.+(curve(V["arm"],f)-m[0])*g["arm"]); e = p+math.radians(max(7.,(13.+(curve(V["elbow"],f-.04)-m[1])*1.8)*g["elbow"]+max(0.,math.degrees(p))*.55)); w = lambda q, b: np.array([math.sin(b)*math.cos(q),-math.sin(q),-math.cos(b)*math.cos(q)]); u1, u2 = w(p,ab*1.35), w(e,ab*.45); q = SH+a1*u1+a2*u2; h = w(e-math.radians(6)+.25*(p-math.radians(3.)),-.02)
        return side(*q,(.75,.85,-.1),h,(-1,.30,0),g["curl"])
    def raw(f, low):
        c = lambda ph, n=1: math.cos(TAU*n*(f-ph)); p = {k:v.copy() for k, v in st.items()}; l, r = foot(f%1), foot((f+.5)%1)
        for h, q in (("l",l),("r",r)): p[h+"f"] = np.array([g["x"],q[0]/K,A.pose_z(q[1]),g["toe"],q[2]])
        p["toe"] = np.array([l[3],r[3]]); yw, ro = -g["yaw"]*(c(0)+.10*c(.02,3)), -g["roll"]*(c(.19)+.16*c(.17,3)); le = g["lean"]+.8*c(.06,2); p["hip"] = np.array([g["sway"]*(c(.27)+.08*c(.27,3)),.005*c(.1,2),-low+g["bounce"]*c(g["when"],2)]); p["turn"] = np.array([le,yw,ro]); p["spine"] = np.array([g["chest"]+.8*c(.16,2),-g["turn"]*yw,-g["tilt"]*ro]); p["head"] = np.array([-le-g["chest"]*.85+g["bob"]*c(.55,2),g["head"]*(g["turn"]-1)*yw,(g["tilt"]-1)*ro*.9])
        p["l"], p["r"] = arm(f%1), arm((f+.5)%1); p["wag"] = np.array([0.]); p["tail"] = np.array([6.,0]); p["breath"] = np.array([.5]); return p
    g["bounce"] = .02; F = np.arange(60)/60; hj = []; i, j, e = (ix["Left"+n] for n in ("UpLeg","Leg","Foot")); leg = (L1+L2)*.9925
    for f in F: A.solve(raw(f,0.)); hj.append(A.P[i]-np.array([0,0,K*g["bounce"]*math.cos(2*TAU*(f-.33))]))
    best = None; want = np.array([max(curve(V["knee"],f),4) for f in F]); hj = np.array(hj); top = P2          # where the feet land, when the heel comes up and how she bobs is searched for, until her knees bend like in the video
    for lift[0] in (.30,.36,.42,.47):
        for P2 in (top*.72,top*.86,top):
            q = np.array([foot(f)[:2] for f in F])
            for s_ in np.arange(-.14,.161,.02):
                dy = hj[:,1]-q[:,0]-s_*tr; dx = hj[:,0]-g["x"]*K; need = (hj[:,2]-q[:,1]-np.sqrt(np.maximum(leg**2-dy**2-dx**2,1e-4)))/K
                for bo in np.arange(.008,.0361,.004):
                    for ph in np.arange(.18,.42,.02):
                        b_ = bo*np.cos(2*TAU*(F-ph)); lo = (need+b_).max(); z = hj[:,2]+(b_-lo)*K-q[:,1]; l = np.sqrt(dy**2+dx**2+z**2); kn = np.degrees(np.pi-np.arccos(np.clip((L1**2+L2**2-l**2)/(2*L1*L2),-1,1))); e_ = float((((kn-want)*np.where(F < d+.05,1.,.35))**2).mean())+60*lo; best = min(best or (1e9,),(e_,lo,bo,ph,s_,lift[0],P2))
    _, low, g["bounce"], g["when"], s_, lift[0], P2 = best; y0 += s_*tr
    def at(t): p = raw(t/T,low); p["tail"][1] = g["wag"]*40*math.sin(TAU*t/T+.6); return p
    c = Clip(A,name,T,[(0,"Calm" if name == "Walk" else "Smile")],loop=(0,T),speed=tr/(d*T),cat="locomotion",tip="an everyday walk, the game moves her" if name == "Walk" else "a runway walk with swinging hips, the game moves her",walk=at); c.low = best; return c
def strut(A): return walk(A,"Strut")
def hobble(A):
    """Badly hurt and still going: short steps, she drops onto the bad leg (right) and hurries off it, bent over, one hand on the wound."""
    c = walk(A,"Limp"); go, T = c.walk, c.sec; w = WOUND(.0,1.02)
    def at(t):
        p = go(t); f = t/T; bad = math.exp(-((f-.68)/.13)**2); ease = .5-.5*math.cos(TAU*(f-.45)); p["hip"] += [-.020*bad,.0,-.030*bad-.008]; p["turn"] += [5*bad,0,-3.5*bad]; p["spine"] += [9+7*bad,3,5*bad]; p["head"] += [-9-3*bad+2*ease,0,-4*bad]
        p["r"] = np.array(w); p["rw"] = np.array([0.]); return p
    c.walk = at; c.faces = [(0,"Worried")]; c.tip = "badly hurt: short uneven steps, bent over, a hand on the wound. The game moves her"; c.cat = "hurt"; return c
# ------------------------------------------------------------------------------------------------ standing
def hurt(A):
    """What she does instead of her idle pose once she is badly hurt. Goes round as a whole."""
    b = stand(A); c = Clip(A,"HurtIdle",4.8,[(0,"Worried")],loop=(0,4.8),tip="badly hurt: bent over, knees soft, a hand on the wound, breathing hard",near=.7,cat="hurt"); c.sway = .6
    c.base = dict(b,hip=b["hip"]+[-.01,.045,-.050],turn=b["turn"]+[9,0,2],spine=b["spine"]+[19,0,-4],head=b["head"]+[-10,0,3],l=side(.230,-.130,.690,(1,.5,.1),(-.2,-.5,-.9),(-.5,.1,-.6),30),r=WOUND(.0,1.02)); c.base.update(rw=np.array([0.]))
    B = c.base
    for i in range(3): t = .8+1.6*i; k = (1.,.7,1.2)[i]; c.key(t,spine=B["spine"]+[3.5*k,0,1.5*(-1)**i],hip=B["hip"]+[0,.004,-.012*k],head=B["head"]+[3*k,5*(i-1),0]).key(t+.8,spine=B["spine"],hip=B["hip"],head=B["head"])
    return c
def floor_hurt(A):
    """She has lost a leg and sits where she fell, propped up on one arm, the other hand on the wound. Goes round as a whole."""
    b = stand(A); c = Clip(A,"FloorHurt",5.4,[(0,"Worried")],loop=(0,5.4),tip="cannot stand any more: sits on the floor propped up on one arm, a hand on the wound",near=1.,cat="hurt"); c.floor = True; c.sway = .6; o = .06
    hp = np.array([0,.04+o,-.735]); c.base = dict(b,hip=hp,turn=np.array([-16.,-6,0]),spine=np.array([12.,6,-3]),head=np.array([2.,6,0]),lf=np.array([.105,-.610+o,.085,10,-52]),rf=np.array([.085,-.500+o,.075,14,-20]),l=side(.050,-.230+o,.330,(1,.3,.1),(-.7,-.6,-.2),(0,.3,-1),26),r=side(.250,.235+o,.050,(.6,1,.2),(.7,.6,0),(0,0,-1),8))
    c.base.update(lw=np.array([1.]),rw=np.array([1.]),knee=np.array([0,-.6,1.])); c.base["hip"] = drop(A,c,.01,hp.copy()); B = c.base
    for i in range(3): t = .9+1.8*i; k = (1.,.6,1.3)[i]; c.key(t,spine=B["spine"]+[4*k,0,1.2*(-1)**i],head=B["head"]+[4*k,7*(i-1),2]).key(t+.9,spine=B["spine"],head=B["head"])
    return c
def idle(A): c = Clip(A,"Idle",6.8,[(0,"Calm")],loop=(0,6.8),tip="only for the preview, the game has its own"); return c
def yawn(A):
    c = Clip(A,"Yawn",4.6,[(0,"Calm"),(.5,"Bored"),(1.15,"Yawn"),(2.95,"Bored"),(3.9,"Calm")],tip="a big yawn behind her hand, then she shakes it off"); m = side(.088,-.128,1.335,(.8,.1,-1.2),(-.72,.02,.70),(-.20,1,.10),12)
    c.hand("r",.45,1.30,m,-1).key(2.75,r=m,rw=[-1]).hand("r",2.75,3.75,None); c.key(.5,head=[5,0,0],spine=[2,0,2]).key(1.5,head=[-13,0,-3],spine=[-7,0,1],hip=c.base["hip"]+[0,0,.004]).key(2.35,head=[-16,-3,-4],spine=[-9,0,1]).key(2.95,head=[3,0,0],spine=[3,0,2]).key(3.2,head=[4,7,2]).key(3.45,head=[4,-7,-2]).key(3.7,head=[2,3,0]); return c
def look(A):
    b = stand(A); c = Clip(A,"LookAround",5.4,[(0,"Calm"),(1.9,"Wary"),(2.9,"Calm"),(4.4,"Smile")],tip="looks left, then right, then back"); c.key(.25,head=b["head"]); c.key(.8,head=[-2,44,-3],spine=b["spine"]+[0,14,0],turn=b["turn"]+[0,3,0]).key(1.8,head=[-4,50,-4],spine=b["spine"]+[0,17,0],turn=b["turn"]+[0,4,0]); c.key(2.2,head=[3,10,0],spine=b["spine"]).key(2.7,head=[-3,-44,3],spine=b["spine"]+[0,-15,0],turn=b["turn"]+[0,-4,0]).key(3.9,head=[-7,-49,6],spine=b["spine"]+[-1,-17,0],turn=b["turn"]+[0,-4,0]).key(4.6,head=b["head"]+[2,0,0],spine=b["spine"]); return c
def wave(A):
    b = stand(A); c = Clip(A,"Wave",3.0,[(0,"Smile"),(.55,"Happy"),(2.2,"Smile")],tip="waves hello"); w = lambda o, t: side(.245+o,-.135,1.400,(1,-.1,-.8),(t,-.10,1),(.05,-1,-.05),8); c.hand("r",.05,.62,w(-.01,-.15),0,(.09,-.06,0))
    for i in range(3): c.key(.82+i*.36,r=w(.055,.50)); c.key(1.0+i*.36,r=w(-.02,-.25))
    c.hand("r",1.95,2.75,None,0,(.07,-.05,0)).key(.6,head=[-2,-4,7],spine=b["spine"]+[-1,-4,3]).key(1.9,head=[-2,-4,8],spine=b["spine"]+[-1,-4,3]); return c
WAY = (.06,-.12,0)
def scratch(A):
    b = stand(A); c = Clip(A,"ScratchHead",3.9,[(0,"Calm"),(.5,"Worried"),(2.0,"Bored"),(3.0,"Calm")],tip="scratches the side of her head and thinks"); q = lambda z, y: side(.150,y-.095,z-.075,(1,.15,-.55),(-.50,.25,.83),(-.80,.30,-.35),50); c.hand("l",.15,.95,q(1.455,.085),-1,WAY)
    for i in range(4): c.key(1.15+i*.38,l=q(1.478,.075)); c.key(1.34+i*.38,l=q(1.452,.092))
    c.hand("l",2.6,3.5,None,0,WAY).key(.9,head=[9,-9,-9],spine=b["spine"]+[2,-3,-2]).key(2.4,head=[7,-14,-10],spine=b["spine"]+[2,-4,-2]); return c
def cross(A):
    b = stand(A); c = Clip(A,"CrossArms",6.4,[(0,"Calm"),(.9,"Bored"),(2.9,"Wary"),(4.4,"Calm")],loop=(1.5,4.9),tip="folds her arms and waits"); L = side(-.030,-.205,1.085,(1,-.15,-.5),(-.95,-.05,.16),(.05,1,-.25),22); R = side(-.040,-.170,1.045,(1,-.15,-.5),(-.95,.25,.20),(.05,1,-.1),22); c.hand("l",.15,1.15,L,0,(.06,-.16,-.01)).hand("r",.05,.95,R,0,(.06,-.10,-.01)).key(5.2,l=L).key(5.25,r=R).hand("l",5.2,6.1,None,0,(.06,-.16,-.01)).hand("r",5.25,6.2,None,0,(.06,-.10,-.01))
    c.key(1.3,spine=b["spine"]+[3,2,0],head=[3,0,-3]).key(1.5,head=[3,4,-3],spine=b["spine"]+[3,2,0]).key(2.6,head=[4,-20,-4]).key(3.7,head=[2,16,3]).key(4.9,head=[3,4,-3],spine=b["spine"]+[3,2,0]); return c
def chat(A):
    b = stand(A); k = {"Brawler":1.25,"Smith":.8}.get(A.name,1.); c = Clip(A,"Chat",5.6,[(0,"Smile"),(1.4,"Calm"),(2.6,"Smile"),(4.0,"Happy"),(5.0,"Smile")],tip="talks with her hands"); up = lambda y, z, x=.215: side(x,y,z,(1,.5,-.6),(-.05,-1,.22),(-.25,-.25,1),20); c.hand("r",.1,.7,up(-.30,1.08),0,(.05,-.05,0)).key(1.05,r=up(-.33,1.12,.235)).key(1.4,r=up(-.30,1.07)).key(1.9,r=up(-.31,1.10,.25)).hand("r",2.1,2.8,None)
    c.hand("l",2.3,2.95,up(-.29,1.06),0,(.05,-.05,0)).key(3.3,l=up(-.33,1.12,.24)).key(3.7,l=up(-.29,1.06)).hand("r",3.5,4.1,up(-.29,1.05),0,(.05,-.05,0)).key(4.2,l=up(-.30,1.12,.30)).key(4.45,r=up(-.30,1.12,.30)).hand("lr",4.7,5.35,None)
    for t, h in ((.5,[4,3,2]),(.8,[-3,3,3]),(1.2,[5,2,0]),(1.8,[-2,-6,-4]),(2.5,[3,-4,0]),(3.0,[-4,5,5]),(3.5,[4,5,3]),(4.2,[-6,0,-5]),(4.8,[3,2,0])): c.key(t,head=np.array(h)*k)
    c.key(1.0,spine=b["spine"]+[2,-5*k,0]).key(2.4,spine=b["spine"]).key(3.3,spine=b["spine"]+[2,6*k,0]).key(4.3,spine=b["spine"]+[-3,0,0]); return c
def laugh(A):
    b = stand(A); c = Clip(A,"Laugh",3.4,[(0,"Smile"),(.3,"Happy"),(2.6,"Smile")],tip="laughs out loud"); belly = side(.030,-.190,1.000,(1,.2,-.2),(-1,-.1,.05),(0,1,0),16); c.hand("l",.1,.6,belly,0,(.06,-.10,0)).key(2.5,l=belly).hand("l",2.5,3.2,None).key(.35,spine=b["spine"]+[-6,0,0],head=[-12,0,3])
    for i in range(7): c.key(.55+i*.26,spine=b["spine"]+[(-4,1)[i%2]+i*.9,0,0],head=[(-9,-2)[i%2]+i*1.2,0,3],hip=b["hip"]+[0,0,-.006*(i%2)])
    return c
def shift(A):
    """Takes the weight off one leg and puts it on the other for a while."""
    b = stand(A); c = Clip(A,"ShiftWeight",5.0,[(0,"Calm"),(2.2,"Bored"),(3.8,"Calm")],tip="shifts her weight to the other leg"); m = np.array([-1,1,1]); n = np.array([1,-1,-1]); w = dict(hip=b["hip"]*m,turn=b["turn"]*n,spine=b["spine"]*n,head=b["head"]*n+[2,6,0]); c.key(.3,**{k:b[k] for k in w}).key(.9,hip=[0,0,-.006]).key(1.4,**w).key(3.6,**w).key(4.1,hip=[0,0,-.006]); x = b["rf"] if A.name == "Brawler" else b["lf"]; return c
def warm(A):
    b = stand(A); c = Clip(A,"WarmHands",6.0,[(0,"Calm"),(1.0,"Relaxed"),(2.6,"Smile"),(4.6,"Calm")],loop=(1.4,4.6),tip="holds her hands to the fire"); q = lambda o, z: side(.120+o,-.360,1.010+z,(1,.4,-.7),(-.10,-.80,.60),(0,-1,-.55),10); c.hand("lr",.2,1.1,q(0,0),0,(.04,-.03,-.03)).key(1.4,l=q(0,0),r=q(0,0)).key(2.2,l=q(-.015,.015),r=q(.01,-.01)).key(3.0,l=side(.022,-.300,1.03,(1,.3,-.7),(-.25,-.8,.6),(-1,-.2,0),10),r=side(.022,-.300,1.03,(1,.3,-.7),(-.25,-.8,.6),(-1,-.2,0),10))
    for i in range(3): s_ = .022*(1 if i%2 else -1); c.key(3.2+i*.2,l=side(.022,-.300+s_,1.03+s_,(1,.3,-.7),(-.25,-.8,.6),(-1,-.2,0),10),r=side(.022,-.300-s_,1.03-s_,(1,.3,-.7),(-.25,-.8,.6),(-1,-.2,0),10))
    c.key(4.3,l=q(0,0),r=q(0,0)).key(4.6,l=q(0,0),r=q(0,0)).hand("lr",4.8,5.7,None,0,(.04,-.03,-.03)).key(1.4,spine=b["spine"]+[7,0,0],head=[6,0,0]).key(4.6,spine=b["spine"]+[7,0,0],head=[6,0,0]); return c
# ------------------------------------------------------------------------------------------------ her own habits
def boxing(A):
    b = stand(A); c = Clip(A,"ShadowBox",5.0,[(0,"Calm"),(.5,"Angry"),(1.5,"Shout"),(1.9,"Angry"),(3.0,"Shout"),(3.6,"Smile"),(4.3,"Wink")],tip="throws a few punches at the air"); gl = side(.090,-.265,1.265,(.7,.3,-1),(-.18,-.45,1),(-1,.35,.15),88); gr = side(.085,-.190,1.255,(.7,.3,-1),(-.18,-.40,1),(-1,.35,.15),88); jab = side(.035,-.545,1.300,(1,.1,-.5),(-.06,-1,0),(-.15,0,-1),90); hook = side(-.02,-.47,1.285,(1,-.1,.1),(-.72,-.70,0),(.1,.1,-1),90); st = .060
    F = lambda y, x=.110: y; c.feet_step("l",.15,.48,[.110,-.135,-4],.04); c.feet_step("r",.35,.70,[.120,.120,28],.04); g = dict(turn=[4,-22,0],spine=[5,-6,0],head=[2,24,0]); c.hand("l",.1,.65,gl,0,(.05,-.10,0)).hand("r",.1,.65,gr,0,(.05,-.10,0)).key(.8,**g,hip=[0,-.005,-.050])
    for t, h in ((1.20,-.040),(1.45,-.055),(2.15,-.040),(2.4,-.055)): c.key(t,hip=[0,-.012,h])
    for t in (1.35,1.85): c.key(t,l=gl,r=gr).key(t+.14,l=jab,turn=[6,-34,0],spine=[6,-14,0],head=[2,42,0]).key(t+.20,l=jab).key(t+.42,l=gl,**g)
    c.key(2.75,l=gl,r=gr,**g,hip=[0,-.012,-.050]).key(2.97,r=hook,turn=[7,24,0],spine=[7,26,0],head=[2,-40,0],hip=[0,-.035,-.055]).key(3.05,r=hook,turn=[7,26,0],spine=[7,27,0]).key(3.40,r=gr,**g,hip=[0,-.010,-.045]).key(3.55,l=gl,r=gr,**g)
    c.feet_step("r",3.75,4.15,c.base["rf"][[0,1,3]],.04); c.feet_step("l",4.1,4.5,c.base["lf"][[0,1,3]],.04); c.hand("lr",3.7,4.55,None,0,(.06,-.08,0)); return c
def brow(A):
    b = stand(A); c = Clip(A,"WipeBrow",3.8,[(0,"Calm"),(.6,"Relaxed"),(2.6,"Calm")],tip="wipes the sweat off her brow"); q = lambda x: side(x,-.150,1.490,(1,-.25,-.15),(-1,-.10,.18),(0,-.5,-1),30); c.hand("r",.15,.85,q(.085),-1,(.10,-.10,0)).key(1.55,r=q(-.045)).key(1.75,r=q(-.050)); fl = side(.330,-.190,1.10,(1,.4,-.6),(.35,-.5,-.85),(-.5,-.2,-.9),14); c.hand("r",1.75,2.25,fl,0,(.05,-.05,0)).key(2.45,r=fl+np.array([.02,-.01,-.06]+[0]*10)).hand("r",2.5,3.4,None,0,(.02,-.02,0)).key(.8,head=[10,-6,-3],spine=b["spine"]+[4,0,0]).key(1.6,head=[8,9,3],spine=b["spine"]+[4,0,0]).key(2.3,head=[-4,-4,0],spine=b["spine"]+[-3,0,0]); return c
def shade(A):
    b = stand(A); c = Clip(A,"ShadeEyes",5.2,[(0,"Calm"),(.7,"Wary"),(3.6,"Smile")],tip="shades her eyes and scouts the distance"); q = side(.055,-.158,1.500,(1,-.25,.05),(-.97,-.20,.10),(0,.15,-1),4); c.hand("r",.1,.85,q,-1,(.10,-.10,0)).key(4.1,r=q,rw=[-1]).hand("r",4.1,4.95,None,0,(.10,-.10,0)); u = lambda y, h=0: dict(head=[-3+h,y*.62,0],spine=b["spine"]+[3,y*.38,0],turn=b["turn"]+[1,y*.10,0]); c.key(.85,**u(4)).key(1.7,**u(46,-2)).key(2.3,**u(49,-3)).key(3.3,**u(-38,-1)).key(4.0,**u(-41)); return c
# ------------------------------------------------------------------------------------------------ floor and seat
BACK = 164.; FLAT = lambda x, y, e=(.6,1,.2), h=(.1,-1,0), c=8, z=.050: side(x,y,z,e,h,(0,0,-1),c)
def rest(A, c, t, hands="lr", gap=.004, parts=("Pants",)):
    """Lifts hands out of whatever they lie on at second t and returns their places in the room."""
    p = c.at(t); c.done = False; out = {}
    for _ in range(4):
        A.solve(p); S = np.concatenate([A.points(i) for i, n in enumerate(A.parts) if n.startswith(parts)])
        for h in hands:
            k = h.upper(); V = np.concatenate([A.points(i) for i, n in enumerate(A.parts) if n.startswith((f"Hand_{k}",f"Glove_{k}"))]); up = 0.
            for v in V[::3]: q = S[((S[:,:2]-v[:2])**2).sum(1) < .014**2]; up = max(up,(q[q[:,2] < v[2]+.09][:,2].max()-v[2]) if len(q) and (q[:,2] < v[2]+.09).any() else -1)
            p[h][2] += (up+gap)/A.K if up > -.05 else 0
    return {h:p[h].copy() for h in hands}
def drop(A, c, t, hip, n=6, down="seat", z=0.):
    """How high the hips are when knee, seat or belly rests on z at second t."""
    knee = A.H[A.ix["LeftLeg"]][2]; K = A.K; inside = {"knee":lambda v: np.abs(v[:,2]-knee) < .10*K,"seat":lambda v: v[:,2] > knee+.18*K,"belly":lambda v: v[:,2] > knee+.10*K}[down]; off = {"knee":.001,"seat":-.018,"belly":-.008}[down]
    legs = [(i,inside(A.D0[f"{i}_v"])) for i, q in enumerate(A.parts) if (q.startswith(("Pants","Skirt")) and "Strap" not in q) or (down == "knee" and q.startswith("Boot_"))]; legs = [q for q in legs if q[1].any()]           # what is around her knees: trousers, or the tops of long boots
    for _ in range(n): p = c.at(t); c.done = False; p["hip"] = np.array(hip,float); A.solve(p); hip[2] += (off+z-min(A.points(i)[m][:,2].min() for i, m in legs))/K
    return hip
def sit(A, name, e, faces, tip, long=5.0):
    """Down onto the floor behind her: a hand on the knee, a hand on the floor, then she settles. And up again the same way."""
    o = .235; U = 2.25; c = Clip(A,name,U+long+2.35,faces,loop=(U+.35,U+long-.2),tip=tip,near=.8); c.floor = True; c.sway = .7; b = c.base; f = lambda q: [q[0],q[1]+o,*q[2:]]; E = {k:np.array(v,float) for k, v in e.items() if k != "down"}; eh = E["hip"]+[0,o,0]; fx = b["lf"][0]; fz = b["lf"][2]
    c.feet_step("l",.15,.50,[.100,-.065,7],.04); c.key(0,knee=b["knee"],rk=b["rk"],lk=b["lk"]); d, g, u = 1.15, 1.60, U; kn = side(.140,-.330+o,.470,(1,.5,.2),(-.15,-.9,-.35),(0,.3,-1),14); back = E["r"].copy(); back[1] += o; hi = back.copy(); hi[2] += .11; hi[1] -= .03; le = E["l"].copy(); le[1] += o
    D = dict(hip=[-.01,.225,-.560],turn=[26,-16,2],spine=[2,-14,0],head=[-10,18,0]); G = dict(hip=eh+[0,0,-.002],turn=[-2,-5,0],spine=[6,-8,0],head=[2,4,0]); Ee = dict(hip=eh,turn=E["turn"],spine=E["spine"],head=E["head"])
    def pose(t, s_): c.key(t,**s_)
    def way(T, sg):                                        # sg 1: down from T on. -1: the same backwards, up to T
        q = lambda t: T+sg*t
        pose(q(.45),dict(hip=[0,.110,-.240],turn=[28,-6,0],spine=[4,-8,0],head=[-12,8,0])); pose(q(d),D); pose(q(d+.22),dict(hip=[.02,.262,-.690],turn=[10,-12,1],spine=[4,-12,0],head=[-2,14,0])); pose(q(g),G); pose(q(u),Ee)
        c.key(q(.2),knee=[0,-1,.1]).key(q(d),knee=E["knee"],rk=[.25,0,0]).key(q(g),rk=[.30,0,0],lk=[0,0,0]).key(q(u-.1),rk=E["rk"],lk=E["lk"]); c.key(q(.15),rk=[0,0,0],lk=[0,0,0])
        c.key(q(g),lf=[.100,-.065,fz,7,0],rf=[fx,b["rf"][1],fz,10,0],toe_l=[0],toe_r=[0]).key(q(g+.24),rf=f([.070,-.230,.120,34,10]),toe_r=[4],lf=[*(np.array([.100,-.065])+(f(E["lf"])[:2]-np.array([.100,-.065]))*.5),fz+.05,(7+E["lf"][3])/2,E["lf"][4]+4]).key(q(u),lf=f(E["lf"]),rf=f(E["rf"]),toe_l=[E["toe"][0]],toe_r=[E["toe"][1]])
        c.key(q(.45),l=side(.235,-.16,.70,(1,.6,.1),(0,-.6,-.9),(-.4,.2,-.9),16),lw=[1]).key(q(d-.05),l=kn,lw=[1]).key(q(g),l=kn).key(q(g+.30),l=side(.400,.10,.330,(1,.6,.2),(.4,-.2,-.9),(-.3,0,-1),12) if abs(le[2]-kn[2]) > .2 else (kn+le)/2).key(q(u),l=le,lw=[1]); c.key(q(.55),r=side(.330,.24,.420,(.6,1,.2),(.4,.2,-.8),(0,-.3,-1),12),rw=[1]).key(q(d-.06),r=hi).key(q(d+.10),r=back,rw=[1]).key(q(u),r=back,rw=[1])
    way(.0,1); c.key(.15,rf=b["rf"]); T = c.sec; M = T-.15; c.key(M-.38,lf=[.100,-.065,fz,7,0],toe_l=[0]); way(T-.18,-1); c.feet_step("l",T-.40,T-.05,[fx,b["lf"][1],0],.04); c.key(T-.02,rf=b["rf"])
    a, z_ = c.loop; drop(A,c,a+.3,eh)
    for k in c.k["hip"]:
        if abs(k-U) < .02 or abs(k-(T-.18-U)) < .02: c.k["hip"][k] = eh.copy()
    for t in (a,z_): c.key(t,hip=eh,spine=E["spine"],head=E["head"],l=le,r=back,turn=E["turn"])
    m = (a+z_)/2; c.key(a+.9,head=E["head"]+[2,22,0],spine=E["spine"]+[0,4,0]).key(m,head=E["head"]+[-6,-18,4]).key(m+.9,head=E["head"]+[-4,-12,-3],spine=E["spine"]+[1,-3,0]); c.eh = eh; c.le = le; c.back = back; return c
def sit_cross(A): import floor_poses as fp; e = fp.POSES["sit_cross"]; return sit(A,"SitCross",e,[(0,"Calm"),(2.2,"Relaxed"),(3.6,"Calm"),(5.2,"Smile"),(7.2,"Calm")],"sits down cross-legged and leans back on her hands")
def sit_knee(A): import floor_poses as fp; e = fp.POSES["sit_knee"]; return sit(A,"SitKnee",e,[(0,"Calm"),(2.4,"Smile"),(4.0,"Bored"),(5.6,"Calm")],"sits on the floor, one arm on her knee")
def kneel(A):
    """One long step, down on the right knee, the left follows, and she sits back on her heels."""
    import floor_poses as fp; E = {k:np.array(v,float) for k, v in fp.POSES["kneel"].items() if k != "down"}; c = Clip(A,"Kneel",11.2,[(0,"Calm"),(2.8,"Relaxed"),(4.6,"Calm"),(6.2,"Smile"),(8.0,"Calm")],loop=(3.3,7.6),tip="kneels down and rests her hands in her lap",near=.9); c.floor = True; c.sway = .7; b = c.base; o = -.300; fz = b["lf"][2]; fx = b["lf"][0]; T = c.sec
    S = lambda y: y+o+.0; eh = E["hip"]+[0,o,0]; lf = E["lf"]+[0,o,0,0,0]; rf = E["rf"]+[0,o,0,0,0]
    def way(T0, sg):
        q = lambda t: T0+sg*t; c.key(q(0),lf=b["lf"],rf=b["rf"],toe_l=[0],toe_r=[0]).key(q(.14),lf=[fx,-.03,.130,5,32],toe_l=[12]).key(q(.42),lf=[.098,-.40,.145,5,8],toe_l=[0]).key(q(.64),lf=[.100,-.66,.093,4,-8],toe_l=[-5]).key(q(.74),lf=[.100,-.68,fz,4,0],toe_l=[0]); d, u, w, f = 1.20, 1.80, 2.35, 2.80
        c.key(q(.18),rf=b["rf"],toe_r=[0]).key(q(.62),rf=[fx*.95,b["rf"][1]+.004,.128,4,48],toe_r=[6]).key(q(d),rf=[.080,b["rf"][1]+.010,.118,2,72],toe_r=[4]).key(q(u),rf=[.077,b["rf"][1]-.002,.118,0,74],toe_r=[10]).key(q(u+.30),rf=[rf[0],rf[1],.085,rf[3],120],toe_r=[80]).key(q(w),rf=rf,toe_r=[BACK])
        c.key(q(d+.08),lf=[.100,-.68,fz,4,0],toe_l=[0]).key(q(d+.24),lf=[.098,-.60,.120,3,30],toe_l=[10]).key(q(d+.44),lf=[.090,-.30,.150,1,62],toe_l=[30]).key(q(u),lf=[lf[0],lf[1],.115,0,78],toe_l=[30]).key(q(u+.30),lf=[lf[0],lf[1],.085,lf[3],122],toe_l=[82]).key(q(w),lf=lf,toe_l=[BACK])
        B = lambda y, z, p=2., yw=0., sp=(0,0,0), hd=(0,0,0): dict(hip=[0,y,z],turn=[p,yw,0],spine=sp,head=hd)
        for t, k in ((.45,B(-.17,-.130,8,3,(-2,-5,0),(-2,3,0))),(d-.05,B(-.370,-.405,5,2,(-1,-3,0),(3,2,0))),(d+.12,B(-.380,-.412,5,1,(0,-2,0),(4,1,0))),(u,B(-.400,-.408,7,0,(0,0,0),(4,0,0))),(u+.18,B(-.395,-.412,9,0,(0,0,0),(5,0,0))),(w-.02,B(-.330,-.535,17,0,(-2,0,0),(2,0,0))),(f,dict(hip=eh,turn=E["turn"],spine=E["spine"],head=E["head"]))): c.key(q(t),**k)
        on = side(.115,-.480,.560,(1,.6,.1),(-.15,-1,-.05),(0,.1,-1),14); pre = side(.150,-.385,.330,(1,.5,.1),(-.2,-1,-.3),(0,.1,-1),14); lh = E["l"]+np.array([0,o]+[0]*11); rh = E["r"]+np.array([0,o]+[0]*11); c.lh, c.rh = lh, rh
        c.key(q(.40),l=side(.225,-.30,.76,(1,.6,.1),(-.1,-.8,-.7),(-.5,.2,-.9),16),lw=[1]).key(q(d-.10),l=on,lw=[1]).key(q(d+.15),l=on).key(q(u+.1),l=side(.190,-.47,.450,(1,.5,.1),(-.1,-1,-.3),(-.2,.1,-1),14)).key(q(w),l=pre).key(q(f),l=lh,lw=[1]); c.key(q(.55),r=side(.290,-.34,.72,(.8,.8,0),(0,-.5,-.9),(-.8,.2,-.3),20),rw=[1]).key(q(d),r=side(.270,-.42,.56,(.8,.8,0),(0,-.5,-.9),(-.8,.2,-.3),20)).key(q(u+.1),r=side(.200,-.47,.450,(1,.5,.1),(-.1,-1,-.3),(-.2,.1,-1),14)).key(q(w),r=pre).key(q(f),r=rh,rw=[1])
        c.key(q(.2),knee=[0,-1,0]).key(q(d-.3),knee=[0,-1,0]).key(q(d),knee=[0,-1,-.15]).key(q(f),knee=E["knee"])
    way(.1,1); way(T-.1,-1); a, z = c.loop; drop(A,c,a+.3,eh,down="knee"); fl = (.1+2.8,T-.1-2.8)
    for t in (*fl,a,z): c.key(t,hip=eh,turn=E["turn"],spine=E["spine"],head=E["head"])
    r = rest(A,c,a+.2); [c.key(t,**r) for t in (*fl,a,z)]; m = (a+z)/2; c.key(a+.9,head=E["head"]+[6,0,3]).key(m,head=E["head"]+[-4,26,0],spine=E["spine"]+[0,5,0]).key(m+1.,head=E["head"]+[-3,-20,0],spine=E["spine"]+[0,-4,0]); return c
def stool(A, seat=.448):
    """Sits down on a stool right behind her: steps back against it, leans forward, and lowers herself. The clip starts with her back to the stool, .37 m in front of its middle."""
    o = .37; K = A.K; z = seat/K; c = Clip(A,"SitStool",11.0,[(0,"Calm"),(1.8,"Relaxed"),(3.4,"Calm"),(5.0,"Smile"),(7.4,"Bored"),(8.8,"Calm")],loop=(2.1,8.6),tip="sits down on a stool",near=0); c.seat = (o*K,seat); b = c.base; c.key(.5,tail=[0,0]).key(1.3,tail=[16,46]).key(9.7,tail=[16,46]).key(10.5,tail=[0,0]); T = c.sec; fx, fy, fz = b["lf"][:3]; hp = np.array([0,o,-.3]); E = dict(turn=[-4,0,0],spine=[6,0,0],head=[3,0,0]); th = side(.105,-.02,.56,(1,.5,.1),(-.28,-1,-.15),(0,.1,-1),14); c.key(0,knee=b["knee"]); ff = lambda s_: [.115,fy-.075,fz,10,0]
    c.feet_step("l",.05,.42,ff(1)[:2]+[10],.035); c.feet_step("r",.28,.62,[.115,fy-.02,10],.03)
    for q in (lambda t: t, lambda t: T-t): c.key(q(.75),hip=[0,.060,-.110],turn=[24,0,0],spine=[6,0,0],head=[-12,0,0]).key(q(1.20),hip=[0,.235,-.320],turn=[34,0,0],spine=[6,0,0],head=[-16,0,0]).key(q(1.55),hip=hp,turn=[14,0,0],spine=[6,0,0],head=[-4,0,0]).key(q(1.95),hip=hp,**E); c.key(q(1.2),l=side(.150,-.13,.60,(1,.6,0),(-.1,-1,-.4),(0,.1,-1),14),r=side(.150,-.13,.60,(1,.6,0),(-.1,-1,-.4),(0,.1,-1),14),lw=[1],rw=[1]).key(q(.55),l=side(.21,-.14,.80,(1,.7,0),(-.1,-.8,-.6),(-.4,.1,-.9),16),r=side(.21,-.14,.80,(1,.7,0),(-.1,-.8,-.6),(-.4,.1,-.9),16),lw=[1],rw=[1]).key(q(1.9),l=th,r=th)
    c.feet_step("r",T-.62,T-.28,[fx,fy,0],.03); c.feet_step("l",T-.42,T-.05,[fx,fy,0],.035); a, e = c.loop; c.key(a+.3,hip=hp); drop(A,c,a+.3,hp,down="seat",z=seat)
    for t in (1.55,1.95,T-1.95,T-1.55,a+.3): c.key(t,hip=hp)
    c.key(a,hip=hp,**E).key(e,hip=hp,**E); r = rest(A,c,a+.1); [c.key(t,**r) for t in (1.9,a,a+.5,e,T-1.9)]; m = (a+e)/2; kn = {}
    c.key(a+1.,head=[4,24,0],spine=[6,5,0]).key(a+2.2,head=[-2,-22,3],spine=[7,-5,0]).key(m+.6,head=[8,0,0],spine=[13,0,0],turn=[2,0,0]).key(m+2.,head=[2,10,-4],spine=[9,3,0],turn=[0,0,0]); return c
def crawl(A):
    """Down to her hands and knees, a look at something on the floor, and up again. From kneeling, so it starts like Kneel."""
    k = kneel(A); c = Clip(A,"CheckFloor",11.2,[(0,"Calm"),(2.9,"Wary"),(5.2,"Surprised"),(6.0,"Smile"),(7.8,"Calm")],loop=(4.3,6.8),tip="goes down on her hands and knees and looks for something on the floor",near=1.1); c.floor = True; c.sway = .7; c.k = {n:dict(v) for n, v in k.k.items()}; a, z = 2.9, c.sec-2.9
    for n in c.k: c.k[n] = {t:v for t, v in c.k[n].items() if t <= a+1e-6 or t >= z-1e-6}
    i = A.ix; y = k.last("lf",4)[1]; h = [0,y-.440,-.452]; P = dict(hip=h,turn=[88,0,0],spine=[-4,0,0],head=[-46,0,0]); H_ = FLAT(.150,y-.850); q = lambda s_, t: (a+t if s_ > 0 else z-t); drop(A,c,5.,h,0)
    for s_ in (1,-1): c.key(q(s_,.45),l=side(.150,y-.64,.16,(.6,1,.2),(0,-1,-.3),(0,-.2,-1),10),r=side(.150,y-.60,.18,(.6,1,.2),(0,-1,-.3),(0,-.2,-1),10),hip=[0,y-.16,-.57],turn=[48,0,0],spine=[2,0,0],head=[-20,0,0]).key(q(s_,.80),l=H_,r=H_,lw=[1],rw=[1]).key(q(s_,1.25),**P,l=H_,r=H_)
    a2, z2 = c.loop; [c.key(t,**P,l=H_,r=H_) for t in (a2,z2)]; c.key(a2+.7,head=[-30,26,0],spine=[-4,8,0]).key(a2+1.6,head=[-34,-24,0],spine=[-4,-8,0]); c.key(q(1,0),knee=[0,-1,-.3]).key(q(1,1.2),knee=[0,-1,-.6]).key(q(-1,1.2),knee=[0,-1,-.6]).key(q(-1,0),knee=[0,-1,-.3]); return c
# ------------------------------------------------------------------------------------------------ dying. The clips end on the floor and stay there. Die_ clips are never picked by herself
def lay(A, c, t, hip, down, n=8):
    """Puts her hips so that nothing of her trunk or head is in the floor at second t, and lets the head down onto it."""
    drop(A,c,t,hip,n,down)
    for _ in range(6): p = c.at(t); c.done = False; p["hip"] = np.array(hip,float); A.solve(p); low = min(A.points(i)[:,2].min() for i, q in enumerate(A.parts) if q.startswith(("Torso","Head_Flesh","Pants","Top","Shirt","Jacket","Apron","Vest","Chest","Pelvis","Thigh"))); hip[2] += max(-.006-low,0)/A.K
    return hip
HIT = lambda b, k=1.: dict(spine=b["spine"]+[20*k,0,0],head=b["head"]+[10*k,0,0],hip=b["hip"]+[0,.050*k,-.030*k],turn=b["turn"]+[6*k,0,0])
def limp_tail(c, t0, t1, lift, swing): return c.key(t0,tail=[0,0],wag=c.base["wag"]).key(t1,tail=[lift,swing],wag=[0])
WOUND = lambda x=.030, z=1.000: side(x,-.185,z,(1,.2,-.2),(-1,-.1,.05),(0,1,0),24)
def to_knees(c, t, b, y=0., d=.42):
    """Both knees give out: from standing at t onto her knees at t+d. y: where her feet stand."""
    fy = b["lf"][1]+y; fz = b["lf"][2]; k1 = lambda z, p: [.092,fy,z,3,p]; c.key(t,lf=[b["lf"][0],fy,fz,0,0],rf=[b["rf"][0],fy,fz,0,0],toe_l=[0],toe_r=[0],knee=[0,-1,0])
    c.key(t+d*.5,lf=k1(.105,30),rf=k1(.103,27),hip=[.012,y-.165,-.175],turn=[10,0,2],toe_l=[2],toe_r=[2]).key(t+d,lf=k1(.118,74),rf=k1(.118,74),toe_l=[10],toe_r=[10],hip=[0,y-.395,-.418],turn=[9,0,0],knee=[0,-1,-.15]); return fy
def die_knees(A):
    b = stand(A); c = Clip(A,"Die_Knees",4.6,[(0,"Shout"),(.45,"Worried"),(1.9,"Surprised"),(2.6,"Out")],tip="hit in the belly: she folds, drops to her knees, looks up, and falls on her face",near=1.2,cat="death"); c.floor = c.stay = True; c.sway = .5
    c.key(.16,**HIT(b)).key(.55,**HIT(b,.8)).hand("r",.05,.40,WOUND(),0,(.05,-.08,0)).hand("l",.10,.60,WOUND(.02,.95),0,(.06,-.10,0)).key(.9,**HIT(b,1.1)); to_knees(c,1.0,b); T = 1.42
    c.key(T,spine=[16,0,0],head=[14,0,0]).key(T+.14,spine=[24,0,0],head=[20,0,0],hip=[0,-.385,-.430]).key(2.25,spine=[2,6,3],head=[-22,8,4],hip=[.01,-.390,-.418],turn=[2,0,2]); limp = lambda s_: side(.235+s_,-.42,.43,(1,.6,.1),(0,-.25,-1),(-1,.2,0),26)
    c.key(1.9,l=WOUND(.02,.95),r=WOUND(),lw=[0],rw=[0]).key(2.35,l=limp(0),r=limp(.015),lw=[1],rw=[1]).key(2.55,head=[-10,12,8],spine=[6,6,4],turn=[6,0,3]); o = -.86; hp = np.array([0,.02+o,-.77]); F = 3.10
    c.key(2.72,hip=[0,-.45,-.440],turn=[26,0,2],spine=[6,2,2],head=[10,10,6]).key(2.92,hip=[0,-.63,-.600],turn=[62,0,1],spine=[0,0,0],head=[4,24,6],knee=[0,-.7,-.7]); ft = lambda x, t_: [x,-.035,.066,t_,BACK]
    c.key(2.80,lf=[.092,b["lf"][1],.116,3,80],rf=[.092,b["lf"][1],.116,3,80],toe_l=[14],toe_r=[14]).key(F+.10,lf=ft(.110,10),rf=ft(.085,2),toe_l=[BACK],toe_r=[BACK])
    E = dict(turn=[89,0,0],spine=[-7,0,0],head=[-16,58,10]); c.key(2.92,l=side(.33,-1.02,.22,(1,.6,.3),(.3,-1,-.3),(-.3,0,-1),22),r=side(.25,-1.20,.30,(1,.6,.3),(0,-1,-.2),(0,0,-1),20),lw=[1],rw=[1])
    LA, RA = FLAT(.395,-1.03,(.8,.6,.3),(.55,.75,0),24), FLAT(.235,-1.62,(1,.2,.3),(-.15,-1,0),22); c.key(F,hip=hp,knee=[0,-.2,-1],**E,l=LA,r=RA).key(4.2,hip=hp,**E,l=LA,r=RA); lay(A,c,4.2,hp,"belly")
    c.key(F,hip=hp).key(F+.12,hip=hp+[0,0,.014],spine=[-9,0,0],head=[-20,58,10]).key(F+.26,hip=hp,**E).key(4.2,hip=hp,**E).key(4.6,hip=hp,**E); return limp_tail(c,2.7,F+.5,-74,14)
def die_back(A):
    b = stand(A); c = Clip(A,"Die_Back",4.2,[(0,"Surprised"),(.5,"Shout"),(1.5,"Worried"),(2.2,"Out")],tip="hit high: she staggers back two steps, the legs fold, and she lands on her back",near=1.3,cat="death"); c.floor = c.stay = True; c.sway = .5; fx, fy, fz = b["lf"][:3]
    fling = lambda x, y, z: side(x,y,z,(.8,.7,-.2),(.5,-.6,.2),(-.4,-.6,-.5),18); c.key(.14,spine=[-15,6,0],head=[16,-6,0],hip=b["hip"]+[0,-.035,-.010],turn=[-3,6,0]).key(.50,spine=[-4,-4,0],head=[2,4,0],hip=[.01,.10,-.050],turn=[-7,0,0]); c.hand("l",.03,.30,fling(.38,-.28,1.08),0,(.05,-.05,0)).hand("r",.03,.34,fling(.36,-.24,1.02),0,(.05,-.05,0))
    c.feet_step("r",.16,.48,[fx+.02,fy+.27,12],.05); c.feet_step("l",.50,.84,[fx+.03,fy+.44,10],.05); c.key(.86,hip=[-.01,.34,-.075],turn=[-10,0,-2],spine=[8,-6,0],head=[14,6,0]).hand("r",.55,1.0,WOUND(.03,1.10),0,(.05,-.08,0)).key(.95,l=fling(.36,-.20,.96)); c.feet_step("r",.90,1.22,[fx+.03,fy+.52,14],.04)
    c.key(1.22,hip=[0,.46,-.100],turn=[-6,0,0],spine=[16,0,3],head=[12,0,4]); y = .62; hp = np.array([0,1.04,-.79]); S = 1.72; f1 = [fx+.03,fy+.44,fz,12,0]; f2 = [fx+.03,fy+.52,fz,16,0]; c.key(1.30,lf=f1,rf=f2,l=fling(.34,-.10,.92),r=WOUND(.03,1.10),lw=[0],rw=[0])
    c.key(1.50,hip=[0,.72,-.400],turn=[6,0,2],spine=[20,0,3],head=[10,0,5],knee=[0,-1,.1]).key(S,hip=[0,.93,-.735],turn=[-14,0,2],spine=[22,0,3],head=[16,0,4]); E = dict(turn=[-88,0,0],spine=[5,0,0],head=[4,34,6])
    c.key(S,l=side(.36,1.06,.24,(.5,1,.2),(.4,.6,-.8),(0,0,-1),12),lw=[1],r=side(.30,1.00,.30,(.5,1,.2),(.3,.5,-.8),(0,0,-1),14),rw=[1]).key(S+.20,hip=hp+[0,0,.01],turn=[-58,0,1],spine=[16,0,2],head=[22,6,4]).key(S+.40,hip=hp,**E).key(S+.50,hip=hp,turn=[-86,0,0],spine=[8,0,0],head=[12,30,6]).key(S+.66,hip=hp,**E).key(3.9,hip=hp,**E)
    LA, RA = side(.60,hp[1]+.30,.046,(.4,.4,-.6),(1,.25,0),(0,0,1),30), side(.37,hp[1]-.02,.046,(.9,.3,-.4),(.35,-1,0),(0,0,1),32); c.key(S+.42,l=LA,r=RA,lw=[1],rw=[1]).key(3.9,l=LA,r=RA)
    c.key(S+.1,lf=f1,rf=f2,toe_l=[0],toe_r=[0]).key(S+.38,lf=[.150,hp[1]-.60,.120,14,-14],rf=[.150,hp[1]-.50,.110,18,-4]).key(S+.80,lf=[.140,hp[1]-.735,.056,26,-62],rf=[.230,hp[1]-.60,.054,48,-52],toe_l=[-62],toe_r=[-52],lk=[.1,0,.3],rk=[1.1,0,.2],knee=[0,-.5,1]).key(S,lk=[0,0,0],rk=[0,0,0],knee=[0,-1,.4]); lay(A,c,3.9,hp,"seat")
    for t, z in ((S+.20,.012),(S+.40,0),(S+.50,.008),(S+.66,0),(3.9,0),(4.2,0)): c.key(t,hip=hp+[0,0,z])
    return limp_tail(c,S-.4,S+.1,-70,40)
def mirror(c):
    """The same for the other side."""
    k = c.k; n = {"l":"r","r":"l"}; o = {}
    for a, v in k.items():
        t = a if a in ("hip","turn","spine","head","knee","froll","tail","wag","breath") else a[:-1]+n[a[-1]] if a.startswith("toe_") else n[a[0]]+a[1:]; f = {"hip":[-1,1,1],"turn":[1,-1,-1],"spine":[1,-1,-1],"head":[1,-1,-1],"knee":[-1,1,1],"tail":[1,-1]}.get(a)
        o[t] = {x:(np.array([-y[1],-y[0]]) if a == "froll" else y*np.array(f) if f else y) for x, y in v.items()}
    c.k = o; return c
def die_side(A):
    b = stand(A); c = Clip(A,"Die_Side",4.4,[(0,"Shout"),(.5,"Worried"),(1.9,"Bored"),(2.7,"Out")],tip="hit in the side: she holds the wound, sinks onto one knee, and tips over sideways",near=1.3,cat="death"); c.floor = c.stay = True; c.sway = .5; fx, fy, fz = b["lf"][:3]; w1, w2 = WOUND(-.06,1.02), WOUND(-.02,.96)
    c.key(.16,spine=[14,10,-12],head=[6,-8,-8],hip=b["hip"]+[-.03,.02,-.02],turn=[4,6,-4]).hand("r",.04,.42,w1,0,(.06,-.10,0)).hand("l",.10,.52,w2,0,(.05,-.08,0)).key(.7,spine=[22,6,8],head=[14,-4,6],hip=[.03,.01,-.060],turn=[6,0,3]); c.feet_step("l",.55,.88,[fx+.05,fy-.24,8],.05)
    K1 = [.090,fy+.004,.118,4,72]; L1 = [fx+.05,fy-.24,fz,8,0]; c.key(1.05,hip=[.03,-.06,-.130],turn=[10,0,3],spine=[22,4,6],head=[12,0,6],rf=b["rf"],toe_r=[0]).key(1.42,hip=[.01,-.155,-.405],turn=[10,0,4],spine=[20,0,6],head=[16,0,6],rf=K1,toe_r=[6],lf=L1).key(1.55,spine=[27,0,6],head=[20,0,6]).key(2.05,hip=[.02,-.160,-.410],turn=[8,0,6],spine=[14,4,4],head=[-4,10,8],lf=L1,rf=K1,toe_r=[6]).key(2.05,l=w2,r=w1,lw=[0],rw=[0])
    hp = np.array([.30,-.16,-.72]); E = dict(turn=[6,10,86],spine=[16,0,4],head=[10,0,12]); S = 2.85; c.key(2.40,hip=[.10,-.17,-.440],turn=[10,0,24],spine=[16,2,6],head=[8,4,14]).key(2.62,hip=[.22,-.17,-.600],turn=[8,6,56],spine=[16,0,6],head=[2,2,16]).key(S,hip=hp,**E).key(S+.10,hip=hp+[0,0,.010],head=[14,0,4]).key(S+.25,hip=hp,**E).key(4.1,hip=hp,**E)
    LA = side(hp[0]+.36,-.62,.045,(.6,.6,-.3),(.25,-1,0),(0,0,-1),24); RA = side(-(hp[0]+.22),-.50,.060,(-.3,-.2,1),(-.3,-1,-.2),(0,0,-1),22); c.key(2.62,l=side(hp[0]+.28,-.50,.16,(.6,.6,-.3),(.2,-1,-.3),(0,0,-1),18),lw=[1]).key(2.55,r=w1,rw=[0]).key(S+.02,l=LA,lw=[1]).key(S+.20,r=RA,rw=[1]).key(4.1,l=LA,r=RA)
    c.key(2.40,lf=[fx+.03,fy-.24,.10,6,8],rf=[.095,fy,.116,2,80],toe_l=[0],toe_r=[10]).key(S,lf=[-.30,-.42,.072,0,38],rf=[.235,-.26,.130,0,70],toe_l=[38],toe_r=[70],froll=[62,60]).key(2.3,froll=[0,0]).key(S+.35,lf=[-.34,-.44,.058,0,42],rf=[.27,-.27,.105,0,72],toe_l=[42],toe_r=[72],froll=[76,72]).key(2.3,knee=[0,-1,0]).key(S,knee=[.1,-1,0]); lay(A,c,4.1,hp,"seat")
    for t, z in ((S,0),(S+.10,.010),(S+.25,0),(4.1,0),(4.4,0)): c.key(t,hip=hp+[0,0,z])
    return limp_tail(mirror(c) if A.name == "Scout" else c,2.2,S+.3,-20,0)          # the Scout has her map tubes on the left
def die_slump(A):
    import floor_poses as fp; E = {k:np.array(v,float) for k, v in fp.POSES["kneel"].items() if k != "down"}; b = stand(A); c = Clip(A,"Die_Slump",4.4,[(0,"Shout"),(.4,"Surprised"),(1.3,"Worried"),(2.5,"Out")],tip="her strength runs out: onto her knees, back onto her heels, and her head sinks",near=1.,cat="death"); c.floor = c.stay = True; c.sway = .5
    c.key(.14,spine=[-10,0,4],head=[-12,0,4],hip=b["hip"]+[0,-.02,-.01]).key(.45,**HIT(b,.7)).hand("l",.06,.42,WOUND(.0,1.14),0,(.06,-.10,0)).key(.80,spine=b["spine"]+[10,0,-5],head=b["head"]+[10,0,-6],hip=b["hip"]+[-.03,.01,-.045]); fy = to_knees(c,.88,b,0,.46); o = -.300; eh = E["hip"]+[0,o+.0,0]; T = 1.34
    c.key(T,spine=[14,0,0],head=[8,0,0]).key(T+.14,spine=[21,0,0],head=[18,0,0],hip=[0,-.385,-.430]).key(1.85,spine=[6,0,4],head=[-10,0,6],hip=[0,-.390,-.418],turn=[4,0,2]).key(1.9,l=WOUND(.0,1.14),lw=[0]); S = 2.35; rest_ = lambda x: side(x,-.47,.085,(1,.7,.1),(.15,-.8,-.45),(-.2,.1,-1),34)
    lf, rf = E["lf"]+[0,o,0,0,0], E["rf"]+[0,o,0,0,0]; c.key(1.95,lf=[.092,fy,.118,3,74],rf=[.092,fy,.118,3,74],toe_l=[10],toe_r=[10]).key(2.15,lf=[.08,(fy+lf[1])/2,.088,0,120],rf=[.08,(fy+rf[1])/2,.088,0,120],toe_l=[80],toe_r=[80],hip=[0,-.335,-.530],turn=[12,0,0]).key(S,lf=lf,rf=rf,toe_l=[BACK],toe_r=[BACK],knee=E["knee"])
    P = dict(turn=[7,0,-3],spine=[30,0,-4],head=[34,8,-8]); c.key(S,hip=eh,turn=[2,0,0],spine=[12,0,0],head=[10,0,0]).key(3.1,hip=eh,**P).key(3.3,hip=eh,turn=[7,0,-3],spine=[28,0,-4],head=[30,8,-8]).key(3.6,hip=eh,**P).key(4.1,hip=eh,**P); c.key(1.9,r=b["r"],rw=[0]).key(2.5,l=rest_(.235),r=rest_(.255),lw=[1],rw=[1]).key(4.1,l=rest_(.235),r=rest_(.255)); drop(A,c,4.1,eh,down="knee")
    for t in (S,3.1,3.3,3.6,4.1,4.4): c.key(t,hip=eh)
    return limp_tail(c,1.6,S,-8,24)
EVERY = [idle,walk,strut,hobble,hurt,floor_hurt,yawn,look,wave,scratch,cross,chat,laugh,shift,warm,sit_cross,sit_knee,kneel,crawl,stool,die_knees,die_back,die_side,die_slump]; OWN = {"Brawler":[boxing],"Smith":[brow],"Scout":[shade]}
NOT = {"Singer":("sit_cross","sit_knee"),"Seer":("sit_cross","sit_knee","die_back"),"Scout":("sit_cross","sit_knee","die_back")}                    # her cape has no bones yet and would sink into the floor
# how often she picks what, 1 is normal. Her own habit, and what fits her temper, comes more often
LIKES = {"Singer":dict(Strut=1.8,Laugh=1.5,Chat=1.6,Wave=1.4,Yawn=1.,CrossArms=.5,CheckFloor=.3),"Seer":dict(Strut=1.6,Chat=1.6,Laugh=1.3,LookAround=1.3,Wave=1.2,CrossArms=.9,Yawn=.6,CheckFloor=.3),"Brawler":dict(ShadowBox=2.2,Laugh=1.5,CrossArms=1.3,SitKnee=1.2,Yawn=1,Kneel=.4,CheckFloor=.3,Wave=1.2),"Smith":dict(WipeBrow=2.,CrossArms=1.8,Laugh=.5,Chat=.7,WarmHands=1.5,Yawn=1.1,CheckFloor=.5,Wave=.5),"Scout":dict(ShadeEyes=2.,LookAround=1.8,CheckFloor=1.,Kneel=1.,Chat=1.2,ScratchHead=1.2,CrossArms=.6)}
def clips(A, only=None): L = [f(A) for f in EVERY+OWN.get(A.name,[]) if (not only or f.__name__ in only) and f.__name__ not in NOT.get(A.name,())]; return {c.name:c for c in L}
if __name__ == "__main__":
    for w in ("brawler","smith","scout","singer","seer"): print(w,*(f"\n  {n:14s}{c.sec:5.1f} s  {c.tip}" for n, c in clips(Actor(w)).items()))
