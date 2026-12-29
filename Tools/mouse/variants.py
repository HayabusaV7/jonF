from paint import *
import pickle, os
A0, F0, HD = J["Arm"], J["ForeArm"], J["Hand"]; al = lambda P: (np.stack([absx(P),Y_(P),Z_(P)],-1)-HD)@d2
noarm = lambda v: skin(v,noarm=True)
def glove_w(v): q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); w = ss(-.060,-.040,(q-HD)@d2)[:,None]; return skin(v)*(1-w)+skin_hand(v)*w
gl = lambda P: sm(d_arm(P),d_hand(P),.012)
trunk = lambda P: d_body(P)
def d_torso(P):      # body without arms, so tops never wrap onto them
    return d_trunk(P)
def boots(top, style, tex="Boot", trim="Trim", sole="Sole", tris=900):
    An, K = J["Foot"], J["Leg"]; ft = lambda P: sm(path(P,[(An+V(0,.015,-.012),.060),(V(.150,.060,.040),.060),(V(.160,.050,.120),.056)],.04),ell(P,V(.160,.052,.110),V(.064,.050,.070)),.02)
    leg = lambda P: cone(P,V(.137,.10,-.016),V(.126,.34,-.012),.056,.074 if style != "slim" else .068); b = lambda P: np.maximum(np.maximum(sm(sm(ft(P),leg(P),.04),d_leg(P)-.012,.02),Y_(P)-top),.014-Y_(P))
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Boot_{n}_D0",b,s,(.0,0,-.16),(.27,top+.03,.24),.0055,tris,tex,smooth=False)
        one(f"Boot_{n}_Sole",lambda P: np.maximum(ft(P)-.015,np.abs(Y_(P)-.014)-.018),s,(.0,-.02,-.16),(.27,.05,.25),.005,260,sole,smooth=False)
        one(f"Boot_{n}_Cuff",lambda P: np.maximum(np.minimum(leg(P),d_leg(P)-.004)-.020,np.abs(Y_(P)-top+.012+.16*(Z_(P)))-.030),s,(.0,top-.10,-.16),(.27,top+.06,.16),.0055,320,trim,smooth=False)
        one(f"Boot_{n}_Toe",lambda P: np.maximum(ft(P)-.006,np.maximum(.128-Z_(P),.024-Y_(P))),s,(.05,0,.10),(.27,.13,.25),.005,160,"Steel" if style != "slim" else trim,smooth=False)
        one(f"Boot_{n}_Strap",lambda P: np.maximum(np.minimum(leg(P),d_leg(P)-.004)-.010,np.abs(Y_(P)-.165-.10*Z_(P))-.013),s,(.0,.10,-.16),(.27,.22,.16),.0050,300,"Strap",smooth=False)
def gloves(tex="Glove", cuff="Trim", big=0.0, cut=.060, ln=.130):
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Glove_{n}_D0",lambda P: np.maximum(np.maximum(gl(P)-.0055,-(gl(P)+.004)),np.maximum(al(P)-cut*HK,-ln-al(P))),s,(.18,.72,-.13),(.60,1.10,.13),.0045,900,tex,W=glove_w,smooth=False)
        one(f"Glove_{n}_Cuff",lambda P: np.maximum(np.maximum(d_arm(P)-.013-big,-(d_arm(P)-.001)),np.maximum(-ln-.012-al(P),al(P)+ln-.022-big*3)),s,(.12,.78,-.13),(.50,1.16,.13),.0045,360,cuff,W=glove_w,smooth=False)
def belt(y, tex="Belt", h=.021, off=.0170, tilt=-.10, buckle="Brass"):
    sm_part("Belt",shell(d_trunk,off,-.004,Rg(lambda x,y_,z: np.abs(y_-(y+tilt*x))-h)),(0,y-.09,-.22),(.26,y+.06,.20),.0050,1400,tex,W=noarm,smooth=False)
    p, ax = on((0,y,.12),off+.003); hard("Belt_Buckle",*boxm(p,(.074,.056,.012),ax),at(p),buckle); hard("Belt_Buckle_Center",*boxm(p+ax[:,2]*.007,(.040,.028,.008),ax),at(p),"Strap",.0014)
