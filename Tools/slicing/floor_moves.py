"""She walks to a marked spot and gets down into a floor pose, step by step. Fully dressed, with hair, tail and soft parts moving along.
python floor_moves.py <character.npz> <folder> <kneel|sit_knee> [every=6] [size=480]      also runs in Blender after --. One picture per frame, 30 per second"""
import os, sys, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import floor_poses as fp, hip_figure as hf, suit_figure as sf
from suit_figure import unit
side = sf.side; BACK = fp.BACK; fp.dr.CALM.update(Pony=(1.8,.75,.17),Back=(1.8,.75,.25),Tail=(1.4,.60,.34))          # nothing whips about while she gets down
def pchip(t, y, x):
    """A smooth curve through the keys that never shoots past them, so a planted foot stays planted."""
    t, y = np.asarray(t,float), np.asarray(y,float); h = np.diff(t); d = np.diff(y,axis=0)/h[:,None]; m = np.zeros_like(y)
    for i in range(1,len(t)-1):
        a, b = d[i-1], d[i]; w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; ok = a*b > 0; m[i] = np.where(ok,(w1+w2)/np.where(ok,w1/np.where(ok,a,1)+w2/np.where(ok,b,1),1),0)
    x = np.clip(x,t[0],t[-1]); i = min(np.searchsorted(t,x,"right")-1,len(t)-2); u = (x-t[i])/h[i]; return y[i]*(1+2*u)*(1-u)**2+m[i]*h[i]*u*(1-u)**2+y[i+1]*u*u*(3-2*u)+m[i+1]*h[i]*u*u*(u-1)
SWING = lambda f: side(.232,.010-f,.850+abs(f)*.10,(.6,1,.0),(.04,-.18-f*.8,-1),(-1,.15,-.1),24)          # f: how far the hand is in front, in meters
def step(y0, y1, x, toe, t0, t1, lift=.075):
    """One step of a foot: the heel comes up first, the foot swings through and lands on the heel."""
    d = t1-t0; y = lambda q: y0+(y1-y0)*q; return [(t0,[x,y0,.0785,toe,0],0),(t0+.18*d,[x,y(.10),.0785+.055,toe,34],14),(t0+.55*d,[x*.93,y(.58),.0785+lift,toe,14],0),(t0+.88*d,[x,y(.985),.0785+.016,toe,-13],-8),(t1,[x,y1,.0785,toe,0],0)]
