"""Level 0, the Two Moons tavern. Every piece is its own labeled, closed mesh, and every placement says what holds it up.
python tavern.py <folder>           writes the .fbx files, Tavern_Layout.json for Tools/unreal/import_tavern.py and Tavern.blend
Meters, Z up. The door is at -X, the bar at +X, the fireplace at +Y, the windows at -Y. Unreal turns Y around."""
import bpy, sys, os, math, json, random, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from kit import Mesh, R, closed
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
out = os.path.abspath(sys.argv[1]); os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "L00_Tavern"; rnd = random.Random(4)
# ---------------------------------------------------------------- materials: painted texture, dark and light paint, worn edge, roughness, metal
MATS = {
 "Floor":("Wood","46302a","84604a","9c7656",.55,0),"Beam":("Wood","2e1d1a","5c3b2c","8a5a3c",.75,0),"Oak":("Wood","5a3524","9c6138","d39a5c",.5,0),"BarTop":("Wood","5a2a1c","a35a30","e0a05e",.28,0),"Pale":("Wood","7a5636","b98d58","e6c08a",.7,0),"Roof":("Wood","2b2024","4e3a36","6e5246",.85,0),"Teal_Wood":("Wood","1c3a42","33646a","6fa39c",.6,0),
 "Plaster":("Plaster","8f7560","cdb08a","e2c9a0",.92,0),"Stone":("Stone","4c4a58","86808a","b3a9a6",.88,0),"Hearth":("Stone","2a2328","4a3e42","6b5a58",.9,0),
 "Iron":("Metal","1f1f28","454450","8b8794",.5,.8),"Brass":("Metal","7a4a1e","c98a3a","ffd889",.32,.9),"Pewter":("Metal","56586a","9296a6","d6d8e2",.35,.8),"Copper":("Metal","6e2f1e","b5603a","f0a070",.34,.9),
 "Leather":("Cloth","4a2620","7e4430","b0704a",.6,0),"Red_Cloth":("Cloth","6a2028","a63a38","d0665a",.9,0),"Sack":("Cloth","7a6040","b09465","d2b888",.95,0),"Wax":("Plaster","c9b48a","f3e6c4","fff6de",.5,0),"Bread":("Stone","9a5a28","d8974a","f0c07a",.8,0),"Clay":("Stone","6e3a2a","a85f42","cf8c66",.75,0),"Soil":("Stone","231a1c","3c2c2a","4e3a34",.95,0),
 "Glass_Green":("Plaster","12402e","2a7a50","9fe0b0",.08,0),"Glass_Amber":("Plaster","5a2a0c","b0611c","ffcf80",.08,0),"Glass_Violet":("Plaster","2c1c4c","5c3f92","c3a6f0",.08,0),"Glass_Blue":("Plaster","123a56","2a7c9c","a5e6f0",.08,0),"Cap":("Plaster","2a8f8a","5fe0cf","c8fff0",.5,0),"Stem":("Plaster","8fb0a4","cfe6d6","f0fff4",.7,0)}
PICTURES = {"Rug":.95,"Banner":.95,"Sign":.6,"Map":.9,"Notes":.9}                # their own colors
LIB, PUT, OPEN = {}, [], {}
def mesh(name, M, mat, soft=42.):
    me = M.build("SM_"+name,soft); LIB["SM_"+name] = (me,mat); n = closed(me)
    if n: OPEN["SM_"+name] = n
def put(name, at, yaw=0., on="floor", folder="Props", scale=1., pitch=0., roll=0., tag="", label=None):
    """on: what holds it up: floor, wall, ceiling, or the label of another piece."""
    k = "SM_"+name; i = sum(p["mesh"] == k for p in PUT)+1; PUT.append(dict(mesh=k,label=label or f"{k}_{i:02d}",at=[float(v) for v in at],yaw=float(yaw),pitch=float(pitch),roll=float(roll),scale=[float(scale)]*3 if not isinstance(scale,(tuple,list)) else [float(v) for v in scale],on=on,folder=folder,tag=tag)); return PUT[-1]["label"]
X90, Y90, Z90 = R("X",90), R("Y",90), R("Z",90)
# ================================================================ the room, 10 x 8 m inside
for v in range(3):
    M = Mesh(20+v); M.board((2.02,2.02,.16),(0,0,-.15),bev=.004,wob=0,cuts=0,tint=.05,clean=.35); w = 2/8
    for i in range(8):
        y = -1+w*(i+.5); c = M.rnd.uniform(-.55,.55)
        if i%3 == v%3: M.board((1+c-.006,w-.012,.05),(-1+(1+c)/2,y,-.025),bev=.008,wob=.0015); M.board((1-c-.006,w-.012,.05),(c+(1-c)/2,y,-.025),bev=.008,wob=.0015)
        else: M.board((1.992,w-.012,.05),(0,y,-.025),bev=.008,wob=.0015)
    mesh(f"Tavern_Floor_{'ABC'[v]}",M,"Floor")
for i in range(5):
    for j in range(4): put(f"Tavern_Floor_{'ABC'[(i*2+j)%3]}",(-4+2*i,-3+2*j,0),180*((i+j)%2),"ground","Room/Floor")
def wall(name, w, hole=None):
    """A plaster wall with its inner face at y=0, going back 30 cm. hole: x0, x1, z0, z1"""
    M = Mesh(3); T, H = .30, 3.42; b = lambda x0, x1, z0, z1: M.board((x1-x0,T,z1-z0),((x0+x1)/2,T/2,(z0+z1)/2),bev=0.0001,wob=0,cuts=0,tint=.5)
    if hole: a, c, d, e = hole; b(-w/2,a,-.2,H); b(c,w/2,-.2,H); d > -.2 and b(a,c,-.2,d); b(a,c,e,H)
    else: b(-w/2,w/2,-.2,H)
    mesh(name,M,"Plaster")
WIN = (-.55,.55,1.0,2.55); wall("Tavern_Wall_200",2.02); wall("Tavern_Wall_300",3.02); wall("Tavern_Wall_Window",2.02,WIN); wall("Tavern_Wall_Door",2.02,(-.62,.62,-.2,2.35)); M = Mesh(3); M.board((.34,.34,3.62),(0,0,1.61),R("Y",0),bev=.0001,wob=0,cuts=0); mesh("Tavern_Wall_Corner",M,"Plaster")
for x in (-4,-2,0,2,4): put("Tavern_Wall_Door" if abs(x) == 4 else "Tavern_Wall_200",(x,4,0),0,"floor","Room/Walls"); put("Tavern_Wall_Window" if x in (-2,2) else "Tavern_Wall_200",(x,-4,0),180,"floor","Room/Walls")
for y in (-3,-1,1,3): put("Tavern_Wall_200",(5,y,0),-90,"floor","Room/Walls")
put("Tavern_Wall_300",(-5,2.5,0),90,"floor","Room/Walls"); put("Tavern_Wall_300",(-5,-2.5,0),90,"floor","Room/Walls"); put("Tavern_Wall_Door",(-5,0,0),90,"floor","Room/Walls")
for x in (-5.15,5.15):
    for y in (-4.15,4.15): put("Tavern_Wall_Corner",(x,y,0),0,"floor","Room/Walls")
EAVE, RIDGE, HALF = 3.45, 5.72, 4.30; SL = math.hypot(HALF,RIDGE-EAVE); AN = math.degrees(math.atan2(RIDGE-EAVE,HALF))
def gable(name, hole):
    M = Mesh(5); n = 40; o = [(-HALF,3.30),(HALF,3.30),(HALF,EAVE),(0,RIDGE),(-HALF,EAVE)]
    if not hole: M.plate(o,.30,(0,.15,0)); mesh(name,M,"Plaster"); return
    c, r = 4.32, .63; ring = [(r*math.cos(a),c+r*math.sin(a)) for a in [2*math.pi*i/n for i in range(n)]]      # two halves around the round window
    for sg in (1,-1):
        half = [(x*sg,z) for x, z in ([(0,c+r)]+[(r*math.sin(a),c+r*math.cos(a)) for a in [math.pi*i/20 for i in range(1,20)]]+[(0,c-r),(0,3.30),(HALF,3.30),(HALF,EAVE),(0,RIDGE)])]; M.plate(half if sg < 0 else half[::-1],.30,(0,.15,0))
    mesh(name,M,"Plaster")
gable("Tavern_Gable",False); gable("Tavern_Gable_Round",True); put("Tavern_Gable",(-5,0,0),90,"wall","Room/Walls"); put("Tavern_Gable_Round",(5,0,0),-90,"wall","Room/Walls")
M = Mesh(9); M.board((2.03,SL+.25,.14),(0,(SL+.25)/2-.05,.12),bev=.0001,wob=0,cuts=0,tint=.1,clean=.4); k = 11
for i in range(k): d = (SL+.2)/k; M.board((2.02,d-.012,.045),(0,d*(i+.5)-.05,.028),bev=.010,wob=.003,clean=.75)
mesh("Tavern_Roof_Panel",M,"Roof")
for i in range(5):
    x = -4+2*i; put("Tavern_Roof_Panel",(x,HALF,EAVE),180,"wall","Room/Roof",roll=AN); put("Tavern_Roof_Panel",(x,-HALF,EAVE),0,"wall","Room/Roof",roll=AN)
