"""The scout's body: a slim, small-busted, natural figure from the shared female base, plus hair and antenna bones."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
os.environ.setdefault("JONF_BODY",os.environ.get("SCOUT_BODY",str(pathlib.Path(__file__).resolve().parent/"scout.json")))
import female_base as fb
from female_base import *
from female_base import B, BI, S
KS = HS/1.46
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
for s, n in ((1,"L"),(-1,"R")): add_bone(f"Jiggle_Side_{n}","Head",hp((s*.082,1.690,.045)),hp((s*.090,1.610,.056))); add_bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",hp((s*.090,1.610,.056)),hp((s*.088,1.505,.062)))
add_bone("Jiggle_Back_1","Head",hp((0,1.690,-.100)),hp((0,1.610,-.118))); add_bone("Jiggle_Back_2","Jiggle_Back_1",hp((0,1.610,-.118)),hp((0,1.540,-.112)))
#   Two antennae with three bones each, measured from the drawing: x (her left, mirrored for the right), y, z in head units and the half width of the feather there
ANTENNA = ((.027,1.800,-.020,.0046),(.031,1.834,-.016,.0044),(.046,1.862,-.004,.0046),(.080,1.886,.022,.0072),(.113,1.888,.050,.0110),(.147,1.874,.082,.0120),(.172,1.851,.106,.0082),(.184,1.832,.118,.0008))
for s, n in ((1,"L"),(-1,"R")):
    K = [hp((s*x,h,z)) for x, h, z, _ in ANTENNA]; J_ = (K[0],K[3],K[5],K[7]); [add_bone(f"Jiggle_Antenna_{n}"+("" if i == 0 else f"_{i+1}"),"Head" if i == 0 else f"Jiggle_Antenna_{n}"+("" if i == 1 else f"_{i}"),J_[i],J_[i+1]) for i in range(3)]
TAIL = PONY = None
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); w = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])): ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(w,(r,ids[i]),1-g); np.add.at(w,(r,ids[i+1]),g); return w
    return f
_skin0 = skin; _head = fb._head
def skin(v, noarm=False):                                       # the front of the crotch stays with the hips when a knee lifts, the same on skin, underwear and trousers
    w = _skin0(v,noarm); v = np.asarray(v,float); f = (ss(.066,.012,np.abs(v[:,0]))*ss(y(.455),y(.492),v[:,1])*ss(-.050,-.005,v[:,2])*.92*(v[:,1] < y(.60)))[:,None]; g = w.copy(); k = w[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]].sum(1,keepdims=True)*f
    g[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]] *= 1-f; g[:,BI["Hips"]] += k[:,0]; return g