def pouch(i, x0, y0, z0, off, s=1.0, a="Pouch", b="Trim"):
    p, ax = on((x0,y0,z0),off); W = at(p); hard(f"Pouch_{i:02d}",*boxm(p-ax[:,1]*.014*s,(.070*s,.076*s,.040*s),ax,.86),W,a); hard(f"Pouch_{i:02d}_Flap",*boxm(p+ax[:,1]*.018*s,(.077*s,.030*s,.048*s),ax),W,b); hard(f"Pouch_{i:02d}_Stud",*boxm(p+ax[:,1]*.008*s+ax[:,2]*.026*s,(.014*s,.014*s,.008),ax),W,"Brass",.0012)
def choker(tex="Strap", charm=True):
    sm_part("Choker",shell(d_body,.0062,.003,Rg(lambda x,y,z: np.abs(y-1.332)-.0125)),(0,1.30,-.08),(.08,1.37,.08),.0034,500,tex,smooth=False)
    if charm: p, ax = on((0,1.318,.06),.010); hard("Choker_Charm",*tube([(*(p-ax[:,2]*.004),.017,.017),(*(p+ax[:,2]*.004),.017,.017)],8,side=ax[:,0]),at(p),"Brass",.0018); hard("Choker_Charm_Mark",*boxm(p+ax[:,2]*.0045,(.010,.010,.004),ax@np.array([[.707,-.707,0],[.707,.707,0],[0,0,1]])),at(p),"Strap",0)
def star_print(base, star, eye, cy, k=1.0):
    b, s_, e = rgb(base), rgb(star), rgb(eye)
    def f(X, Y):
        c = full(X,b); m = .5+.5*np.sin(X*49.1+1.8*np.sin(Y*49.1+1)); c = mixc(c,b*.72,(m < .16)*.7); x, y = X/k, (Y-cy)/k
        w = np.maximum(np.abs(x)-.052,np.abs(y+.004+.0*x)-.020); t = (y < .030-np.abs(x)*.0)&(y > -.032)&(np.abs(x) < (.030-y)*.95+.002); c[t] = s_      # cheese wedge guild mark
        for hx0, hy0, r in ((-.012,-.014,.0085),(.016,-.020,.0065),(.002,.008,.0055)): c[np.hypot(x-hx0,y-hy0) < r] = e
        return c
    return f
def band(X, Y):
    c = cloth("2a2330","3d3346","1a141e")(X,Y); c[np.abs(Y-1.050) < .0070] = rgb("e2572c"); c[np.abs(Y-1.034) < .0040] = rgb("f3b52c"); return c
