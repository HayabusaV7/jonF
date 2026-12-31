"""Traces every lock on her lock map and writes hair_lines.json next to this file: the outline of the whole hair per height, and two edges per lock from root to tip.
python trace_hair.py <folder>      the folder holds hair_locks.png (the lock map) and hair_sheet.png. They are not in the repo.
A point is (turn, across, height) in head units, or (999, x, height, z) for a point in space. Every lock() or tile() line below is one lock of hair, see README.md."""
import sys; from pathlib import Path; from PIL import Image; from scipy import ndimage as nd
import json, numpy as np; from scipy.interpolate import PchipInterpolator as Pc
W = Path(sys.argv[1]); A = np.asarray(Image.open(W/"hair_locks.png").convert("RGB")).astype(int)
#  view: x0,y0,x1,y1 in the sheet
BOX=dict(front=(60,10,660,640),t45=(680,10,1280,640),left=(1340,10,1920,640),back135=(1950,10,2520,640),back=(70,695,670,1325),back225=(690,695,1230,1325),right=(1270,695,1840,1325),top=(1920,720,2510,1340))
def seg(v):
    x0,y0,x1,y1=BOX[v]; a=A[y0:y1,x0:x1]; r,g,b=a[...,0],a[...,1],a[...,2]; sat=a.max(-1)-a.min(-1); ink=a.max(-1)<95; hair=(sat>45)&~ink; hair=nd.binary_opening(hair,iterations=1); l,n=nd.label(hair); s=nd.sum(hair,l,range(1,n+1)); keep=[i+1 for i in range(n) if s[i]>150]; L=np.zeros_like(l)
    for k,i in enumerate(sorted(keep,key=lambda i:-s[i-1])): L[l==i]=k+1
    return a,L,ink
TOP=dict(front=32,t45=38,left=32,back135=24,back=22,back225=26,right=25); S=.0002907; TURN=dict(front=0,t45=-45,left=-90,back135=-135,back=180,back225=135,right=90); X0=dict(front=623,back=600,left=402,right=744)
H=lambda v,Y: 1.844-(Y-TOP[v])*S*(1.017 if v=='left' else 1); SEG={v:seg(v) for v in TOP}
def edge(v,Y):
    a,L,ink=SEG[v]; r=(np.abs(a-np.array([222,212,208])).max(-1)>34)[int(Y/2)]; x=np.where(r)[0]; return (x.min()*2,x.max()*2+2) if len(x) else None
# the outline of the whole hair: measured where nothing flicks out, by hand where tips stand off
P=[]
for Y in range(40,331,14):
    f,b,l,r=(edge(v,Y+TOP[v]-28) for v in ('front','back','left','right')); s=S; P.append((1.844-(Y-28)*S,((f[1]-f[0])/2+(b[1]-b[0])/2)/2*S,-((l[1]-402)*S*1.017+(744-r[0])*S)/2,((402-l[0])*S*1.017+(r[1]-744)*S)/2))
low=[(420,.1335,-.1690,.1070),(500,.1365,-.1760,.1040),(580,.1375,-.1785,.0960),(660,.1355,-.1780,.0850),(740,.1290,-.1700,.0740),(800,.1200,-.1580,.0660),(860,.1060,-.1430,.0580),(920,.0880,-.1250,.0480),(980,.0720,-.1080,.0380),(1040,.0560,-.0900,.0250),(1120,.0400,-.0700,.0100)]
P=np.array([(1.8455,.004,-.034,-.018)]+[(1.844-6*S,.022,-.058,.002)]+P+[(1.844-(y-28)*S,w,b,f) for y,w,b,f in low]); P=P[np.argsort(P[:,0])]
for i in (1,2,3): P[:,i]=np.r_[P[0,i],nd.gaussian_filter1d(P[:,i],1.,mode='nearest')[1:-2],P[-2:,i]]
def sup(yaw,h):
    t=np.radians(yaw); w,b,f=(np.interp(h,P[:,0],P[:,i]) for i in (1,2,3)); q=np.linspace(0,2*np.pi,721); c=np.cos(q); K=np.stack([np.sin(q)*w,-.024+np.where(c>0,c*(f+.024),-c*(b+.024))],1)@[np.cos(t),np.sin(t)]; return K.min(),K.max()
