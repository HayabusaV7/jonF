"""The smith's body: tall and powerful, fitted to her own body sheet (smith.json), plus hair bones and the muscles of her arms."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
os.environ.setdefault("JONF_BODY",os.environ.get("SMITH_BODY",str(pathlib.Path(__file__).resolve().parent/"smith.json")))
import female_base as fb
from female_base import *
from female_base import B, BI, S, _head, CHIN
KS = HS/1.46
_dl = FIT.get("deltoid"); _d_arm, _d_under = fb.d_arm, fb.d_under          # deltoid: half sizes of the shoulder muscle (across, along the arm, front to back) and how far its middle sits below the joint
_ax = np.cross(d1,V(0,0,1)); _ax /= np.linalg.norm(_ax); _RM = np.stack([_ax,d1,np.cross(_ax,d1)],1).astype(np.float32)
def d_arm(P):
    """The measured arm, with a biceps in front, a triceps behind and a deltoid on the shoulder. The muscles are waves on the arm itself, so nothing can crease."""
    if not _dl: return _d_arm(P)
    q = P-J["Arm"]; t = q@d1/np.linalg.norm(J["ForeArm"]-J["Arm"]); z = q@_RM[:,2]; x = q@_RM[:,0]; r = np.sqrt(x*x+z*z)+1e-5; c = z/r; w = lambda a, s: np.exp(-((t-a)/s)**2); m = FIT.get("biceps",.004)
    bump = m*w(.60,.24)*np.clip(c,0,1)**2+m*.8*w(.45,.26)*np.clip(-c,0,1)**2-m*.45*w(.52,.30)*np.exp(-(c/.35)**2); f = (P-J["ForeArm"])@d2/np.linalg.norm(J["Hand"]-J["ForeArm"]); o = 1/(1+np.exp(np.clip((r-.10)/.008,-40,40)))
    d = path(P,fb.ARM,.012)-bump*o; return sm(d,ell(P,J["Arm"]+d1*_dl[3],V(*_dl[:3]),_RM),.034)
def d_under(P): return sm(d_trunk(P),ell(P,V(0,y(.4960),-.004),V(.0360,.0600,.0560)),.024) if _dl else _d_under(P)          # her seat sits further forward than on the base
fb.d_arm, fb.d_under = d_arm, d_under                    # skin, weights, underwear and gloves all use them
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
for s, n in ((1,"L"),(-1,"R")): add_bone(f"Jiggle_Side_{n}","Head",hp((s*.088,1.690,.040)),hp((s*.090,1.610,.048))); add_bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",hp((s*.090,1.610,.048)),hp((s*.090,1.530,.050)))
add_bone("Jiggle_Back_1","Head",hp((0,1.690,-.100)),hp((0,1.590,-.118))); add_bone("Jiggle_Back_2","Jiggle_Back_1",hp((0,1.590,-.118)),hp((0,1.500,-.120)))
TAIL = PONY = None
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); w = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])): ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(w,(r,ids[i]),1-g); np.add.at(w,(r,ids[i+1]),g); return w
    return f
_skin0 = skin
def skin(v, noarm=False):                                       # the front of the crotch stays with the hips when a knee lifts, the same on skin, underwear and trousers
    w = _skin0(v,noarm); v = np.asarray(v,float); f = (ss(.066,.012,np.abs(v[:,0]))*ss(y(.455),y(.492),v[:,1])*ss(-.050,-.005,v[:,2])*.92*(v[:,1] < y(.60)))[:,None]; g = w.copy(); k = w[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]].sum(1,keepdims=True)*f
    g[:,[BI["LeftUpLeg"],BI["RightUpLeg"]]] *= 1-f; g[:,BI["Hips"]] += k[:,0]; return g