for v in range(2):                                         # a low stone foot along the walls
    M = Mesh(30+v); z = 0
    for r_, h in ((0,.25),(1,.20)):
        x = -.5+(.0 if r_ == 0 else -.0)
        while x < .49:
            w = min(M.rnd.uniform(.26,.44),.5-x); w = .5-x if .5-x-w < .16 else w; M.stone((w-.008,.16 if r_ == 0 else .13,h-.006),(x+w/2,-.06 if r_ == 0 else -.045,z+h/2)); x += w
        z += h
    mesh(f"Tavern_Foot_{'AB'[v]}",M,"Stone")
for i in range(10):
    x = -4.5+i; put(f"Tavern_Foot_{'AB'[i%2]}",(x,-4,0),180,"floor","Room/Foot")
    if 1.2 < abs(x) < 3: put(f"Tavern_Foot_{'AB'[i%2]}",(x,4,0),0,"floor","Room/Foot")
for i in range(8):
    y = -3.5+i; put(f"Tavern_Foot_{'BA'[i%2]}",(5,y,0),-90,"floor","Room/Foot")
    if abs(y) > 1: put(f"Tavern_Foot_{'BA'[i%2]}",(-5,y,0),90,"floor","Room/Foot")
# ---------------------------------------------------------------- timber
M = Mesh(40); M.board((3.24,.24,.24),(0,0,1.62),Y90,bev=.022,wob=.008,tint=.5); M.board((.34,.34,.16),(0,0,.08),bev=.02,wob=.004,cuts=0,tint=.35); mesh("Tavern_Post",M,"Beam")
M = Mesh(41); T_ = np.linspace(0,math.pi/2,9); c_ = [(.80*(1-math.cos(t))-.015,-.80+1.06*math.sin(t)) for t in T_]; d_ = [(.80*(1-math.cos(t))-.015+.15*math.cos(t)+.05*math.sin(2*t),-.80+1.06*math.sin(t)-.14*math.sin(t)-.05*math.sin(2*t)) for t in T_]
M.plate([(-.015,-.80)]+[(x,z) for x, z in d_]+[(d_[-1][0]+.12,d_[-1][1]),(d_[-1][0]+.12,c_[-1][1])]+[(x,z) for x, z in c_[::-1][:-1]],.15,bev=.014,tint=.55); mesh("Tavern_Brace",M,"Beam")          # one curved piece from the post up to the beam
M = Mesh(42); M.board((10.0,.26,.26),(0,0,0),bev=.022,wob=.008,tint=.45); mesh("Tavern_Plate_Beam",M,"Beam")
M = Mesh(43); M.board((8.04,.26,.28),(0,0,0),Z90,bev=.024,wob=.009,tint=.55); mesh("Tavern_Tie_Beam",M,"Beam")
M = Mesh(44); M.board((RIDGE-3.60,.22,.20),(0,0,(RIDGE-3.60)/2-.06),Y90,bev=.02,wob=.005,tint=.5); M.board((.30,.30,.12),(0,0,.05),bev=.02,wob=.003,cuts=0,tint=.4); mesh("Tavern_King_Post",M,"Beam")
M = Mesh(45); M.board((SL-.02,.18,.20),(0,SL/2,0),Z90,bev=.02,wob=.006,tint=.5); mesh("Tavern_Rafter",M,"Beam")
M = Mesh(46); M.board((1.72,.14,.14),(0,0,0),bev=.016,wob=.004,tint=.6); mesh("Tavern_Strut",M,"Beam")
M = Mesh(47); M.board((10.0,.20,.24),(0,0,0),bev=.02,wob=.006,tint=.4); mesh("Tavern_Ridge_Beam",M,"Beam")
for x in (-4.86,-3,-1,1,3,4.86):
    for y in (3.86,-3.86):
        if y > 0 and abs(x) == 1: continue             # there the beam lies on the chimney
        p = put("Tavern_Post",(x,y,0),0,"floor","Room/Timber")
        if abs(x) < 4: put("Tavern_Brace",(x,y-.10*np.sign(y),3.20),-90*np.sign(y),p,"Room/Timber")
for y in (3.86,-3.86): put("Tavern_Plate_Beam",(0,y,3.33),0,"SM_Tavern_Post_01","Room/Timber")
for x in (-4.86,-3,-1,1,3,4.86): t = put("Tavern_Tie_Beam",(x,0,3.583),0,"SM_Tavern_Plate_Beam_01","Room/Timber"); put("Tavern_King_Post",(x,0,3.72),0,t,"Room/Timber") if x not in (4.86,) else None; [put("Tavern_Rafter",(x,-HALF*s,EAVE-.10),0 if s > 0 else 180,"wall","Room/Timber",roll=AN) for s in (1,-1)]
for x in (-3,-1,1,3): [put("Tavern_Strut",(x,.78*s,4.26),90*s,"SM_Tavern_Tie_Beam_02","Room/Timber",pitch=-38) for s in (1,-1)]
put("Tavern_Ridge_Beam",(0,0,RIDGE-.17),0,"SM_Tavern_King_Post_01","Room/Timber")
for s in (1,-1): put("Tavern_Post",(-4.86,.80*s,0),0,"floor","Room/Timber",scale=(1,1,1.068))
# ---------------------------------------------------------------- door
M = Mesh(50); [M.board((.240,.05,2.29),(-.48+.240*i,0,1.155),bev=.010,wob=.002,cuts=0,uvrot=True) for i in range(5)]; [M.board((1.08,.035,.16),(0,-.04,z),bev=.010,wob=.002,cuts=0,tint=.35) for z in (.42,1.88)]; mesh("Tavern_Door_Leaf",M,"Oak")
M = Mesh(51); [M.board((.92,.014,.055),(-.06,-.066,z),bev=.006,wob=.001,cuts=1) for z in (.42,1.88)]; [M.lathe([(.016,0),(.012,.012),(.0,.016)],8,(x,-.072,z),X90) for z in (.42,1.88) for x in (-.42,-.16,.10,.34)]; M.lathe([(.05,0),(.045,.014),(0,.016)],12,(.40,-.024,1.12),X90); M.rod([(.40+.055*math.sin(a),-.055,1.075-.055*math.cos(a)) for a in np.arange(14)*2*math.pi/14],.009,6,loop=True); mesh("Tavern_Door_Iron",M,"Iron")
M = Mesh(52); [M.board((2.40,.20,.14),(x,0,1.20),Y90,bev=.014,wob=.004,tint=.5) for x in (-.66,.66)]; M.board((1.60,.24,.18),(0,0,2.40),bev=.018,wob=.004,tint=.45); M.board((1.20,.34,.05),(0,.05,.015),bev=.01,wob=.002,tint=.3); mesh("Tavern_Door_Frame",M,"Beam")
f = put("Tavern_Door_Frame",(-5.02,0,0),90,"floor","Room/Door"); d = put("Tavern_Door_Leaf",(-5.03,0,.03),90,f,"Room/Door"); put("Tavern_Door_Iron",(-5.03,0,.03),90,d,"Room/Door")
# ---------------------------------------------------------------- windows
M = Mesh(55); a, b, z0, z1 = WIN; [M.board((z1-z0+.10,.16,.12),(x,0,(z0+z1)/2),Y90,bev=.012,wob=.003,tint=.5) for x in (a,b)]; M.board((1.36,.20,.13),(0,0,z1+.03),bev=.014,wob=.004,tint=.45); M.board((1.40,.34,.08),(0,-.07,z0-.01),bev=.014,wob=.003,tint=.6); mesh("Tavern_Window_Frame",M,"Oak")
M = Mesh(56); M.board((z1-z0,.045,.05),(0,0,(z0+z1)/2),Y90,bev=.006,wob=.001,cuts=0); [M.board((1.1,.045,.045),(0,0,z),bev=.006,wob=.001,cuts=0) for z in (z0+.52,z0+1.04)]; mesh("Tavern_Window_Bars",M,"Oak")
M = Mesh(57); M.board((1.10,.012,z1-z0),(0,0,(z0+z1)/2),bev=.0001,wob=0,cuts=0); mesh("Tavern_Window_Glass",M,"@Window")
M = Mesh(58); [M.board((.135,.030,1.50),(.07+.137*i,0,.75),bev=.007,wob=.002,cuts=0,uvrot=True) for i in range(4)]; [M.board((.52,.022,.09),(.275,-.024,z),bev=.006,wob=.001,cuts=0,tint=.6) for z in (.25,1.25)]; mesh("Tavern_Shutter",M,"Teal_Wood")
for x in (-2,2): f = put("Tavern_Window_Frame",(x,-3.99,0),180,"wall","Room/Windows"); g = put("Tavern_Window_Bars",(x,-4.02,0),180,f,"Room/Windows"); put("Tavern_Window_Glass",(x,-4.06,0),180,f,"Room/Windows"); put("Tavern_Shutter",(x+.63,-3.975,1.02),0,f,"Room/Windows",scale=(.62,1,1)); put("Tavern_Shutter",(x-.63,-3.975,1.02),180,f,"Room/Windows",scale=(.62,-1,1))
M = Mesh(59); n = 12; [M.board((.37,.20,.13),(.66*math.cos(q),0,.66*math.sin(q)),R("Y",-math.degrees(q)-90),bev=.012,wob=.002,cuts=0) for q in np.arange(n)*2*math.pi/n]; mesh("Tavern_Moon_Window_Frame",M,"Oak")
M = Mesh(60); M.plate([(.62*math.cos(q),.62*math.sin(q)) for q in np.arange(32)*2*math.pi/32],.02,uv=(-.62,-.62,1.24,1.24)); mesh("Tavern_Moon_Window_Glass",M,"@Moon")
f = put("Tavern_Moon_Window_Frame",(5.02,0,4.32),-90,"wall","Room/Windows"); put("Tavern_Moon_Window_Glass",(5.05,0,4.32),-90,f,"Room/Windows")
# ================================================================ fireplace: courses of stone around an opening
M = Mesh(70); W2, D, OW, OH = 1.14, .74, .56, .92; z = 0.; row = 0
M.board((2*W2-.10,.40,3.36),(0,-.16,1.682),bev=.001,wob=0,cuts=0,tint=.1,clean=.3)                                       # the dark core, behind the opening
for sg in (1,-1): M.board((W2-OW-.08,D-.06,1.50),(sg*(W2+OW)/2,-D/2+.01,.75),bev=.001,wob=0,cuts=0,tint=.1,clean=.3)
M.board((2*W2-.1,D-.06,.40),(0,-D/2+.01,1.36),bev=.001,wob=0,cuts=0,tint=.1,clean=.3)
while z < 1.50:
    h = (.24,.20,.22,.19,.23,.21,.21)[row%7]; h = min(h,1.50-z)
    for sg in (1,-1):
        x = OW if z+h*.5 < OH else 0.0; x = max(0.,x-(.0)); first = True
        while x < W2-.01:
            w = min(M.rnd.uniform(.24,.42) if not (first and row%2) else M.rnd.uniform(.16,.26),W2-x); w = W2-x if W2-x-w < .13 else w; first = False
            if not (z+h > OH-.02 and z < OH+.22 and x < .72 and x+w > 0 and x < OW+.10): M.stone((w-.008,.14,h-.007),(sg*(x+w/2),-D+.01+M.rnd.uniform(-.012,.012),z+h/2))
            x += w
        for k in range(2): M.stone((.14,.34,h-.007),(sg*(W2-.02+M.rnd.uniform(-.01,.01)),-D+.20+.345*k,z+h/2)); z+h*.5 < OH and M.stone((.12,.34,h-.007),(sg*(OW+.05),-D+.24+.345*k,z+h/2),tint=.2,clean=.45)
    z += h; row += 1