for v in ('t45','back135','back225'):
    o=[]
    for Y in range(TOP[v]+60,TOP[v]+300,20): e=edge(v,Y); k=sup(TURN[v],H(v,Y)); o.append(((e[0]+e[1])/2-(k[0]+k[1])/2/S,(e[1]-e[0])*S,k[1]-k[0]))
    o=np.array(o); X0[v]=float(np.median(o[:,0])); print(v,'middle',round(X0[v]),'spread',round(o[:,0].std()),'width drawn/hull',np.round((o[:,1]/o[:,2])[[0,4,8,11]],2))
def con(v,ids,root,tip,n=9):
    a,L,ink=SEG[v]; m=np.isin(L,ids); m=nd.binary_dilation(m,iterations=2); m=nd.binary_fill_holes(m); l,k=nd.label(m); m=l==1+np.argmax(nd.sum(m,l,range(1,k+1)))
    from skimage import measure
    c=max(measure.find_contours(np.pad(m,1).astype(float),.5),key=len)[:-1,::-1]-1; c=c*2+1; i=np.argmin(np.hypot(*(c-root).T)); j=np.argmin(np.hypot(*(c-tip).T)); f=np.concatenate([c[i:],c[:i]]); k=(j-i)%len(c); A,B=f[:k+1],np.concatenate([f[k:],f[:1]])[::-1]
    def rs(q): d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; s=np.linspace(0,d[-1],n); q=np.stack([np.interp(s,d,nd.gaussian_filter1d(q[:,k],4,mode='nearest')) for k in (0,1)],1); return q
    A,B=rs(A),rs(B); A[-1]=B[-1]=tip; return A,B
OUT=[]; EY=np.array([0,1.690,-.024])
def level(q): w,b,f=(np.interp(q[1],P[:,0],P[:,i]) for i in (1,2,3)); z=q[2]+.024; return np.hypot(q[0]/w,z/(f+.024 if z>0 else -b-.024))-1+100*max(q[1]-P[-1,0],0)
def onto(q):
    d=np.asarray(q,float)-EY; d/=np.linalg.norm(d); lo,hi=0.,.25
    for _ in range(30): m=(lo+hi)/2; lo,hi=(lo,m) if level(EY+d*m)>0 else (m,hi)
    return EY+d*lo
def seen(turn,u,h):
    t=np.radians(turn); w,b,f=(np.interp(h,P[:,0],P[:,i]) for i in (1,2,3)); q=np.linspace(0,2*np.pi,1441); c=np.cos(q); K=np.stack([np.sin(q)*w,0*q+h,-.024+np.where(c>0,c*(f+.024),-c*(b+.024))],1); U=K@[np.cos(t),0,np.sin(t)]; ok=(K-EY)@[-np.sin(t),0,np.cos(t)]>=-1e-6; i=np.where(ok)[0][np.argmin(np.abs(U[ok]-u))]; return K[i]
