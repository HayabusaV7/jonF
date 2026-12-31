"""Lays the outline of her head and hair over the hair sheet from 7 sides. Prints the average, 95 % and worst miss in cm for every side. Goal: 0.5 on average.
python check_hair.py smith.npz <folder with hair_sheet.png> out.png [-v]      gray = both, orange = only the drawing, blue = only the model. -v lists the worst spots. Needs opencv. Horns are left out, the sheet has none."""
import sys,json,os,numpy as np,cv2; from PIL import Image; from scipy import ndimage as nd
from pathlib import Path; T_=str(Path(__file__).resolve().parent.parent)+'/'; os.environ['JONF_BODY']=T_+'smith/smith.json'; sys.path[:0]=[T_+d for d in ('smith','brawler','female','shared','mouse')]; import body as B
S=.00059; TOPH=1.8455; BOX=dict(front=(60,5,650,625),t45=(675,5,1262,625),left=(1330,5,1895,625),b135=(1945,5,2510,625),back=(65,715,645,1355),b225=(672,715,1215,1355),right=(1255,715,1825,1355)); TOP=dict(front=25,t45=28,left=20,b135=21,back=730,b225=727,right=726); X0=dict(front=370.5,t45=949,left=1529,b135=2177,back=357,b225=992,right=1641); YAW=dict(front=0,t45=45,left=90,b135=135,back=180,b225=225,right=270)
CM=B.HS*B.PETITE*100; PX=1/S; W,Hh=700,640; YT=40; LOWH=1.558                # below this height the collar begins
sheet=np.asarray(Image.open(Path(sys.argv[2])/'hair_sheet.png').convert('RGB')).astype(int); BGc=np.median(sheet[:12].reshape(-1,3),0)
def ref(v):
    x0,y0,x1,y1=BOX[v]; o=np.zeros((Hh,W),bool); im=np.full((Hh,W,3),222,np.uint8); a=sheet[y0:y1,x0:x1]; k=np.abs(a-BGc).max(-1)>30; k=nd.binary_fill_holes(k); L,n=nd.label(k); k=L==1+np.argmax(nd.sum(k,L,range(1,n+1))); ox=int(round(W/2-X0[v]+x0)); oy=YT-TOP[v]+y0
    for yy in range(a.shape[0]):
        Y=yy+oy
        if 0<=Y<Hh:
            xs=np.arange(a.shape[1])+ox; m=(xs>=0)&(xs<W); o[Y,xs[m]]=k[yy][m]; im[Y,xs[m]]=a[yy][m]
    # open gaps between locks: background colour inside
    return o,im
def model(P,yaw,skip=('Horn',)):
    t=np.radians(yaw); m=np.zeros((Hh,W),np.uint8)
    for n,q,T in P:
        if n.startswith(skip): continue
        u=q[:,0]*np.cos(t)-q[:,2]*np.sin(t); X=np.round(np.stack([W/2+u*PX,YT+(TOPH-q[:,1])*PX],1)*16).astype(np.int32)[T]
        for x in X: cv2.fillConvexPoly(m,x,1,cv2.LINE_8,4)
    return m>0
def load(f):
    z=np.load(f); M=json.loads(bytes(z['meta']).decode()); P=[]
    for i,p in enumerate(M['parts']):
        if not (p['name'].startswith(('Hair','Head','Ear','Horn')) or p['name']=='Neck_Flesh'): continue
        v=z[f'{i}_v']/B.PETITE; q=np.stack([v[:,0],v[:,2],-v[:,1]],1); P.append((p['name'],(q-B.HC)/B.HS+B.HC0,z[f'{i}_t']))
    return P,M
def edge(m): e=m&~nd.binary_erosion(m); e[int(YT+(TOPH-LOWH)*PX):]=0; return e
def run(f,verbose=False,out='hair.png'):
    P,M=load(f); res={}; tiles=[]
    for v in BOX:
        r,_=ref(v); g=model(P,YAW[v]); e1,e2=edge(r),edge(nd.binary_fill_holes(g)); d1,d2=nd.distance_transform_edt(~e1),nd.distance_transform_edt(~e2); A=d2[e1]*S*CM; B_=d1[e2]*S*CM; al=np.r_[A,B_]; res[v]=(al.mean(),np.percentile(al,95),al.max())
        bad=[(x,y,q,'drawing') for y,x,q in zip(*np.where(e1),A) if q>1.2]+[(x,y,q,'model') for y,x,q in zip(*np.where(e2),B_) if q>1.2]; spots=[]
        for x,y,q,w in sorted(bad,key=lambda b:-b[2]):
            if all(abs(x-c[0])+abs(y-c[1])>35 for c in spots): spots.append((x,y,q,w))
        if verbose: print(v,[(w,round((x-W/2)*S,3),round(TOPH-(y-YT)*S,3),round(q,1)) for x,y,q,w in spots])
        o=np.full((Hh,W,3),235,np.uint8); o[r&g]=(200,200,205); o[r&~g]=(255,150,90); o[g&~r]=(90,150,255); cv2.putText(o,f'{v} {res[v][0]:.2f} / {res[v][2]:.2f}',(8,24),0,.8,(0,0,0),2); tiles.append(o[:,80:620])
    tiles.append(np.full_like(tiles[0],235)); Image.fromarray(np.vstack([np.hstack(tiles[:4]),np.hstack(tiles[4:])])).save(out); 
    for v,r in res.items(): print(f'{v:6s} mean {r[0]:.2f} p95 {r[1]:.2f} max {r[2]:.2f}')
    print('mean of all %.2f'%np.mean([r[0] for r in res.values()])); return res
if __name__=='__main__': run(sys.argv[1],'-v' in sys.argv,sys.argv[3])
