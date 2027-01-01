"""Plays clips one after another like the game does: walk to a place, do something, go on. The same rules as AJfMind in Unreal/Source/JonF/JfMind.cpp, so the preview shows what the game will do.
  L = Life("scout", (x,y), yaw);  L.go((x,y)); L.play("Yawn"); L.face(yaw); L.wait(1);  L.frame(f) -> turns, places, mood for picture f, 30 a second"""
import math, numpy as np, rig, acts, bake
FPS = 30; FADE = .30; TURN = 190.                          # seconds to blend from one clip into the next, and degrees per second while turning
wrap = lambda a: (a+180)%360-180
def slerp(a, b, k):
    d = (a*b).sum(-1,keepdims=True); b = np.where(d < 0,-b,b); d = np.clip(np.abs(d),0,1); w = np.arccos(d); s = np.sin(w); m = s < 1e-4; s = np.where(m,1,s); q = np.where(m,a*(1-k)+b*k,(np.sin((1-k)*w)*a+np.sin(k*w)*b)/s); return q/np.linalg.norm(q,axis=-1,keepdims=True)
def mats(k): w, x, y, z = np.moveaxis(k,-1,0); return np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],-1).reshape(*k.shape[:-1],3,3)
class Life:
    def __init__(s, who, at=(0,0), yaw=0., seed=0):
        s.A = rig.Actor(who); s.C = bake.load(who); s.pos, s.yaw = np.array(at,float), float(yaw); s.F = []; s.rng = np.random.default_rng(seed); s.blink = 40+int(s.rng.integers(40)); s.part, s.t = "Idle", 0.
        for c in s.C.values(): c["k"] = np.stack([rig.SH.quats(f) for f in c["q"]])
    def put(s, name, t, mood): s.F.append((name,t,s.pos.copy(),s.yaw,mood))
    def wait(s, sec): [s.put("Idle",(len(s.F)/FPS)%s.C["Idle"]["seconds"],"Calm") for _ in range(round(sec*FPS))]; return s
    def face(s, yaw):
        while abs(wrap(yaw-s.yaw)) > .5: s.yaw += np.clip(wrap(yaw-s.yaw),-TURN/FPS,TURN/FPS); s.step(0,.8)
        return s
    def step(s, move, rate=1.):
        W = s.C["Walk"]; s.t = (s.t+rate/FPS)%W["seconds"]; a = math.radians(s.yaw); s.pos += np.array([math.sin(a),-math.cos(a)])*W["speed"]/100/FPS*move; s.put("Walk",s.t,"Calm")
    def go(s, to, yaw=None):
        to = np.array(to,float); s.t = 0. if not s.F or s.F[-1][0] != "Walk" else s.t
        for _ in range(900):
            d = to-s.pos; l = np.linalg.norm(d)
            if l < .05: break
            w = math.degrees(math.atan2(d[0],-d[1])); off = wrap(w-s.yaw); s.yaw += np.clip(off,-TURN/FPS,TURN/FPS); s.step(max(0.,math.cos(math.radians(off)))**2*min(1,l/.25+.35),1)
        return s if yaw is None else s.face(yaw)
    def play(s, name, stay=0.):
        """stay: seconds longer in the middle part, if the clip has one."""
        c = s.C[name]; n = round(c["seconds"]*FPS); ts = [f/FPS for f in range(n+1)]
        if stay and c["loop"]: a, b = c["loop"]; i, j = round(a*FPS), round(b*FPS); ts = ts[:j]+[a+(k/FPS)%(b-a) for k in range(round(stay*FPS))]; ts += [f/FPS for f in range(round(ts[-1]*FPS)+1,n+1)]
        for t in ts: s.put(name,t,[m for x, m in c["faces"] if x <= t+1e-6][-1])
        return s
    def pose(s, name, t):
        c = s.C[name]; f = t*FPS; n = len(c["k"])-1; i = min(int(f),n); j = min(i+1,n); u = f-int(f); return slerp(c["k"][i],c["k"][j],u),c["h"][i]*(1-u)+c["h"][j]*u
    def frame(s, f):
        """Turns, places, where she stands, which way, mood and lids."""
        f = min(f,len(s.F)-1); n, t, pos, yaw, mood = s.F[f]; k, h = s.pose(n,t); b = f
        while b > 0 and f-b < FADE*FPS and s.F[b-1][0] == n: b -= 1
        if b > 0 and f-b < FADE*FPS and s.F[b-1][0] != n: n0, t0 = s.F[b-1][:2]; t0 = (t0+(f-b+1)/FPS)%s.C[n0]["seconds"] if n0 in ("Idle","Walk") else t0; k0, h0 = s.pose(n0,t0); u = (f-b+1)/(FADE*FPS+1); u = u*u*(3-2*u); k, h = slerp(k0,k,u),h0*(1-u)+h*u
        lid = {0:1,1:2,2:2,3:1}.get((f+s.blink)%(83+s.blink%20),0); D, P = s.A.world(mats(k),h); return D,P,pos,yaw,mood,lid