def body(y, z, pitch=2., yaw=0., tilt=0., x=0., spine=(0,0,0), head=(0,0,0)): return dict(hip=[x,y,z],turn=[pitch,yaw,tilt],spine=list(spine),head=list(head))
class Move:
    """keys: (seconds, pose parts). Feet and body have their own keys, so a foot can stay where it is while the body goes on."""
    def __init__(s, F, name):
        s.F = F; s.K = F.K; end = fp.ground(F,fp.POSES[name]); s.end = end; s.tr = {}
        (s.kneel if name == "kneel" else s.sit)(end)
    def track(s, k, keys): s.tr[k] = ([a for a, _ in keys],[np.asarray(b,float).ravel() for _, b in keys])
    def feet(s, c, keys): s.track(c+"f",[(a,b) for a, b, _ in keys]); s.track("toe_"+c,[(a,[t]) for a, _, t in keys])
    def body(s, keys): [s.track(k,[(t,b[k]) for t, b in keys]) for k in ("hip","turn","spine","head")]
    def arms(s, c, keys):
        """keys: (seconds, hand, True if the numbers are in the room). Everything is turned into places in the room first, so a hand can go from swinging to resting on the floor."""
        o = []; F = s.F
        for t, q, room in keys:
            q = np.array(q,float)
            if not room:
                p = s.at(t,arms=False); D, P = F.solve(p); i = F.ix["Spine2"]; C = D[i]; m = np.array([1 if c == "l" else -1,1,1.]); q[:3] = (P[i]+C@(q[:3]*m*s.K-F.H[i]))*m/s.K; q[6:9] = (C@(q[6:9]*m))*m; q[9:12] = (C@(q[9:12]*m))*m
            for a in (slice(3,6),slice(6,9),slice(9,12)): q[a] = unit(q[a])
            o.append((t,q))
        s.track(c,o)
    def at(s, t, arms=True):
        p = {k:v.copy() for k, v in s.end.items()}; g = lambda k: pchip(*s.tr[k],t)
        for k in ("hip","turn","spine","head","lf","rf","knee","lk","rk")+(("l","r") if arms else ()):
            if k in s.tr: p[k] = g(k)
        p["toe"] = np.array([g("toe_l")[0],g("toe_r")[0]]); p["rest"] = np.zeros(2); p["lw"] = p["rw"] = np.array([1. if arms else 0.]); p["tail"] = np.zeros(2); return p
    def walk(s, y, feet, t):
        """feet: (left or right, from, to) one after another, .46 s each. Returns the body keys of the walk and when it ends."""
        n = len(feet); L = {"l":[],"r":[]}; B = []; now = {"l":y,"r":y}; S = .46; yy = lambda: (now["l"]+now["r"])/2
        for c in "lr": L[c].append((0.,[.095,y,.0785,8 if c == "l" else 10,0],0))
        B.append((0.,body(y+.004,-.006,1))); B.append((t,body(y-.01,-.014,3)))
        for i, (c, to) in enumerate(feet):
            a = t+i*S; b = a+S*1.06; L[c] += [k for k in step(now[c],to,.082,7,a,b)]; mid = y if i == 0 else yy(); now[c] = to; sg = 1 if c == "l" else -1; far = yy(); B.append((a+S*.52,body((mid+far)/2-.03,-.018,4,sg*3,sg*-1.5,-sg*.016,(0,-sg*5,sg*1.5),(-3,sg*2,0)))); B.append((a+S*1.02,body(far-.02,-.040,5,sg*-6,0,0,(0,sg*10,0),(-4,-sg*4,0))))
        return L, B, t+n*S
    def kneel(s, e):
        y = 1.25; L, B, T = s.walk(y,[("r",.86),("l",.46),("r",.125)],.35); ef = {c:list(e[c+"f"]) for c in "lr"}; toe = float(e["toe"][0]); z = float(e["hip"][2])
        a = T-.02; L["l"] += [(a,[.095,.46,.0785,7,0],0),(a+.12,[.095,.40,.130,6,32],12),(a+.36,[.095,-.10,.150,5,8],0),(a+.62,[.100,-.500,.095,4,-8],-5),(a+.72,[.100,-.520,.0785,4,0],0)]                # a long last step
        d = a+1.12; L["r"] += [(a+.10,[.082,.125,.0785,7,0],0),(a+.55,[.080,.130,.128,4,48],6),(d,[.078,.135,.118,2,72],4)]                                              # and down on the right knee
        u = d+.62; L["l"] += [(d+.10,[.100,-.520,.0785,4,0],0),(d+.24,[.098,-.440,.120,3,30],10),(d+.44,[.090,-.120,.150,1,62],30),(u,[ef["l"][0],ef["l"][1],.115,0,78],30)]                          # the left knee follows
        w = u+.55; L["r"] += [(u,[.077,.125,.118,0,74],10),(u+.30,[ef["r"][0],ef["r"][1],.085,ef["r"][3],120],80),(w,ef["r"],toe)]; L["l"] += [(u+.30,[ef["l"][0],ef["l"][1],.085,ef["l"][3],122],82),(w,ef["l"],toe)]; f = w+.42          # feet flat, then she sits back on her heels
        B += [(a+.45,body(-.02,-.130,8,3,0,0,(-2,-5,0),(-2,3,0))),(d-.05,body(-.215,-.405,5,2,0,0,(-1,-3,0),(3,2,0))),(d+.12,body(-.225,-.412,5,1,0,0,(0,-2,0),(4,1,0))),(u,body(-.245,-.408,7,0,0,0,(0,0,0),(4,0,0))),(u+.18,body(-.240,-.412,9,0,0,0,(0,0,0),(5,0,0))),(w-.02,body(-.070,-.535,17,0,0,0,(-2,0,0),(2,0,0))),(f,dict(hip=e["hip"]+[0,0,-.004],turn=[5,0,0],spine=[-1,0,0],head=[4,0,0])),(f+.30,{k:e[k] for k in ("hip","turn","spine","head")})]
        s.body(B); [s.feet(c,L[c]) for c in "lr"]; s.track("knee",[(0,[0,-1,0]),(d-.3,[0,-1,0]),(d,[0,-1,-.15]),(f,e["knee"])]); s.long = f+.30; s.down = a+.4
        P = lambda z_, y_: side(.150,y_,z_,(1,.5,.1),(-.22,-1,-.12),(0,.1,-1),12)
        on = side(.115,-.330,.560,(1,.6,.1),(-.15,-1,-.05),(0,.1,-1),14)                     # the left hand pushes off from the raised knee
        s.arms("l",[(0,SWING(0),0),(.35,SWING(.01),0),(.35+.46,SWING(.13),0),(.35+.92,SWING(-.12),0),(.35+1.38,SWING(.12),0),(a+.55,SWING(-.02),0),(d-.05,on,1),(d+.15,on,1),(u,SWING(.03),0),(w,side(.150,-.235,.330,(1,.5,.1),(-.2,-1,-.3),(0,.1,-1),14),1),(f+.02,e["l"],1),(f+.3,e["l"],1)])
        s.arms("r",[(0,SWING(0),0),(.35,SWING(-.01),0),(.35+.46,SWING(-.12),0),(.35+.92,SWING(.13),0),(.35+1.38,SWING(-.12),0),(a+.55,SWING(.12),0),(d,SWING(.02),0),(u,SWING(.03),0),(w,side(.150,-.235,.330,(1,.5,.1),(-.2,-1,-.3),(0,.1,-1),14),1),(f+.06,e["r"],1),(f+.3,e["r"],1)])
    def sit(s, e):
        y = 1.05; L, B, T = s.walk(y,[("r",.66),("l",.24),("r",-.17),("l",-.30)],.35); E = {c:list(e[c+"f"]) for c in "lr"}; z = float(e["hip"][2]); a = T
        d = a+1.12; g = d+.50; L["r"] += [(a+.05,[.082,-.17,.0785,12,0],0),(d,[.100,-.170,.0785,14,0],0),(g,[.100,-.170,.0785,14,0],0),(g+.20,[.070,-.230,.120,34,10],4),(g+.52,E["r"],0)]; L["l"] += [(a+.10,[.100,-.300,.0785,7,0],0),(g,[.105,-.302,.0785,6,0],0),(g+.30,E["l"],0),(g+.5,E["l"],0)]; f = g+.62
        B += [(a+.12,body(-.215,-.030,4)),(a+.58,body(-.110,-.260,30,-6,0,0,(4,-8,0),(-12,8,0))),(d,body(-.010,-.560,26,-16,2,-.01,(2,-14,0),(-10,18,0))),(d+.22,body(.030,-.680,10,-12,1,0,(4,-12,0),(-2,14,0))),(g,dict(hip=e["hip"]+[0,0,-.004],turn=[-2,-5,0],spine=[6,-8,0],head=[2,4,0])),(f,{k:e[k] for k in ("hip","turn","spine","head")}),(f+.2,{k:e[k] for k in ("hip","turn","spine","head")})]
        s.body(B); [s.feet(c,L[c]) for c in "lr"]; s.track("knee",[(0,[0,-1,0]),(a+.2,[0,-1,.1]),(d,e["knee"]),(f,e["knee"])]); s.track("rk",[(0,[0,0,0]),(a,[0,0,0]),(d,[.25,0,0]),(g,[.30,0,0]),(g+.52,e["rk"]),(f,e["rk"])]); s.long = f+.2; s.down = a+.2
        kn = side(.140,-.330,.470,(1,.5,.2),(-.15,-.9,-.35),(0,.3,-1),14); back = list(e["r"]); hi = list(back); hi[2] += .11; hi[1] -= .03
        s.arms("l",[(0,SWING(0),0),(.35,SWING(.01),0),(.35+.46,SWING(.12),0),(.35+.92,SWING(-.12),0),(.35+1.38,SWING(.12),0),(a,SWING(-.03),0),(a+.55,SWING(.16),0),(d,kn,1),(g,kn,1),(g+.30,[*(np.array(e["l"][:3])+[.02,.02,.05]),*e["l"][3:]],1),(f,e["l"],1)])
        s.arms("r",[(0,SWING(0),0),(.35,SWING(-.01),0),(.35+.46,SWING(-.12),0),(.35+.92,SWING(.12),0),(.35+1.38,SWING(-.12),0),(a,SWING(.03),0),(a+.62,side(.300,.130,.440,(.6,1,.2),(.4,.2,-.8),(0,-.3,-1),12),1),(d-.06,hi,1),(d+.08,back,1),(f,back,1)])
    def clean(s, p):
        """Whatever would reach into the floor in this frame is lifted onto it."""
        F, K = s.F, s.K
        for _ in range(2):
            F.target(p)
            for c, k in (("l","L"),("r","R")):
                z = min(F.skin(F.no[n])[:,2].min() for n in F.no if n.startswith(f"Boot_{k}")); p[c+"f"][2] += max(.001-z,0)/K; z = F.skin(F.no[f"Hand_{k}_Flesh"])[:,2].min(); p[c][2] += max(.001-z,0)/K
            n = F.no["Pants_D0"]; z = F.skin(n)[:,2].min(); p["hip"][2] += max(-.014-z,0)/K
        return p
