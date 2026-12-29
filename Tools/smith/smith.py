"""The guild smith: a tall, strong enchanter with small horns. Body: the 'strong' type. Hair: hair.py, style 'shag'. Every piece is separate, closed and removable."""
import sys, pathlib; sys.path.append(str(pathlib.Path(__file__).resolve().parent.parent/"brawler"))
from paint import *
import paint as PT, hair as HR, slice_ready, json, os
SKIN = "a4684a"; tone(SKIN,blush="c65a48",light="cf9468",shade="7c4a38"); PT.LIP[:] = [rgb("7d2f34"),rgb("a14a48"),rgb("e09a86")]
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; q_ = lambda P: np.stack([absx(P),Y_(P),Z_(P)],-1); al = lambda P: (q_(P)-HD)@d2; al2 = lambda P: (q_(P)-A0)@d1
noarm = lambda v: skin(v,noarm=True); gl = lambda P: sm(d_arm(P),d_hand(P),.012)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.055,-.036,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = np.zeros((len(v),len(B)),np.float32); f = ss(-.045,.045,(q-F0)@d2); l = v[:,0] >= 0
    for t, m in (("Left",l),("Right",~l)): w[m,BI[t+"Arm"]] = (1-f)[m]; w[m,BI[t+"ForeArm"]] = f[m]
    return w
at_ = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0))
bone_w = lambda n: (lambda v: only(n,v))
C = lambda a, b, c, s=None, k=1: (cloth(a,b,c,s,k),TILE,.005)
def scar(c, x, y):                                              # a burn nick through her right brow, and soot on one cheek
    c[(np.abs(x+.046-.25*(y-1.700)) < .0014)&(np.abs(y-1.697) < .0150)] = sk("ffd2b4"); m = (noise(x/.0045,y/.0045,8) > .62)&(g2(x-.052,y-1.632,.016,.007) > .45); c[m] = rgb("54342c"); return c
HAIR = ("1f5a5c","4fb3a6","12333a","e0793a")
LOOK = dict(name="Smith",hair=HAIR,eye=("ffd873","f09a2a","8a3d10","2a0f08"),droop=.16,mouth="smirk",brow=(-.002,.004,.010),lash="b5532f",mole=False,extra=scar)
def iron(X, Y): c = full(X,rgb("4d5566")); c = mixc(c,rgb("7b879d"),(noise(X/.010,Y/.010,2) > .80)*.6); return mixc(c,rgb("343a48"),(noise(X/.010,Y/.010,6) > .84)*.6)
LOOK["tex"] = {"Hair":(HR.paint(HAIR,rgb,mixc,noise),(1,1,0,0),.0078),"HairIn":(HR.paint(("17383d","1f4f52","0e252b","17383d"),rgb,mixc,noise),(1,1,0,0),.0156),"Horn":(lambda X, Y: np.where(((Y/.024)%1 < .22)[...,None],rgb("4a3a38"),mixc(full(X,rgb("7d6a62")),rgb("e8b98a"),np.clip((Y-.26)/.16,0,1))),(.128,.640,0,0),.005),
 "Shirt":C("33363f","454955","23252d"),"Leather":C("7a4a2c","96603a","55311d"),"LeatherDk":C("4a2c1e","5e3a28","311c13"),"Pants":C("5b5346","70685a","423b31","857b68"),"Boot":C("3b2a24","503a31","261a16"),"Sole":C("1f1a1c","2e272a","131012"),"Glove":C("8b5530","a96c40","613920"),"Iron":(iron,TILE,.005),"Glow":(lambda X, Y: np.where((noise(X/.01,Y/.01,3) > .75)[...,None],rgb("ffe0a0"),rgb("ff9a3c")),TILE,.005),"Trim":C("c98a35","ecb65c","96601f")}
lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T)
unit_ = lambda v: np.asarray(v,float)/np.linalg.norm(v)
def outfit():
    # sleeveless high-neck shirt
    hole = lambda P: absx(P)-(.104*SW+.62*np.maximum(y(.790)-Y_(P),0))
    shirt = shell(d_trunk,.0080,.004,lambda P: np.maximum(np.maximum(y(.5500)-Y_(P),Y_(P)-y(.8400)),hole(P))); sm_part("Shirt_D0",shirt,(0,.92,-.17),(.22,1.47,.21),.0044,9000,"Shirt",W=noarm)
    sm_part("Shirt_Collar",shell(d_body,.0110,.003,lambda P: np.maximum(np.abs(Y_(P)-y(.8330))-.0125,absx(P)-.0470)),(0,1.39,-.09),(.07,1.47,.06),.0030,700,"Trim",W=noarm,smooth=False,ol=.0020)
    # trousers, tucked into the boots
    us = ((.505,.008),(.440,.012),(.360,.016),(.290,.020),(.235,.020),(.190,.012)); lg = lambda P: path(P,[(lc(u)+V(.003,0,0),lr(u)+b) for u, b in us],.05)
    pb = lambda P: sm(np.maximum(d_trunk(P)-.0125,y(.452)-Y_(P)),lg(P),.026); pa = lambda P: np.maximum(np.maximum(pb(P),np.maximum(Y_(P)-y(.5640),y(.175)-Y_(P))),.0030-absx(P)*(Y_(P) < y(.470))-(Y_(P) >= y(.470))); sm_part("Pants_D0",pa,(0,.27,-.20),(.26,1.00,.17),.0050,4200,"Pants",W=noarm,smooth=False)
    for s, n in ((1,"L"),(-1,"R")):                             # iron knee plates
        k = J["Leg"]*[s,1,1]; f = float(on((abs(k[0]),k[1]+.004,.12),.0085,pb)[0][2]); W_ = (lambda n_: (lambda v: only(n_+"Leg",v)*.5+only(n_+"UpLeg",v)*.5))("Left" if s > 0 else "Right"); hard(f"Knee_{n}",*boxm((k[0],k[1]+.004,f),(.076,.092,.020),rx(-.05),.78),W_,"Iron"); hard(f"Knee_{n}_Ridge",*boxm((k[0],k[1]+.004,f+.012),(.022,.080,.012),rx(-.05),.7),W_,"Trim",.0014)
    # leather apron: a bib and a split skirt that follows the thighs
    skirt = lambda P: loft(P,y(.330),y(.560),Zero,lambda u: .108*SH["hips"]+.10*(.52-u)*(u < .52),lambda u: .052+.07*(.54-u),lambda u: -.050+0*u,2.4)
    ab = lambda P: sm(np.maximum(d_trunk(P)-.018,y(.44)-Y_(P)),skirt(P)-.010,.045); wide = lambda P: np.interp(Y_(P),[y(.330),y(.50),y(.60),y(.66),y(.76)],[.128,.140,.128,.100,.066])
    ap = lambda P: np.maximum(np.maximum(np.maximum(ab(P)-.007,-(ab(P)+.004)),np.maximum(y(.350)+.10*np.maximum(absx(P)-.06,0)-Y_(P),Y_(P)-y(.7560))),np.maximum(absx(P)-wide(P),-Z_(P)))
    def ap_w(v):
        w = noarm(v); g = ss(y(.525),y(.420),v[:,1])*.92; s = ss(-.085,.085,v[:,0]); o = w*(1-g)[:,None]; o[:,BI["LeftUpLeg"]] += g*s; o[:,BI["RightUpLeg"]] += g*(1-s); return o
    sm_part("Apron_D0",ap,(0,.55,-.01),(.24,1.33,.24),.0046,9000,"Leather",W=ap_w)
    st = lambda P: np.maximum(np.abs(absx(P)-.058)-.0130,np.maximum(y(.742)-Y_(P),Y_(P)-y(.8600))); sm_part("Apron_Straps",shell(d_trunk,.0170,-.0085,st),(0,1.25,-.15),(.11,1.49,.19),.0038,1800,"LeatherDk",W=noarm,smooth=False,ol=.0022)
    for i, (x, u) in enumerate(((.058,.7440),(.104,.585),(.112,.530))):
        for s, n in ((1,"L"),(-1,"R")): p, ax = on((s*x,y(u),.16),.026); hard(f"Apron_Rivet_{n}_{i+1}",*tube([(*(p-ax[:,2]*.004),.0085,.0085),(*(p+ax[:,2]*.004),.0060,.0060)],7,side=ax[:,0]),ap_w(np.repeat(p[None],16,0)[:1]).repeat(14+2,0)[:14] if False else at_(p),"Trim",.0012)
    p, ax = on((0,y(.700),.20),.0285); hard("Apron_Rune",*tube([(*(p-ax[:,2]*.003),.030,.030),(*(p+ax[:,2]*.003),.030,.030)],6,side=ax[:,0]),at_(p),"Iron",.0018); hard("Apron_Rune_Glow_1",*boxm(p+ax[:,2]*.004,(.0075,.036,.004),ax),at_(p),"Glow",0); hard("Apron_Rune_Glow_2",*boxm(p+ax[:,2]*.0042+ax[:,1]*.006,(.026,.0075,.004),ax@np.array([[.8,-.6,0],[.6,.8,0],[0,0,1]])),at_(p),"Glow",0)
    # belt, hammer loop and hammer
    sm_part("Belt",shell(lambda P: sm(d_trunk(P)-.0150,np.maximum(ab(P)-.009,np.maximum(absx(P)-.140,.01-Z_(P))),.02),.0095,.0040,lambda P: np.abs(Y_(P)-(y(.5600)-.05*absx(P)))-.0210),(0,.93,-.22),(.26,1.05,.17),.0046,1500,"LeatherDk",W=noarm,smooth=False)
    p, ax = on((0,y(.560),.16),.0125,lambda P: ab(P)-.009); hard("Belt_Buckle",*boxm(p,(.074,.054,.012),ax),at_(p),"Trim"); hard("Belt_Buckle_Center",*boxm(p+ax[:,2]*.007,(.040,.026,.008),ax),at_(p),"LeatherDk",.0012)
    p, ax = on((-.128,y(.552),.09),.058); W_ = at_(p); rr = np.array([ax[:,0],ax[:,1],ax[:,2]]).T; d = ax[:,1]
    hard("Hammer_Loop",*boxm(p,(.040,.030,.034),ax),W_,"LeatherDk"); h0 = p+ax[:,2]*.012; hard("Hammer_Handle",*tube([(*(h0+d*.050),.0110,.0110),(*(h0-d*.020),.0120,.0120),(*(h0-d*.160),.0105,.0105),(*(h0-d*.215),.0140,.0140)],7,side=ax[:,0]),W_,"Leather"); hc = h0+d*.074
    hard("Hammer_Head",*boxm(hc,(.128,.066,.062),ax),W_,"Iron"); hard("Hammer_Head_Face",*boxm(hc-ax[:,0]*.072,(.024,.080,.076),ax),W_,"Iron"); hard("Hammer_Head_Peen",*boxm(hc+ax[:,0]*.078,(.036,.036,.052),ax),W_,"Iron"); hard("Hammer_Head_Glow",*boxm(hc+ax[:,2]*.0315,(.084,.012,.004),ax),W_,"Glow",0)
    p, ax = on((.150,y(.538),.04),.052); W_ = at_(p); hard("Pouch_01",*boxm(p-ax[:,1]*.012,(.070,.078,.040),ax,.88),W_,"Leather"); hard("Pouch_01_Flap",*boxm(p+ax[:,1]*.020,(.076,.030,.047),ax),W_,"LeatherDk"); hard("Pouch_01_Stud",*boxm(p+ax[:,1]*.008+ax[:,2]*.025,(.012,.012,.007),ax),W_,"Trim",.0012)
    # boots
    a = J["Foot"]; ft = lambda P: sm(path(P,[(a+V(0,.012,-.006),.0500),(a+V(.003,-.030,.040),.0520),(a+V(.007,-.036,.104),.0480)],.034),ell(P,a+V(.008,-.036,.100),V(.0550,.0440,.0600)),.016); lg2 = lambda P: path(P,[(a+V(0,.01,-.004),.0480),(lc(.130),lr(.130)+.012),(lc(.215),lr(.215)+.020)],.03); top_ = y(.205)
    b = lambda P: np.maximum(np.maximum(sm(sm(ft(P),lg2(P),.035),d_leg(P)-.010,.018),Y_(P)-top_),.025-Y_(P))
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",b,s,(.02,0,-.12),(.26,top_+.02,.21),.0048,1500,"Boot",W=noarm,smooth=False); one(f"Boot_{n}_Sole",lambda P: np.maximum(np.minimum(sm(ft(P),lg2(P),.035)-.0095,d_leg(P)-.0135),np.abs(Y_(P)-.0100)-.0180),s,(.02,-.01,-.11),(.26,.04,.22),.0042,320,"Sole",W=noarm,smooth=False)
        one(f"Boot_{n}_Toe",lambda P: np.maximum(np.minimum(ft(P)-.0055,d_leg(P)-.0125),np.maximum(a[2]+.096-Z_(P),.026-Y_(P))),s,(.03,0,.05),(.26,.12,.22),.0042,220,"Iron",W=noarm,smooth=False)
        for i, u in enumerate((.085,.150)): one(f"Boot_{n}_Strap_{i+1}",lambda P: np.maximum(sm(sm(ft(P),lg2(P),.035),d_leg(P)-.010,.018)-.0070,np.abs(Y_(P)-y(u)-.10*Z_(P))-.0120),s,(.02,y(u)-.06,-.12),(.26,y(u)+.06,.16),.0044,320,"LeatherDk",W=noarm,smooth=False)
        # forge gloves with a flared cuff
        one(f"Glove_{n}_D0",lambda P: np.maximum(np.maximum(gl(P)-.0062,-(gl(P)-.0002)),-.050-al(P)),s,(.30,.82,-.11),(.64,1.14,.13),.0034,3400,"Glove",W=glove_w,smooth=False,ol=.0022)
        cf = lambda P: d_arm(P)-(.0100+.16*np.maximum(-.040-al(P),0)); one(f"Glove_{n}_Cuff",lambda P: np.maximum(np.maximum(cf(P),-(cf(P)+.0060)),np.maximum(al(P)+.030,-.118-al(P))),s,(.26,.90,-.12),(.58,1.22,.12),.0042,800,"Glove",W=skin_arm,smooth=False); one(f"Glove_{n}_Trim",lambda P: np.maximum(np.maximum(cf(P)-.0035,-(cf(P)+.0075)),np.abs(al(P)+.114)-.0075),s,(.26,.96,-.12),(.52,1.24,.12),.0040,360,"Trim",W=skin_arm,smooth=False,ol=.0020)
        # glowing work marks burned into the upper arms
        for i, (t0, h_) in enumerate(((.128,.0085),(.156,.0050),(.178,.0050))): one(f"Enchant_{n}_{i+1}",lambda P: np.maximum(np.maximum(d_arm(P)-.0018,-(d_arm(P)+.0030)),np.abs(al2(P)-t0)-h_),s,(.14,1.06,-.10),(.44,1.40,.10),.0030,420,"Glow",W=skin_arm,ol=0)
    # iron shoulder plate, left side only
    W_ = lambda v: only("LeftArm",v)*.65+only("LeftShoulder",v)*.35; r_ = .052*AR**.6
    def dome(k, g, lo_, hi_): c = A0+d1*k+V(.004,.004,0); return lambda P: np.maximum(np.maximum(ell(P,c,V(r_*1.10+g,r_*1.05+g,r_*1.12+g)),-ell(P,c,V(r_*1.10+g-.007,r_*1.05+g-.007,r_*1.12+g-.007))),np.maximum(lo_-(q_(P)-A0)@(-d1)*-1,(q_(P)-A0)@d1-hi_)+0*P[...,0])
    for i, (k, g, a_, b_) in enumerate(((.004,.012,-.075,.034),(.026,.005,.020,.070))): one(f"Pauldron_L_{i+1}",(lambda f_: (lambda P: np.maximum(f_(P),A0[1]-.030-Y_(P)-.25*(q_(P)-A0)@d1)))(dome(k,g,a_,b_)),1,(.06,1.18,-.14),(.38,1.54,.14),.0046,900,"Iron",W=W_,smooth=False)
    p = A0+d1*.012+V(.004,.004,0)+unit_(V(.55,.80,.25))*(r_*1.08+.013); hard("Pauldron_L_Stud",*tube([(*(p-unit_(V(.55,.80,.25))*.004),.0140,.0140),(*(p+unit_(V(.55,.80,.25))*.012),.0070,.0070)],7),W_,"Trim",.0014)