def pt(v,q): return [TURN[v],round((q[0]-X0[v])*S*(1.017 if v=='left' else 1),5),round(H(v,q[1]),5)]
R0=np.array([.030,1.90,-.006])                          # where all top locks start: the back end of the parting
free=lambda q: [999]+[round(float(k),5) for k in q]      # a point in space
def lock(name,color,v=None,ids=None,root=None,tip=None,A=None,B=None,grow=0.,wide=0.,crown=0.,spread=.010,end=None,**k):
    k.setdefault('tone',2 if name=='Nape' or color=='7048f0' else 1 if color in ('2090f0','2890f0') else 0); k.setdefault('flame',1 if k['tone']<2 and (color in ('b040ff','f038b0','b01010','d01818') or 'dip' in k) else 2 if k['tone']<2 and name in ('Back_Top','Back_Low') else 0); k['up']=round(k['up']-(.0065 if name in ('Bang','Crown','Back_Top') or color=='ff5030' else .002 if name=='Nape' else .0045 if k['up']<0 and color not in ('30c838','38e048') else 0),5); n=len(OUT)
    build(name,color,v,ids,root,tip,A,B,grow,wide,crown,**k)
    dn=.013 if name=='Nape' else .007 if color in ('20e0f8','20e0ff','2090f0','2890f0') else 0          # deep locks lie further in, which lifts them on the curve of the neck: put them back to the drawn height
    for q in OUT[n]['A']+OUT[n]['B']:
        if dn and q[0]!=999: q[2]=round(q[2]-dn*min(max((1.71-q[2])/.07,0),1),5)
    if end is not None: OUT[n].setdefault('fat',.60)
    if end is not None: OUT[n]['end']=[round(float(q),5) for q in end]          # the last part of the lock swings out to this point
def build(name,color,v,ids,root,tip,A,B,grow,wide,crown,**k):
    if v is None: OUT.append(dict(name=name,color=color,A=[free(q) for q in A],B=[free(q) for q in B],**k)); return
    if ids is not None: a,b=con(v,ids,root,tip)
    else: a,b=np.array(A,float),np.array(B,float)
    if wide: m=(a+b)/2; f=np.linspace(1+wide,1,len(a))[:,None] if len(a)==len(b) else 1; a,b=(m+(a-m)*f,m+(b-m)*f) if len(a)==len(b) else (a,b)
    a,b=[pt(v,q) for q in a],[pt(v,q) for q in b]
    if grow: r=[(a[0][1]+b[0][1])/2,(a[0][2]+b[0][2])/2]; w=max(abs(a[2][1]-b[2][1])*.40,.006); s=1 if a[1][1]>b[1][1] else -1; a=[[TURN[v],r[0]*.93+s*w,r[1]+grow]]+a[1:]; b=[[TURN[v],r[0]*.93-s*w,r[1]+grow]]+b[1:]
    if crown:                                             # on over the top of the head, out of sight in this view, to the parting
        pa,pb=seen(*a[1]),seen(*b[1]); m=(pa+pb)/2; d=pa-pb; n=np.linalg.norm(d); d/=n; n=min(n,.060); e=np.array(crown if isinstance(crown,tuple) else R0); out=[]
        for f,w in ((0.,.16),(.36,.42),(.70,.78)): c=onto(e*(1-f)+m*f); out.append((free(onto(c+d*n*w/2)),free(onto(c-d*n*w/2))))
        a=[x[0] for x in out]+a[1:]; b=[x[1] for x in out]+b[1:]
    OUT.append(dict(name=name,color=color,A=a,B=b,**k))
