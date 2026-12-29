"""One picture of many models cut at random places and angles.   python cut_sheet.py out.png <meshes.txt> <seed> <model> ...
A model is a character file (.npz, .glb) or the name of a level piece such as SM_Barrel_01. Add @12 to pick another random cut."""
import bpy, sys, os, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H,os.path.join(H,"..","mouse"),os.path.join(H,"..","brawler"),os.path.join(H,"..","shared")]
import mouse_blender as mb, slicer as S, models as M, people, cut_look as K
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt as cdt
from PIL import Image, ImageDraw, ImageFont
out, txt, names = sys.argv[1], sys.argv[2], sys.argv[3:]; W, H_ = 520, 640; cols = 5; L = M.level(txt) if os.path.exists(txt) else []; sheet = Image.new("RGB",(W*cols,H_*((len(names)+cols-1)//cols)))
for i, a in enumerate(names):
    a, _, seed = a.partition("@"); r = np.random.default_rng(int(seed or 1)); ch = a.endswith((".npz",".glb"))
    if ch: P, sk, par = people.load(a)
    else: bpy.ops.wm.read_factory_settings(use_empty=True); P, sk, par = M.pick(L,a), (), None
    MT = {}
    for p in P:
        if p.get("mat"):                                 # a file from outside our tools: keep its picture, add our shading
            im = next((n.image for n in p["mat"].node_tree.nodes if n.type == "TEX_IMAGE" and n.image),None); n = p["name"]; k = p["mat"].name+"_T"; MT[n] = bpy.data.materials.get(k) or (mb.toon_mat(k,im,"face" if ("Head" in n or "Eye" in n) else "skin" if "_Flesh" in n else "cloth",False,"Eye" in n) if im else K.flat_toon((.5,.5,.5)))
        elif ch: MT[p["name"]] = next(o for o in bpy.data.objects if o.name.endswith("_"+p["name"])).data.materials[0]
        else: MT[p["name"]] = K.flat_toon((.33,.155,.062) if p["inner"] == "wood" and min(p["color"]) > .8 else p["color"])      # wood gets its grain from a picture inside the game, so use a plain brown here
    V = np.concatenate([p["v"] for p in P]); T = np.concatenate([p["t"]+n for p, n in zip(P,np.cumsum([0]+[len(p["v"]) for p in P]))]); size = np.ptp(V,axis=0); mid = (V.min(0)+V.max(0))/2; co = mid+(r.random(3)-.5)*size*.55; co[2] = V[:,2].min()+size[2]*(.22+.50*r.random()) if ch else co[2]; no = r.normal(size=3); no[1] *= .55; no /= np.linalg.norm(no)
    C = S.cut(P,co,no,sk,cdt,None,max(.012,float(size.max())*.004),par); sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    gap = float(size.max())*.085; cut = K.cap_mat()
    for c in C:
        m = np.concatenate([p["v"] for p in c if not p.get("cap")]); s = 1 if ((m-co)@no).mean() > 0 else -1; sh = no*s*gap; sh = sh+(m.mean(0)-mid)*.04
        for p in c:
            cp = p.get("cap"); mt = cut if cp == "flesh" else K.inside_mat(cp) if cp and cp in ("wood","metal","glass","stone") or (cp == "cloth" and not ch) else MT[p.get("src",p["name"])]; K.mesh(p,p["name"],mt,sc.collection,sh)
    sc.render.engine = "CYCLES"; sc.cycles.samples = 10; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 60; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*mb.lin("4f7079"),1)
    ext = float(np.linalg.norm(size*[1,.5,1]))+gap*2; c = mb.camera(sc,tuple(mid),ext*2.4,-34 if no[0]*no[1] > 0 else 34,85,.30 if no[2]*no[1] < 0 else .12); sc.render.resolution_x, sc.render.resolution_y = W, H_; sc.render.filepath = "/tmp/cs.png"; bpy.ops.render.render(write_still=True); im = Image.open("/tmp/cs.png").convert("RGB"); sheet.paste(im,((i%cols)*W,(i//cols)*H_)); print(a.split("/")[-1],len(C),"pieces",flush=True)
sheet.save(out)
