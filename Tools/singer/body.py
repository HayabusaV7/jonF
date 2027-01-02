"""The singer's body: tall, very slim and very busty, fitted to her own sheets (singer.json), plus bones for the jelly tendrils of her hair and for her fin ears."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
os.environ.setdefault("JONF_BODY",os.environ.get("SINGER_BODY",str(pathlib.Path(__file__).resolve().parent/"singer.json")))
import female_base as fb
from female_base import *
from female_base import B, BI, S, _head, CHIN
KS = HS/1.46
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
#   Her two long front tendrils and the bundle on the back of her head, in head units. The places come from trace_hair.py
SIDE = ((.0700,1.7300,.0450),(.0800,1.6200,.0500),(.0850,1.5000,.0420))
PONY = ((0,1.8080,-.0900),(0,1.8060,-.1560),(0,1.7100,-.1880),(0,1.6100,-.1950),(0,1.5200,-.2050))
for s, n in ((1,"L"),(-1,"R")): K = [hp((s*x,h,z)) for x, h, z in SIDE]; add_bone(f"Jiggle_Side_{n}","Head",K[0],K[1]); add_bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",K[1],K[2])
for i in range(4): add_bone(f"Jiggle_Pony_{i+1}","Head" if i == 0 else f"Jiggle_Pony_{i}",hp(PONY[i]),hp(PONY[i+1]))
EAR = ((.0720,1.6820,-.0180),(.1380,1.7350,-.0680))          # a fin ear turns at its root
for s, n in ((1,"L"),(-1,"R")): add_bone(f"Jiggle_Ear_{n}","Head",*(hp((s*x,h,z)) for x, h, z in EAR))
TAIL = None; PONY = [hp(p) for p in PONY]
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); w = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])): ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(w,(r,ids[i]),1-g); np.add.at(w,(r,ids[i+1]),g); return w
    return f
_skin0 = skin
def skin(v, noarm=False):                                       # the front of the crotch stays with the hips when a knee lifts, the same on skin, underwear and shorts
    w = _skin0(v,noarm); v = np.asarray(v,float); f = (ss(.066,.012,np.abs(v[:,0]))*ss(y(.455),y(.492),v[:,1])*ss(-.050,-.005,v[:,2])*.92*(v[:,1] < y(.60)))[:,None]; g = w.copy(); k = w[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]].sum(1,keepdims=True)*f
    g[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]] *= 1-f; g[:,BI["Hips"]] += k[:,0]; return g