for i in range(7): q = math.radians(-54+18*i); M.stone((.21,.20,.27),(.62*math.sin(q)*1.05,-D-.005,.62+.62*math.cos(q)*.88-.02),R("Y",math.degrees(q)),tint=.75 if i == 3 else None)                       # the arch
while z < 3.34:
    k = np.clip((z-1.5)/.9,0,1); hw = W2-.14*k; h = min(M.rnd.uniform(.20,.26),3.36-z); h = 3.36-z if 3.36-z-h < .1 else h; x = -hw+(0 if row%2 else .0); fy = -.40-.26*(1-k)**1.5
    while x < hw-.01: w = min(M.rnd.uniform(.26,.46),hw-x); w = hw-x if hw-x-w < .14 else w; M.stone((w-.008,.20,h-.007),(x+w/2,fy+.04+M.rnd.uniform(-.01,.01),z+h/2)); x += w
    for sg in (1,-1): M.stone((.16,abs(fy)-.02,h-.007),(sg*(hw-.04),fy/2+.06,z+h/2))
    if k < 1: M.board((2*hw-.1,abs(fy)-.06,h+.02),(0,fy/2,z+h/2),bev=.001,wob=0,cuts=0,tint=.1,clean=.3)
    z += h; row += 1
mesh("Fireplace_Stone",M,"Stone")
M = Mesh(71); [M.stone((.52,.34,.09),(-.78+.52*i,-D-.20,.051)) for i in range(4)]; [M.stone((.40,.60,.05),(-.40+.40*i,-.42,.029),tint=.2,clean=.5) for i in range(3)]; mesh("Fireplace_Hearth",M,"Hearth")
M = Mesh(72); M.board((2.56,.30,.17),(0,-D-.02,1.585),bev=.022,wob=.008,tint=.5); [M.board((.26,.20,.16),(x,-D-.02,1.43),bev=.018,wob=.003,cuts=0,tint=.4) for x in (-.92,.92)]; mesh("Fireplace_Mantel",M,"Oak")
M = Mesh(73); lg = lambda M, a, b, r, t=.5: (M.rod([a,tuple((np.array(a)+np.array(b))/2+np.array([.008,.006,.004])),b],[r,r*1.04,r*.94],8,t)); [lg(M,(-.30,-.46+.13*i,.143),(.30,-.46+.13*i,.15),.055,.3+.1*i) for i in range(3)]; lg(M,(-.24,-.52,.245),(.26,-.22,.255),.050,.5); lg(M,(.22,-.50,.25),(-.20,-.24,.33),.045,.4); mesh("Fireplace_Logs",M,"Beam")
M = Mesh(74); [M.rod([(x,-.60,.05),(x,-.60,.26)],.012,6) for x in (-.24,.24)]; [M.rod([(x,-.62,.08),(x,-.16,.08)],.012,6) for x in (-.24,-.08,.08,.24)]; M.rod([(-.27,-.60,.08),(.27,-.60,.08)],.013,6); M.rod([(-.27,-.18,.08),(.27,-.18,.08)],.013,6); [M.rod([(x,-.18,.05),(x,-.18,.08)],.012,6) for x in (-.24,.24)]; [M.lathe([(.018,0),(.026,.02),(.014,.045),(0,.05)],8,(x,-.60,.255)) for x in (-.24,.24)]; mesh("Fireplace_Grate",M,"Iron")
M = Mesh(75); M.lathe([(.05,0),(.15,.03),(.19,.10),(.185,.17),(.15,.235),(.165,.255),(.165,.27),(.14,.27),(.13,.235),(.0,.235)],16); [M.rod([(.055*math.cos(a)*2.1,.055*math.sin(a)*2.1,.02),(.055*math.cos(a)*2.4,.055*math.sin(a)*2.4,-.035)],[.016,.010],6) for a in (.5,2.6,4.7)]; M.rod([(-.16+.0,0,.25)]+[(-.17*math.cos(q),0,.25+.19*math.sin(q)) for q in np.linspace(.15,math.pi-.15,9)]+[(.16,0,.25)],.009,6); mesh("Cauldron",M,"Iron")
M = Mesh(76); M.rod([(0,0,0),(0,0,.40)],.014,6); M.rod([(0,0,.40),(0,-.02,.43),(.0,-.05,.44)],.013,6); mesh("Fireplace_Hook",M,"Iron")
FP = put("Fireplace_Stone",(0,4,0),0,"floor","Fireplace"); put("Fireplace_Hearth",(0,4,0),0,"floor","Fireplace"); MT = put("Fireplace_Mantel",(0,4,0),0,FP,"Fireplace"); G = put("Fireplace_Grate",(0,4,0),0,"SM_Fireplace_Hearth_01","Fireplace"); put("Fireplace_Logs",(0,4,0),0,G,"Fireplace")
M = Mesh(77)
for q in (0,60,120): M.board((1.,.0006,1.),(0,0,.5),R("Z",q),bev=0,wob=0,cuts=0)
LIB["SM_Flame"] = (None,"@Flame")
def flame(name):
    me = bpy.data.meshes.new("SM_"+name); V, F, U = [], [], []
    for q in (0,60,120): c, s_ = math.cos(math.radians(q))/2, math.sin(math.radians(q))/2; b = len(V); V += [(-c,-s_,0),(c,s_,0),(c,s_,1),(-c,-s_,1)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(1,0),(1,1),(0,1)]
    me.from_pydata(V,[],F); me.uv_layers.new(name="UV0").data.foreach_set("uv",np.array(U,np.float32).ravel()); LIB["SM_"+name] = (me,"@Flame")
flame("Flame"); put("Flame",(0,3.62,.20),10,"SM_Fireplace_Logs_01","Fireplace",scale=(.62,.42,.66),tag="fire",label="FX_Fire_01"); put("Flame",(-.17,3.58,.19),40,"SM_Fireplace_Logs_01","Fireplace",scale=(.32,.26,.42),tag="fire",label="FX_Fire_02"); put("Flame",(.18,3.64,.19),80,"SM_Fireplace_Logs_01","Fireplace",scale=(.34,.28,.46),tag="fire",label="FX_Fire_03")
# ================================================================ bar
M = Mesh(80); L_ = 4.4; M.board((L_-.06,.44,.90),(0,.03,.49),bev=.001,wob=0,cuts=0,tint=.15,clean=.5); M.board((L_,.60,.10),(0,0,.05),bev=.012,wob=.003,tint=.35)
for i in range(6): M.board((.92,.10,.13),(-L_/2+.07+(L_-.14)/5*i,-.24,.51),Y90,bev=.014,wob=.003,cuts=0,tint=.45)
for i in range(5):
    x0 = -L_/2+.07+(L_-.14)/5*i+.07; w = (L_-.14)/5-.14; [M.board((w/4-.004,.03,.70),(x0+w/4*(k+.5),-.215,.50),bev=.007,wob=.0015,cuts=0,uvrot=True) for k in range(4)]; M.board((w,.07,.10),(x0+w/2,-.235,.87),bev=.010,wob=.002,cuts=0,tint=.6); M.board((w,.07,.09),(x0+w/2,-.235,.145),bev=.010,wob=.002,cuts=0,tint=.6)