GOLD = ("f3b52c","ffe07a","c97a1c","d9532b")
FACE = dict(hair=GOLD, eye=("ff9df0","b34be0","4d1c86","24103f"), fur=("6d4c48","8b655c"))
def v1():            # guild thief
    P = dict(FACE,name="Thief",droop=.22,mouth="smirk",brow=(.000,.006,.016),lash="c9587a")
    P["tex"] = {"Boot":(cloth("5c3a2c","744b38","402719"),TILE,.005),"Trim":(cloth("d0552c","ea7a45","a23c1f",None,4),TILE,.005),"Sole":(cloth("2a2029","2a2029","1b141b"),TILE,.005),"Strap":(cloth("33242c","4c3841","20161c"),TILE,.005),"Glove":(cloth("3d2a35","55404c","2a1b24"),TILE,.005),"Belt":(cloth("5c3a2c","5c3a2c","44291d","d9a35a"),TILE,.005),
      "Pouch":(cloth("8a6a3c","a5834f","6b4f2a"),TILE,.005),"Top":(cloth("1f6e6a","2c8a83","16514f"),TILE,.005),"Cape":(cloth("5b2b63","74407c","40194a",None,2),TILE,.005),"Shorts":(cloth("3b2c52","4e3c69","2a1e3d","8f78b8"),TILE,.005),"Sock":(stripes("2b2233","e6dcc6"),TILE,.005),"Corset":(cloth("6b4030","84543f","4d2b20","e0a860"),TILE,.005)}
    top = lambda x,y,z: np.maximum(np.maximum(1.032-y,y-np.where(z > -.01,1.176+np.clip(x-.030,0,.07)*1.05,1.215)),x-.168-.6*np.clip(1.17-y,0,1)); sm_part("Top_D0",shell(d_torso,.0075,.006,Rg(top)),(0,1.00,-.17),(.21,1.29,.21),.0045,9000,"Top",W=noarm)
    tr = lambda x,y,z: np.maximum(np.abs(y-np.where(z > -.01,1.176+np.clip(x-.030,0,.07)*1.05,1.215))-.0085,x-.150); sm_part("Top_Trim",shell(d_torso,.0110,.004,Rg(tr)),(0,1.00,-.17),(.21,1.29,.21),.0042,3000,"Trim",W=noarm)
    co = lambda x,y,z: np.maximum(.925-.35*np.clip(.05-x,0,1)*(z > 0)-y,y-(1.040-.25*np.clip(.06-x,0,1)*(z > 0))); sm_part("Corset_D0",shell(d_trunk,.0125,-.001,Rg(co)),(0,.86,-.16),(.20,1.08,.18),.0045,6000,"Corset",W=noarm)
    bl = lambda P: sm(d_trunk(P)-.015,ell(P,V(.110,.765,0),V(.134,.085,.128)),.04); sh = lambda P: np.maximum(np.maximum(bl(P),np.maximum(Y_(P)-.897,.700-Y_(P))),.0035-absx(P)*(Y_(P) < .735)-(Y_(P) >= .735)); sm_part("Shorts_D0",sh,(0,.64,-.24),(.30,.94,.22),.0055,6000,"Shorts",W=noarm)
    sm_part("Shorts_Hem",lambda P: np.maximum(np.maximum(d_leg(P)-.024,-(d_leg(P)-.002)),np.maximum(np.abs(Y_(P)-.700)-.013,.0035-absx(P))),(0,.66,-.18),(.30,.74,.18),.0050,1600,"Trim",W=noarm,smooth=False)
    sm_part("Socks_D0",shell(d_leg,.0095,.003,Rg(lambda x,y,z: np.maximum(.25-y,y-.600))),(0,.23,-.15),(.26,.62,.15),.0050,5000,"Sock",W=noarm); sm_part("Socks_Band",shell(d_leg,.0145,.003,Rg(lambda x,y,z: np.abs(y-.598)-.010)),(0,.57,-.15),(.26,.62,.15),.0050,900,"Trim",W=noarm,smooth=False)
    belt(.898,off=.0215); pouch(1,-.17,.875,.06,.050); pouch(2,.19,.875,.00,.050,1.15); boots(.300,"chunky"); gloves()
    sho = lambda P: sm(sm(d_body(P),d_arm(P),.06),cone(P,V(0,1.30,-.02),V(.110,1.250,-.018),.060,.055),.05)
    def cape(P): a = np.arctan2(X_(P),Z_(P)); return np.maximum(np.maximum(-.050-.25*(1.30-Y_(P))-X_(P),np.maximum(np.maximum(sho(P)-.022,-(sho(P)-.008)),Y_(P)-1.285)),(1.175+.022*np.abs(((a/.42)%2)-1)-.03*np.clip(-Z_(P)*8,0,1)+.55*np.clip(.085-absx(P),0,1)*(Z_(P) > 0))-Y_(P))
    sm_part("Capelet_D0",cape,(-.26,1.08,-.18),(.26,1.33,.16),.0060,3200,"Cape",sided=True,smooth=False,W=lambda v: skin(v)*.5+noarm(v)*.5)
    def cowl(P): r = np.hypot(X_(P)/1.12,Z_(P)+.010); a = np.arctan2(X_(P),Z_(P)); return np.hypot((r-.078)/1.25,(Y_(P)-1.312-.012*np.cos(a)*-1+.004*np.sin(a*5)))-.030
    sm_part("Cowl_D0",cowl,(-.16,1.25,-.16),(.16,1.38,.16),.0060,900,"Cape",sided=True,smooth=False,W=lambda v: only("Spine2",v)*.5+only("Neck",v)*.5)
    p, ax = on((0,1.262,.06),.030); hard("Capelet_Pin",*tube([(*(p-ax[:,2]*.006),.024,.024),(*(p+ax[:,2]*.006),.019,.019)],6,side=ax[:,0]),at(p),"Brass")
    cap(); bangs("part"); sides("wolf"); back("wolf"); crown(); ears(); tail(); return P
