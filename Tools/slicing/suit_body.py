"""Writes the shared female base in a thin, opaque, seamless leotard with no support, so the chest hangs the way it does without a bra. For shape and physics tests.
python suit_body.py <out.npz>        uses JONF_BODY like every other body. Add "bra" to keep the supported shape in the same suit.
The suit is cut from the skin itself: every suit point sits on one skin edge (bind_a, bind_b, bind_t) at a set height above it (bind_o), so it follows any dent exactly and skin can never show through."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
if "bra" not in sys.argv: os.environ["JONF_SUPPORT"] = "none"
from female_base import *
import json, slice_ready
THICK = .0032; PARTS = []                                  # suit thickness in meters
def mesh(fn, lo, hi, res, tris): v, t = solid(fn,lo,hi,res,tris); return v, orient(v,t,grad(fn,v))
def region(v):
    """Below 0 inside the suit: scooped tank neckline, wide straps, fully closed at the sides up to the armpit, and a low leg line that covers the hips and the whole backside."""
    v = np.stack([np.abs(v[:,0]),v[:,1],v[:,2]],1); x, h, z = v.T; a = J["Arm"]; k = ss(-.045,.020,z); neck = .075*(1-np.hypot(x/.0600,(h-y(.8350))/(.050+.052*k))); neck = np.maximum(neck,np.minimum(h-y(.8300),.048-x)*.6); c = (v-a-V(.014,-.010,0))/V(1,1.20,1.5); hole = np.hypot(np.hypot(c[:,0],c[:,1]),c[:,2]); ring = .0560*(.7+.3*SW)-hole
    f32 = v.astype(np.float32); arm = np.minimum((v-a)@d1-.016,d_trunk(f32)-d_arm(f32)); leg = min(y(.4600),FOLD_Y-.017)+.16*np.maximum(x-.03,0)-h; o = neck                                                      # the hem stays under the fold at every backside size
    for q in (ring,arm,leg): m = np.maximum(.014-np.abs(o-q),0)/.014; o = np.maximum(o,q)+m*m*.0035                       # rounded corners
    return o
def clip(v, t, f):
    """The part of a mesh where f < 0, cut along a smooth line. Returns points as (a, b, how far from a to b) and triangles."""
    f = np.where(np.abs(f) < 2e-4,-2e-4,f); key = {}; P = []; F = []
    def pt(a, b):
        k = (a,b) if a < b else (b,a)
        if k not in key: key[k] = len(P); P.append((*k,0. if a == b else f[k[0]]/(f[k[0]]-f[k[1]])))
        return key[k]
    ins = f < 0
    for tri in t[ins[t].any(1)]:
        o = []
        for a, b in zip(tri,np.roll(tri,-1)):
            if ins[a]: o.append(pt(a,a))
            if ins[a] != ins[b]: o.append(pt(a,b))
        F += [(o[0],o[i],o[i+1]) for i in range(1,len(o)-1)]
    P = np.array(P); return P[:,0].astype(int), P[:,1].astype(int), P[:,2], np.array(F)
def even(fn, lo, hi, res, rounds=12):
    """A mesh of near-equal triangles, which bends and dents far better than a reduced one. Points slide sideways to even out, then go back onto the shape."""
    v, t = solid(fn,lo,hi,res,None); v = np.asarray(v,float); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]]); c = np.maximum(np.bincount(e[:,0],minlength=len(v)),1)[:,None]; q = lambda p: np.stack([np.abs(p[:,0]),p[:,1],p[:,2]],1).astype(np.float32)
    for _ in range(rounds): n = grad(fn,v.astype(np.float32)); m = np.stack([np.bincount(e[:,0],v[e[:,1],i],len(v)) for i in range(3)],1)/c-v; v = v+.6*(m-n*(m*n).sum(1,keepdims=True)); v = v-n*np.clip(fn(q(v)),-.004,.004)[:,None]
    v = v.astype(np.float32); return v, orient(v,t,grad(fn,v))
def shoulders(v, t, W):
    """Evenly blended shoulder and armpit weights, so raising an arm stretches the side a little instead of dragging it up like a wing."""
    q = np.stack([np.abs(v[:,0]),v[:,1],v[:,2]],1).astype(np.float32); a = J["Arm"]; u = (q-a)@d1; m = ((d_trunk(q) > d_arm(q))&(u > -.004)&(v[:,1] > y(.4186))).astype(float); m = np.maximum(m*(u > .034),m*(q[:,1] > a[1]-.02)); m[(u > .012)&(q[:,0] > .19*SW)] = 1; m[q[:,1] < y(.60)] *= (W[:,[i for n, i in BI.items() if "Arm" in n or "Hand" in n]].sum(1) > .5)[q[:,1] < y(.60)]
    e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]]); c = np.maximum(np.bincount(e[:,0],minlength=len(v)),1)
    for _ in range(20): m = .35*m+.65*np.bincount(e[:,0],m[e[:,1]],len(v))/c
    W = np.array(W,float); A = [i for n, i in BI.items() if "Arm" in n]; F_ = [i for n, i in BI.items() if "Fore" in n or "Hand" in n]; old = W[:,sorted(set(A+F_))].sum(1); body = W.copy(); body[:,sorted(set(A+F_))] = 0; r = body.sum(1); lone = r < 1e-6; body[lone,BI["Spine2"]] = 1; body /= body.sum(1,keepdims=True)
    arm = np.zeros_like(W); arm[:,sorted(set(A+F_))] = W[:,sorted(set(A+F_))]; no = old < 1e-6; L = v[:,0] >= 0; arm[no&L,BI["LeftArm"]] = 1; arm[no&~L,BI["RightArm"]] = 1; arm /= arm.sum(1,keepdims=True); return (body*(1-m[:,None])+arm*m[:,None]).astype(np.float32)
def d_apart(P): h = np.maximum(P[...,1]-y(.4860),0); return np.maximum(d_body(P),.0062-np.hypot(np.abs(P[...,0]),h))       # keeps a clean gap between the thighs
v, t = even(d_apart,(0,0,-.20),(.46,1.50,.22),.0072); W0 = shoulders(v,t,skin(v)); PARTS.append(("Body_Flesh",v,t,W0)); n = grad(d_apart,v)
f = region(v)
a, b, m, F = clip(v,t,f); edge = np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u, c = np.unique(edge,axis=0,return_counts=True); N_ = len(a); rim = {tuple(q) for q in u[c == 1]}
R_ = [(p,q) for tri in F for p, q in zip(tri,np.roll(tri,-1)) if (min(p,q),max(p,q)) in rim]                        # open edges, joined to an inside layer so the suit is one closed piece
FF = np.concatenate([F,F[:,::-1]+N_,np.array([(q,p,p+N_) for p, q in R_]+[(q,p+N_,q+N_) for p, q in R_])]); ba, bb, bt = np.r_[a,a], np.r_[b,b], np.r_[m,m]; bo = np.r_[np.full(N_,THICK),np.full(N_,-.0008)]
L = lambda q: q[ba]*(1-bt)[:,None]+q[bb]*bt[:,None]; nn = L(n); nn /= np.linalg.norm(nn,axis=1,keepdims=True); PARTS.append(("Suit",L(v)+nn*bo[:,None],FF,L(W0)))
hc = J["Hand"]; hv, ht = mesh(d_hand,tuple(hc-V(.13,.20,.13)),tuple(hc+V(.13,.08,.15)),.0030,5200); PARTS.append(("Hands_Flesh",hv,ht,skin_hand(hv)))
hv, ht = mesh(d_head,(0,1.38,-.17),(.12,1.75,.12),.0030,11000); PARTS.append(("Head_Flesh",hv,ht,only("Head",hv)))
hv, ht = mesh(d_ear,(.05,1.48,-.08),(.13,1.68,.04),.0022,1400); PARTS.append(("Ears_Flesh",hv,ht,only("Head",hv)))
z = lambda a: np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {"bind_a":ba.astype(np.int32),"bind_b":bb.astype(np.int32),"bind_t":bt.astype(np.float32),"bind_o":(bo*PETITE).astype(np.float32),"hidden":(f < -.010)}; cut = slice_ready.stamp([(n,v,t) for n, v, t, _ in PARTS])
meta = {"name":"Suit_Body","height":SH["height"],"shape":SH,"support":"bra" in sys.argv,"bust":[float(q)*PETITE for q in (BUST["x"],BUST["y"],BUST["z"],BUST["size"])],"bones":[[n,p,(z(a[None])[0]*PETITE).tolist(),(z(b[None])[0]*PETITE).tolist()] for n,p,a,b in B],"parts":[]}
for i, (n, v, t, w) in enumerate(PARTS): k = np.argsort(-w,1)[:,:6]; ww = np.take_along_axis(w,k,1); ww /= np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(v)*PETITE,f"{i}_t":t.astype(np.int32),f"{i}_wi":k.astype(np.int16),f"{i}_ww":ww.astype(np.float32)}); meta["parts"].append({"name":n,"mat":"Under" if n == "Suit" else "Clay","inside":cut[n]})
arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); out = next((q for q in sys.argv[1:] if q.endswith(".npz")),"suit_body.npz"); np.savez_compressed(out,**arr); print(out,len(PARTS),"parts",sum(len(p[2]) for p in PARTS),"tris, height",round(SH["height"],2),"drop",SH["bust_drop"],"top",SH["bust_top"])
