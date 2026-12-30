"""Contact sheet of clothes coming apart: one row per cut, a few moments each. Clothed characters, seen from a normal distance.
python layer_sheet.py <folder with brawler.npz and smith.npz> <out.png> [case,case,...] [moments, such as 0,.2,.6,4]      needs bpy, numpy, scipy, numba"""
import bpy, sys, os, time, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("shared","mouse","brawler","unreal")]
import mouse_blender as mb, brawler_motion as mm, character as C, layer_data as LD, layers as LY, layer_show as LS, cut_look as CL, fall
from mathutils.geometry import delaunay_2d_cdt as cdt; from PIL import Image, ImageDraw
src, out = sys.argv[1:3]; WANT = (sys.argv[3] if len(sys.argv) > 3 else "strap,sleeve,waist,diagonal,thigh,apron_both,pauldron,smith_clothes").split(","); STOPS = [float(q) for q in (sys.argv[4] if len(sys.argv) > 4 else "0,.2,.6,4").split(",")]; RES = (430,560)
def fan(F, eye, p, q): e = np.array(eye,float); p, q = [np.array(F.at(*a) if len(a) == 2 else a,float) for a in (p,q)]; return e, p-e, q-e
def near(F, part, rest, a, b): p = F.at(part,rest); return p+a, p+b
S, A = "Top_Straps", "Apron_Straps"
#    name: who, blade, heavy
CASES = {"strap":("brawler",lambda F: fan(F,(12,-150,125),*near(F,S,(6.6,-8,125),[-4,0,.6],[4,0,-.6])),False),
         "strap_heavy":("brawler",lambda F: fan(F,(12,-150,125),*near(F,S,(6.6,-8,125),[-6,0,6],[22,0,-22])),True),
         "sleeve":("brawler",lambda F: fan(F,(40,-150,115),(20.5,-2,109),(36,-2,122)),True), "waist":("brawler",lambda F: fan(F,(6,-170,95),(-50,0,84),(60,0,88)),True),
         "diagonal":("brawler",lambda F: fan(F,(6,-170,115),(-25,0,82),(30,0,142)),True), "thigh":("brawler",lambda F: fan(F,(-6,-170,60),(-45,0,64),(3,0,56)),True),
         "clothes":("brawler",lambda F: fan(F,(6,-170,115),(-16,-10,130),(24,-10,98)),False), "apron":("smith",lambda F: fan(F,(8,-150,140),*near(F,A,(5.5,-13,143),[-4,0,.6],[4,0,-.6])),False),
         "apron_both":("smith",lambda F: fan(F,(0,-150,140),F.at(A,(-5.5,-13,143))+[-5,0,0],F.at(A,(5.5,-13,143))+[5,0,0]),False),
         "scout_strap":("scout",lambda F: fan(F,(4,-150,130),*near(F,"Harness_D0",(2.,-12,127),[-3,0,3],[3,0,-3])),False), "scout_clothes":("scout",lambda F: fan(F,(6,-170,115),(-14,-10,134),(20,-10,100)),False),
         "scout_cape":("scout",lambda F: fan(F,(4,190,112),(52,20,101),(-52,20,107)),False), "scout_waist":("scout",lambda F: fan(F,(6,-170,100),(-60,0,98),(60,0,101)),True), "pauldron":("smith",lambda F: fan(F,(30,-150,145),(9,-6,144),(20,-6,137)),False),
         "smith_clothes":("smith",lambda F: fan(F,(0,-170,125),(-24,-10,150),(24,-10,90)),False), "smith_belt":("smith",lambda F: fan(F,(0,-170,105),(-2.5,-10,125),(-9,-10,80)),False)}
stay = ((0,0,0),(0,0,0),None); low = lambda c: c.x[:,2].min() < 5
#    how the pieces of her move: slide, spin, frames until they are let go. The last value: pieces pass through each other
GO = {"strap_heavy":(lambda i, c: stay if low(c) else ((-.5,-.3,.05),(.4,-.2,-.4),8),False), "sleeve":(lambda i, c: stay if i == 0 else ((.45,-.45,.0),(.3,.5,.1),8),True), "waist":(lambda i, c: stay if low(c) else ((.9,-.45,.05),(.5,.35,.3),8),False), "scout_waist":(lambda i, c: stay if low(c) else ((.9,-.45,.05),(.5,.35,.3),8),False),
      "diagonal":(lambda i, c: stay if low(c) else ((-.75,-.45,.1),(.6,-.3,-.7),8),False), "thigh":(lambda i, c: ((.12,.10,0),(-.25,.55,0),8) if i == 0 else stay if low(c) else ((-.5,-.5,.1),(1.,1.4,.6),8),True)}
