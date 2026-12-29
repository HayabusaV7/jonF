"""Jon F: mouse woman, shared body. Meters, Y up, facing +Z, her left is +X. About five heads tall, adult build."""
import importlib.util, sys, numpy as np, math
import base_sculpt as S
from base_sculpt import V, ell, cone, sm, smx, path, rx, rz, surface, grad, orient, d1, d2, FING
J = S.J
J.update({"Hips":V(0,.900,0),"Spine":V(0,.970,-.010),"Spine1":V(0,1.055,-.014),"Spine2":V(0,1.150,-.014),"Neck":V(0,1.300,-.012),"Head":V(0,1.362,.004),
 "UpLeg":V(.098,.860,0),"Leg":V(.120,.455,.008),"Foot":V(.136,.100,-.022),"ToeBase":V(.150,.028,.080),"Shoulder":V(.036,1.268,-.012),"Arm":V(.136,1.256,-.018)})
J["ForeArm"] = J["Arm"]+d1*.212; J["Hand"] = J["ForeArm"]+d2*.200
HK = 1.28                                              # bigger, simpler hands
H = lambda a, b, c: J["Hand"]+(S.hx*a+S.hz*b+S.hn*c)*HK
S.H = H
for n, (b, L) in FING.items():
    J[f"Hand{n}1"] = H(.078-abs(b-.007)*.18,b,0); J[f"Hand{n}2"] = H(.078+.030*L-abs(b-.007)*.18,b*1.06,-.003); J[f"Hand{n}3"] = H(.078+.052*L-abs(b-.007)*.18,b*1.08,-.010)
J["HandThumb1"] = H(.022,.026,-.006); J["HandThumb2"] = H(.045,.044,-.012); J["HandThumb3"] = H(.064,.053,-.017)

def d_arm(P):
    A, F, Hd = J["Arm"], J["ForeArm"], J["Hand"]
    a = path(P, [(A+V(-.006,0,0),.0385),(A*.6+F*.4,.0330),(F,.0275)], .03)
    a = sm(a, ell(P, A+V(.006,-.012,.002), V(.037,.046,.040)), .028)
    a = sm(a, ell(P, F*.74+Hd*.26, V(.0270,.054,.0275), rz(.70)), .025)
    return sm(a, cone(P, F, Hd, .0285, .0215), .025)
