"""Writes a woman's body as separate labeled parts with skeleton weights, scaled to her finished height.
With no settings it writes the approved base, female_base.npz. Set JONF_BODY for other bodies, see body_shape.py."""
from female_base import *
import json, os, slice_ready
PARTS = []
def add(name, v, t, w, mat, n=None, smooth=True): PARTS.append((name,v,t,w,mat,n,smooth))
def mesh(fn, lo, hi, res, tris): v, t = solid(fn,lo,hi,res,tris); n = grad(fn,v); return v, orient(v,t,n), n
absx = lambda P: np.abs(P[...,0])
v, t, n = mesh(d_body,(0,0,-.20),(.46,1.50,.22),.0050,46000); w = skin(v); c = v[t].mean(1); ax, ay = np.abs(c[:,0]), c[:,1]; q = np.stack([ax,ay,c[:,2]],1); L = c[:,0] >= 0
arm = arm_mask(q) > .5; fore = arm&((q-J["ForeArm"])@d2 > 0); leg = (ay < y(.468))&~arm; shin = ay < J["Leg"][1]; neck = (ay > y(.826))&(ax < .07); reg = {"Torso":~arm&~leg&~neck,"Neck":neck}
for s, m in (("L",L),("R",~L)): reg.update({"Arm_Upper_"+s:arm&~fore&m,"Arm_Fore_"+s:fore&m,"Leg_Thigh_"+s:leg&~shin&m,"Leg_Shin_"+s:leg&shin&m})
for k, m in reg.items(): u, i = np.unique(t[m],return_inverse=True); add(k+"_Flesh",v[u],i.reshape(-1,3),w[u],"Clay",n[u])
hc = J["Hand"]; hbox = ((.18,.70,-.10),(.60,1.02,.12)) if body_shape.label(SH) == "Female_Base" else (hc-V(.13,.20,.13),hc+V(.13,.08,.15))
v, t, n = mesh(d_hand,*hbox,.0030,5200)
for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Hand_{s}_Flesh",v[u],i.reshape(-1,3),skin_hand(v[u]),"Clay",n[u])
v, t, n = mesh(d_head,(0,1.38,-.17*max(1,SH["ribs"]*1.08)),(.12,1.75,.12),.0027,14000); add("Head_Flesh",v,t,only("Head",v),"Clay",n)
v, t, n = mesh(d_ear,(.05,1.48,-.08),(.13,1.68,.04),.0020,1600)
for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}",v[u],i.reshape(-1,3),only("Head",v[u]),"Clay",n[u])
BW = max(.17*max(1,SH["ribs"]*1.08),BUST["x"]+.080*BUST["size"]+.012)                                                # the top reaches around the widest point of the bust
BL = float(U(BUST_LOW))*T if SH["bust"] > 1.02 else BUST_LOW                                                         # solid() adds leg length itself. Without this, long legs cut the hem off above a full bust
bra = lambda P: np.maximum(np.maximum(d_trunk(P)-.0040,-(d_trunk(P)+.005)),np.maximum(BUST_LOW-P[...,1],np.minimum(np.maximum(P[...,1]-np.where(P[...,2] > 0,y(.738)+.50*np.minimum(absx(P),.07),y(.718)),absx(P)-BW),np.maximum(np.maximum(P[...,1]-y(.850),y(.71)-P[...,1]),np.abs(absx(P)-.066)-.0085))))
brief = lambda P: np.maximum(np.maximum(d_under(P)-.0040,-(d_under(P)+.005)),np.maximum(P[...,1]-y(.560),y(.474)-.036*np.exp(-(P[...,0]/.022)**2)+np.maximum(0,absx(P)-.034)*.74-P[...,1]))
v, t, n = mesh(bra,(0,BL-.03,-.14),(.24,1.47,.24),.0036,10000); add("Underwear_Top",v,t,skin(v,True),"Under",n)
v, t, n = mesh(brief,(0,.76,-.19),(.20,.99,.12),.0036,8000); add("Underwear_Bottom",v,t,skin(v,True),"Under",n)
for n_ in body_shape.layers():
    if n_ not in body_shape.LAYERS: raise SystemExit(f"Unknown layer {n_}. Use: {', '.join(body_shape.LAYERS)}")
    import female_base as fb; f_, m_ = body_shape.LAYERS[n_]; g_ = lambda P: np.maximum(np.maximum(d_body(P)-.0022,-(d_body(P)+.0030)),f_(fb,np.concatenate([np.abs(P[...,:1]),P[...,1:]],-1)))
    v, t, n = mesh(g_,(0,.80,-.14),(.46,1.50,.16),.0030,5000); add(n_,v,t,skin(v),m_,n)
z = lambda a: np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}; meta = {"name":body_shape.label(SH),"shape":SH,"height":SH["height"],"heads":HEADS,"bones":[[n_,p,(z(a[None])[0]*PETITE).tolist(),(z(b[None])[0]*PETITE).tolist()] for n_,p,a,b in B],"parts":[]}
cut_ = slice_ready.stamp([(p[0],p[1],p[2]) for p in PARTS])
for i, (name,v,t,w,mat,n,smooth) in enumerate(PARTS):
    k = np.argsort(-w,1)[:,:4]; ww = np.take_along_axis(w,k,1); ww /= np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(v)*PETITE,f"{i}_t":t.astype(np.int32),f"{i}_wi":k.astype(np.int16),f"{i}_ww":ww.astype(np.float32),f"{i}_n":z(n)}); meta["parts"].append({"name":name,"mat":mat,"inside":cut_[name]})
arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); OUT = meta["name"].lower()+".npz"; np.savez_compressed(OUT,**arr); print(OUT,len(PARTS),"parts",sum(len(p[2]) for p in PARTS),"tris",os.path.getsize(OUT)//1024,"KB")
