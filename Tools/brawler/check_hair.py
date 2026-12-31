"""Lays the outline of her hair over the hair sheet from 7 sides. Prints average, 95 % and worst miss in cm, and where the worst spots are. Goal: 0.5 on average, 1.2 worst.
python check_hair.py brawler.npz <folder> out.png [map]      The folder holds hair_sheet.png and hair_locks.png: save references/hair.webp and hair_locks.webp as PNG under those names. map: shows the lock map instead of the sheet. Needs numba.
Rows: drawing, model in the colors of its locks, outline. Gray = both, orange = only the drawing, blue = only the model. Measured down to the collar. Below that the ponytail follows the design sheet."""
import sys, os, pathlib, numpy as np, numba as nb; from PIL import Image; from scipy import ndimage as nd
H_ = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H_)]+[str(H_.parent/d) for d in ("female","shared","mouse")]; NPZ, REF, OUT = sys.argv[1:4]; os.environ.setdefault("JONF_BODY",str(H_/"brawler.json"))
import female_base as fb
S=.235/339; X0=dict(front=337,t45=892,left=1476.7,b135=2115,back=331,b225=1000,right=1666); TH=dict(front=0,t45=45,left=90,b135=135,back=180,b225=225,right=270)
BOX=dict(front=(145,5,515,585),t45=(695,5,1215,725),left=(1300,5,1850,725),b135=(1935,5,2430,750),back=(130,705,530,1435),b225=(675,705,1170,1435),right=(1260,705,1845,1435))
@nb.njit()
def raster(P,F,part,w,h):
    Z=np.full((h,w),-1e9); I=np.full((h,w),-1,np.int32); N=np.full((h,w),-1,np.int32)
    for k in range(len(F)):
        a,b,c=P[F[k,0]],P[F[k,1]],P[F[k,2]]; x0=max(int(min(a[0],b[0],c[0])),0); x1=min(int(max(a[0],b[0],c[0]))+1,w-1); y0=max(int(min(a[1],b[1],c[1])),0); y1=min(int(max(a[1],b[1],c[1]))+1,h-1); D=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(D)<1e-9: continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/D; v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/D
                if u>=0 and v>=0 and u+v<=1:
                    z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    if z>Z[y,x]: Z[y,x]=z; I[y,x]=part[k]; N[y,x]=k
    return Z,I,N
rgb=lambda h: tuple(int(h[i:i+2],16) for i in (0,2,4))
def from_npz(f):
    import json; D=np.load(f); M=json.loads(bytes(D['meta']).decode()); P=[]
    for i,p in enumerate(M['parts']):
        n=p['name']
        if n.startswith(('Hair_','Head_F','Neck_F','Ear_L_F','Ear_R_F')): v=D[f'{i}_v']/fb.PETITE; v=np.stack([v[:,0],v[:,2],-v[:,1]],1); v=(v-fb.HC)/fb.HS+fb.HC0; P.append(('Head' if not n.startswith('Hair') else n,'c8c8c8' if not n.startswith('Hair') else M['locks'].get(n,'ffc040'),v,D[f'{i}_t']))
    return P
def draw(P,view,k=1.,colors=None):
    x0,y0,x1,y1=BOX[view]; w,h=int((x1-x0)*k),int((y1-y0)*k); th=np.radians(TH[view]); cy=447 if y0<400 else 1147; V=[];F=[];I=[];o=0
    for i,(n,c,v,t) in enumerate(P): V.append(v);F.append(t+o);I.append(np.full(len(t),i,np.int32));o+=len(v)
    V=np.concatenate(V);F=np.concatenate(F).astype(np.int64);I=np.concatenate(I); a=V[:,0]*np.cos(th)-V[:,2]*np.sin(th); d=V[:,0]*np.sin(th)+V[:,2]*np.cos(th)
    Q=np.stack([(X0[view]+a/S-x0)*k,(cy-(V[:,1]-1.580)/S-y0)*k,d],1); Z,Id,N=raster(Q,F,I,w,h)
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); L=np.array([-.36*np.cos(th)-.8*np.sin(th),.46,-.36*-np.sin(th)*-1+.8*np.cos(th)]); L=np.array([np.cos(th)*-.36+np.sin(th)*.8,.46,-np.sin(th)*-.36+np.cos(th)*.8]); sh=n@L; C=np.array([rgb(c) for _,c,_,_ in P])
    im=np.full((h,w,3),226.); m=Id>=0; s=np.where(sh[N[m]]>.05,1.,.78)[:,None]; im[m]=C[Id[m]]*s
    e=np.zeros((h,w),bool); e[:,1:]|=Id[:,1:]!=Id[:,:-1]; e[1:]|=Id[1:]!=Id[:-1]; dz=np.abs(np.diff(Z,axis=1,prepend=Z[:,:1])); e|=(dz>.012)&m; im[nd.binary_dilation(e,iterations=1)&(nd.binary_dilation(m))]=25; return im.astype(np.uint8),Id,m