def curve(pts, n):         # smooth line through (x, y, z, radius) points
    P = np.array([pts[0]]+list(pts)+[pts[-1]], float); m = len(pts)-1; o = []
    for i in range(n+1): t = i/n*m; k = min(int(t),m-1); f = t-k; a,b,c,d = P[k:k+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return [(V(*p[:3]), float(p[3])) for p in o]
LEG = curve([(.100,.850,-.002,.1060),(.106,.770,.000,.1035),(.113,.670,.004,.0900),(.118,.560,.008,.0690),(.120,.480,.010,.0545),(.121,.430,.006,.0500),(.124,.350,-.010,.0545),(.128,.270,-.016,.0480),(.133,.180,-.018,.0360),(.136,.110,-.020,.0318)],22)
def d_leg(P):
    l = path(P, LEG, .012)
    l = sm(l, ell(P, V(.130,.745,-.006), V(.072,.150,.088), rz(.07)), .06)          # outer thigh
    l = sm(l, ell(P, V(.121,.462,.034), V(.027,.034,.026)), .040)                   # kneecap
    l = sm(l, ell(P, V(.124,.345,-.034), V(.044,.085,.042), rz(.05)), .045)         # calf
    f = path(P, [(V(.137,.100,-.022),.0325),(V(.143,.066,.018),.0320),(V(.149,.040,.062),.0290),(V(.153,.026,.100),.0230)], .020)
    f = sm(f, ell(P, V(.137,.042,-.024), V(.027,.040,.030)), .045)                  # heel
    f = sm(f, ell(P, V(.151,.026,.088), V(.042,.021,.038)), .020)                   # ball of the foot
    for x, z, r in ((.128,.146,.0150),(.147,.146,.0115),(.161,.140,.0105),(.173,.131,.0098),(.184,.120,.0092)): f = sm(f, cone(P, V(x*.9+.015,.022,.096), V(x,.0165,z), r*1.05, r), .007)
    return np.maximum(sm(l, f, .028), .0015-P[...,1])
def d_body(P): return sm(d_trunk(P), d_arm(P), .024)
def d_trunk(P):
    d = ell(P, V(0,.880,-.004), V(.150,.088,.098))
    d = sm(d, ell(P, V(.094,.838,-.002), V(.102,.106,.104)), .06)
    d = sm(d, ell(P, V(.080,.822,-.064), V(.096,.094,.092)), .04)
    d = sm(d, ell(P, V(.062,.925,-.004), V(.082,.082,.082)), .07)                   # hips ease into the waist
    d = sm(d, ell(P, V(0,1.000,.002), V(.099,.135,.076)), .07)
    d = sm(d, ell(P, V(0,.950,.026), V(.076,.074,.058)), .06)                       # soft lower stomach
    d = sm(d, ell(P, V(0,1.115,-.010), V(.108,.110,.082)), .06)
    d = sm(d, ell(P, V(0,1.212,-.014), V(.108,.062,.064)), .05)
    d = sm(d, cone(P, V(.020,1.264,-.010), V(.120,1.257,-.016), .031, .037), .04)
    d = sm(d, cone(P, V(0,1.325,-.018), V(.078,1.272,-.022), .028, .022), .045)
    b = ell(P, V(.080,1.122,.082), V(.084,.080,.084), rx(-.10))                      # bust: teardrop, weight low, long slope above
    b = sm(b, cone(P, V(.074,1.244,.022), V(.080,1.148,.074), .026, .063), .060)
    b = sm(b, cone(P, V(.112,1.215,.000), V(.098,1.140,.055), .026, .050), .050)     # flows toward the arm
    d = sm(d, b, .030)
    d = sm(d, cone(P, V(0,1.280,-.016), V(0,1.430,-.010), .0335, .0300), .032)
    d = sm(d, cone(P, V(.014,1.256,.038), V(.112,1.268,.006), .0060, .0066), .014)
    d = smx(d, -cone(P, V(0,1.045,.084), V(0,.965,.090), .009, .009), .024)
    d = smx(d, -ell(P, V(0,.945,.087), V(.0070,.0125,.014)), .009)
    d = smx(d, -cone(P, V(.118,.945,.080), V(.050,.835,.112), .008, .008), .030)
    d = smx(d, -cone(P, V(0,1.240,-.098), V(0,.950,-.088), .0125, .0115), .035)
    d = smx(d, -cone(P, V(0,.850,-.168), V(0,.760,-.150), .010, .010), .020)
    return sm(d, d_leg(P), .032)
def d_hand(P):
    d = path(P, [(H(-.030,0,0),.0220),(H(.006,-.001,0),.0265)], .01)
    for n, (b, L) in FING.items(): d = sm(d, cone(P, H(.010,b*.62,0), J[f"Hand{n}1"], .0200, .0165), .012)
    for n in FING:
        a, b, c = (J[f"Hand{n}{i}"] for i in (1,2,3)); d = sm(d, path(P, [(a,.0138),(b,.0128),(c,.0116),(c+(c-b)*.75,.0088)], .004), .005)
    a, b, c = (J[f"HandThumb{i}"] for i in (1,2,3))
    return sm(d, path(P, [(H(.004,.010,-.004),.0215),(a,.0185),(b,.0145),(c,.0125),(c+(c-b)*.7,.0090)], .008), .010)

HS, HC0, HC = 1.46, V(0,1.572,-.004), V(0,1.352,-.002)
S.HS, S.HC = HS, HC
hp = lambda p: (V(*p)-HC0)*HS+HC                       # head space -> world
uh = lambda q: (np.asarray(q)-HC)/HS+HC0               # world -> head space
def _head(P):
    d = ell(P, V(0,1.722,-.012), V(.0850,.0930,.0960))
    d = sm(d, ell(P, V(0,1.672,.018), V(.0760,.0600,.0610)), .03)
    c = V(0,1.5965,.0535)                                                           # chin: small, softly pointed
    d = sm(d, cone(P, V(.0330,1.6560,.0260), c, .0405, .0062), .014)                # soft cheek running straight into the chin
    d = sm(d, cone(P, V(.0480,1.6640,-.0060), c, .0290, .0062), .014)               # slim jaw line up to the ear
    d = sm(d, cone(P, V(0,1.6085,.0400), V(0,1.6350,-.0060), .0085, .0260), .011)   # clean jaw underside, chin to throat
    d = sm(d, ell(P, V(.0300,1.6400,.0380), V(.0270,.0220,.0240)), .022)            # cheek softness
    d = smx(d, -ell(P, V(.0370,1.656,.1100), V(.036,.032,.0230)), .024)
    d = sm(d, cone(P, V(0,1.644,.0740), V(0,1.6345,.0825), .0034, .0030), .018)
    d = sm(d, cone(P, V(0,1.634,.0560), V(0,1.6060,.0540), .0175, .0085), .014)
    d = sm(d, ell(P, V(0,1.6170,.0640), V(.0115,.0070,.0058)), .010)                # soft lips in profile
    return sm(d, cone(P, V(0,1.500,-.012), V(0,1.622,-.014), .0205, .0205), .008)
def d_head(P): return _head((P-HC)/HS+HC0)*HS

# ------------------------------------------------------------------ bones
B = []; BI = {}
def bone(n, par, a, b): BI[n] = len(B); B.append((n, par, np.array(a, float), np.array(b, float)))
mir = lambda p: V(-p[0],p[1],p[2])
bone("Hips",None,J["Hips"],J["Spine"]); bone("Spine","Hips",J["Spine"],J["Spine1"]); bone("Spine1","Spine",J["Spine1"],J["Spine2"]); bone("Spine2","Spine1",J["Spine2"],J["Neck"]); bone("Neck","Spine2",J["Neck"],J["Head"]); bone("Head","Neck",J["Head"],J["Head"]+V(0,.36,0))
for T, f in (("Left",lambda p: p),("Right",mir)):
    g = lambda k: f(J[k])
    bone(T+"UpLeg","Hips",g("UpLeg"),g("Leg")); bone(T+"Leg",T+"UpLeg",g("Leg"),g("Foot")); bone(T+"Foot",T+"Leg",g("Foot"),g("ToeBase")); bone(T+"ToeBase",T+"Foot",g("ToeBase"),f(J["ToeBase"]+V(.004,0,.06)))
    bone(T+"Shoulder","Spine2",g("Shoulder"),g("Arm")); bone(T+"Arm",T+"Shoulder",g("Arm"),g("ForeArm")); bone(T+"ForeArm",T+"Arm",g("ForeArm"),g("Hand")); bone(T+"Hand",T+"ForeArm",g("Hand"),g("HandMiddle1"))
    for F in ("Thumb","Index","Middle","Ring","Pinky"):
        q = [J[f"Hand{F}{i}"] for i in (1,2,3)]; q.append(q[2]+(q[2]-q[1])*.8)
        for i in range(3): bone(f"{T}Hand{F}{i+1}", T+"Hand" if i == 0 else f"{T}Hand{F}{i}", f(q[i]), f(q[i+1]))
TAIL = [V(0,.868,-.115),V(.030,.780,-.235),V(.105,.735,-.345),V(.215,.790,-.400),V(.290,.910,-.395),V(.300,1.045,-.350),V(.245,1.140,-.320)]
for s, n in ((1,"L"),(-1,"R")):
    bone(f"Jiggle_Bust_{n}","Spine2",V(s*.070,1.165,.015),V(s*.082,1.115,.165))
    bone(f"Jiggle_Glute_{n}","Hips",V(s*.080,.850,-.030),V(s*.084,.815,-.150))
    bone(f"Jiggle_Ear_{n}","Head",hp((s*.060,1.796,-.012)),hp((s*.138,1.876,-.026)))
    bone(f"Jiggle_Side_{n}","Head",hp((s*.088,1.690,.040)),hp((s*.086,1.590,.050))); bone(f"Jiggle_Side_{n}_2",f"Jiggle_Side_{n}",hp((s*.086,1.590,.050)),hp((s*.080,1.470,.060)))
bone("Jiggle_Back_1","Head",hp((0,1.690,-.100)),hp((0,1.590,-.110))); bone("Jiggle_Back_2","Jiggle_Back_1",hp((0,1.590,-.110)),hp((0,1.480,-.110)))
for i in range(6): bone(f"Jiggle_Tail_{i+1}","Hips" if i == 0 else f"Jiggle_Tail_{i}",TAIL[i],TAIL[i+1])
PONY = [hp(p) for p in ((0,1.812,-.070),(.022,1.822,-.140),(.050,1.740,-.190),(.066,1.620,-.205),(.070,1.480,-.190),(.060,1.360,-.170))]
for i in range(5): bone(f"Jiggle_Pony_{i+1}","Head" if i == 0 else f"Jiggle_Pony_{i}",PONY[i],PONY[i+1])

# ------------------------------------------------------------------ weights
def ss(a, b, x): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def only(n, v): W = np.zeros((len(v),len(B)),np.float32); W[:,BI[n]] = 1; return W
def arm_mask(q): p = np.asarray(q,np.float32); return ss(-.010,.010,d_trunk(p)-d_arm(p)+.030*ss(-.02,.05,(p-J['Arm'])@d1))*ss(-.035,.045,(p-J['Arm'])@d1)*(q[:,1]>.70)*(1-ss(.030,.062,q[:,2])*(q[:,0]<.20))
def skin(v, legs_only=False, noarm=False):
    v = np.asarray(v, float); n = len(v); W = np.zeros((n,len(B)),np.float32); x, y, z = np.abs(v[:,0]), v[:,1], v[:,2]; left = ss(-.020,.020,v[:,0]); q = np.stack([x,y,z],1)
    rem = np.ones(n)
    for (k, yy), hw in zip((("Hips",.930),("Spine",1.010),("Spine1",1.100),("Spine2",1.290),("Neck",1.375)),(.045,.045,.045,.030,.026)):
        up = ss(yy-hw,yy+hw,y); W[:,BI[k]] += rem*(1-up); rem = rem*up
    W[:,BI["Head"]] += rem
    def push(k, f):
        nonlocal W
        W = W*(1-f)[:,None]; W[:,BI["Left"+k]] += f*left; W[:,BI["Right"+k]] += f*(1-left)
    K, An, To = J["Leg"], J["Foot"], J["ToeBase"]
    push("UpLeg", ss(.900,.770,y)*ss(0,.03,np.maximum(x,ss(.83,.78,y)*.03))*(1-arm_mask(q)))
    push("Leg", ss(K[1]+.050,K[1]-.045,y)); push("Foot", ss(An[1]+.035,An[1]-.020,y)); push("ToeBase", ss(To[2]-.030,To[2]+.015,z)*ss(.13,.10,y))
    gl = np.linalg.norm((q-V(.082,.822,-.095))/V(.090,.085,.075),axis=1); gw = .75*ss(1.1,.35,gl)*(z < -.03)*(x < .25); W *= (1-gw)[:,None]; W[:,BI["Jiggle_Glute_L"]] += gw*left; W[:,BI["Jiggle_Glute_R"]] += gw*(1-left)
    if noarm: am = np.zeros(n)
    else:
        am = arm_mask(q); push("Shoulder", ss(.036,.100,x)*ss(1.19,1.24,y)*.7*(am < .99)); W = W*(1-am)[:,None]; W[:,BI["LeftArm"]] += am*left; W[:,BI["RightArm"]] += am*(1-left)
        push("ForeArm", ss(-.036,.036,(q-J["ForeArm"])@d2)*(am > 0)); push("Hand", ss(-.030,.020,(q-J["Hand"])@d2)*(am > 0))
    d = np.linalg.norm((q-V(.079,1.128,.092))/V(.100,.105,.090),axis=1); bw = .95*ss(1.10,.40,d)*ss(.020,.070,z)*(1-am); l2 = ss(-.012,.012,v[:,0]); W = W*(1-bw)[:,None]; W[:,BI["Jiggle_Bust_L"]] += bw*l2; W[:,BI["Jiggle_Bust_R"]] += bw*(1-l2)
    return W
def skin_hand(v):
    v = np.asarray(v, float); n = len(v); W = np.zeros((n,len(B)),np.float32); p = np.concatenate([np.abs(v[:,:1]),v[:,1:]],1)-J["Hand"]; a, b = p@S.hx/HK, p@S.hz/HK; side = np.where(v[:,0]>=0,0,1)
    idx = np.stack([np.abs(b-FING[f][0]*1.05) for f in FING],1).argmin(1); th = (b > .036+.12*np.maximum(0,.02-a))&(a < .088)&(a > -.005)
    for k, T in enumerate(("Left","Right")):
        m = side == k; w = ss(-.045,.005,a[m]); r = np.where(m)[0]; W[r,BI[T+"ForeArm"]] += 1-w; W[r,BI[T+"Hand"]] += w
        for fi, f in enumerate(FING):
            q = np.where(m&(idx == fi)&~th)[0]
            for i in (1,2,3): j = (J[f"Hand{f}{i}"]-J["Hand"])@S.hx/HK; t = ss(j-.008,j+.008,a[q]); W[q] *= (1-t)[:,None]; W[q,BI[f"{T}Hand{f}{i}"]] += t
        q = np.where(m&th)[0]; dr = J["HandThumb3"]-J["HandThumb1"]; dr = dr/np.linalg.norm(dr)
        for i in (1,2,3): t = ss(-.012,.012,(np.concatenate([np.abs(v[q,:1]),v[q,1:]],1)-J[f"HandThumb{i}"])@dr); W[q] *= (1-t)[:,None]; W[q,BI[f"{T}HandThumb{i}"]] += t
    return W
def chain_w(names, pts, soft=.35):
    pts = [np.asarray(p, float) for p in pts]
    def f(v):
        v = np.asarray(v, float); W = np.zeros((len(v),len(B)),np.float32); best = np.full(len(v),1e9); val = np.zeros(len(v))
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            ab = b-a; t = np.clip((v-a)@ab/ab.dot(ab),0 if i else -.5,1 if i < len(pts)-2 else 1.3); d = np.linalg.norm(v-a-t[:,None]*ab,axis=1); m = d < best; best[m] = d[m]; val[m] = i+t[m]
        k = np.clip(val-soft+1,0,len(names)-1.001); i = k.astype(int); g = ss(0,1,k-i); r = np.arange(len(v)); ids = np.array([BI[n] for n in names]); np.add.at(W,(r,ids[i]),1-g); np.add.at(W,(r,ids[i+1]),g); return W
    return f