def head_extras():
    h = HR.build("shag",11,part=-22,length=.092,side=.070,fringe=-3,volume=1.20,loose=4); base_back = back_w(np.zeros((1,3))) if False else None
    W = {"Back_Low":back_w,"Back_Top":back_w,"Nape":back_w,"Side_L":side_w(1),"Side_R":side_w(-1)}
    for name, g, V_, F_, U_ in h.named(): v = (V_-HC0)*HS+HC; add(name,v,F_,U_,W.get(g,HW)(v),"Hair",.0026,False)
    fn = lambda P: np.maximum(np.maximum(d_scalp(P)-.0060*HS,-(d_scalp(P)+.010)),hp((0,1.757,0))[1]-.006*np.abs((P[...,0]/.020)%2-1)-.75*np.maximum(np.abs(P[...,0])-.045,0)-.62*np.maximum(.030-(P[...,2]-HC[2]),0)-P[...,1]); v, t = surface(fn,*fit((0,1.40,-.18),(.14,1.80,.15)),.0050,700); n = grad(d_scalp,v); t = orient(v,t,n); add("Hair_Cap",v,t,np.stack([np.abs(v[:,0])*3%1,np.clip((hp((0,1.84,0))[1]-v[:,1])*2.6,.25,.95)],1),HW(v),"HairIn",.0026,False)
    v, t = solid(d_ear,(.05,1.48,-.08),(.13,1.70,.04),.0020,1600); n = grad(d_ear,v); t = orient(v,t,n)
    for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Ear_{s}_Flesh",v[u],i.reshape(-1,3),np.tile([[.12,1.10]],(len(u),1)),HW(v[u]),"Skin",.0016,n=n[u])
    for s, n in ((1,"L"),(-1,"R")):                             # short horns that sweep back
        r = HR.at(s*47,40,-.010)[0]; K = [r,r+[s*.034,.034,.006],r+[s*.062,.066,-.016],r+[s*.070,.092,-.060],r+[s*.052,.128,-.096]]; R_ = (.0250,.0225,.0180,.0115,.0010); tv, tt, tu = tube([hq((*k,q,q)) for k, q in zip(K,R_)],7,11,side=(s,0,.4)); hard(f"Horn_{n}",tv,tt,tu*[1,2.6],HW,"Horn")
        c = np.array(K[1])*.4+np.array(K[2])*.6; e = np.array(K[2])-np.array(K[1]); e /= np.linalg.norm(e); hard(f"Horn_{n}_Ring",*tube([hq((*(c-e*.007),.0245,.0245)),hq((*(c+e*.007),.0230,.0230))],7,side=(s,0,.4)),HW,"Trim",.0016)
    p = hp((.0905,1.6330,-.022)); hard("Earring_L",*tube([(*p,.0045,.0045),(*(p+V(.001,-.010,0)),.0075,.0075),(*(p+V(.002,-.026,0)),.0010,.0010)],5),HW,"Trim",.0012)
