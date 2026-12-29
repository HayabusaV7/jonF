"""Mouse woman on the shared female base: adds ear, hair and tail bones."""
import sys, pathlib; sys.path += [str(pathlib.Path(__file__).resolve().parent.parent/d) for d in ("female","shared","mouse")]
import female_base as fb
from female_base import *
from female_base import B, BI, S
KS = HS/1.46                                             # head parts were first drawn for a bigger head
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
OLD_TAIL = [V(0,.868,-.115),V(.030,.780,-.235),V(.105,.735,-.345),V(.215,.790,-.400),V(.290,.910,-.395),V(.300,1.045,-.350),V(.245,1.140,-.320)]
T0 = V(0,y(.543),-.118); TAIL = [T0+(p-OLD_TAIL[0])*1.02 for p in OLD_TAIL]
for s, n in ((1,"L"),(-1,"R")):
    add_bone(f"Jiggle_Ear_{n}","Head",hp((s*.060,1.796,-.012)),hp((s*.138,1.876,-.026)))
    add_bone(f"Jiggle_Side_{n}","Head",hp((s*.088,1.690,.040)),hp((s*.086,1.590,.050))); add_bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",hp((s*.086,1.590,.050)),hp((s*.080,1.470,.060)))
add_bone("Jiggle_Back_1","Head",hp((0,1.690,-.100)),hp((0,1.590,-.110))); add_bone("Jiggle_Back_2","Jiggle_Back_1",hp((0,1.590,-.110)),hp((0,1.480,-.110)))
for i in range(6): add_bone(f"Jiggle_Tail_{i+1}","Hips" if i == 0 else f"Jiggle_Tail_{i}",TAIL[i],TAIL[i+1])
PONY = [hp(p) for p in ((0,1.812,-.070),(.022,1.822,-.140),(.050,1.740,-.190),(.066,1.610,-.205),(.070,1.450,-.195),(.060,1.300,-.175))]
for i in range(5): add_bone(f"Jiggle_Pony_{i+1}","Head" if i == 0 else f"Jiggle_Pony_{i}",PONY[i],PONY[i+1])
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); w = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])): ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(w,(r,ids[i]),1-g); np.add.at(w,(r,ids[i+1]),g); return w
    return f

_skin0 = skin
def skin(v, noarm=False):                                       # the front of the crotch stays with the hips when a knee lifts, the same on skin, underwear and trousers
    w = _skin0(v,noarm); v = np.asarray(v,float); f = (ss(.066,.012,np.abs(v[:,0]))*ss(y(.455),y(.492),v[:,1])*ss(-.050,-.005,v[:,2])*.92*(v[:,1] < y(.60)))[:,None]; h = np.zeros_like(w); h[:,BI["Hips"]] = 1; k = w[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]].sum(1,keepdims=True)*f
    g = w.copy(); g[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]] *= 1-f; g[:,BI["Hips"]] += k[:,0]; return g