mesh("Bar_Counter",M,"Oak")
M = Mesh(81); [M.board((L_+.22,.255,.075),(0,-.265+.258*i,1.0),bev=.014,wob=.003) for i in range(3)]; mesh("Bar_Top",M,"BarTop")
M = Mesh(82); M.rod([(-L_/2+.12,-.42,.20),(L_/2-.12,-.42,.20)],.022,10); [M.rod([(x,-.42,.20),(x,-.27,.20)],.014,6) for x in (-1.9,-.65,.65,1.9)]; [M.lathe([(.034,0),(.034,.02),(0,.03)],10,(x,-.42,.20),R("Y",90*s)) for x, s in ((-L_/2+.12,-1),(L_/2-.12,1))]; mesh("Bar_Foot_Rail",M,"Brass")
BX, BY = 3.05, -.15; BC = put("Bar_Counter",(BX,BY,0),-90,"floor","Bar"); BT = put("Bar_Top",(BX,BY,0),-90,BC,"Bar"); put("Bar_Foot_Rail",(BX,BY,0),-90,BC,"Bar")
M = Mesh(83); W = 3.0; M.board((W,.44,.88),(0,-.24,.44),bev=.012,wob=.002,cuts=0,tint=.25); [M.board((W/4-.05,.04,.74),(-W/2+W/4*(i+.5),-.47,.43),bev=.016,wob=.002,cuts=0,uvrot=True,tint=.45+.1*(i%2)) for i in range(4)]; M.board((W+.10,.52,.06),(0,-.25,.91),bev=.012,wob=.003,tint=.6)
for x in (-W/2+.05,0,W/2-.05): M.board((1.62,.30,.07),(x,-.17,1.74),Y90,bev=.012,wob=.003,cuts=1,tint=.4)
for z in (1.38,1.84): [M.board((W/2-.08,.30,.045),(sx*W/4,-.17,z),bev=.009,wob=.002,tint=.55) for sx in (-1,1)]
M.board((W+.16,.38,.10),(0,-.19,2.58),bev=.018,wob=.004,tint=.5); M.board((W-.02,.03,1.62),(0,-.035,1.74),bev=.004,wob=.001,cuts=0,tint=.2,clean=.7); mesh("Back_Bar",M,"Oak")
BB = put("Back_Bar",(4.86,BY,0),-90,"floor","Bar")
KNOB = Mesh(84); [KNOB.lathe([(.012,0),(.012,.015),(.022,.028),(0,.038)],8,(-W/2+W/4*(i+.5)+.27*(1 if i%2 == 0 else -1),-.49,.52),X90) for i in range(4)]; mesh("Back_Bar_Knobs",KNOB,"Brass"); put("Back_Bar_Knobs",(4.86,BY,0),-90,BB,"Bar")
# bottles, mugs and other small things
BOT = {"A":[(.038,0),(.042,.01),(.042,.15),(.030,.19),(.014,.215),(.013,.27),(.018,.272),(.018,.285),(.012,.287)],"B":[(.030,0),(.055,.03),(.062,.075),(.045,.125),(.015,.155),(.013,.21),(.019,.212),(.019,.225),(.012,.227)],"C":[(.046,0),(.050,.01),(.050,.10),(.040,.13),(.018,.145),(.018,.18),(.024,.182),(.024,.196),(.016,.198)],"D":[(.028,0),(.032,.01),(.026,.18),(.013,.24),(.012,.32),(.017,.322),(.017,.336),(.011,.338)]}
for k, c in zip("ABCD",("Glass_Green","Glass_Violet","Glass_Amber","Glass_Blue")): M = Mesh(90); M.lathe(BOT[k],14,smooth=True); mesh(f"Bottle_{k}",M,c,60)
M = Mesh(91); M.lathe([(.013,0),(.015,.030),(.0,.034)],8); mesh("Cork",M,"Pale")
def bottle(k, at, on, folder="Bar/Bottles"): b = put(f"Bottle_{k}",at,rnd.uniform(0,360),on,folder); put("Cork",(at[0],at[1],at[2]+BOT[k][-1][1]-.012),0,b,folder)
for z, n0 in ((.94,7),(1.4025,10),(1.8625,10)):
    for i in range(n0):
        u = -1.36+2.72*(i+.5)/n0
        if abs(u) < .10 or (z < 1 and abs(u) < .5): continue
        k = rnd.choice("ABCD"); bottle(k,(4.86-.17+rnd.uniform(-.03,.03),BY+u+rnd.uniform(-.04,.04),z),BB)
M = Mesh(92); M.lathe([(.046,0),(.048,.008),(.043,.055),(.045,.115),(.038,.115),(.036,.020),(.0,.020)],12,tint=.5,staves=.22,smooth=False); mesh("Mug_Wood",M,"Oak")
M = Mesh(93); [M.lathe([(.0485,z),(.0495,z+.004),(.0495,z+.012),(.0475,z+.016)],12) for z in (.014,.088)]; M.rod([(.044,0,.096),(.078,0,.094),(.088,0,.072),(.086,0,.044),(.072,0,.026),(.045,0,.024)],.0065,6); mesh("Mug_Bands",M,"Brass")
M = Mesh(94); M.lathe([(.037,.085),(.040,.112),(.034,.128),(.018,.137),(0,.139)],12); [M.lathe([(.0,-.014),(.014,-.004),(.014,.006),(0,.014)],7,(.022*math.cos(a),.022*math.sin(a),.130)) for a in (.3,2.2,4.1)]; mesh("Mug_Foam",M,"Wax")
def mug(at, on, foam=True, folder="Props/Tableware"):
    y = rnd.uniform(0,360); m = put("Mug_Wood",at,y,on,folder); put("Mug_Bands",at,y,m,folder); foam and put("Mug_Foam",at,y,m,folder)
M = Mesh(95); M.lathe([(.07,0),(.075,.006),(.115,.018),(.118,.024),(.080,.014),(0,.013)],18); mesh("Plate",M,"Pewter",50)
M = Mesh(96); M.lathe([(.05,0),(.09,.012),(.105,.045),(.085,.085),(.045,.102),(0,.104)],14,squash=.72); [M.board((.09,.012,.012),(-.045+.045*i,0,.100-.006*abs(i-1)),R("Z",70),bev=.003,wob=0,cuts=0,tint=.9) for i in range(3)]; mesh("Bread",M,"Bread",70)
M = Mesh(97); M.plate([(0,0),(.16,0),(.16,.07),(0,.07)],.09,bev=.006,tint=.7); mesh("Cheese",M,"Wax")
M = Mesh(98); M.lathe([(.026,0),(.026,.095),(.020,.102),(.0,.098)],10,tint=.6); M.rod([(.024,0,.09),(.028,0,.06),(.026,0,.045)],[.006,.008,.004],6); mesh("Candle",M,"Wax",60)
M = Mesh(99); M.lathe([(.055,0),(.060,.006),(.058,.014),(.022,.018),(.020,.030),(.034,.034),(.036,.052),(.028,.052),(.027,.038),(0,.038)],14); mesh("Candle_Holder",M,"Brass",50)
def candle(at, on, h=1., holder=True, folder="Props/Candles"):
    x, y, z = at
    if holder: on = put("Candle_Holder",at,0,on,folder); z += .036
    c = put("Candle",(x,y,z),rnd.uniform(0,360),on,folder,scale=(1,1,h)); put("Flame",(x,y,z+.093*h),rnd.uniform(0,90),c,folder,scale=(.038,.038,.075),tag="candle",label=f"FX_Candle_{sum(p['tag'] == 'candle' for p in PUT)+1:02d}")
# kegs on a cradle
M = Mesh(100); prof = [(.205,-.30),(.225,-.295),(.262,-.15),(.274,0),(.262,.15),(.225,.295),(.205,.30),(.195,.282),(0,.282)]; prof = [(0,-.282),(.195,-.282)]+prof; M.lathe(prof,16,rot=X90,tint=.5,staves=.22,smooth=False); mesh("Keg_Body",M,"Oak")
M = Mesh(101); [M.lathe([(r0,z-.022),(r0+.010,z-.020),(r1+.010,z+.020),(r1,z+.022)],16,rot=X90,smooth=False) for z, r0, r1 in ((-.235,.240,.252),(-.10,.267,.271),(.10,.271,.267),(.235,.252,.240))]; mesh("Keg_Hoops",M,"Iron")
M = Mesh(102); M.rod([(0,-.28,-.10),(0,-.37,-.10)],.013,8); M.rod([(0,-.36,-.10),(0,-.365,-.145)],[.012,.010],8); M.rod([(0,-.335,-.10),(0,-.335,-.055)],.006,6); M.rod([(-.032,-.335,-.050),(.032,-.335,-.050)],.008,6); mesh("Keg_Tap",M,"Brass")
M = Mesh(103); [M.board((1.30,.12,.12),(0,y,.42),bev=.014,wob=.003,tint=.5) for y in (-.17,.17)]; [M.board((.42,.12,.12),(x,y,.21),Y90,bev=.014,wob=.002,cuts=0,tint=.4) for x in (-.56,.56) for y in (-.17,.17)]; [M.board((.34,.09,.10),(x,0,.14),Z90,bev=.010,wob=.002,cuts=0) for x in (-.56,.56)]; [M.board((.10,.46,.075),(x,0,.505),bev=.010,wob=.002,cuts=0,tint=.6) for x in (-.56,-.06,.06,.56)]; mesh("Keg_Cradle",M,"Beam")
KC = put("Keg_Cradle",(4.56,-2.62,0),-90,"floor","Bar/Kegs")
for i, y in enumerate((-.31,.31)): k = put("Keg_Body",(4.56,-2.62+y,.741),-90,KC,"Bar/Kegs"); put("Keg_Hoops",(4.56,-2.62+y,.741),-90,k,"Bar/Kegs"); put("Keg_Tap",(4.56,-2.62+y,.741),-90,k,"Bar/Kegs")
k = put("Keg_Body",(4.56,-2.62,1.182),-90,"SM_Keg_Body_01","Bar/Kegs"); put("Keg_Hoops",(4.56,-2.62,1.182),-90,k,"Bar/Kegs"); put("Keg_Tap",(4.56,-2.62,1.182),-90,k,"Bar/Kegs")
# ================================================================ furniture
M = Mesh(110); M.lathe([(.165,.66),(.185,.668),(.187,.700),(.175,.712),(0,.712)],14,smooth=False,grain="x"); mesh("Bar_Stool_Seat",M,"Leather",50)
M = Mesh(111); M.lathe([(.15,.625),(.170,.632),(.170,.664),(0,.664)],12,smooth=False,tint=.6); legs = [(math.cos(a),math.sin(a)) for a in (.785,2.356,3.927,5.498)]; [M.rod([(c*.205,s*.205,0),(c*.115,s*.115,.64)],[.020,.026],7,.5,False) for c, s in legs]; ring = [(c*.180,s*.180,.18) for c, s in legs]; [M.rod([ring[i],ring[(i+1)%4]],.013,6) for i in range(4)]; ring = [(c*.155,s*.155,.36) for c, s in legs]; [M.rod([ring[i],ring[(i+1)%4]],.012,6) for i in (0,2)]; mesh("Bar_Stool_Legs",M,"Oak")
for x, y in ((2.36,-1.75),(2.32,-.95),(2.38,1.35)): l = put("Bar_Stool_Legs",(x,y,0),rnd.uniform(0,90),"floor","Furniture"); put("Bar_Stool_Seat",(x,y,0),0,l,"Furniture")
M = Mesh(112); n = 7; w = 1.24/n
for i in range(n):                                         # planks sawn to a circle
    y0, y1 = -.62+w*i+.004, -.62+w*(i+1)-.004; q = np.linspace(max(y0,-.612),min(y1,.612),6); X_ = [math.sqrt(max(.62**2-a*a,.004)) for a in q]; M.plate([(x,a) for x, a in zip(X_,q)]+[(-x,a) for x, a in zip(X_[::-1],q[::-1])],.055,(0,0,.745),R("X",90),bev=.009,tint=M.rnd.uniform(.3,.7))
