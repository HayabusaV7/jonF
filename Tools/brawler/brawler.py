"""The Brawler's outfit, cut for the shared female base. Every piece is separate and removable."""
from paint import *
import json, os, slice_ready
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; al = lambda P: (np.stack([absx(P),Y_(P),Z_(P)],-1)-HD)@d2; al2 = lambda P: (np.stack([absx(P),Y_(P),Z_(P)],-1)-A0)@d1
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
def band(X, Y): c = cloth("2a2330","3d3346","1a141e")(X,Y); c[np.abs(Y-y(.6795)) < .0065] = rgb("e2572c"); c[np.abs(Y-y(.6700)) < .0036] = rgb("f3b52c"); return c
GOLD = ("f3b52c","ffe07a","c97a1c","d9532b")
LOOK = dict(name="Brawler",hair=GOLD,eye=("ff9df0","b34be0","4d1c86","24103f"),fur=("6d4c48","8b655c"),droop=.06,mouth="grin",brow=(.002,.002,.018),lash="d9704a")
C = lambda a, b, c, s=None, k=1: (cloth(a,b,c,s,k),TILE,.005)
LOOK["tex"] = {"Boot":C("e8dfd0","ffffff","bdb19d"),"Dark":C("26202b","3a3140","17121a"),"Trim":C("26202b","3a3140","17121a"),"Sole":C("e2572c","f5784a","b23e1d"),"Strap":C("26202b","3a3140","17121a"),"Pouch":C("e2572c","f5784a","b23e1d"),"Top":(band,(.50,.40,-.25,1.10),.0045),"Jacket":C("e2572c","f5784a","b23e1d",None,3),"Pants":C("3f4a5e","536078","2c3546","8fa0bd"),"Rib":(stripes("26202b","453a4d",.012),TILE,.005),"Toe":C("a9b6c9","dfe8f5","8795ad")}
def outfit():
    # top
    top = lambda P: np.maximum(np.maximum(min(y(.6640),BUST_LOW-.004)-Y_(P),Y_(P)-np.where(Z_(P) > -.005,y(.7330)+.62*np.minimum(absx(P),.066)-.50*np.maximum(absx(P)-.072,0),y(.7240))),absx(P)-.175); sm_part("Top_D0",shell(d_trunk,.0085,.004,top),(0,min(1.12,BUST_LOW-.03),-.15),(.24,1.36,.25),.0042,9000,"Top",W=noarm)
    st = lambda P: np.maximum(np.abs(absx(P)-.066)-.0105,np.maximum(y(.735)-Y_(P),Y_(P)-y(.8500))); sm_part("Top_Straps",shell(d_trunk,.0068,.002,st),(0,1.24,-.15),(.10,1.47,.17),.0034,3000,"Strap",W=noarm,ol=.0020)
    # trousers
    lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T)
    us = ((.505,.008),(.440,.010),(.360,.013),(.290,.020),(.215,.022),(.140,.034),(.105,.030),(.086,.012)); lg = lambda P: path(P,[(lc(u)+V(.004,0,0),lr(u)+b) for u, b in us],.05)
    pb = lambda P: sm(np.maximum(d_trunk(P)-.0120,y(.452)-Y_(P)),lg(P),.026); pa = lambda P: np.maximum(np.maximum(pb(P),np.maximum(Y_(P)-y(.5640),y(.082)-Y_(P))),.0030-absx(P)*(Y_(P) < y(.470))-(Y_(P) >= y(.470)))
    fly = lambda P: .0040*np.exp(-(X_(P)/.060)**2-((Y_(P)-y(.505))/.060)**2)*(Z_(P) > 0); pa0 = pa; pa = lambda P: np.where(Y_(P) < y(.5640)-.004,pa0(P)-fly(P),pa0(P))
    sm_part("Pants_D0",pa,(0,.11,-.20),(.25,1.00,.17),.0050,4600,"Pants",W=noarm,smooth=False)
    sm_part("Pants_Cuff",lambda P: np.maximum(np.maximum(pb(P)-.004,np.abs(Y_(P)-y(.094))-.016),.004-absx(P)),(0,.12,-.16),(.24,.20,.13),.0050,700,"Rib",W=noarm,smooth=False)
    for s, n in ((1,"L"),(-1,"R")):
        c = lc(.355).astype(float)*[s,1,1]+[s*(lr(.355)+.022),0,0]; W_ = (lambda n_: (lambda v: only(n_+"UpLeg",v)))("Left" if s > 0 else "Right"); hard(f"Pants_Pocket_{n}",*boxm(c,(.034,.112,.096),np.eye(3),.92),W_,"Pants"); hard(f"Pants_Pocket_{n}_Flap",*boxm(c+(s*.004,.050,0),(.038,.032,.104)),W_,"Dark"); hard(f"Pants_Pocket_{n}_Stud",*boxm(c+(s*.024,.046,0),(.006,.013,.013)),W_,"Brass",.0012)
    # belt and pouch
    sm_part("Belt",shell(d_trunk,.0165,-.004,lambda P: np.abs(Y_(P)-(y(.5600)-.06*absx(P)))-.0185),(0,.88,-.20),(.22,1.02,.14),.0044,1500,"Strap",W=noarm,smooth=False)
    p, ax = on((0,y(.560),.10),.0195); at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0)); hard("Belt_Buckle",*boxm(p,(.062,.047,.010),ax),at_(p),"Brass"); hard("Belt_Buckle_Center",*boxm(p+ax[:,2]*.006,(.034,.024,.007),ax),at_(p),"Strap",.0012)
    p, ax = on((-.115,y(.536),.07),.038); W_ = at_(p); hard("Pouch_01",*boxm(p-ax[:,1]*.012,(.064,.070,.034),ax,.86),W_,"Pouch"); hard("Pouch_01_Flap",*boxm(p+ax[:,1]*.018,(.070,.028,.041),ax),W_,"Dark"); hard("Pouch_01_Stud",*boxm(p+ax[:,1]*.008+ax[:,2]*.022,(.012,.012,.007),ax),W_,"Brass",.0012)
    # boots
    a = J["Foot"]; ft = lambda P: sm(path(P,[(a+V(0,.012,-.006),.0480),(a+V(.003,-.030,.040),.0500),(a+V(.007,-.036,.104),.0460)],.034),ell(P,a+V(.008,-.036,.100),V(.0530,.0430,.0580)),.016); lg2 = lambda P: cone(P,a+V(0,.01,-.004),lc(.150),.0460,.0560); top_ = y(.128)
    b = lambda P: np.maximum(np.maximum(sm(sm(ft(P),lg2(P),.035),d_leg(P)-.009,.018),Y_(P)-top_),.025-Y_(P))
    for s, n in ((1,"L"),(-1,"R")):
        W_ = noarm; one(f"Boot_{n}_D0",b,s,(.02,0,-.10),(.24,top_+.02,.20),.0045,1100,"Boot",W=W_,smooth=False); one(f"Boot_{n}_Sole",lambda P: np.maximum(np.minimum(sm(ft(P),lg2(P),.035)-.0095,d_leg(P)-.0125),np.abs(Y_(P)-.0100)-.0180),s,(.02,-.01,-.10),(.24,.04,.21),.0042,320,"Sole",W=W_,smooth=False)
        one(f"Boot_{n}_Toe",lambda P: np.maximum(np.minimum(ft(P)-.0050,d_leg(P)-.0120),np.maximum(a[2]+.098-Z_(P),.026-Y_(P))),s,(.03,0,.05),(.24,.11,.21),.0042,200,"Toe",W=W_,smooth=False); one(f"Boot_{n}_Strap",lambda P: np.maximum(sm(ft(P),lg2(P),.035)-.0085,np.abs(Y_(P)-.108-.14*Z_(P))-.0110),s,(.02,.06,-.10),(.24,.16,.14),.0042,320,"Strap",W=W_,smooth=False)
        # hand wraps, jacket sleeves
        one(f"Wrap_{n}_D0",lambda P: np.maximum(np.maximum(gl(P)-.0042,-(gl(P)+.003)),np.maximum(al(P)-.052,-.075-al(P))),s,(.28,.80,-.09),(.60,1.10,.11),.0036,1000,"Wrap",W=glove_w,smooth=False,ol=.0018)
        AX = .036*((AR-1)*.95+.06*MU) if (AR != 1 or MU) else 0          # sleeves grow with the arms
        ar = lambda P: path(P,[(A0*.64+F0*.36,.052+AX),(F0*.96+A0*.04+V(.003,0,0),.062+AX*.9),(F0*.45+HD*.55,.064+AX*.6),(F0*.12+HD*.88,.046+AX*.3)],.03)
        one(f"Jacket_Sleeve_{n}_D0",lambda P: np.maximum(np.maximum(ar(P),-(d_arm(P)-.003)),.070-al2(P)),s,(.12,.95,-.12),(.52,1.36,.12),.0050,1100,"Jacket",W=skin_arm,smooth=False); one(f"Jacket_Cuff_{n}",lambda P: np.maximum(np.maximum(d_arm(P)-.021,-(d_arm(P)-.001)),np.abs(al(P)+.030)-.018),s,(.28,.90,-.10),(.52,1.12,.10),.0042,460,"Rib",W=skin_arm,smooth=False)
        one(f"Jacket_Collar_{n}",lambda P: np.maximum(np.maximum(ar(P)-.0085,-(d_arm(P)-.003)),np.abs(al2(P)-.076)-.0150),s,(.10,1.15,-.12),(.36,1.42,.12),.0044,420,"Rib",W=skin_arm,smooth=False)
    # jacket back, hanging off the shoulders
    jb = lambda P: d_trunk(P)-.024; sm_part("Jacket_D0",lambda P: np.maximum(np.maximum(jb(P),-(jb(P)+.011)),np.maximum(np.maximum(y(.640)-Y_(P),Y_(P)-(y(.752)-.03*np.clip(-Z_(P)*8,0,1))),Z_(P)-.012)),(0,1.07,-.18),(.24,1.33,.05),.0048,2200,"Jacket",W=noarm,smooth=False)
    sm_part("Jacket_Hem",lambda P: np.maximum(np.maximum(jb(P)-.005,-(jb(P)+.013)),np.maximum(np.abs(Y_(P)-y(.640))-.0180,Z_(P)-.014)),(0,1.06,-.18),(.24,1.14,.05),.0046,700,"Rib",W=noarm,smooth=False)
    # choker
    sm_part("Choker",shell(d_body,.0055,.003,lambda P: np.maximum(np.abs(Y_(P)-y(.8330))-.0095,absx(P)-.0440)),(0,1.40,-.08),(.07,1.46,.05),.0028,600,"Strap",smooth=False,W=noarm,ol=.0018); p, ax = on((0,y(.8285),.05),.0085); hard("Choker_Charm",*tube([(*(p-ax[:,2]*.003),.0130,.0130),(*(p+ax[:,2]*.003),.0130,.0130)],8,side=ax[:,0]),at_(p),"Brass",.0014); hard("Choker_Charm_Mark",*boxm(p+ax[:,2]*.0034,(.0078,.0078,.003),ax@np.array([[.707,-.707,0],[.707,.707,0],[0,0,1]])),at_(p),"Strap",0)
def save(path_, dressed=True):
    PARTS.clear(); body_parts(); P = dict(LOOK)
    if dressed: outfit()
    cap(); bangs("sweep"); sides("short"); back("up"); crown(); pony(); ears(notch=True,rings_=3); tail(); S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"]}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    for i, p in enumerate(PARTS):
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__": save("brawler.npz")
