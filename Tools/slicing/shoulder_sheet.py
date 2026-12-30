"""Test sheet for shoulders and armpits: the arms go up to the side and to the front, seen from the front, three-quarter and back.
python shoulder_sheet.py <suit_body.npz> <out.png> [older Tools folder, for a before and after] ["quick"] ["few"]
Prints how much the volume of the shoulder and upper arm changes on the way up, in percent. Needs bpy and Pillow."""
import sys, os, subprocess, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); A_ = sys.argv[1:]
POSE = [("side",a) for a in (0,45,90,135,170)]+[("front",a) for a in (90,170)]
if "few" in A_: POSE = [("side",a) for a in (45,90,135,170)]+[("front",90),("front",170)]
def arms(sf, F, way, deg):
    """Both arms nearly straight, deg above hanging, seen from the chest. 0 is the relaxed standing arm."""
    if deg == 0: return sf.make()
    a = np.radians(deg); A = (F.H[F.ix["LeftArm"]]-0)/F.K; L = (np.linalg.norm(F.H[F.ix["LeftForeArm"]]-F.H[F.ix["LeftArm"]])+np.linalg.norm(F.H[F.ix["LeftHand"]]-F.H[F.ix["LeftForeArm"]]))/F.K*1.2; s, c = np.sin(a), np.cos(a); up = (0,0,0)
    if way == "side": d = np.array([s,-.10*s,-c]); pole = (.0,1,-.2) if deg < 100 else (.6,1,0); palm = (0,-.3,-1) if deg < 100 else (-.4,-1,0)
    else: d = np.array([.10+.05*s,-s,-c]); pole = (.7,.2,-.7) if deg < 100 else (1,.2,0); palm = (-1,0,-.2) if deg < 100 else (-.4,-1,0)
    d = d/np.linalg.norm(d); q = sf.side(*(A+d*L),pole,d,palm,10); return sf.make(l=q,r=q)
if A_[0] == "solve":                                       # runs with the figure code of the Tools folder in A_[3]
    sys.path.insert(0,os.path.join(A_[3],"slicing")); import suit_figure as sf; F = sf.Figure(A_[1]); o = {}
    for k, (w, d) in enumerate(POSE):
        p = arms(sf,F,w,d); F.start(p) if "quick" in A_ else F.start(p).settle(p,.4); o.update({f"{k}_{i}":q.astype(np.float32) for i, q in enumerate(F.parts())}); o[f"{k}_P"] = F.P[:F.nb]
    np.savez(A_[2],**o); sys.exit()
import suit_figure as sf, suit_stage as ss
from PIL import Image, ImageDraw, ImageFont
npz, out = A_[:2]; old = next((a for a in A_[2:] if os.path.isdir(a)),None); Q = "quick" in A_; F = sf.Figure(npz); K = F.K; tmp = tempfile.mkdtemp(); R = []
for tag, T in ([("Before",old)] if old else [])+[("After",os.path.join(H,".."))]: f = os.path.join(tmp,tag+".npz"); subprocess.run([sys.executable,os.path.abspath(__file__),"solve",npz,f,os.path.abspath(T)]+[q for q in ("few","quick") if q in A_],check=True); R.append((tag,np.load(f)))
W, Hh, G, L, TOP = (300,300,8,150,120) if Q else (380,400,12,190,150); VIEW = (("Front",0),("Three-\nquarter",40),("Back",180)); font = lambda n: ImageFont.truetype("DejaVuSans-Bold.ttf",n)
class Shown:                                               # what the stage needs to draw a figure
    def __init__(s, D, k): s.pn, s.F, s.hidden = F.pn, F.F, F.hidden; s.D, s.k = D, k
    def parts(s): return [s.D[f"{s.k}_{i}"] for i in range(len(F.pn))]
rows = len(R)*len(VIEW); I = Image.new("RGB",(L+len(POSE)*(W+G)+G,TOP+rows*(Hh+G)+G),(214,218,223)); d = ImageDraw.Draw(I); ink = (28,33,40); d.text((I.width/2,TOP*.30),"Shoulders and armpits, arms going up",font=font(20 if Q else 40),fill=ink,anchor="mm"); S = ss.Stage(W,Hh,samples=12,quick=Q)
for c, (w, a) in enumerate(POSE):
    d.text((L+c*(W+G)+W/2,TOP*.78),"Arms down" if a == 0 else f"To the {w}, {a}°",font=font(15 if Q else 25),fill=ink,anchor="mm")
    for r, (tag, D) in enumerate(R):
        S.figure(Shown(D,c)); z = F.H[F.ix["LeftArm"]][2]+(.055 if a > 100 else -.005)*K
        for v, (n, ang) in enumerate(VIEW):
            y = TOP+(r*len(VIEW)+v)*(Hh+G); S.look((0,-.01*K,z),1.42*K,ang,.03 if ang < 90 else .06,70); p = os.path.join(tmp,"c.jpg"); S.shot(p); I.paste(Image.open(p).convert("RGB"),(L+c*(W+G),y))
            if c == 0: d.multiline_text((L/2,y+Hh/2),f"{tag}\n{n}" if len(R) > 1 else n,font=font(14 if Q else 24),fill=ink,anchor="mm",align="center")
I.save(out)
# volume of the shoulder and upper arm: skin whose rest place is near the joint or on the upper arm
T = F.F[0]; ix = F.ix
def volume(D, k, S, sg):
    q = F.X0*[sg,1,1]; A, E = F.H[ix["LeftArm"]], F.H[ix["LeftForeArm"]]; e = (E-A)/np.linalg.norm(E-A); h = (q-A)@e; m = (h > -.035*K)&(h < .75*np.linalg.norm(E-A))&((F.arm > .5)|(np.linalg.norm(q-A,axis=1) < .075*K)); t = T[m[T].all(1)]; p = D[f"{k}_0"].astype(float) if D is not None else F.X0
    ed = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); key = np.sort(ed,1); _, inv, n = np.unique(key,axis=0,return_inverse=True,return_counts=True); ring = ed[n[inv.ravel()] == 1]; nxt = dict(ring.tolist()); v = np.einsum("ij,ij->i",p[t[:,0]],np.cross(p[t[:,1]],p[t[:,2]])).sum()/6; left = set(nxt)
    while left:                                            # close each open ring with a fan
        a = left.pop(); loop = [a]; b = nxt[a]
        while b != a and b in left: left.discard(b); loop.append(b); b = nxt[b]
        c = p[loop].mean(0); L_ = p[loop]; v -= np.einsum("ij,ij->i",np.tile(c,(len(loop),1)),np.cross(L_,np.roll(L_,-1,0))).sum()/6
    return v
v0 = volume(None,0,"Left",1)
for tag, D in R: print(tag,"shoulder and upper arm volume, percent of rest:",{f"{w} {a}":round(100*volume(D,k,"Left",1)/v0,1) for k, (w, a) in enumerate(POSE)},flush=True)
print("DONE",out,I.size)