mesh("Round_Table_Top",M,"Oak")
M = Mesh(113); M.lathe([(.11,.08),(.13,.12),(.075,.20),(.062,.36),(.085,.50),(.13,.62),(.15,.66),(0,.66)],10,smooth=False,staves=.1); [M.board((1.0,.10,.09),(0,0,.045+.0),R("Z",45+90*i),bev=.016,wob=.003,cuts=1,tint=.45) for i in range(2)]; [M.board((.98,.09,.07),(0,0,.690),R("Z",90*i),bev=.012,wob=.002,cuts=1,tint=.5) for i in range(2)]; mesh("Round_Table_Base",M,"Beam")
M = Mesh(114); [M.board((1.36,.205,.055),(0,-.31+.207*i,.745),bev=.011,wob=.003) for i in range(4)]; mesh("Long_Table_Top",M,"Pale")
M = Mesh(115); [M.board((.70,.11,.11),(sx*.52,sy*.24,.36),R("Y",90-sx*5),bev=.013,wob=.003,cuts=0,tint=.5) for sx in (-1,1) for sy in (-1,1)]; [M.board((.70,.09,.09),(sx*.50,0,.680),Z90,bev=.012,wob=.002,cuts=0) for sx in (-1,1)]; [M.board((.44,.07,.09),(sx*.555,0,.16),Z90,bev=.010,wob=.002,cuts=0) for sx in (-1,1)]; M.board((1.10,.07,.09),(0,0,.16),bev=.012,wob=.003,tint=.6); mesh("Long_Table_Base",M,"Oak")
M = Mesh(116); M.lathe([(.165,.405),(.18,.412),(.18,.440),(.17,.448),(0,.448)],12,smooth=False,grain="x"); [M.rod([(math.cos(a)*.165,math.sin(a)*.165,0),(math.cos(a)*.10,math.sin(a)*.10,.415)],[.018,.024],7,.4,False) for a in (.5,2.6,4.7)]; q = [(math.cos(a)*.143,math.sin(a)*.143,.14) for a in (.5,2.6,4.7)]; [M.rod([q[i],q[(i+1)%3]],.010,6) for i in range(3)]; mesh("Stool",M,"Oak",50)
TA = (-2.15,-1.95); ta = put("Round_Table_Base",(*TA,0),12,"floor","Furniture"); tt = put("Round_Table_Top",(*TA,0),12,ta,"Furniture"); [put("Stool",(TA[0]+.88*math.cos(a),TA[1]+.88*math.sin(a),0),rnd.uniform(0,90),"floor","Furniture") for a in (.4,2.3,4.1)]
TB = (1.0,-2.0); tb = put("Long_Table_Base",(*TB,-.007),0,"floor","Furniture"); tc = put("Long_Table_Top",(*TB,0),0,tb,"Furniture"); put("Stool",(TB[0]-1.02,TB[1]+.25,0),20,"floor","Furniture"); put("Stool",(TB[0]+.35,TB[1]+.78,0),50,"floor","Furniture")
M = Mesh(117); [M.board((1.70,.165,.05),(0,-.085+.168*i,.44),bev=.010,wob=.002) for i in range(2)]; [M.board((.10,.34,.42),(x,0,.21),bev=.014,wob=.002,cuts=0,tint=.4) for x in (-.68,.68)]; M.board((1.30,.05,.10),(0,0,.33),bev=.010,wob=.002); mesh("Bench",M,"Oak"); put("Bench",(0,-3.60,0),0,"floor","Furniture")
M = Mesh(118); [M.board((1.42,.05,.215),(0,.20,.64+.222*i),bev=.011,wob=.003) for i in range(3)]; [M.board((1.36,.07,.46),(x,.20,.70),Y90 if False else None,bev=.014) for x in ()]; [M.board((1.30,.08,.09),(x,.20,.65),Y90,bev=.014,wob=.003,tint=.4) for x in (-.72,.72)]; [M.board((.62,.08,.09),(x,-.22,.31),Y90,bev=.014,wob=.002,cuts=0,tint=.4) for x in (-.72,.72)]; [M.board((.54,.11,.055),(x,-.02,.635),Z90,bev=.013,wob=.002,cuts=0,tint=.6) for x in (-.72,.72)]; [M.board((1.40,.15,.045),(0,-.20+.153*i,.40),bev=.009,wob=.002) for i in range(3)]; M.board((1.40,.045,.12),(0,-.25,.33),bev=.010,wob=.002); mesh("Settle",M,"Oak")
M = Mesh(119); M.lathe([(.0,0),(.20,.0),(.245,.03),(.25,.07),(.21,.105),(0,.12)],4,rot=R("Z",45),smooth=False,grain="x"); mesh("Cushion",M,"Red_Cloth",30)
se = put("Settle",(-1.95,2.35,0),118,"floor","Furniture"); c, s_ = math.cos(math.radians(118)), math.sin(math.radians(118)); [put("Cushion",(-1.95+u*c+.03*s_,2.35+u*s_-.03*c,.4225),118,se,"Furniture") for u in (-.32,.34)]
M = Mesh(120); M.board((2.2,1.46,.014),(0,0,.007),bev=.003,wob=0,cuts=0); [setattr(M,"_",None)]; mesh("Rug",M,"@Rug"); me = LIB["SM_Rug"][0]; [me.uv_layers[0].data[l].uv.__setitem__(slice(None),(me.vertices[me.loops[l].vertex_index].co.x/2.2+.5,me.vertices[me.loops[l].vertex_index].co.y/1.46+.5)) for l in range(len(me.loops))]; put("Rug",(0,1.95,0),4,"floor","Furniture")
# ---------------------------------------------------------------- barrels, crates, sacks, firewood
M = Mesh(130); M.lathe([(.0,.02),(.235,.02),(.245,0),(.262,.004),(.305,.22),(.322,.43),(.305,.64),(.262,.856),(.245,.86),(.238,.835),(0,.835)],16,staves=.22,smooth=False); mesh("Barrel_Body",M,"Oak")
M = Mesh(131); [M.lathe([(a,z-.024),(a+.011,z-.021),(b+.011,z+.021),(b,z+.024)],16,smooth=False) for z, a, b in ((.075,.274,.284),(.26,.309,.315),(.60,.315,.309),(.785,.284,.274))]; mesh("Barrel_Hoops",M,"Iron")
for x, y in ((-4.52,1.90),(-4.50,2.60),(-2.50,3.50),(4.52,1.86)): b = put("Barrel_Body",(x,y,0),rnd.uniform(0,90),"floor","Props/Barrels"); put("Barrel_Hoops",(x,y,0),0,b,"Props/Barrels")
M = Mesh(132); s2 = .56; [M.board((s2,.115,.028),(0,-.225+.1125*i if False else -s2/2+.0575+.1112*i,z),bev=.006,wob=.0015,cuts=0) for i in range(5) for z in (.014,.526)]; [M.board((s2-.03,.024,.115),(0,sy*(s2/2-.014),.030+.0575+.1*i*1.0+.0*i),bev=.006,wob=.0015,cuts=0) for sy in (-1,1) for i in range(5)]; [M.board((s2-.06,.024,.115),(sx*(s2/2-.014),0,.030+.0575+.1*i),Z90,bev=.006,wob=.0015,cuts=0) for sx in (-1,1) for i in range(5)]; [M.board((.54,.055,.055),(sx*(s2/2+.0),sy*(s2/2+.0),.27),Y90,bev=.010,wob=.001,cuts=0,tint=.35) for sx in (-1,1) for sy in (-1,1)]; mesh("Crate",M,"Pale")
c1 = put("Crate",(-4.42,-3.42,0),4,"floor","Props/Crates"); put("Crate",(-3.72,-3.46,0),-9,"floor","Props/Crates"); put("Crate",(-4.40,-3.40,.545),16,c1,"Props/Crates",scale=.8)
M = Mesh(133); M.lathe([(.0,.0),(.17,.0),(.215,.05),(.225,.17),(.19,.30),(.10,.375),(.055,.395),(.085,.44),(.095,.455),(.05,.45),(0,.44)],12,squash=.86); mesh("Sack",M,"Sack",70); put("Sack",(-3.72,-2.86,0),20,"floor","Props/Crates"); put("Sack",(4.62,2.45,0),80,"floor","Props/Crates")
M = Mesh(134); q = random.Random(3)
for r_, n in ((0,5),(1,4),(2,3)):
    for i in range(n): x, z = -.26+.13*i+.065*r_, .068+.113*r_; M.rod([(x,-.21+q.uniform(-.02,.02),z),(x,.21+q.uniform(-.02,.02),z)],[.066,.064],8,q.uniform(.3,.8),False)
