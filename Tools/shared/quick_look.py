"""A quick look at a character in her idle, from six sides, with both hands close up. No Blender: two seconds instead of minutes. For drafts only, the game looks better.
python quick_look.py <brawler, smith or scout> <out.png>       needs numba and Pillow. Ears and eyes are drawn wrong here, because painted parts are see-through in the game"""
import sys, os, math, numpy as np, json, types
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path[:0]=[T+"/"+d for d in ("slicing","shared","mouse","brawler")]
sys.modules.setdefault("bpy",types.ModuleType("bpy"))
import brawler_motion as mm, shoulder as SH
from numba import njit
from PIL import Image, ImageDraw
class B:
    def __init__(s,n,h,t): s.name=n; s.head_local=h; s.tail_local=t; s.parent=None; s.matrix_local=types.SimpleNamespace(to_3x3=lambda: np.eye(3))
def rig_of(M):
    bs=[B(b[0],b[2],b[3]) for b in M["bones"]]; ix={b.name:b for b in bs}
    for b,q in zip(bs,M["bones"]): b.parent=ix[q[1]] if q[1] else None
    return types.SimpleNamespace(data=types.SimpleNamespace(bones=bs))
def pose(M,name,f=20,start=-14,move=None):
    """turn since rest and head place of every bone"""
    r=rig_of(M); mm.ATT=1. if name=="Brawler" else -1.; mm.SUB=2; mm.MOVE=move; bones,out=mm.simulate(r,name,range(start,f+1)); mm.MOVE=None; _,rot,loc=out[-1]
    H=np.array([b[2] for b in M["bones"]],float); par=[[c[0] for c in M["bones"]].index(b[1]) if b[1] else -1 for b in M["bones"]]; D=np.zeros((len(H),3,3)); P=np.zeros((len(H),3))
    for i,p in enumerate(par):
        if p<0: D[i]=rot[i]; P[i]=H[i]+loc[i]
        else: D[i]=D[p]@rot[i]; P[i]=P[p]+D[p]@(H[i]-H[p]+loc[i])
    return D,P,H
def skin(D_,M,D,P,H,keep=None):
    out=[]
    for i,p in enumerate(M["parts"]):
        if keep and not keep(p["name"]): continue
        v=D_[f"{i}_v"].astype(float); wi=D_[f"{i}_wi"].astype(int); ww=D_[f"{i}_ww"].astype(float); ww/=ww.sum(1,keepdims=True); o=np.zeros_like(v)
        for k in range(wi.shape[1]): o+=ww[:,k:k+1]*(np.einsum("nij,nj->ni",D[wi[:,k]],v-H[wi[:,k]])+P[wi[:,k]])
        t=D_[f"{i}_t"].astype(int); uv=D_[f"{i}_uv"].reshape(-1,3,2).astype(float).mean(1)%1; tx=D_["T_"+p["tex"]]; c=tx[np.clip(((1-uv[:,1])*tx.shape[0]).astype(int),0,tx.shape[0]-1),np.clip((uv[:,0]*tx.shape[1]).astype(int),0,tx.shape[1]-1),:3].astype(float)
        out.append((o,t,c,p["smooth"]))
    return out
@njit(cache=True)
def ras(S,T,C,N,ID,w,h,zb,im,idb,nb):
    for q in range(len(T)):
        a,b,c=S[T[q,0]],S[T[q,1]],S[T[q,2]]; d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-12: continue
        x0=max(int(min(a[0],b[0],c[0])),0); x1=min(int(max(a[0],b[0],c[0]))+1,w-1); y0=max(int(min(a[1],b[1],c[1])),0); y1=min(int(max(a[1],b[1],c[1]))+1,h-1)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d; v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
                if u<0 or v<0 or u+v>1: continue
                z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                if z<zb[y,x]:
                    zb[y,x]=z; idb[y,x]=ID[q]
                    for k in range(3): im[y,x,k]=C[q,k]; nb[y,x,k]=N[q,0,k]*(1-u-v)+N[q,1,k]*u+N[q,2,k]*v
def view(parts,c,az,size,wh,el=5.,ss=2):
    w,h=wh[0]*ss,wh[1]*ss; a,e=math.radians(az),math.radians(el); f=-np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)]); r=np.array([math.cos(a),math.sin(a),0]); u=np.cross(r,f); R=np.stack([r,-u,f]); s=h/size
    zb=np.full((h,w),1e9); im=np.full((h,w,3),0.); idb=np.full((h,w),-1); nb=np.zeros((h,w,3)); Lg=-f*.55+r*-.5+u*.65; Lg/=np.linalg.norm(Lg)
    for i,(v,t,col,sm) in enumerate(parts):
        q=(v-c)@R.T; S=np.stack([q[:,0]*s+w/2,q[:,1]*s+h/2,q[:,2]],1); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn=np.zeros_like(v); [np.add.at(vn,t[:,k],fn) for k in range(3)]; N=vn[t] if sm else np.repeat(fn[:,None],3,1); N=N/np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-15)
        ras(S,t,col,N,np.full(len(t),i),w,h,zb,im,idb,nb)
    nb/=np.maximum(np.linalg.norm(nb,axis=2,keepdims=True),1e-9); l=nb@Lg; sh=np.where(l>.12,1.,.66)*(.9+.1*np.clip(l,0,1)); o=im*sh[...,None]; o[idb<0]=(214,208,200)
    z=np.where(zb>1e8,5,zb); e_=np.zeros((h,w),bool); k=ss
    for ax in (0,1): d=np.abs(z-np.roll(z,k,ax))>.012; i2=(idb!=np.roll(idb,k,ax)); e_|=d|(i2&(np.abs((nb*np.roll(nb,k,ax)).sum(2))<.8))
    o[e_]=(40,28,34); return Image.fromarray(o.clip(0,255).astype(np.uint8)).resize(wh,Image.LANCZOS)
def sheet(npz,out,name=None,f=20,move=None,plain=False):
    D_=np.load(npz); M=json.loads(bytes(D_["meta"]).decode()); name=name or M["name"]; D,P,H=pose(M,name,f,min(-14,f-30),move); ix={b[0]:i for i,b in enumerate(M["bones"])}
    keep=(lambda n: n.endswith("_Flesh") or n.startswith(("Underwear","Hair","Eye"))) if plain else None; ps=skin(D_,M,D,P,H,keep); tall=H[ix["Head"]][2]*1.16
    S=Image.new("RGB",(6*440,620+3*0+440),(255,255,255))
    for k,a in enumerate((0,35,-35,90,-90,180)): S.paste(view(ps,np.array([0,0,tall*.66]),a,tall*.62,(440,620)),(k*440,0))
    k=0
    for s,az in (("Right",(0,-60,180)),("Left",(0,60,180))):
        w=P[ix[s+"Hand"]]; m=D[ix[s+"Hand"]]@(np.array(M["bones"][ix[s+"Hand"]][3])-H[ix[s+"Hand"]])+w
        for a in az: S.paste(view(ps,m,a,.27,(440,440)),(k*440,620)); k+=1
    S.save(out)
if __name__=="__main__": who,out=sys.argv[1:3]; sheet(f"{T}/{who}/{who}.npz",out,plain="plain" in sys.argv)
