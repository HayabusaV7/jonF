"""The seer's body: a slim star-born woman with a very full bust, fitted to her design sheet (seer.json). She always stands in heeled boots, so her feet are sculpted on their toes. Plus bones for her long hair and her tail."""
import sys, os, pathlib; _T = pathlib.Path(__file__).resolve().parent.parent; sys.path += [str(_T/d) for d in ("female","shared","mouse")]
os.environ.setdefault("JONF_BODY",os.environ.get("SEER_BODY",str(pathlib.Path(__file__).resolve().parent/"seer.json")))
import female_base as fb
from female_base import *
from female_base import B, BI, S
KS = HS/1.46
# ---------------------------------------------------------------- heels: knee and ankle sit higher, the foot slopes down to the ball
_h = FIT["heel"]; ANK = V(legc(_h["ankle"][0]),y(_h["ankle"][0]),legz(_h["ankle"][0])+_h["ankle"][1]); BALL = V(ANK[0]+_h["out"],.0200,ANK[2]+_h["ball"]); KNEE_U = _h["knee"]
J.update({"Foot":ANK,"ToeBase":BALL,"Leg":V(legc(KNEE_U),y(KNEE_U),legz(KNEE_U)+.004)})
def _move(n, a, b): i = BI[n]; B[i] = (n,B[i][1],np.array(a,float),np.array(b,float))
for _s, _f in (("Left",lambda p: p),("Right",fb.mir)): _move(_s+"UpLeg",_f(J["UpLeg"]),_f(J["Leg"])); _move(_s+"Leg",_f(J["Leg"]),_f(ANK)); _move(_s+"Foot",_f(ANK),_f(BALL)); _move(_s+"ToeBase",_f(BALL),_f(BALL+V(.006,-.004,.058)))
_ca = SH["calves"]
def d_leg(P):
    """Her leg from the measured curves, with a soft knee and a calf, on a foot that stands on its toes."""
    u0 = _h["ankle"][0]; l = loft(P, y(u0-.008), y(.558), lambda u: (LO(u)+LI(u))/2, lambda u: (LO(u)-LI(u))/2, LF, LB, 2.15); k, r = legc(KNEE_U), J["Leg"]; zf = lambda f: float(LF(f))*T
    l = sm(l, ell(P, V(k-.001,y(KNEE_U+.004),zf(KNEE_U)-.0225), V(.0190,.0290,.0135)), .050); l = sm(l, ell(P, V(legc(KNEE_U-.026),y(KNEE_U-.026),zf(KNEE_U-.026)-.0235), V(.0110,.0190,.0105)), .050)
    a, b = ANK, BALL; h = V(a[0]-.001,a[1]-.046,a[2]-.030); t = V(b[0],.0150,b[2])
    f = path(P,[(a+V(0,.012,.000),.0250),(a+V(.002,-.024,.018),.0255),((a+b)/2+V(.001,-.004,.006),.0235),(t+V(-.002,.007,-.006),.0190)],.022); f = sm(f,ell(P,h,V(.0220,.0300,.0250),rx(.45)),.030)          # ankle, instep and heel
    f = sm(f,cone(P,h+V(.004,-.014,.014),t+V(.010,-.002,-.010),.0160,.0140),.026); f = sm(f,ell(P,t+V(0,.001,.002),V(.0350,.0150,.0270)),.018)          # the arch and the ball
    for e, q in ((-.0215,.0040),(.0225,-.0060)): f = sm(f,ell(P,a+V(e,q,-.004),V(.0080,.0120,.0115)),.016)
    for dx, z, r in ((-.017,.048,.0112),(-.001,.050,.0090),(.0105,.045,.0083),(.0205,.038,.0078),(.0295,.029,.0072)): f = sm(f,cone(P,t+V(dx*.8,-.002,.010),V(t[0]+dx,.0130,t[2]+z),r*1.05,r),.0055)
    return np.maximum(sm(l,f,.024),.0012-P[...,1])
def d_under(P): return sm(d_trunk(P),ell(P,V(0,y(.4960+FIT.get("crotch_up",0)),_h.get("gusset",-.008)),V(.0360,.0600,.0600)),.024)
fb.d_leg, fb.d_under = d_leg, d_under
# ---------------------------------------------------------------- hair and tail bones
def add_bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
SIDE = lambda s: [hp((s*.082,1.690,.045)),hp((s*.092,1.600,.050)),hp((s*.100,1.500,.052)),hp((s*.100,1.400,.050))]          # the long locks beside her face
BACK = {"C":[hp((0,1.700,-.120)),hp((0,1.590,-.145)),hp((0,1.470,-.165)),hp((0,1.350,-.175)),hp((0,1.230,-.175))]}
for s, n in ((1,"L"),(-1,"R")): BACK[n] = [hp((s*.085,1.690,-.060)),hp((s*.105,1.580,-.080)),hp((s*.135,1.460,-.095)),hp((s*.160,1.340,-.100)),hp((s*.165,1.230,-.100))]
for s, n in ((1,"L"),(-1,"R")):
    k = SIDE(s); [add_bone(f"Jiggle_Side_{n}"+("" if i == 0 else f"_{i+1}"),"Head" if i == 0 else f"Jiggle_Side_{n}"+("" if i == 1 else f"_{i}"),k[i],k[i+1]) for i in range(3)]
for n, k in BACK.items(): p_ = "Jiggle_Back_" + ("" if n == "C" else n+"_"); [add_bone(p_+str(i+1),"Head" if i == 0 else p_+str(i),k[i],k[i+1]) for i in range(4)]
#   The tail leaves her lower back, hangs down behind her left leg and ends in a small crescent. Same bone names as the Brawler's tail
TAIL = [V(*p) for p in _h["tail"]]
for i in range(6): add_bone(f"Jiggle_Tail_{i+1}","Hips" if i == 0 else f"Jiggle_Tail_{i}",TAIL[i],TAIL[i+1])
PONY = None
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