mesh("Firewood",M,"Pale"); put("Firewood",(1.62,3.60,0),0,"floor","Fireplace")
# ================================================================ lamps
M = Mesh(140); M.lathe([(.075,0),(.085,.010),(.085,.022),(.060,.030),(0,.030)],6,smooth=False); M.lathe([(.090,.235),(.095,.245),(.060,.285),(.022,.315),(.014,.335),(0,.338)],6,smooth=False); [M.rod([(.072*math.cos(a),.072*math.sin(a),.02),(.080*math.cos(a),.080*math.sin(a),.24)],.0065,5) for a in np.arange(6)*math.pi/3]; M.rod([(.022*math.cos(a),0,.352+.022*math.sin(a)) for a in np.arange(10)*2*math.pi/10],.005,5,loop=True); mesh("Lantern_Frame",M,"Iron")
M = Mesh(141); M.lathe([(.058,.030),(.068,.236),(0,.236)],6,smooth=False); mesh("Lantern_Glass",M,"@Lamp")
M = Mesh(142); M.board((.24,.05,.07),(0,-.022,.0),Y90,bev=.010,wob=.001,cuts=0); mesh("Lantern_Plate",M,"Oak"); M = Mesh(143); M.rod([(0,-.04,.05),(0,-.14,.085),(0,-.22,.075),(0,-.245,.045),(0,-.225,.030)],.009,6); M.rod([(0,-.04,-.05),(0,-.12,.02),(0,-.17,.082)],.007,6); mesh("Lantern_Arm",M,"Iron")
LAMPS = []
def lantern(at, yaw, on, folder="Lights/Lanterns"):
    x, y, z = at; a = math.radians(yaw); f = lambda d, h: (x+d*math.sin(a),y-d*math.cos(a),z+h); p = put("Lantern_Plate",at,yaw,on,folder); r = put("Lantern_Arm",at,yaw,p,folder); q = f(.228,.030-.374); l = put("Lantern_Frame",q,yaw,r,folder); put("Lantern_Glass",q,yaw,l,folder); LAMPS.append(dict(kind="lantern",at=[q[0],q[1],q[2]+.14]))
for x, y, yaw in ((-3,3.74,0),(3,3.74,0),(-1,-3.74,180),(-4.74,.80,90)): lantern((x,y,2.12),yaw,"SM_Tavern_Post_01")
M = Mesh(144); M.rod([(.80*math.cos(a),.80*math.sin(a),0) for a in np.arange(24)*2*math.pi/24],.001,4,loop=True); M = Mesh(144); n = 12; [M.board((.44,.10,.085),(.80*math.cos(a),.80*math.sin(a),0),R("Z",math.degrees(a)+90),bev=.012,wob=.002,cuts=0) for a in np.arange(n)*2*math.pi/n]; [M.board((1.56,.075,.065),(0,0,0),R("Z",45+90*i),bev=.010,wob=.002,cuts=1,tint=.45) for i in range(2)]; M.lathe([(.11,-.06),(.13,-.045),(.13,.05),(.09,.075),(0,.075)],10,smooth=False,tint=.6); mesh("Chandelier_Wheel",M,"Oak")
def chain(M, a, b, r=.020, w=.0045):
    a, b = Vector(a), Vector(b); L = (b-a).length; n = max(2,round(L/(r*2.6))); d = (b-a)/n; u = d.normalized(); x = u.cross(Vector((0,0,1)) if abs(u.z) < .9 else Vector((1,0,0))).normalized(); y = u.cross(x); h = d.length/2+w*1.1
    for i in range(n): c = a+d*(i+.5); s = x if i%2 else y; M.rod([tuple(c+u*h*math.sin(q)+s*r*.62*math.cos(q)) for q in np.arange(8)*2*math.pi/8],w,5,loop=True)