top=dict(up=.0,t=.011,crown=True,lift=.026); mid=dict(t=.0095,grow=.045,wide=.14); nape=dict(t=.0085,grow=.055,wide=.16,lift=.007)
FX=lambda X: (X-623)*S; LZ=lambda X: -(X-402)*S*1.017; RZ=lambda X: (X-744)*S; Hf=lambda Y: 1.844-(Y-32)*S
# --- bangs. The big one: half way between what the front and the side drawing show
def two(front,right,k): return [seen(0,FX(x),Hf(y))*(1-w)+seen(90,RZ(q),Hf(y))*w for (x,y),q,w in zip(front,right,k)]
kk=np.linspace(0,.50,9)**1.0
A=two([(728,125),(680,113),(600,135),(520,200),(450,290),(395,360),(330,440),(270,520),(238,712)],[905,903,900,885,835,780,693,625,560],kk); B=two([(738,140),(730,190),(700,250),(640,320),(580,390),(520,440),(400,515),(300,580),(238,712)],[950,980,992,975,945,915,820,700,560],kk)
lock('Bang','e02020',A=A,B=B,up=.0025,t=.012,lift=.004,deep=.024)
lock('Bang','ff6a4a','front',A=[(728,130),(700,170),(668,215),(645,300),(615,390),(590,460),(558,528)],B=[(738,140),(746,200),(742,255),(720,320),(680,400),(630,465),(558,528)],up=.0050,t=.009,deep=.020)
lock('Bang','ffa000','front',A=[(665,240),(616,330),(576,410),(558,455),(553,500)],B=[(690,240),(658,330),(628,400),(592,455),(553,500)],up=-.0010,t=.006)
lock('Bang','b01010','right',[3],(880,88),(460,383),up=.0010,t=.011,crown=(.031,1.90,.022),lift=.004,end=(-.152,1.728,.026),bend=.50,tilt=0.018)
rg=[(905,125),(903,113),(900,135),(885,200),(835,290),(780,360),(693,440),(625,520),(565,690)]; rf=[(955,140),(995,190),(1010,250),(985,320),(940,390),(885,440),(790,520),(690,600),(565,690)]
lock('Bang','d01818','right',A=rg,B=rf,up=-.0035,t=.010,lift=.0,end=(-.134,1.650,-.036))          # the same bang as the side drawing has it, under the first one: it covers the temple
lock('Bang','c01010','front',A=[(715,45),(620,70),(520,115),(430,190),(370,275)],B=[(745,95),(690,120),(600,185),(490,270),(370,275)],up=-.0010,t=.009)
# --- top, her left
lock('Side_L','ff5030','left',[3],(293,112),(530,603),up=.0035,t=.011,crown=(.031,1.90,.024),lift=.004); lock('Crown','b040ff','left',[2],(318,92),(803,372),up=-.0005,t=.0115,crown=(.031,1.90,.010),lift=.006,end=(.148,1.725,-.108),bend=.45,tilt=-0.014); lock('Crown','f010c0','left',A=[(362,95),(405,70),(452,92),(502,162),(560,250),(640,330)],B=[(355,100),(420,185),(495,248),(560,290),(610,318),(640,330)],up=-.002,t=.009,wide=.9,crown=(.031,1.90,.002))
lock('Back_Top','ff60b0','back135',A=[(410,55),(365,90),(350,190),(375,300),(430,410),(510,465),(560,490),(640,530),(740,557)],B=[(425,55),(480,95),(540,180),(590,280),(630,370),(665,440),(690,490),(712,525),(740,557)],**top|dict(up=-.002,lift=.004))
lock('Back_Top','c018f0','back135',[6],(450,60),(835,615),**top|dict(up=-.004,t=.0095,lift=.004),wide=.12,end=(.058,1.716,-.188),bend=.45,flame=1)
# --- top, back
lock('Back_Top','f020b8','back',[3],(560,68),(522,660),**top|dict(lift=.006),end=(.026,1.678,-.200)); lock('Back_Top','ff5cae','back',[1],(568,70),(608,716),**top|dict(up=.003,t=.012,lift=.007)); lock('Back_Top','f818d0','back',[2],(575,66),(643,735),**top|dict(lift=.006),end=(-.018,1.672,-.198))
# --- top, her right
lock('Back_Top','ff70b8','back225',A=[(625,55),(540,80),(420,170),(330,330),(278,450),(258,560),(256,615),(262,655)],B=[(640,60),(678,110),(675,200),(640,330),(590,430),(505,535),(385,605),(262,655)],**top|dict(up=-.0015,lift=.004))
lock('Back_Top','c050ff','back225',A=[(640,58),(682,130),(662,260),(605,400),(525,520),(470,600),(430,690),(412,785)],B=[(660,50),(745,70),(795,190),(780,310),(755,455),(700,560),(560,670),(412,785)],**top|dict(up=-.0015,t=.0105,lift=.014))
lock('Crown','f038b0','right',A=[(840,85),(770,62),(690,85),(610,160),(550,250),(500,340),(445,400)],B=[(850,92),(790,120),(720,200),(650,290),(590,345),(525,385),(445,400)],up=-.003,t=.0095,wide=.1,crown=(.031,1.90,.010),lift=.004,end=(-.156,1.726,-.100),bend=.45,tilt=-.012)
# --- middle layer
lock('Back_Low','20e0f8','back',[12],(280,410),(400,762),**mid,up=-.0080,lift=.022); lock('Back_Low','20e0ff','back',[9],(862,350),(775,772),**mid,up=-.0080,lift=.022); lock('Back_Low','2090f0','back',[16],(240,510),(315,810),**mid,up=-.0075,lift=.018); lock('Back_Low','2890f0','back',[15],(918,500),(857,808),**mid,up=-.0075,lift=.018)
lock('Back_Low','7048f0','back',A=[(425,400),(395,560),(420,680),(470,770),(540,825),(592,905)],B=[(715,400),(735,560),(720,660),(655,720),(605,800),(592,905)],up=-.0165,t=.0095,lift=.008)
# the sides as roof tiles, front to back: every lock starts under a top lock, its front edge lies over the back edge of the one before
def onto_h(q): w,b,f=(np.interp(q[1],P[:,0],P[:,i]) for i in (1,2,3)); z=q[2]+.024; m=1/np.hypot(q[0]/w,z/(f+.024 if z>0 else -b-.024)); return np.array([q[0]*m,q[1],-.024+z*m])
def tile(name,color,az0,h0,az1,h1,hw,end=None,**k):
    f=np.linspace(0,1,9); a=np.radians(az0+(az1-az0)*f**1.15); h=h0+(h1-h0)*f; C=np.array([onto_h(np.array([.1*np.sin(x),y,-.024+.1*np.cos(x)])) for x,y in zip(a,h)]); T=np.gradient(C,axis=0); D=C-EY; d=np.cross(T,D); d/=np.linalg.norm(d,axis=1,keepdims=True); d*=np.sign((d*np.stack([np.cos(a),0*a,-np.sin(a)],1)).sum(1))[:,None]*(1 if az1>az0 else -1)          # d points to the back of the head
    w=hw*np.array([.75,.95,1.05,1.08,1.05,.95,.75,.45,0]); lock(name,color,A=[onto_h(q) for q in C-d*w[:,None]],B=[onto_h(q) for q in C+d*w[:,None]],end=end,**k)
