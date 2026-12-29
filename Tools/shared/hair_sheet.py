"""Plain gray picture of hair styles on the shared head: front, three-quarter, side, back, from above.
python hair_sheet.py out.png '[("shag",1,None,0),("bob",3,lambda h: HR.bun(h),0)]'     style, seed, add-ons, 1 to color the groups. Needs bpy."""
import sys, bpy, math, pathlib, numpy as np
sys.path += [str(pathlib.Path(__file__).resolve().parent.parent/d) for d in ("shared","female","mouse")]
import hair as HR; from female_base import *; from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(n, c): m = bpy.data.materials.new(n); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"]; q.inputs[0].default_value = (*c,1); q.inputs["Roughness"].default_value = .6; return m
clay = mat("c",(.52,.50,.48)); G = dict(Nape=(.55,.25,.2),Back_Low=(.25,.5,.25),Back_Top=(.6,.42,.2),Side_L=(.55,.55,.15),Side_R=(.55,.55,.15),Crown=(.25,.35,.65),Bang=(.65,.3,.55),Loose=(.2,.6,.6)); GM = {k:mat(k,v) for k, v in G.items()}; gray = mat("h",(.60,.60,.62)); dark = mat("cap",(.16,.15,.17))
hm = []
for fn, lo, hi, r in ((lambda P: np.maximum(d_head(P),1.415-P[...,1]),(0,1.40,-.17),(.12,1.78,.12),.004),(d_ear,(.05,1.45,-.08),(.14,1.72,.05),.003),((lambda P: np.maximum(d_trunk(P),1.415-P[...,1])),(0,1.39,-.2),(.16,1.52,.2),.005)): v, t = solid(fn,lo,hi,r,9000); hm.append((v,orient(v,t,grad(fn,v))))
capv, capt = surface(lambda P: np.maximum(np.maximum(d_scalp(P)-.006,-(d_scalp(P)+.010)),hp((0,1.735,0))[1]-.22*np.maximum(.03-P[...,2],0)-P[...,1]-.0),(0,1.35,-.18),(.14,1.80,.15),.006,3000)
def obj(v, t, m, x, z, sm=False): me = bpy.data.meshes.new("m"); me.from_pydata([(a+x,-c,b+z) for a, b, c in np.asarray(v).tolist()],[],np.asarray(t).tolist()); me.polygons.foreach_set("use_smooth",[sm]*len(t)); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new("o",me))
styles = eval(sys.argv[2]); n = 0
for r, (name, seed, add, color) in enumerate(styles):
    h = HR.build(name,seed)
    if add: add(h)
    n = sum(len(o[3]) for o in h.named())
    print(name,seed,len(h.out),"clumps",n,"tris")
    for c, yaw in enumerate((0,-40,-90,180,0)):
        a = math.radians(yaw); R_ = np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]); O = np.array([0,1.52,0]); X, Z = c*.42, -r*.52
        tilt = np.eye(3)
        if c == 4: q = math.radians(32); tilt = np.array([[1,0,0],[0,math.cos(q),-math.sin(q)],[0,math.sin(q),math.cos(q)]])
        tr = lambda v: (np.asarray(v)-O)@R_.T@tilt.T+O
        for v, t in hm: obj(tr(v),t,clay,X,Z,True)
        obj(tr(capv),orient(capv,capt,grad(d_scalp,capv)),dark,X,Z)
        for nm, g, V, F, U in h.named(): obj(tr((V-HC0)*HS+HC),F,GM.get(g,GM["Bang"]) if color else gray,X,Z)
sc.render.engine = "CYCLES"; sc.cycles.samples = 14; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.28,.30,.34,1)
for e, q in ((3.2,(50,0,-38)),(.8,(60,0,130))): l = bpy.data.lights.new("s","SUN"); l.energy = e; l.angle = .1; o = bpy.data.objects.new("s",l); o.rotation_euler = [math.radians(a) for a in q]; sc.collection.objects.link(o)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"; W, H_ = 2.1, .52*len(styles); c.ortho_scale = max(W,H_); co.location = (.84,-6,1.55-(len(styles)-1)*.26); co.rotation_euler = (math.pi/2,0,0); sc.render.resolution_x, sc.render.resolution_y = 1800, int(1800*H_/W); sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