CAM = {"brawler":((.05,0,.80),4.6), "smith":((-.02,0,.88),5.2), "scout":((.02,0,.86),4.9), "scout_cape":((.02,0,.86),4.9,180)}          # aim, distance and, if it is not from the front, the angle
def motion(case):
    if case not in GO: return None
    go, solo = GO[case]
    def f(s):
        sc = bpy.context.scene; ctr, o = fall.simulate(sc,[[dict(name="x",v=c.x/100,t=np.zeros((1,3),int))] for c in s.chunks],[go(i,c) for i, c in enumerate(s.chunks)],150,solo)
        def one(i):
            def at(t): k = min(t*30,148.9); a = int(k); (p0, q0), (p1, q1) = o[a][i], o[a+1][i]; q = q0.slerp(q1,k-a); r = LS.turn((q.w,q.x,q.y,q.z)); return r, (p0*(1-k+a)+p1*(k-a))*100-r@(ctr[i]*100)
            return at
        return [one(i) for i in range(len(s.chunks))]
    return f
def load(n):
    f = os.path.join(src,n+".npz"); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rig, _ = mb.build(f,sc,0,False); D, M = C.load(f); mm.ATT = 1. if n == "brawler" else -1.
    B = lambda: {b.name:(np.array(rig.matrix_world@b.head)*100,np.array(rig.matrix_world@b.tail)*100) for b in rig.pose.bones}; rest, _, _ = C.posed(D,M,rig); b0 = B(); mm.apply(rig,M["name"],range(0,21)); sc.frame_set(20); bpy.context.view_layer.update(); posed, sk, _ = C.posed(D,M,rig); info, rows = LD.layers(M["parts"],M.get("layers")); F = LY.Figure(rest,posed,info,rows,B(),b0); F.SK, F.meta = sk, M["parts"]; return F
def stage(n, F):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; _, col = mb.build(os.path.join(src,n+".npz"),sc,0,False); mats = {p["name"]:next(o for o in col.objects if o.name.endswith("_"+p["name"])).data.materials[0] for p in F.meta}; [bpy.data.objects.remove(o) for o in list(col.objects)]
    w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.10,.15,.19,1); sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 30; sc.view_settings.view_transform = "Standard"; sc.render.threads_mode = "FIXED"; sc.render.threads = 1; sc.render.resolution_x, sc.render.resolution_y = RES
    me = bpy.data.meshes.new("SM_Floor"); me.from_pydata([(-4,-4,-.012),(4,-4,-.012),(4,4,-.012),(-4,4,-.012)],[],[(0,1,2,3)]); me.materials.append(CL.flat_toon((.13,.22,.26))); sc.collection.objects.link(bpy.data.objects.new("SM_Floor",me)); return sc, mats
WHO = {}; strips = []
for case in WANT:
    n, blade, heavy = CASES[case]
    if n not in WHO: WHO[n] = load(n)
    F = WHO[n]; sc, mats = stage(n,F); R = F.slash(*blade(F),240,heavy); print(case,"heavy" if heavy else "light",flush=True)
    for I in R.islands:
        if I.touched or I.simulate or not I.held: print("   ",I.garment,"held" if I.held else "loose",", ".join(I.why),I.net.n,"points",int((I.alive > .02).sum()),"free")
    s = LS.Show(F,R,cdt,motion(case)).run(STOPS); s.report(); CUT = CL.cap_mat(); row = []; tg, d, turn = (*CAM.get(case,CAM[n]),0)[:3]
    if case in GO: tg, d = (tg[0]+.05,0,tg[2]-.08), d*1.3
    for k, P in enumerate(s.saved):
        col = bpy.data.collections.new("Now"); sc.collection.children.link(col)
        for q in P: CL.mesh(q,q["name"],CUT if q.get("cap") == "flesh" else mats[q.get("src",q["name"]) if q.get("cap") else q["name"]],col)
        mb.camera(sc,tg,d,turn,85,.10); f = os.path.join(bpy.app.tempdir,"m.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); row.append(Image.open(f).convert("RGB")); [bpy.data.objects.remove(o) for o in list(col.objects)]
    W = Image.new("RGB",(RES[0]*len(row),RES[1])); [W.paste(i,(RES[0]*k,0)) for k, i in enumerate(row)]; T = ImageDraw.Draw(W); [T.text((8+RES[0]*k,8),f"{case.replace('_',' ')}, {'heavy' if heavy else 'light'} slash, {q:g} s",fill=(255,230,150)) for k, q in enumerate(STOPS)]; strips.append(W)
    Z = Image.new("RGB",(strips[0].width,sum(w.height for w in strips))); y = 0
    for w in strips: Z.paste(w,(0,y)); y += w.height
    Z.save(out)