T1=dict(t=.0115,tilt=.011,dip=.013)
for g,m,c in (('L',1,('30e8ff','30c8ff','2088f0','2490f0','3098f0','1838b8','2060d0','2068d8')),('R',-1,('38e8ff','38c8ff','2888f0','2c90f0','38a8ff','1828a0','2050c8','2058d0'))):
    S_,L_=f'Side_{g}','Back_Low'; q=lambda x,h,z_: (m*x,h,z_)
    tile(S_,c[0],m*60,1.785,m*104,1.700,.025,q(*((.159,1.668,-.082) if m>0 else (.164,1.666,-.082))),up=-.0080,tone=0,**T1); tile(S_,c[1],m*82,1.782,m*122,1.678,.027,q(.122,1.670,-.150),up=-.0090,tone=0,**T1); tile(L_,c[2],m*102,1.772,m*136,1.652,.026,q(.100,1.626,-.126),up=-.0100,tone=0,**T1); tile(L_,c[3],m*120,1.766,m*152,1.642,.025,up=-.0110,lift=.012,tone=1,**T1)
    tile(S_,c[4],m*(102 if m>0 else 84),1.728,m*(112 if m>0 else 106),1.622,.021,q(*((.113,1.606,-.055) if m>0 else (.121,1.608,-.052))),up=-.0055,tone=1,**(T1|dict(dip=.008))); tile(L_,c[5],m*110,1.720,m*127,1.622,.019,up=-.0155,lift=.010,tone=1,**T1); tile(L_,c[6],m*124,1.715,m*141,1.612,.019,up=-.0160,lift=.010,tone=2,**T1); tile(L_,c[7],m*139,1.710,m*154,1.606,.020,q(.045,1.611,-.150),up=-.0120,tone=2,flame=1,bend=.5,**T1)