def save(path_, dressed=True):
    PARTS.clear(); body_parts(); P = dict(LOOK)
    if dressed: outfit()
    head_extras(); S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; k_ = PETITE; z = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); arr = {}
    meta = {"name":P["name"],"label":"SK_Smith","shape":SH,"parts":[],"bones":[[n,par,(z(a[None])[0]*k_).tolist(),(z(b[None])[0]*k_).tolist()] for n,par,a,b in B],"tex":sorted(used),"mask":["Lids","Iris"]}
    cut_ = slice_ready.stamp([(p["name"],p["v"],p["t"]) for p in PARTS])
    for i, p in enumerate(PARTS):
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); arr.update({f"{i}_v":z(p["v"])*k_,f"{i}_t":p["t"].astype(np.int32),f"{i}_uv":np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1).astype(np.float32),f"{i}_wi":idx.astype(np.int16),f"{i}_ww":ww.astype(np.float32)})
        if p["n"] is not None: arr[f"{i}_n"] = z(p["n"])
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"]*k_,"smooth":p["smooth"],"inside":cut_[p["name"]]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path_,**arr); print(len(PARTS),"parts",sum(len(p["t"]) for p in PARTS),"tris",os.path.getsize(path_)//1024,"KB")
if __name__ == "__main__": save("smith.npz")
