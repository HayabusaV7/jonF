"""Writes the female base as separate labeled parts with skeleton weights (female_base.npz), scaled to her finished height."""
from female_base import *
import json, os
PARTS = []
def add(name, v, t, w, mat, n=None, smooth=True): PARTS.append((name,v,t,w,mat,n,smooth))
def mesh(fn, lo, hi, res, tris): v, t = solid(fn,lo,hi,res,tris); n = grad(fn,v); return v, orient(v,t,n), n
absx = lambda P: np.abs(P[...,0])
v, t, n = mesh(d_body,(0,0,-.20),(.46,1.50,.22),.0050,46000); w = skin(v); c = v[t].mean(1); ax, ay = np.abs(c[:,0]), c[:,1]; q = np.stack([ax,ay,c[:,2]],1); L = c[:,0] >= 0
arm = arm_mask(q) > .5; fore = arm&((q-J["ForeArm"])@d2 > 0); leg = (ay < y(.468))&~arm; shin = ay < J["Leg"][1]; neck = (ay > y(.826))&(ax < .07); reg = {"Torso":~arm&~leg&~neck,"Neck":neck}
for s, m in (("L",L),("R",~L)): reg.update({"Arm_Upper_"+s:arm&~fore&m,"Arm_Fore_"+s:fore&m,"Leg_Thigh_"+s:leg&~shin&m,"Leg_Shin_"+s:leg&shin&m})
for k, m in reg.items(): u, i = np.unique(t[m],return_inverse=True); add(k+"_Flesh",v[u],i.reshape(-1,3),w[u],"Clay",n[u])
v, t, n = mesh(d_hand,(.18,.70,-.10),(.60,1.02,.12),.0030,5200)
for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Hand_{s}_Flesh",v[u],i.reshape(-1,3),skin_hand(v[u]),"Clay",n[u])
v, t, n = mesh(d_head,(0,1.38,-.17),(.12,1.75,.12),.0027,14000); add("Head_Flesh",v,t,only("Head",v),"Clay",n)
v, t, n = mesh(d_ear,(.05,1.48,-.08),(.13,1.68,.04),.0020,1600)
for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}",v[u],i.reshape(-1,3),only("Head",v[u]),"Clay",n[u])
bra = lambda P: np.maximum(np.maximum(d_trunk(P)-.0040,-(d_trunk(P)+.005)),np.maximum(y(.6730)-P[...,1],np.minimum(np.maximum(P[...,1]-np.where(P[...,2] > 0,y(.738)+.50*np.minimum(absx(P),.07),y(.718)),absx(P)-.17),np.maximum(np.maximum(P[...,1]-y(.812),y(.71)-P[...,1]),np.abs(absx(P)-.066)-.0085))))
brief = lambda P: np.maximum(np.maximum(d_trunk(P)-.0040,-(d_trunk(P)+.005)),np.maximum(P[...,1]-y(.560),y(.474)+np.maximum(0,absx(P)-.034)*.74-P[...,1]))
v, t, n = mesh(bra,(0,1.14,-.14),(.19,1.43,.20),.0036,10000); add("Underwear_Top",v,t,skin(v,True),"Under",n)
v, t, n = mesh(brief,(0,.78,-.19),(.20,.99,.12),.0036,8000); add("Underwear_Bottom",v,t,skin(v,True),"Under",n)
z = lambda a: np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}; meta = {"name":"Female_Base","height":T*PETITE,"heads":HEADS,"bones":[[n_,p,(z(a[None])[0]*PETITE).tolist(),(z(b[None])[0]*PETITE).tolist()] for n_,p,a,b in B],"parts":[]}
for i, (name,v,t,w,mat,n,smooth) in enumerate(PARTS):
    k = np.argsort(-w,1)[:,:4]; ww = np.take_along_axis(w,k,1); ww /= np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(v)*PETITE,f"{i}_t":t.astype(np.int32),f"{i}_wi":k.astype(np.int16),f"{i}_ww":ww.astype(np.float32),f"{i}_n":z(n)}); meta["parts"].append({"name":name,"mat":mat})
arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed("female_base.npz",**arr); print(len(PARTS),"parts",sum(len(p[2]) for p in PARTS),"tris",os.path.getsize("female_base.npz")//1024,"KB")
