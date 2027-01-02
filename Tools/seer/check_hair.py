"""Lays the outline of her head and hair over the hair sheet from 7 sides. Prints the average, 95 % and worst miss in cm for every side.
python check_hair.py seer.npz <folder with hair.png, made from references/hair.webp> out.png      gray = both, orange = only the drawing, blue = only the model. Needs opencv.
Horns and ears are left out, the sheet has none. Below the chin her hair follows the design sheet, where it is longer: there the sheet is stretched by the same factor as in trace_hair.py (LONG). Below her shoulders it is not measured, because on the sheet the hair hangs in the air, in the game it hangs behind her arms."""
import sys,json,os,numpy as np,cv2; from PIL import Image; from scipy import ndimage as nd
from pathlib import Path; T_=str(Path(__file__).resolve().parent.parent)+'/'; os.environ['JONF_BODY']=T_+'seer/seer.json'; sys.path[:0]=[T_+d for d in ('seer','brawler','female','shared','mouse')]; import body as B
S=.235/285; TOPH=1.847; LONG=1.43; LOWH=1.545; CM=B.HS*B.PETITE*100
BOX=dict(front=(60,5,690,690),t45=(700,5,1260,690),left=(1330,5,1840,690),b135=(1910,5,2470,690),back=(70,700,650,1400),b225=(680,700,1200,1400),right=(1270,700,1770,1400)); TOP=dict(front=28,t45=27,left=23,b135=20,back=711,b225=709,right=709); YAW=dict(front=0,t45=45,left=90,b135=135,back=180,b225=225,right=270)
W,Hh,YT=960,760,40; PX=1/S; sheet=np.asarray(Image.open(Path(sys.argv[2])/'hair.png').convert('RGB')).astype(int); BGc=np.median(sheet[:10].reshape(-1,3),0)
def ref(v):
    x0,y0,x1,y1=BOX[v]; a=sheet[y0:y1,x0:x1]; k=nd.binary_fill_holes(np.abs(a-BGc).max(-1)>36); L,n=nd.label(k); k=L==1+np.argmax(nd.sum(k,L,range(1,n+1))); o=np.zeros((Hh,W),bool)
    for Y in range(Hh):
        h=TOPH-(Y-YT)*S; h=h if h>1.58 else 1.58-(1.58-h)/LONG; yy=int(round(TOP[v]+(TOPH-h)/S))-y0
        if 0<=yy<k.shape[0]: o[Y,(W-k.shape[1])//2:(W-k.shape[1])//2+k.shape[1]]=k[yy]
    return o
def model(P,yaw):
    t=np.radians(yaw); m=np.zeros((Hh,W),np.uint8)
    for n,q,T in P:
        X=np.round(np.stack([W/2+(q[:,0]*np.cos(t)-q[:,2]*np.sin(t))*PX,YT+(TOPH-q[:,1])*PX],1)*16).astype(np.int32)[T]
        for x in X: cv2.fillConvexPoly(m,x,1,cv2.LINE_8,4)
    return nd.binary_fill_holes(m>0)
z=np.load(sys.argv[1]); M=json.loads(bytes(z['meta']).decode()); P=[]
for i,p in enumerate(M['parts']):
    if p['name'].startswith('Hair') or p['name'] in ('Head_Flesh','Neck_Flesh'): v=z[f'{i}_v']/B.PETITE; P.append((p['name'],(np.stack([v[:,0],v[:,2],-v[:,1]],1)-B.HC)/B.HS+B.HC0,z[f'{i}_t']))
cut=int(YT+(TOPH-LOWH)*PX)
def edge(m):
    """Only the outer line: the first and the last point of every row and of every column from above."""
    e=m&~nd.binary_erosion(m); o=np.zeros_like(m); r=np.where(m.any(1))[0]; o[r,m[r].argmax(1)]=1; o[r,W-1-m[r][:,::-1].argmax(1)]=1; c=np.where(m.any(0))[0]; o[m[:,c].argmax(0),c]=1; o&=e; o[cut:]=0; return o
tiles=[]; al=[]
for v in BOX:
    r=ref(v); g=model(P,YAW[v]); e2=edge(g); d2=nd.distance_transform_edt(~e2); best=None
    for dx in range(-150,151,2):                             # the sheet does not say where her middle is, so the best sideways place is searched
        e1=np.roll(edge(r),dx,1); q=(d2[e1].mean()+nd.distance_transform_edt(~e1)[e2].mean())/2
        if best is None or q<best[0]: best=(q,dx)
    r=np.roll(r,best[1],1); e1=edge(r); d1=nd.distance_transform_edt(~e1); a=np.r_[d2[e1],d1[e2]]*S*CM; al.append(a.mean()); print(f'{v:6s} mean {a.mean():.2f}  95 % {np.percentile(a,95):.2f}  worst {a.max():.2f} cm')
    o=np.full((Hh,W,3),235,np.uint8); o[r&g]=(200,200,205); o[r&~g]=(255,150,90); o[g&~r]=(90,150,255); o[cut]=(120,120,120); cv2.putText(o,f'{v} {a.mean():.2f} / {a.max():.2f} cm',(8,24),0,.8,(0,0,0),2); tiles.append(o[:,130:830])
tiles.append(np.full_like(tiles[0],235)); Image.fromarray(np.vstack([np.hstack(tiles[:4]),np.hstack(tiles[4:])])).save(sys.argv[3]); print('mean of all sides %.2f cm'%np.mean(al))