tile('Side_R','20e8ff',-36,1.768,-70,1.692,.022,(-.152,1.660,.036),up=-.0060,tone=0,**T1)          # the tip that stands off beyond her far cheek at 45 degrees
# --- nape
for i,c,r,t in ((11,'889020',(300,670),(440,1012)),(13,'909828',(880,700),(737,1018)),(20,'884820',(280,790),(385,990)),(19,'904820',(890,800),(795,986)),(24,'804018',(475,870),(517,1008)),(25,'804018',(705,870),(667,1015))): lock('Nape',c,'back',[i],r,t,**nape,up=-.0195 if i in (11,13) else -.0225)
lock('Nape','707810','back',A=[(415,720),(445,800),(500,900),(550,980),(598,1055)],B=[(785,640),(770,770),(710,870),(650,960),(598,1055)],up=-.0165,t=.009,grow=.03)
lock('Nape','889020','left',[13],(690,670),(565,916),**nape,up=-.0185); lock('Nape','808010','left',[12],(770,640),(695,903),**nape,up=-.021); lock('Nape','884820','left',[25],(690,790),(676,970),**nape,up=-.024)
n0=nape|dict(wide=0)
lock('Nape','889828','right',A=[(600,640),(600,740),(585,800),(582,890),(600,958)],B=[(500,640),(505,760),(520,850),(550,910),(600,958)],**n0,up=-.0185); lock('Nape','687010','right',A=[(520,640),(520,780),(520,880),(500,950),(460,1005)],B=[(380,640),(375,760),(400,840),(445,910),(460,1005)],**n0,up=-.021); lock('Nape','805018','right',A=[(390,660),(385,780),(410,860),(410,930),(390,980)],B=[(260,660),(280,780),(330,850),(370,900),(390,980)],**n0,up=-.023)
# --- face framing: across from the front drawing, depth from the side drawing
Q=lambda L: [(x,Hf(y),z) for x,y,z in L]
F=lambda L: [(x,h,z+.031*min(max((1.665-h)/.085,0),1)**1.3) for x,h,z in Q(L)]          # her hood lies here: the end of the face lock comes forward to hang in front of it, not through it as on the hair sheet
lock('Side_L','30c838',A=F([(.033,118,.036),(.056,165,.030),(.084,250,.022),(.100,350,.008),(.105,450,-.006),(.102,560,-.0150),(.1037,660,-.0300),(.1018,740,-.0344),(.0943,840,-.0253),(.084,960,-.0033)]),B=F([(.0315,160,.060),(.035,250,.0650),(.0545,350,.0650),(.0775,470,.0500),(.0880,560,.0250),(.090,620,.0050),(.094,700,-.0171),(.094,780,-.0186),(.090,870,-.0112),(.084,960,-.0033)]),up=.0095,t=.010)
lock('Side_R','38e048',A=Q([(-.070,440,.020),(-.088,560,-.0128),(-.101,610,-.0375),(-.104,690,-.042),(-.098,780,-.038),(-.092,870,-.010),(-.078,950,.026)]),B=Q([(-.068,440,.050),(-.086,540,.036),(-.102,640,.044),(-.106,760,.040),(-.099,820,.034),(-.087,870,.026),(-.078,950,.026)]),up=0.,t=.0095)
json.dump(dict(profile=[[round(float(k),5) for k in p] for p in P],locks=OUT),open(Path(__file__).resolve().parent/'hair_lines.json','w'),separators=(',',':')); print(len(OUT),'locks'); print(np.round(P,3).tolist())
