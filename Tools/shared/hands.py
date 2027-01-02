"""How an arm ends: which way a palm faces, how far a wrist may bend, how the forearm turns with the hand and how fingers close. Plain numpy. Every clip and every pose goes through here, so no hand can come out backwards or broken.
At rest an arm hangs with the thumb in front and the palm toward the thigh. That is also the middle of its range.
Two helper bones per forearm, ForeArmTwist1 and ForeArmTwist2, carry half and all of the turn of the hand, so the forearm turns like a real one (two bones that cross) and never wrings at the wrist.
  python hands.py <character.npz>      adds those bones and their weights. Last step of every build, see extras.finish. A second time changes nothing
  python hands.py check                checks the idle, hop and stretch of every character. Run it after any change to an arm"""
import sys, os, json, math, numpy as np
FINGERS = ("Index","Middle","Ring","Pinky")
LIMIT = dict(turn=(-80,85),     # forearm, degrees from thumb in front. Above 0 the palm turns to the back, below 0 to the front
             bend=(-55,62),     # wrist. Above 0 toward the palm, below 0 toward the back of the hand
             side=(-28,20))     # wrist. Above 0 toward the thumb
RELAX = dict(Index=.72,Middle=.95,Ring=1.15,Pinky=1.30)      # a hand at ease closes more toward the little finger. A fist closes evenly
unit = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-12)
def turn(ax, a): k = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]],float); return np.eye(3)+math.sin(a)*k+(1-math.cos(a))*k@k
def arc(a, b): a, b = unit(a), unit(b); c = np.cross(a,b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else turn(c/s,math.atan2(s,a@b))
def frame(d, u): d = unit(d); s = unit(np.cross(d,u)); return np.stack([d,s,np.cross(d,s)],1)
class Hand:
    """One hand at rest, from the bones alone. ix: number of each bone, H, T: heads and tails, S: Left or Right."""
    def __init__(s, ix, H, T, S):
        w = ix[S+"Hand"]; s.S = S; s.sg = 1 if S == "Left" else -1; s.fore = unit(H[w]-H[ix[S+"ForeArm"]]); s.along = unit(T[w]-H[w]); th = H[ix[S+"HandIndex1"]]-H[ix[S+"HandPinky1"]]; s.palm = unit(np.cross(s.along,th)*s.sg); s.thumb = unit(np.cross(s.palm,s.along))*s.sg
        a, b = H[ix[S+"HandThumb1"]], H[ix[S+"HandThumb3"]]; t = unit(b-a); to = s.palm*.55-s.thumb*.85; s.thumb_ax = unit(np.cross(t,to-t*(to@t))); s.curl_ax = unit(np.cross(s.along,s.palm))
    def aim(s, Df, point, palm, strict=True):
        """Turn of the hand that points it along `point` with the palm toward `palm`, as close as a real wrist gets. Df: turn of the forearm. Returns turn of the hand, turn of the forearm around its length in radians, and what was asked for in degrees."""
        Dw = frame(point,palm)@frame(s.along,s.palm).T; ax = unit(Df@s.fore); h = Dw@s.fore; S_ = arc(ax,h); Tw = S_.T@Dw@Df.T; tw = math.atan2(ax@np.array([Tw[2,1]-Tw[1,2],Tw[0,2]-Tw[2,0],Tw[1,0]-Tw[0,1]]),np.trace(Tw)-1); return s.limit(Df,ax,S_,tw,strict)
    def limit(s, Df, ax, S_, tw, strict=True):
        B = turn(ax,tw)@Df; w = np.array([S_[2,1]-S_[1,2],S_[0,2]-S_[2,0],S_[1,0]-S_[0,1]]); n = np.linalg.norm(w); w = w/max(n,1e-12)*math.atan2(n,np.trace(S_)-1); f_, d_ = unit(np.cross(ax,B@s.palm)), unit(np.cross(ax,B@s.thumb)); G = np.stack([f_,d_],1); bend, side = np.degrees(np.linalg.lstsq(G,w,rcond=None)[0]); deg = -s.sg*math.degrees(tw); ask = (deg,bend,side)
        if not strict: return S_@B, tw, ask
        c = lambda k, x: min(max(x,LIMIT[k][0]),LIMIT[k][1]); deg, bend, side = c("turn",deg), c("bend",bend), c("side",side); tw = -s.sg*math.radians(deg); B = turn(ax,tw)@Df; f_, d_ = unit(np.cross(ax,B@s.palm)), unit(np.cross(ax,B@s.thumb)); w = np.radians(bend)*f_+np.radians(side)*d_; n = np.linalg.norm(w); return (turn(w/n,n) if n > 1e-9 else np.eye(3))@B, tw, ask
    def read(s, Df, Dw):
        """Turn, bend and side of a hand that already has a pose, in degrees."""
        ax = unit(Df@s.fore); S_ = arc(ax,Dw@s.fore); Tw = S_.T@Dw@Df.T; tw = math.atan2(ax@np.array([Tw[2,1]-Tw[1,2],Tw[0,2]-Tw[2,0],Tw[1,0]-Tw[0,1]]),np.trace(Tw)-1); return s.limit(Df,ax,S_,tw,False)[2], tw
    def twist(s, Df, tw, k): return turn(unit(Df@s.fore),tw*k/2)@Df                         # k: 1 or 2, the helper bone
    def finger(s, name, curl):
        """Turn of one finger bone in its parent. curl: radians per joint, 1.35 is a fist."""
        n = name[len(s.S)+4:-1]
        if n == "Thumb": return turn(s.thumb_ax,curl*(.10,.42,.50)[int(name[-1])-1]+.04)
        k = RELAX[n]; q = min(max(curl/1.2,0),1); return turn(s.curl_ax,curl*(k+(1-k)*q)*(.80,1.,.70)[int(name[-1])-1])
# ---------------------------------------------------------------- helper bones
def weights(t):
    """Shares of forearm, helper 1 and helper 2 at place t, 0 elbow, 1 wrist. The turn grows evenly along the forearm."""
    g = np.clip((np.asarray(t,float)-.12)/.74,0,1); return np.where(g < .5,1-2*g,0),np.where(g < .5,2*g,2-2*g),np.where(g < .5,0,2*g-1)
def add(path):
    D = dict(np.load(path)); M = json.loads(bytes(D["meta"]).decode()); names = [b[0] for b in M["bones"]]
    if "LeftForeArmTwist1" in names: return
    ix = {n:i for i, n in enumerate(names)}; H = np.array([b[2] for b in M["bones"]],float); new = {}
    for S in ("Left","Right"):
        e, w = H[ix[S+"ForeArm"]], H[ix[S+"Hand"]]; new[S] = (len(M["bones"]),e,w-e); M["bones"] += [[f"{S}ForeArmTwist1",S+"ForeArm",(e+(w-e)*.40).tolist(),(e+(w-e)*.60).tolist()],[f"{S}ForeArmTwist2",S+"ForeArm",(e+(w-e)*.70).tolist(),(e+(w-e)*.90).tolist()]]
    n = len(M["bones"])
    stiff = {f"x{i}_wi" for i, m in enumerate(M.get("extra",[])) if m.get("bone")}          # a real bone never bends, so it stays with the forearm alone
    for k in [k for k in D if k.endswith("_wi") and k not in stiff]:
        v, wi, ww = D[k[:-2]+"v"].astype(float), D[k].astype(int), D[k[:-1]+"w"].astype(float); hit = np.isin(wi,[ix["LeftForeArm"],ix["RightForeArm"]])&(ww > 0)
        if not hit.any(): continue
        r = np.where(hit.any(1))[0]; W = np.zeros((len(r),n)); np.add.at(W,(np.arange(len(r))[:,None],wi[r]),ww[r])
        for S, (b, e, d) in new.items(): f = W[:,ix[S+"ForeArm"]].copy(); q = weights((v[r]-e)@d/(d@d)); [W.__setitem__((slice(None),c),f*x) for c, x in zip((ix[S+"ForeArm"],b,b+1),q)]
        top = np.argsort(-W,1)[:,:wi.shape[1]]; x = np.take_along_axis(W,top,1); x *= (ww[r].sum(1)/np.maximum(x.sum(1),1e-9))[:,None]; wi[r], ww[r] = top, x; D[k], D[k[:-1]+"w"] = wi.astype(D[k].dtype), ww.astype(D[k[:-1]+"w"].dtype)
    D["meta"] = np.frombuffer(json.dumps(M).encode(),np.uint8); np.savez_compressed(path,**D); print("forearm helpers added to",os.path.basename(path))
# ---------------------------------------------------------------- the check
class _Rig:                                                 # what brawler_motion needs of a rig, without Blender
    class B: pass
    def __init__(s, M):
        s.data, s.data.bones = s, []; by = {}
        for n, p, h, t in M["bones"]: b = _Rig.B(); b.name, b.head_local, b.tail_local, b.parent = n, h, t, by.get(p); b.matrix_local = type("m",(),{"to_3x3":staticmethod(lambda: np.eye(3))}); by[n] = b; s.data.bones.append(b)
def play(M, frames, move=None, sub=1, att=None):
    """[(frame, turn of every bone since rest, place of its head)] for a character's own clip."""
    import types; sys.modules.setdefault("bpy",types.ModuleType("bpy")); T_ = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path[:0] = [os.path.join(T_,"brawler"),os.path.join(T_,"shared")]; import brawler_motion as mm
    keep = mm.SUB, mm.MOVE, mm.ATT; mm.SUB, mm.MOVE, mm.ATT = sub, move, att if att is not None else 1. if M["name"] == "Brawler" else -1.; bones, out = mm.simulate(_Rig(M),M["name"],frames); mm.SUB, mm.MOVE, mm.ATT = keep; ix = {b.name:i for i, b in enumerate(bones)}; par = [ix[b.parent.name] if b.parent else -1 for b in bones]; H = np.array([b.head_local for b in bones],float); res = []
    for f, rot, loc in out:
        D, P = np.zeros((len(H),3,3)), np.zeros((len(H),3))
        for i, p in enumerate(par): D[i], P[i] = (rot[i],H[i]+loc[i]) if p < 0 else (D[p]@rot[i],P[p]+D[p]@(H[i]-H[p]+loc[i]))
        res.append((f,D,P))
    return res
def check(npz):
    M = json.loads(bytes(np.load(npz)["meta"]).decode()); names = [b[0] for b in M["bones"]]; ix = {n:i for i, n in enumerate(names)}; H, T = (np.array([b[k] for b in M["bones"]],float) for k in (2,3)); import brawler_motion as mm; bad = 0
    for S in ("Left","Right"):
        h = Hand(ix,H,T,S); inn = h.palm*[h.sg,1,1]
        if inn[0] > -.4: bad += 1; print("  the palm of",S,"does not face the thigh at rest",inn.round(2))
        for f in FINGERS:
            q = T[ix[f"{S}Hand{f}3"]]-H[ix[f"{S}Hand{f}1"]]
            if q@h.palm < -.002: bad += 1; print("  finger",S,f,"bends to the back of the hand at rest")
    for clip, fr, mv in (("Idle",range(-6,51),None),("Hop",range(44,241),None),("Stretch",range(-6,151),mm.Stretch(**mm.STRETCH[M["name"]]))):
        for S in ("Left","Right"):
            h = Hand(ix,H,T,S); R_ = []
            for f, D, P in play(M,fr,mv): R_.append((*h.read(D[ix[S+"ForeArm"]],D[ix[S+"Hand"]])[0],math.degrees(math.acos(np.clip(unit(P[ix[S+"ForeArm"]]-P[ix[S+"Arm"]])@unit(P[ix[S+"Hand"]]-P[ix[S+"ForeArm"]]),-1,1)))))
            R_ = np.array(R_); lo, hi = R_.min(0), R_.max(0); no = [k for i, k in enumerate(("turn","bend","side")) if lo[i] < LIMIT[k][0]-3 or hi[i] > LIMIT[k][1]+3]+(["elbow"] if hi[3] > 150 else []); bad += len(no)
            print(f"  {M['name']:8}{clip:8}{S:6}"+"  ".join(f"{k} {a:4.0f} to {b:4.0f}" for k, a, b in zip(("turn","bend","side","elbow"),lo,hi))+("   TOO FAR: "+", ".join(no) if no else ""))
    return bad
if __name__ == "__main__":
    if sys.argv[1] != "check": add(sys.argv[1])
    else:
        T_ = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); play_ = sys.argv[2:] or [os.path.join(T_,w,w+".npz") for w in ("brawler","smith","scout","singer","seer") if os.path.exists(os.path.join(T_,w,w+".npz"))]; sys.path[:0] = [os.path.join(T_,"brawler")]; import types; sys.modules.setdefault("bpy",types.ModuleType("bpy")); n = sum(check(p) for p in play_); print("hands: all good" if not n else f"hands: {n} problems"); sys.exit(bool(n))
