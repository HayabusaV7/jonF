"""The brawler's body: a sturdy, full figure from the shared female base, fitted to her own body sheet, plus ear, hair and tail bones."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
os.environ.setdefault("JONF_BODY",os.environ.get("BRAWLER_BODY",str(pathlib.Path(__file__).resolve().parent/"brawler.json")))
import female_base as fb
from female_base import *
from female_base import B, BI, S
KS = HS/1.46                                             # head parts were first drawn for a bigger head
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
#   Tail: a slow hook out to her left and up, as on the design sheet. The names of all bones are the same as in the first build, so her clips still fit
TAIL = [V(0,.975,-.112),V(.060,.850,-.215),V(.200,.752,-.325),V(.370,.735,-.410),V(.505,.825,-.455),V(.548,.965,-.448),V(.470,1.125,-.390)]
EAR = V(.112,1.830,-.030)                                 # middle of a mouse ear, in head units
for s, n in ((1,"L"),(-1,"R")):
    add_bone(f"Jiggle_Ear_{n}","Head",hp((s*.068,1.782,-.030)),hp((s*EAR[0],EAR[1],EAR[2])))
    add_bone(f"Jiggle_Side_{n}","Head",hp((s*.084,1.665,.030)),hp((s*.082,1.600,.045))); add_bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",hp((s*.082,1.600,.045)),hp((s*.062,1.530,.060)))
add_bone("Jiggle_Back_1","Head",hp((0,1.690,-.100)),hp((0,1.590,-.110))); add_bone("Jiggle_Back_2","Jiggle_Back_1",hp((0,1.590,-.110)),hp((0,1.500,-.110)))
for i in range(6): add_bone(f"Jiggle_Tail_{i+1}","Hips" if i == 0 else f"Jiggle_Tail_{i}",TAIL[i],TAIL[i+1])
PONY = [hp(p) for p in ((0,1.800,-.110),(0,1.812,-.185),(0,1.735,-.235),(0,1.640,-.245),(0,1.545,-.235),(0,1.450,-.215))]
for i in range(5): add_bone(f"Jiggle_Pony_{i+1}","Head" if i == 0 else f"Jiggle_Pony_{i}",PONY[i],PONY[i+1])
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); w = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])): ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(w,(r,ids[i]),1-g); np.add.at(w,(r,ids[i+1]),g); return w
    return f

_skin0 = skin; _head = fb._head
def skin(v, noarm=False):                                       # the front of the crotch stays with the hips when a knee lifts, the same on skin, underwear and trousers
    w = _skin0(v,noarm); v = np.asarray(v,float); f = (ss(.066,.012,np.abs(v[:,0]))*ss(y(.455),y(.492),v[:,1])*ss(-.050,-.005,v[:,2])*.92*(v[:,1] < y(.60)))[:,None]; h = np.zeros_like(w); h[:,BI["Hips"]] = 1; k = w[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]].sum(1,keepdims=True)*f
    g = w.copy(); g[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]] *= 1-f; g[:,BI["Hips"]] += k[:,0]; return g