SH=np.asarray(Image.open(os.path.join(REF,'hair_sheet.png')).convert('RGB')).astype(int); LM=np.asarray(Image.open(os.path.join(REF,'hair_locks.png')).convert('RGB')).astype(int)
CM=fb.HH*fb.PETITE*100/.235*S              # cm per sheet pixel
def refmask(view,low=0):
    x0,y0,x1,y1=BOX[view]; a=SH[y0:y1,x0:x1]; b=LM[y0:y1,x0:x1]; bg=np.median(SH[600:640,20:100].reshape(-1,3),0); fig=np.abs(a-np.median(a[:12,:12].reshape(-1,3),0)).max(-1)>26; fig=nd.binary_fill_holes(nd.binary_opening(fig)); l,n=nd.label(fig); fig=l==1+np.argmax(nd.sum(fig,l,range(1,n+1))); hair=(a[...,0]-a[...,2]>108)&fig; hair=nd.binary_opening(nd.binary_closing(hair,iterations=2),iterations=1); return fig,hair
SP={}; CUT=1.595         # above: whole head and hair. Below: hair only
def compare(P,view):
    im,Id,m=draw(P,view); fig,hair=refmask(view); y0=BOX[view][1]; cy=447 if y0<400 else 1147; row=int(cy-(CUT-1.580)/S-y0); names=np.array([p[0]!='Head' for p in P]+[False]); mh=names[Id]
    A=fig.copy(); A[row:]=hair[row:]; B=m.copy(); B[row:]=mh[row:]&~(fig&~hair)[row:]; low=int(cy+60-y0); lim=int(cy+200-y0)
    if view in('front','t45','back','b225','right','left','b135'): A[low:]&=False; B[low:]&=False
    ed=lambda q: q&~nd.binary_erosion(q); e1,e2=ed(A),ed(B); e1[low-4:]=0; e2[low-4:]=0; e1[row-2:row+2]=0; e2[row-2:row+2]=0
    # the neck and collar hide the ponytail differently: only the outer contour below the chin counts
    d1=nd.distance_transform_edt(~e1); d2=nd.distance_transform_edt(~e2); a=np.r_[d2[e1],d1[e2]]*CM; o=np.full(A.shape+(3,),235,np.uint8); o[A&B]=(200,200,205); o[A&~B]=(255,150,90); o[B&~A]=(90,150,255); sp=[]
    for y,x,d in sorted([(y,x,d2[y,x]*CM) for y,x in zip(*np.where(e1))]+[(y,x,-d1[y,x]*CM) for y,x in zip(*np.where(e2))],key=lambda q:-abs(q[2])):
        if all(abs(x-p[0])+abs(y-p[1])>30 for p in sp) and abs(d)>1.2: sp.append((int(x),int(y),round(float(d),1)))
    SP[view]=[(x+BOX[view][0],y+y0,d) for x,y,d in sp[:6]]; return a,o,im
if __name__=='__main__':
    P=from_npz(NPZ); rows=[[],[],[]]; res=[]
    for v in X0:
        a,o,im=compare(P,v); x0,y0,x1,y1=BOX[v]; ref=(LM if 'map' in sys.argv else SH)[y0:y1,x0:x1].astype(np.uint8); [r.append(q) for r,q in zip(rows,(ref,im,o))]; res.append(a); print(v,'%.2f mean %.2f p95 %.2f max'%(a.mean(),np.percentile(a,95),a.max()),SP[v])
    a=np.concatenate(res); print('all %.2f'%a.mean()); h=max(q.shape[0] for q in rows[0]); pad=lambda q: np.pad(q,((0,h-q.shape[0]),(0,8),(0,0)),constant_values=226); C=np.vstack([np.hstack([pad(q) for q in r]) for r in rows]); Image.fromarray(C).resize((C.shape[1]*6//10,C.shape[0]*6//10),1).save(OUT)