def v2():            # tavern brawler
    P = dict(FACE,name="Brawler",droop=.06,mouth="grin",brow=(.002,.002,.018),lash="d9704a")
    P["tex"] = {"Boot":(cloth("e8dfd0","ffffff","bdb19d"),TILE,.005),"Trim":(cloth("26202b","3a3140","17121a"),TILE,.005),"Sole":(cloth("e2572c","f5784a","b23e1d"),TILE,.005),"Strap":(cloth("26202b","3a3140","17121a"),TILE,.005),"Glove":(cloth("e9dcc2","fff6df","bfae8f"),TILE,.005),"Belt":(cloth("26202b","3a3140","17121a"),TILE,.005),"Pouch":(cloth("e2572c","f5784a","b23e1d"),TILE,.005),
      "Top":(band,(.50,.40,-.25,.95),.0045),"Jacket":(cloth("e2572c","f5784a","b23e1d",None,3),TILE,.005),"Pants":(cloth("3f4a5e","536078","2c3546","8fa0bd"),TILE,.005),"Rib":(stripes("26202b","453a4d",.012),TILE,.005)}
    top = lambda x,y,z: np.maximum(np.maximum(1.022-y,y-np.where(z > -.01,1.150+.62*np.minimum(x,.090),1.140)),x-.195); sm_part("Top_D0",shell(d_torso,.0080,.006,Rg(top)),(0,1.00,-.17),(.21,1.29,.21),.0045,9000,"Top",W=noarm)
    st = lambda x,y,z: np.maximum(np.abs(x-(.078-.20*np.clip(y-1.18,0,1)))-.0095,np.maximum(1.165-y,y-1.31)); sm_part("Top_Straps",shell(d_torso,.0062,.003,Rg(st)),(0,1.13,-.15),(.12,1.32,.19),.0040,1600,"Strap",W=noarm)
    lg = lambda P: path(P,[(V(.102,.835,0),.118),(V(.120,.660,.002),.112),(V(.134,.440,.008),.088),(V(.140,.300,.000),.098),(V(.140,.200,-.010),.078)],.05)
    pb = lambda P: sm(np.maximum(d_trunk(P)-.012,.70-Y_(P)),lg(P),.03); pa = lambda P: np.maximum(np.maximum(pb(P),np.maximum(Y_(P)-.878,.180-Y_(P))),.0030-absx(P)*(Y_(P) < .700)-(Y_(P) >= .700)); sm_part("Pants_D0",pa,(0,.15,-.24),(.32,.92,.22),.0065,2600,"Pants",W=noarm,smooth=False)
    for s, n in ((1,"L"),(-1,"R")):
        c = np.array([s*.232,.545,.004]); hard(f"Pants_Pocket_{n}",*boxm(c,(.040,.120,.110),np.eye(3),.92),at(c),"Pants"); hard(f"Pants_Pocket_{n}_Flap",*boxm(c+(s*.004,.052,0),(.046,.036,.120)),at(c),"Trim")
    belt(.872,off=.0200); pouch(1,-.13,.845,.09,.045,1.25,"Jacket","Trim")
    boots(.215,"chunky"); gloves(cut=.050,ln=.100)
    ar = lambda P: path(P,[(A0*.62+F0*.38,.066),(F0+V(.004,0,0),.076),(F0*.45+HD*.55,.080),(F0*.12+HD*.88,.058)],.03); al2 = lambda P: (np.stack([absx(P),Y_(P),Z_(P)],-1)-A0)@d1
    jb = lambda P: d_torso(P)-.034
    def jacket(P): x, y, z = absx(P),Y_(P),Z_(P); body_ = np.maximum(np.maximum(jb(P),-(jb(P)+.012)),np.maximum(np.maximum(.985-y,y-(1.165-.05*np.clip(-z*8,0,1))),z-.035)); return body_
    sm_part("Jacket_D0",jacket,(0,.95,-.20),(.26,1.24,.22),.0060,2200,"Jacket",W=noarm,smooth=False)
    sm_part("Jacket_Hem",lambda P: np.maximum(np.maximum(jb(P)-.006,-(jb(P)+.014)),np.maximum(np.abs(Y_(P)-.985)-.022,Z_(P)-.037)),(0,.94,-.20),(.26,1.02,.20),.0055,700,"Rib",W=noarm,smooth=False)
    for s, n in ((1,"L"),(-1,"R")):
        one(f"Jacket_Sleeve_{n}_D0",lambda P: np.maximum(np.maximum(ar(P),-(d_arm(P)-.004)),.052-al2(P)),s,(.10,.90,-.13),(.50,1.24,.13),.0060,900,"Jacket",W=lambda v: skin_arm(v),smooth=False)
        one(f"Jacket_Cuff_{n}",lambda P: np.maximum(np.maximum(d_arm(P)-.024,-(d_arm(P)-.002)),np.abs(al(P)+.036)-.020),s,(.20,.85,-.13),(.50,1.08,.13),.0050,420,"Rib",W=lambda v: skin_arm(v),smooth=False)
        one(f"Jacket_Collar_{n}",lambda P: np.maximum(np.maximum(ar(P)-.010,-(d_arm(P)-.004)),np.abs(al2(P)-.060)-.018),s,(.08,1.05,-.13),(.40,1.30,.13),.0055,360,"Rib",W=lambda v: skin_arm(v),smooth=False)
        p, ax = on((s*.120,.10,0),0); 
    choker(); cap(); bangs("sweep"); sides("short"); back("up"); crown(); pony(); ears(notch=True,rings_=3); tail(); return P
