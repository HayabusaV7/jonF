"""Writes the shared female base in a sports top and shorts as a test body, test_body.npz. Uses JONF_BODY like every other body."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
from female_base import *
import json, slice_ready
absx = lambda P: np.abs(P[...,0]); PARTS = []
def mesh(fn, lo, hi, res, tris): v, t = solid(fn,lo,hi,res,tris); n = grad(fn,v); return v, orient(v,t,n)
v, t = mesh(d_body,(0,0,-.20),(.46,1.50,.22),.0050,46000); PARTS.append(("Body_Flesh",v,t,skin(v)))
hc = J["Hand"]; v, t = mesh(d_hand,tuple(hc-V(.13,.20,.13)),tuple(hc+V(.13,.08,.15)),.0032,4000); PARTS.append(("Hands_Flesh",v,t,skin_hand(v)))
v, t = mesh(d_head,(0,1.38,-.17),(.12,1.75,.12),.0032,9000); PARTS.append(("Head_Flesh",v,t,only("Head",v)))
v, t = mesh(d_ear,(.05,1.48,-.08),(.13,1.68,.04),.0024,1200); PARTS.append(("Ears_Flesh",v,t,only("Head",v)))
top = lambda P: np.maximum(np.maximum(d_trunk(P)-.0055,-(d_trunk(P)+.004)),np.maximum(BUST_LOW-.012-P[...,1],np.minimum(np.maximum(P[...,1]-np.where(P[...,2] > 0,y(.752)+.35*np.minimum(absx(P),.08),y(.735)),absx(P)-.17*max(1,SH["ribs"]*1.08)),np.maximum(np.maximum(P[...,1]-y(.850),y(.71)-P[...,1]),np.abs(absx(P)-.070)-.0150))))
v, t = mesh(top,(0,BUST_LOW-.05,-.15),(.25,1.47,.25),.0038,11000); PARTS.append(("Top",v,t,skin(v,True)))
sh = lambda P: np.maximum(np.maximum(d_trunk(P)-.0060,-(d_trunk(P)+.004)),np.maximum(P[...,1]-y(.565),y(.415)-P[...,1])); v, t = mesh(sh,(0,.66,-.20),(.24,1.01,.14),.0042,9000); PARTS.append(("Shorts",v,t,skin(v,True)))
z = lambda a: np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}; cut = slice_ready.stamp([(n,v,t) for n, v, t, _ in PARTS]); meta = {"name":"Test_Body","height":SH["height"],"shape":SH,"bones":[[n,p,(z(a[None])[0]*PETITE).tolist(),(z(b[None])[0]*PETITE).tolist()] for n,p,a,b in B],"parts":[]}
for i, (n, v, t, w) in enumerate(PARTS): k = np.argsort(-w,1)[:,:4]; ww = np.take_along_axis(w,k,1); ww /= np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(v)*PETITE,f"{i}_t":t.astype(np.int32),f"{i}_wi":k.astype(np.int16),f"{i}_ww":ww.astype(np.float32)}); meta["parts"].append({"name":n,"mat":"Under" if n in ("Top","Shorts") else "Clay","inside":cut[n]})
arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed("test_body.npz",**arr); print(len(PARTS),"parts",sum(len(p[2]) for p in PARTS),"tris")