def curve(a, b, t): t = np.clip(t,0,1); return a+(b-a)*t*t*(3-2*t)
if __name__ == "__main__":
    import bpy, time, math, mouse_blender as mb
    A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]; npz, out, name = A[:3]; opt = dict(a.split("=") for a in A[3:]); every, size = int(opt.get("every",1)), int(opt.get("size",1280)); os.makedirs(out,exist_ok=True); sc, F, M, obs = fp.stage(npz,every > 1); sc.eevee.taa_render_samples = 4 if every > 1 else 12
    F._press = lambda n, v, now: v                         # underwear is not seen under whole clothes, and fitting it into every fold takes most of the time
    for o, q in zip(obs,M["parts"]): o.hide_render = q["name"].startswith("Underwear")
    ring = bpy.data.meshes.new("SM_Spot"); n = 64; R0 = lambda r: [(r*math.cos(a),r*math.sin(a)-.04,.002) for a in np.arange(n)*2*math.pi/n]; ring.from_pydata(R0(.50)+R0(.535),[],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]); m = bpy.data.materials.new("M_Spot"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o, e = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*mb.lin("ef8a3c"),1); t.links.new(e.outputs[0],o.inputs[0]); ring.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("SM_Spot",ring))
    sc.render.resolution_x, sc.render.resolution_y = size, size*9//16; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93; W = Move(F,name); last = round((W.long+1.4)*30); print("frames",last,"walk ends",W.down,"down",W.long,flush=True); F.start(W.clean(W.at(0))); t0 = time.time()
    for f in range(last):
        t = f/30; q = W.clean(W.at(t)); b = math.sin(t*1.9)*.5; q["spine"][0] += b; F.step(q)          # she breathes
        if f%every or f < int(opt.get("from",0)): continue
        P = fp.show(M,obs,F.points()); g = np.clip((t-W.down)/1.7,0,1); mb.camera(sc,(0,curve(.36,-.10,t/max(W.down,1)),curve(.80,.52,g)),curve(8.6,6.1,g),curve(-42,-36,g),85,curve(.10,.17,g),"Cam_Move"); sc.render.filepath = os.path.join(out,f"m_{f:04d}.jpg"); bpy.ops.render.render(write_still=True)
        if f%30 == 0: print(f,round(time.time()-t0),"s",flush=True)