def skin_arm(v):
    q = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1); W = np.zeros((len(v),len(B)),np.float32); f = ss(-.050,.050,(q-F0)@d2); l = v[:,0] >= 0
    for T, m in (("Left",l),("Right",~l)): W[m,BI[T+"Arm"]] = (1-f)[m]; W[m,BI[T+"ForeArm"]] = f[m]
    return W
def v3():            # sci-fi guild ranger
    P = dict(FACE,name="Ranger",droop=.40,mouth="calm",brow=(-.002,.000,.010),lash="4aa8b0")
    def suit(X, Y):
        A = np.abs(X); c = full(X,rgb("2c3350")); c = mixc(c,rgb("3b4468"),(noise(X/.010,Y/.010,2) > .85)*.7); hv = A < .030+.55*np.clip(Y-1.02,0,.10)*(Y < 1.12)+.055*(Y >= 1.12); w = (A > .070+.30*np.clip(1.02-Y,0,.2))&(Y < 1.03)&(Y > .80); c[w] = rgb("e9e4d6"); c[(np.abs(A-(.070+.30*np.clip(1.02-Y,0,.2))) < .0050)&(Y < 1.03)&(Y > .80)] = rgb("33e0c8")
        c[(Y > 1.075)&(Y < 1.200)&(A > .020)] = rgb("e9e4d6"); c[(np.abs(Y-1.075) < .005)&(A > .020)] = rgb("33e0c8"); c[(A < .0045)&(Y > .86)] = rgb("e5a93a"); c[(np.abs(Y-1.045) < .010)] = rgb("1f2338"); c[(Y < .68)&(A > .165)] = rgb("e9e4d6"); c[(A > .20)&(Y > .95)&(np.abs((Y%.05)-.025) < .0045)] = rgb("33e0c8"); return c
    P["tex"] = {"Boot":(cloth("e9e4d6","ffffff","c4bca8"),TILE,.005),"Trim":(cloth("d9532b","f07a4c","a93c1c"),TILE,.005),"Sole":(cloth("20243a","20243a","141729"),TILE,.005),"Strap":(cloth("20243a","343a5a","141729"),TILE,.005),"Glove":(cloth("20243a","343a5a","141729"),TILE,.005),"Belt":(cloth("20243a","343a5a","141729"),TILE,.005),"Pouch":(cloth("e9e4d6","ffffff","c4bca8"),TILE,.005),"Suit":(suit,BIG,.0050),"Plate":(cloth("e9e4d6","ffffff","c4bca8",None,2),TILE,.005),"Glow":(flatc("33e0c8","d6fff6"),TILE,.005),"Scarf":(cloth("d9532b","f07a4c","a93c1c"),TILE,.005)}
    sm_part("Suit_D0",shell(d_body,.0075,.006,Rg(lambda x,y,z: np.maximum(.25-y,y-1.300))),(0,.22,-.25),(.46,1.33,.25),.0055,22000,"Suit")
    belt(.888,off=.0185,tilt=-.22,buckle="Glow"); pouch(1,-.18,.840,.05,.048,1.1); pouch(2,.10,.850,-.12,.050,1.1); boots(.330,"slim"); gloves(ln=.060,cut=.060)
    for s, n in ((1,"L"),(-1,"R")):
        T = "Left" if s > 0 else "Right"; m = np.array([s,1,1.]); a, f, h = A0*m, F0*m, HD*m; u = (h-f)/np.linalg.norm(h-f)
        hard(f"Gauntlet_{n}_D0",*tube([(*(f+u*.040),.046,.046),(*(f+u*.052),.058,.056),(*(f+u*.150),.066,.062),(*(f+u*.188),.056,.054)],7,side=(0,0,1)),lambda v: only(T+"ForeArm",v),"Plate"); hard(f"Gauntlet_{n}_Glow",*tube([(*(f+u*.100),.0665,.0635),(*(f+u*.112),.0675,.0645)],7,side=(0,0,1)),lambda v: only(T+"ForeArm",v),"Glow",.0010); hard(f"Gauntlet_{n}_Rim",*tube([(*(f+u*.176),.063,.060),(*(f+u*.200),.063,.060)],7,side=(0,0,1)),lambda v: only(T+"ForeArm",v),"Trim")
        dn = (f-a)/np.linalg.norm(f-a); o = np.cross([0,0,1.],dn)*s; o /= np.linalg.norm(o); W = (lambda T_: (lambda v: only(T_+"Shoulder",v)*.35+only(T_+"Arm",v)*.65))(T)
        for i, (k, r) in enumerate(((-.022,.070),(.030,.062))):
            c = a+dn*k+o*.008; hard(f"Pauldron_{n}_{i+1:02d}_D0",*tube([(*(c-dn*.030),r*.55,r*.55),(*(c-dn*.008),r*.98,r*.95),(*(c+dn*.030),r*1.10,r*1.05),(*(c+dn*.038),r*1.00,r*.96)],8,side=(0,0,1)),W,"Plate" if i == 0 else "Trim")
        for z, nm in ((.015,"Hip"),): p, ax = on((s*.24,.800,z),.030); hard(f"Hip_Plate_{n}_D0",*boxm(p,(.120,.130,.018),ax,.72),lambda v: only(T+"UpLeg",v)*.6+only("Hips",v)*.4,"Plate"); hard(f"Hip_Plate_{n}_Glow",*boxm(p+ax[:,2]*.008,(.018,.060,.008),ax),lambda v: only(T+"UpLeg",v)*.6+only("Hips",v)*.4,"Glow",.0010)
        k = J["Leg"]*m; hard(f"Knee_{n}_D0",*tube([(k[0],k[1]+.052,k[2]+.044,.030,.012),(k[0],k[1]+.020,k[2]+.062,.052,.020),(k[0],k[1]-.030,k[2]+.058,.046,.020),(k[0],k[1]-.066,k[2]+.046,.020,.010)],6,side=(1,0,0)),lambda v: only(T+"Leg",v),"Plate")
    def scarf(P_): r = np.hypot(X_(P_)/1.10,Z_(P_)+.008); a = np.arctan2(X_(P_),Z_(P_)); return np.hypot((r-.076)/1.2,(Y_(P_)-1.318+.014*np.cos(a)+.005*np.sin(a*4+1))/1.15)-.032
    sm_part("Scarf_D0",scarf,(-.16,1.24,-.16),(.16,1.40,.16),.0060,900,"Scarf",sided=True,smooth=False,W=lambda v: only("Spine2",v)*.5+only("Neck",v)*.5)
    hard("Scarf_Tail",*tube([(-.055,1.310,-.095,.030,.012),(-.085,1.220,-.140,.040,.010),(-.100,1.080,-.165,.046,.008),(-.120,.960,-.190,.050,.006)],4,7,side=(1,0,0)),chain_w(["Jiggle_Back_1","Jiggle_Back_2"],[V(-.06,1.31,-.10),V(-.09,1.15,-.15),V(-.12,.95,-.19)],.6),"Scarf")
    cap(); bangs("blunt"); sides("short"); back("up"); braid(); ears(notch=True,rings_=1); tail(); return P