CZ = 2.42; M = Mesh(145); [chain(M,(.74*math.cos(a),.74*math.sin(a),.04),(.03*math.cos(a),.03*math.sin(a),.56)) for a in (.785,2.356,3.927,5.498)]; chain(M,(0,0,.56),(0,0,3.50-CZ)); mesh("Chandelier_Chain",M,"Iron")
M = Mesh(146); [M.lathe([(.05,.040),(.055,.046),(.055,.056),(.030,.060),(0,.060)],10,(.80*math.cos(a),.80*math.sin(a),0)) for a in np.arange(8)*2*math.pi/8+.39]; mesh("Chandelier_Cups",M,"Brass",50)
ch = put("Chandelier_Chain",(-1,0,CZ),0,"SM_Tavern_Tie_Beam_03","Lights/Chandelier"); wh = put("Chandelier_Wheel",(-1,0,CZ),0,ch,"Lights/Chandelier"); cu = put("Chandelier_Cups",(-1,0,CZ),0,wh,"Lights/Chandelier"); [candle((-1+.80*math.cos(a),.80*math.sin(a),CZ+.058),cu,rnd.uniform(.75,1.15),False,"Lights/Chandelier") for a in np.arange(8)*2*math.pi/8+.39]; LAMPS.append(dict(kind="chandelier",at=[-1,0,CZ+.28]))
# crystal lamps over the bar, the cool light against the warm room
M = Mesh(147); [M.lathe([(.0,-.02),(r,.03),(r*.82,h*.72),(0,h)],5,(x,y,.0),R("X",tx)@R("Y",ty),smooth=False,tint=t) for r, h, x, y, tx, ty, t in ((.045,.26,0,0,0,0,.6),(.030,.18,.036,.01,-4,16,.4),(.028,.16,-.034,.012,-6,-18,.7),(.024,.14,.0,-.036,18,0,.5))]; mesh("Crystal",M,"@Crystal",20)
M = Mesh(148); M.lathe([(.0,-.05),(.05,-.045),(.085,-.015),(.090,.02),(.080,.024),(.070,.0),(0,-.005)],10,smooth=False); [M.rod([(.082*math.cos(a),.082*math.sin(a),.015),(.070*math.cos(a),.070*math.sin(a),.20),(.0,.0,.335)],.005,5) for a in (.5,2.6,4.7)]; M.lathe([(.016,.325),(.020,.335),(.012,.35),(0,.352)],8); mesh("Crystal_Holder",M,"Brass",50)
M = Mesh(149); chain(M,(0,0,.345),(0,0,3.50-2.02),.017,.004); mesh("Crystal_Chain",M,"Iron")
for y in (-1.45,1.15): c = put("Crystal_Chain",(3,y,2.02),0,"SM_Tavern_Tie_Beam_05","Lights/Crystals"); h = put("Crystal_Holder",(3,y,2.02),0,c,"Lights/Crystals"); put("Crystal",(3,y,2.02),rnd.uniform(0,90),h,"Lights/Crystals"); LAMPS.append(dict(kind="crystal",at=[3,y,2.12]))
# ================================================================ sign, banners, notice board, map
M = Mesh(150); M.plate([(-.66,-.26),(.66,-.26),(.70,0),(.66,.26),(-.66,.26),(-.70,0)],.05,bev=.010,uv=(-.70,-.29,1.40,.58)); mesh("Sign_Board",M,"@Sign"); M = Mesh(151); [chain(M,(x,0,.235),(x,0,3.50-2.80),.018,.0042) for x in (-.52,.52)]; mesh("Sign_Chains",M,"Iron")
c = put("Sign_Chains",(3,-.15,2.80),-90,"SM_Tavern_Tie_Beam_05","Bar"); put("Sign_Board",(3,-.15,2.80),-90,c,"Bar")
M = Mesh(152); n = 9; V = lambda x: .012*math.sin(x*9); pts = [(-.36,0),(.36,0),(.36,-1.25),(0,-1.52),(-.36,-1.25)]; M.plate(pts,.012,(0,0,0),uv=(-.36,-1.52,.72,1.52)); mesh("Banner",M,"@Banner"); M = Mesh(153); M.rod([(-.42,0,.012),(.42,0,.012)],.014,8); [M.lathe([(.0,-.02),(.024,-.01),(.024,.012),(0,.026)],8,(x,0,.012),R("Y",90*s)) for x, s in ((-.42,-1),(.42,1))]; [M.rod([(x,.09,.05),(x,0,.040),(x,-.012,.012)],.007,6) for x in (-.30,.30)]; mesh("Banner_Rod",M,"Brass")
for x in (-2,2.0): r_ = put("Banner_Rod",(x,3.915,2.96),0,"wall","Decor"); put("Banner",(x,3.915,2.96),0,r_,"Decor")
M = Mesh(154); [M.board((1.16,.025,.235),(0,-.02,-.235+.238*i),bev=.007,wob=.002,cuts=1) for i in range(3)]; [M.board((1.28,.06,.075),(0,-.035,z),bev=.012,wob=.002,cuts=1,tint=.35) for z in (-.375,.375)]; [M.board((.76,.06,.075),(x,-.036,0),Y90,bev=.012,wob=.002,cuts=0,tint=.4) for x in (-.60,.60)]; mesh("Notice_Board",M,"Oak")
nb = put("Notice_Board",(-5,-2.35,1.62),90,"wall","Decor")
for i in range(4): M = Mesh(155+i); M.plate([(-.10,-.13),(.10,-.13),(.10,.13),(-.10,.13)],.003,uv=(-.10-.20*(i%2),-.13-.26*(1-i//2),.40,.52)); mesh(f"Notice_{'ABCD'[i]}",M,"@Notes")
M = Mesh(160); M.lathe([(.009,0),(.009,.004),(0,.007)],8,rot=X90); mesh("Pin",M,"Brass")
for k, (u, z, t) in zip("ABCDA",((-.38,.12,4),(-.12,.10,-5),(.14,.14,3),(.40,.08,-3),(-.24,-.20,-8))): n = put(f"Notice_{k}",(-5+.0345,-2.35+u,1.62+z),90,nb,"Decor",pitch=t); put("Pin",(-5+.036,-2.35+u,1.62+z+.10),90,n,"Decor")
M = Mesh(161); M.board((.52,.39,.003),(0,0,.0015),bev=.0005,wob=0,cuts=0); mesh("Map",M,"@Map"); me = LIB["SM_Map"][0]; [me.uv_layers[0].data[l].uv.__setitem__(slice(None),(me.vertices[me.loops[l].vertex_index].co.x/.52+.5,me.vertices[me.loops[l].vertex_index].co.y/.39+.5)) for l in range(len(me.loops))]
TOP = .7735; put("Map",(TB[0]-.05,TB[1]+.02,TOP),176,tc,"Props/Tableware"); candle((TB[0]+.44,TB[1]-.20,TOP),tc); mug((TB[0]-.46,TB[1]-.20,TOP),tc)
M = Mesh(162); M.rod([(-.24,0,.022),(.24,0,.022)],.022,10); mesh("Scroll",M,"Wax"); put("Scroll",(TB[0]+.18,TB[1]+.29,TOP),14,tc,"Props/Tableware")
candle((TA[0]+.02,TA[1]+.05,TOP),tt); mug((TA[0]+.33,TA[1]+.16,TOP),tt); mug((TA[0]-.30,TA[1]+.24,TOP),tt); mug((TA[0]-.05,TA[1]-.40,TOP),tt,False); p = put("Plate",(TA[0]+.22,TA[1]-.24,TOP),0,tt,"Props/Tableware"); put("Bread",(TA[0]+.22,TA[1]-.24,TOP+.0135),30,p,"Props/Tableware"); p = put("Plate",(TA[0]-.34,TA[1]-.12,TOP),0,tt,"Props/Tableware"); put("Cheese",(TA[0]-.40,TA[1]-.10,TOP+.0135),-20,p,"Props/Tableware")
BZ = 1.0375; mug((BX-.20,BY-1.05,BZ),BT); mug((BX-.24,BY+.72,BZ),BT); mug((BX+.10,BY+1.62,BZ),BT,False); mug((BX+.12,BY+1.76,BZ),BT,False); bottle("B",(BX+.02,BY-1.78,BZ),BT); bottle("A",(BX+.14,BY-1.66,BZ),BT); candle((BX+.10,BY-.35,BZ),BT); candle((BX+.06,BY+1.98,BZ),BT)
candle((-.85,3.27,1.666),MT); candle((.92,3.27,1.666),MT,.8); bottle("D",(.70,3.29,1.666),MT,"Fireplace"); mug((-.60,3.26,1.666),MT,False)
M = Mesh(163); M.lathe([(.0,0),(.10,0),(.115,.02),(.15,.17),(.165,.18),(.165,.215),(.145,.215),(.135,.19),(0,.19)],12,smooth=False,staves=.08); mesh("Pot",M,"Clay",40); M = Mesh(164); M.lathe([(.125,.185),(.136,.195),(.08,.212),(0,.216)],10); mesh("Pot_Soil",M,"Soil",60)
SH = ((0,0,.30,.085,0),(.055,.02,.20,.060,14),(-.05,.03,.24,.066,-10),(.0,-.055,.15,.048,4),(-.045,-.035,.12,.038,-16)); M = Mesh(165); [M.rod([(x,y,.19),(x+h*.12*math.sin(math.radians(t)),y,.19+h*.5),(x+h*math.sin(math.radians(t)),y,.19+h)],[r*.24,r*.18,r*.15],8) for x, y, h, r, t in SH]; mesh("Shroom_Stems",M,"Stem",70); M = Mesh(166); [M.lathe([(0,-.004),(r*.9,-.010),(r,.006),(r*.86,r*.42),(r*.46,r*.72),(0,r*.80)],12,(x+h*math.sin(math.radians(t)),y,.19+h),R("Y",t)) for x, y, h, r, t in SH]; mesh("Shroom_Caps",M,"@Shroom",60)
for at, s, on in (((2.30,-3.79,1.03),.62,"SM_Tavern_Window_Frame_02"),((-1.70,-3.79,1.03),.55,"SM_Tavern_Window_Frame_01"),((4.40,-3.52,0),1.5,"floor")): p = put("Pot",at,rnd.uniform(0,360),on,"Decor/Plants",scale=s); put("Pot_Soil",at,0,p,"Decor/Plants",scale=s); y = rnd.uniform(0,360); q = put("Shroom_Stems",at,y,p,"Decor/Plants",scale=s); put("Shroom_Caps",at,y,q,"Decor/Plants",scale=s); LAMPS.append(dict(kind="shroom",at=[at[0],at[1]+(.12 if at[2] > .5 else .25),at[2]+.45*s],size=s))
LAMPS.append(dict(kind="fire",at=[0,3.40,.52])); LAMPS.append(dict(kind="moon",at=[4.55,0,4.2]))
# ================================================================ moonbeams: a few glowing sheets from each window to the floor
def beam(name, dx=.24/.80, dz=-.50/.80, L=3.6):
    me = bpy.data.meshes.new("SM_"+name); V, F, U = [], [], []; x0, x1, z0, z1 = -.50, .50, 1.06, 2.50
    ends = lambda z: min(L,(z-.01)/-dz)                       # down to the floor and not into the cellar
    for i in range(7): x = x0+(x1-x0)*(i+.5)/7; b = len(V); l0, l1 = ends(z0), ends(z1); V += [(x,.10,z0),(x+dx*l0,.10+l0,z0+dz*l0),(x+dx*l1,.10+l1,z1+dz*l1),(x,.10,z1)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(l0/L,0),(l1/L,1),(0,1)]
    for z in np.linspace(z0+.12,z1-.12,5): b = len(V); l = ends(z); V += [(x0,.10,z),(x1,.10,z),(x1+dx*l,.10+l,z+dz*l),(x0+dx*l,.10+l,z+dz*l)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(0,1),(l/L,1),(l/L,0)]
    me.from_pydata(V,[],F); me.uv_layers.new(name="UV0").data.foreach_set("uv",np.array(U,np.float32).ravel()); LIB["SM_"+name] = (me,"@Beam")
beam("Moonbeam"); [put("Moonbeam",(x,-4,0),0,"wall","Lights/Moonbeams",label=f"FX_Moonbeam_{i+1:02d}") for i, x in enumerate((-2,2))]
# ================================================================ outside: hills in the haze
def hills(name, r, h0, h1, seed, n=72):
    q = random.Random(seed); ph = [q.uniform(0,6.28) for _ in range(5)]; me = bpy.data.meshes.new("SM_"+name); V, F = [], []
    for i in range(n): a = 2*math.pi*i/n; h = h0+(h1-h0)*(.5+.5*(.5*math.sin(3*a+ph[0])+.3*math.sin(7*a+ph[1])+.2*math.sin(13*a+ph[2]))); V += [(r*math.cos(a),r*math.sin(a),-6),((r+4)*math.cos(a),(r+4)*math.sin(a),h)]
    F = [(2*i,2*i+1,2*((i+1)%n)+1,2*((i+1)%n)) for i in range(n)]; me.from_pydata(V,[],F); me.uv_layers.new(name="UV0"); LIB["SM_"+name] = (me,"@"+name.split("_",1)[1])
hills("Outside_Hills_Near",34,-1.8,.9,3); hills("Outside_Hills_Far",70,.6,4.6,8); put("Outside_Hills_Near",(0,0,0),0,"ground","Outside"); put("Outside_Hills_Far",(0,0,0),0,"ground","Outside")
M = Mesh(170); [M.board((x1-x0,y1-y0,.08),((x0+x1)/2,(y0+y1)/2,-.46),bev=.0001,wob=0,cuts=0) for x0, x1, y0, y1 in ((-40,-5.28,-40,40),(7.88,40,-40,40),(-5.28,7.88,-40,-4.28),(-5.28,7.88,11.08,40),(5.28,7.88,-4.28,4.02))]; mesh("Outside_Ground",M,"@Hills_Near"); put("Outside_Ground",(0,0,0),0,"ground","Outside")
# ================================================================ the wing, the rooms upstairs and the cellar
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"tavern_wing.py"),encoding="utf-8").read(),"tavern_wing.py","exec"))
# ================================================================ put it together
SPECIAL = {"@Window":("9fd0ff",.6),"@Moon":(None,1.6),"@Flame":("ffb040",9),"@Lamp":("ffc56a",6),"@Crystal":("49e6e0",5),"@Shroom":("4fe0cc",1.6),"@Beam":("9dbdff",.05),"@Hills_Near":("1d2f45",.8),"@Hills_Far":("39537a",.8),"@Water":("2fa79c",.5),"@Steam":("9fd8d0",.03),"@Ember":("ff6a20",6),"@Mirror":("8fa0b8",.3),"@Ramp":("ff00ff",.0)}
TEX = os.path.join(out,"tex"); lin = lambda h: tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def material(k):
    n = "M_World_"+k.strip("@"); m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); o = N.new("ShaderNodeOutputMaterial")
    def img(f, data=False): i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(TEX,f),check_existing=True); i.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; return i
    if k in SPECIAL:
        c, p = SPECIAL[k]; e = N.new("ShaderNodeEmission"); e.inputs[1].default_value = p
        if c: e.inputs[0].default_value = lin(c)
        else: L(img("T_World_Moon_Glass.png").outputs[0],e.inputs[0])
        if k in ("@Window","@Steam","@Beam","@Ramp"): e2 = N.new("ShaderNodeBsdfTransparent"); L(e2.outputs[0],o.inputs[0])
        else: L(e.outputs[0],o.inputs[0])
        return m
    b = N.new("ShaderNodeBsdfPrincipled"); L(b.outputs[0],o.inputs[0]); v = N.new("ShaderNodeVertexColor"); v.layer_name = "Col"; sp = N.new("ShaderNodeSeparateColor"); L(v.outputs[0],sp.inputs[0])
    if k[1:] in PICTURES: L(img(f"T_World_{k[1:]}.png").outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value = PICTURES[k[1:]]; return m
    tx, dk, lt, ed, ro, me_ = MATS[k]; s2 = N.new("ShaderNodeSeparateColor"); L(img(f"T_World_{tx}.png",True).outputs[0],s2.inputs[0]); mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value, mx.inputs[7].default_value = lin(dk), lin(lt); ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .7; ad.inputs[2].default_value = -.2; L(sp.outputs[0],ad.inputs[0]); a2 = N.new("ShaderNodeMath"); L(ad.outputs[0],a2.inputs[0]); L(s2.outputs[0],a2.inputs[1]); a2.use_clamp = True; L(a2.outputs[0],mx.inputs[0])
    m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs[7].default_value = lin(ed); g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = .75; L(sp.outputs[1],g.inputs[0]); L(g.outputs[0],m2.inputs[0]); L(mx.outputs[2],m2.inputs[6]); m3 = N.new("ShaderNodeMix"); m3.data_type = "RGBA"; m3.blend_type = "MULTIPLY"; m3.inputs[0].default_value = 1; L(m2.outputs[2],m3.inputs[6]); L(sp.outputs[2],m3.inputs[7]); L(m3.outputs[2],b.inputs["Base Color"]); b.inputs["Roughness"].default_value = ro; b.inputs["Metallic"].default_value = me_; return m
LIB.pop("SM_Banner_x",None); COL = {}; OBS = {}
for p in PUT:
    me, mat = LIB[p["mesh"]]
    if not me.materials: me.materials.append(material(mat))
    o = bpy.data.objects.new(p["label"],me); S_ = Matrix.Diagonal((*p["scale"],1)); o.matrix_world = Matrix.Translation(p["at"])@(R("Z",p["yaw"])@R("Y",p["pitch"])@R("X",p["roll"])).to_4x4()@S_; o["support"] = p["on"]; f = p["folder"].split("/")[0]
    if f not in COL: COL[f] = bpy.data.collections.new(f); sc.collection.children.link(COL[f])
    COL[f].objects.link(o); OBS[p["label"]] = o
bpy.context.view_layer.update()
# ---------------------------------------------------------------- does every piece touch what holds it up
def world(o): V = [o.matrix_world@v.co for v in o.data.vertices]; return V, [tuple(f.vertices) for f in o.data.polygons]
W_ = {}; tree = lambda l: W_.setdefault(l,BVHTree.FromPolygons(*world(OBS[l]))); bad = []; floors = [l for l in OBS if "_Floor_" in l or "Rug" in l or "Hearth" in l or "Runner" in l]; walls = [l for l in OBS if "_Wall_" in l or "_Gable" in l or "Tavern_Post" in l or "Fireplace_Stone" in l]
def gap(l, hold):
    a = tree(l); V = world(OBS[l])[0]; best = 9.
    for h in hold:
        if h == l: continue
        t = tree(h)
        if a.overlap(t): return 0.
        for v in V: d = t.find_nearest(v,.5)[3]; best = min(best,d if d is not None else 9.)
        for v in world(OBS[h])[0]: d = a.find_nearest(v,.05)[3]; best = min(best,d if d is not None else 9.)
    return best
for p in PUT:
    if p["on"] == "ground" or p["mesh"] in ("SM_Flame","SM_Cave_Steam"): continue
    if p["on"] not in ("floor","wall","ceiling") and p["on"] not in OBS: bad.append((p["label"],"unknown support",p["on"])); continue
    hold = floors if p["on"] == "floor" else walls if p["on"] == "wall" else [p["on"]]
    if p["on"] in ("SM_Tavern_Post_01",): hold = [l for l in OBS if "Tavern_Post" in l]
    if "Beam_0" in p["on"] or "King_Post" in p["on"]: hold = [l for l in OBS if l.startswith(p["on"][:-3])]
    if "Joist" in p["mesh"]: hold = floors
    g = gap(p["label"],hold); g > .006 and bad.append((p["label"],p["on"],"gap %.1f mm" % (g*1000)))
    if "Room" not in p["folder"] and "Outside" not in p["folder"] and "Moonbeam" not in p["mesh"]: y_ = p["at"]; z = min(v.z for v in world(OBS[p["label"]])[0])-(3.2 if y_[2] > 3.1 else -3.2 if y_[2] < -.2 else 0); z < -.008 and "Cave" not in p["mesh"] and "Cave" not in p["folder"] and not (p["folder"].startswith("Wing") or p["folder"].startswith("Cellar/Walls")) and bad.append((p["label"],"under the floor","%.1f mm" % (z*1000)))
print(len(LIB),"meshes",len(PUT),"placed",sum(len(LIB[p["mesh"]][0].polygons) for p in PUT),"faces; open edges:",OPEN); print("NOT HELD UP:",len(bad),*bad[:40],sep="\n  ")
# ---------------------------------------------------------------- lights for the preview, files
for i, l in enumerate(LAMPS):
    k = l["kind"]; c, p, r = {"fire":("ff8a3c",90,.12),"chandelier":("ffc27a",80,.35),"lantern":("ffb765",22,.05),"crystal":("58ece6",16,.05),"shroom":("4fe0cc",3,.08),"moon":("86a6ff",20,.4),"hang":("ffc489",45,.08),"sconce":("ffb765",16,.05),"hearth":("ff8a3c",60,.12),"stove":("ff6a20",10,.1),"pit":("ffd2a0",80,.3),"cave":("45e0e0",22,.1)}[k]; q = bpy.data.lights.new(f"L_{k}_{i:02d}","POINT"); q.color = lin(c)[:3]; q.energy = p; q.shadow_soft_size = r; o = bpy.data.objects.new(q.name,q); o.location = l["at"]; sc.collection.objects.link(o)
q = bpy.data.lights.new("L_Moonlight","SUN"); q.color = lin("9ab8ff")[:3]; q.energy = 3.; q.angle = .02; o = bpy.data.objects.new(q.name,q); o.rotation_euler = Vector((.22,.80,-.56)).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o); w = bpy.data.worlds.new("W_Night"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = lin("2a3f74"); w.node_tree.nodes["Background"].inputs[1].default_value = .6
json.dump(dict(put=PUT,lamps=LAMPS,mesh={k:m for k, (_, m) in LIB.items()},mats=MATS,pictures=PICTURES),open(os.path.join(out,"Tavern_Layout.json"),"w"),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"Tavern.blend"),check_existing=False)
if "shots" in sys.argv:
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = 800, 450; cam = bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    for i, (a, b, l) in enumerate((((-4.5,-.6,1.72),(2.5,.4,1.5),18),((-3.2,-3.3,1.7),(1.2,3.3,1.3),19),((1.8,-.3,1.65),(-1.6,-4,1.4),20),((.6,-.3,1.6),(5,.0,1.8),20))):
        cam.location = a; cam.rotation_euler = (Vector(b)-Vector(a)).to_track_quat("-Z","Y").to_euler(); cam.data.lens = l; sc.render.filepath = os.path.join(out,f"shot_{i}.png"); bpy.ops.render.render(write_still=True)
if "fbx" in sys.argv:
    F = os.path.join(out,"fbx"); os.makedirs(F,exist_ok=True); tmp = bpy.data.scenes.new("Export"); bpy.context.window.scene = tmp
    for k, (me, _) in LIB.items():
        o = bpy.data.objects.new("X",me); tmp.collection.objects.link(o); [q.select_set(False) for q in tmp.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=os.path.join(F,k+".fbx"),use_selection=True,object_types={"MESH"},mesh_smooth_type="OFF",colors_type="SRGB",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE"); bpy.data.objects.remove(o)
print("DONE")
