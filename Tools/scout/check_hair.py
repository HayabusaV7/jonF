"""Lays the outline of her head and hair over the hair sheet from 7 sides. Prints the average, 95 % and worst miss in cm. Goal: 0.5 on average.
python check_hair.py scout.npz <folder with hair_sheet.png> out.png      gray = both, orange = only the drawing, blue = only the model. Needs opencv."""
import sys, json, numpy as np, cv2; from pathlib import Path; from PIL import Image; from scipy import ndimage as nd
sys.argv,arg=["x","--nocover"],sys.argv; import scout as SC
BOX=dict(front=(60,10,660,640),t45=(680,10,1280,640),left=(1340,10,1920,640),back135=(1950,10,2520,640),back=(70,695,670,1325),back225=(690,695,1230,1325),right=(1270,695,1840,1325),top=(1920,720,2510,1340))
V=dict(front='l0',t45='l45',left='l90',back135='l135',back='l180',back225='l225',right='l270'); S=.0002907*2; SC_=S*1191          # sheet px to picture px
X0=dict(front=311.5,back=300,left=201,right=372,t45=248,back135=218,back225=322); T=dict(front=16,t45=19,left=16,back135=12,back=11,back225=13,right=12.5)
def ref(img,v):
    x0,y0,x1,y1=BOX[v]; a=img.crop((x0,y0,x1,y1)); a=a.resize((int(a.width*SC_),int(a.height*SC_)),1); o=Image.new('RGB',(660,700),(222,212,208)); o.paste(a,(int(330-X0[v]*SC_),int(528-(1.844-1.580)*1191-T[v]*SC_))); return o
z=np.load(arg[1]); M=json.loads(bytes(z['meta']).decode()); k_=SC.PETITE; hair={}
P=[]
for i,p in enumerate(M['parts']):
    n=p['name']
    if n.startswith(('Antenna','Shirt','Cape','Underwear','Harness','Clasp','Belt','Map','Arm','Hand','Body','Glove','Eyelids')): continue
    v=z[f'{i}_v']/k_; q=np.stack([v[:,0],v[:,2],-v[:,1]],1); q=(q-SC.HC)/SC.HS+SC.HC0
    if q[:,1].max()<1.55 or np.abs(q[:,0]).max()>.30: continue
    P.append((n,q,z[f'{i}_t']))
sh=Image.open(Path(arg[2])/'hair_sheet.png').convert('RGB'); PX=1191; CM=94/PX; LIM=int(528-(1.575-1.580)*PX); tiles=[]; res={}
def mask(turn):
    t=np.radians(turn); m=np.zeros((700,660),np.uint8)
    for n,q,T in P:
        u=q[:,0]*np.cos(t)+q[:,2]*np.sin(t); X=np.stack([330+u*PX,528-(q[:,1]-1.580)*PX],1); X=np.round(X*16).astype(np.int32)[T]
        for k in range(0,len(X)): cv2.fillConvexPoly(m,X[k],1,cv2.LINE_8,4)
    return m>0
def edge(m): e=m&~nd.binary_erosion(m); e[LIM-6:]=0; return e
for v,l in V.items():
    turn=-int(l[1:]); a=np.asarray(ref(sh,v)).astype(int); r=np.abs(a-np.array([222,212,208])).max(-1); bg=np.median(a[190:240,60:110].reshape(-1,3),0) if 0 else None
    k=r>34; f_=nd.binary_fill_holes(k)&~k; q,c=nd.label(f_); c0=np.median(np.r_[a[178:200,240:300].reshape(-1,3)[np.abs(a[178:200,240:300].reshape(-1,3)-215).max(-1)>0]],0); far=nd.median(np.abs(a-c0).max(-1),q,range(1,c+1)); z_=nd.sum(f_,q,range(1,c+1)); k=nd.binary_opening(k|np.isin(q,[i+1 for i in range(c) if far[i]>9 or z_[i]<300]),iterations=1); L,n=nd.label(k); k=L==1+np.argmax(nd.sum(k,L,range(1,n+1))); g=mask(turn); e1,e2=edge(k),edge(g); d1=nd.distance_transform_edt(~e1); d2=nd.distance_transform_edt(~e2); A=d2[e1]*CM; B=d1[e2]*CM; al=np.r_[A,B]; bad=[(int(x),int(y),round(float(q),1),'drawing') for y,x,q in zip(*np.where(e1),A) if q>1.2]+[(int(x),int(y),round(float(q),1),'model') for y,x,q in zip(*np.where(e2),B) if q>1.2]; spots=[]
    for x,y,q,w_ in sorted(bad,key=lambda b:-b[2]):
        if all(abs(x-c[0])+abs(y-c[1])>28 for c in spots): spots.append((x,y,q,w_))
    if '-v' in arg: print('   over 1.2 cm:',[(w_,round((x-330)/PX,3),round(1.580+(528-y)/PX,3),q) for x,y,q,w_ in spots])
    res[v]=(al.mean(),np.percentile(al,95),al.max())
    y1,x1=np.where(e1); w=(k&~g); o=np.full((700,660,3),235,np.uint8); o[k&g]=(200,200,205); o[k&~g]=(255,150,90); o[g&~k]=(90,150,255); o[LIM:]=235; im=o[150:560].copy(); cv2.putText(im,f'{v} {al.mean():.2f} / {np.percentile(al,95):.2f} / {al.max():.2f}',(8,24),0,.7,(0,0,0),2); tiles.append(im)
for v,r in res.items(): print(f'{v:8s} mean {r[0]:.2f} p95 {r[1]:.2f} max {r[2]:.2f}')
tiles.append(np.full_like(tiles[0],235)); C=np.vstack([np.hstack(tiles[:4]),np.hstack(tiles[4:])]); Image.fromarray(C).save(arg[3])
