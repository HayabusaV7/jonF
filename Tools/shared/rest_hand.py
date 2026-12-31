"""Finds a pose in which a hand rests on her clothes: fingertips close to them, nothing inside them, and no wrist past its limit. Prints a line for POSE in Tools/brawler/brawler_motion.py. About a minute.
python rest_hand.py <brawler, smith or scout> <Left or Right> [character.npz]"""
import sys, os; T_=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T_)
import quick_look as fast, json, numpy as np, brawler_motion as mm
from scipy.spatial import cKDTree
from scipy.optimize import minimize
import hands as HN
who,side=sys.argv[1:3]; npz=sys.argv[3] if len(sys.argv)>3 else os.path.join(T_,"..",who,who+".npz"); D_=dict(np.load(npz)); M=json.loads(bytes(D_["meta"]).decode()); N=M["name"]; k=0 if side=="Left" else 1; L=side[0]
free=("Hand_"+L,"Wrap_"+L,"Glove_"+L); skipb=free+("Arm_","Hair","Eye","Ear","Jacket","Cape","Boot","Tail","Enchant","Hand_","Wrap_","Glove_","Head","Horn","Antenna","Tubes","Map")
names=[b[0] for b in M["bones"]]; ix={n:i for i,n in enumerate(names)}; HH=np.array([b[2] for b in M["bones"]],float); TT=np.array([b[3] for b in M["bones"]],float); hand=HN.Hand(ix,HH,TT,side)
# game quality: one frame that already holds the idle
def pose(p):
    q=[list(map(tuple,(a[:3],a[3:6],a[6:9],a[9:12])))+[a[12]] for a in (p,)][0]; P=list(BASE); P[k]=tuple(q); mm.POSE[N]=tuple(P); return fast.pose(M,N,20,17)
BASE=mm.POSE[N]; b=BASE[k]; x0=np.array([*b[0],*b[1],*b[2],*b[3],b[4]],float)
D,P,H=pose(x0); ob=fast.skin(D_,M,D,P,H,lambda n: not n.startswith(skipb) and not n.startswith("Bone")); V=[];Nn=[]
for v,t,_,_ in ob:
    f=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); n=np.zeros_like(v); [np.add.at(n,t[:,c],f) for c in range(3)]; V.append(v); Nn.append(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12))
V=np.concatenate(V); Nn=np.concatenate(Nn); T=cKDTree(V)
def dist(p):
    D,P,H=pose(p); h=np.concatenate([q[0] for q in fast.skin(D_,M,D,P,H,lambda n:n.startswith(free))]); 
    d,i=T.query(h,k=6); s=((h[:,None]-V[i])*Nn[i]).sum(2); sg=np.where(s.mean(1)>=0,1,-1); sd=np.where(np.abs(s[:,0])<d[:,0],np.where(sg>0,d[:,0],-d[:,0]),d[:,0]*sg); tips=np.array([P[ix[f"{side}Hand{f}3"]]+D[ix[f"{side}Hand{f}3"]]@(TT[ix[f"{side}Hand{f}3"]]-HH[ix[f"{side}Hand{f}3"]]) for f in ("Index","Middle","Ring","Pinky")]); dt=T.query(tips)[0]; a,_=hand.read(D[ix[side+"ForeArm"]],D[ix[side+"Hand"]]); return sd,dt,a
def cost(u,show=False):
    p=x0.copy(); p[:3]+=u[:3]*.02; p[6:9]+=u[3:6]*.2; p[9:12]+=u[6:9]*.2; p[12]+=u[9]*.15; sd,dt,a=dist(p); pen=np.maximum(.0012-sd,0); c=(pen.sum()*8+pen.max()*300)+np.maximum(dt-.010,0).sum()*60+(u**2).sum()*.02+sum(max(abs(x)-l,0)*.05 for x,l in zip(a,(70,45,18)))
    if show: print(who,side,"cost",round(c,2),"deepest mm",round(-sd.min()*1000,1),"tips mm",(dt*1000).round(0),"angles",np.round(a)); 
    return (c,p) if show else c
u=np.zeros(10); cost(u,True)
for _ in range(2): r=minimize(cost,u,method="Powell",options=dict(maxfev=420,xtol=.02,ftol=.003),bounds=[(-3,3)]*10); u=r.x
c,p=cost(u,True); print("RESULT",who,side,f"(({p[0]:.3f},{p[1]:.3f},{p[2]:.3f}),({p[3]:.2f},{p[4]:.2f},{p[5]:.2f}),({p[6]:.2f},{p[7]:.2f},{p[8]:.2f}),({p[9]:.2f},{p[10]:.2f},{p[11]:.2f}),{p[12]:.2f})")