def v0():            # body check: every body layer plus the last clothing layer, no outfit
    P = dict(FACE,name="Body",droop=.06,mouth="grin",brow=(.002,.002,.018),lash="d9704a"); P["tex"] = {}; cap(); bangs("sweep"); sides("short"); back("up"); ears(notch=True,rings_=0); tail(); return P
def save(fn, path):
    PARTS.clear(); body_parts(straps=fn in (v0,v2),thin=fn is v3); P = fn(); S_ = spec(P); used = {p["tex"] for p in PARTS}; tex = {k: np.asarray(image(S_[k])) for k in used}; out = []
    for p in PARTS:
        w, h, x0, y0 = S_[p["tex"]][1]; idx = np.argsort(-p["W"],1)[:,:4]; ww = np.take_along_axis(p["W"],idx,1); ww = ww/np.maximum(ww.sum(1,keepdims=True),1e-9); uv = np.stack([(p["uv"][:,0]-x0)/w,(p["uv"][:,1]-y0)/h],1)
        q = lambda a: None if a is None else np.stack([a[:,0],-a[:,2],a[:,1]],1).astype(np.float32); out.append(dict(name=p["name"],v=q(p["v"]),t=p["t"].astype(np.int32),uv=uv.astype(np.float32),wi=idx.astype(np.int16),ww=ww.astype(np.float32),tex=p["tex"],ol=p["ol"],smooth=p["smooth"],n=q(p["n"])))
    bones = [(n,par,(a[0],-a[2],a[1]),(b[0],-b[2],b[1])) for n,par,a,b in B]; arr = {}; meta = {"name":P["name"],"parts":[],"bones":[[n,par,list(map(float,a)),list(map(float,b))] for n,par,a,b in bones],"tex":sorted(used),"mask":["Lids","Iris"]}
    for i, p in enumerate(out):
        for k in ("v","t","uv","wi","ww","n"):
            if p[k] is not None: arr[f"{i}_{k}"] = p[k]
        meta["parts"].append({"name":p["name"],"tex":p["tex"],"ol":p["ol"],"smooth":p["smooth"]})
    for k, a in tex.items(): arr["T_"+k] = a
    arr["meta"] = np.frombuffer(json.dumps(meta).encode(),np.uint8); np.savez_compressed(path,**arr); print(P["name"],len(out),"parts",sum(len(p["t"]) for p in out),"tris",os.path.getsize(path)//1024,"KB")
import json
if __name__ == "__main__":
    pick = sys.argv[1:] or ["1","2","3"]
    for k in pick: save({"0":v0,"1":v1,"2":v2,"3":v3}[k],f"mouse_{k}.npz")
