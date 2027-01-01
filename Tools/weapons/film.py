"""Pictures of an attack as the player sees it.  python film.py <folder with Jon_Arms.npz and Moonfall.blend> <out.jpg> <clip> [angle] [n pictures] [side]"""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look as K, moves as MV; from grip import Arms, eye
src, out, clip = sys.argv[1:4]; num = [float(a) for a in sys.argv[4:] if a.lstrip("-").replace(".","").isdigit()]; b = MV.bake(clip); ang = num[0] if num else b["angle"]; n = int(num[1]) if len(num) > 1 else 12; roll = math.radians((ang-b["angle"]+180)%360-180)
bpy.ops.wm.open_mainfile(filepath=os.path.join(src,"Moonfall.blend")); sc = bpy.context.scene; sword = [o for o in sc.objects if o.name.startswith("SM_Moonfall")]
with bpy.data.libraries.load(os.path.join(src,"Jon_Arms.blend")) as (a, c): c.objects = [x for x in a.objects if x.startswith("SM_Jon")]
arms = {o.name[3:]:o for o in c.objects}; A = Arms(os.path.join(src,"Jon_Arms.npz"))
for o in arms.values(): o.parent = None; o.modifiers.clear(); o.matrix_world = Matrix(); sc.collection.objects.link(o)
cam = K.stage(sc,6,(480,270)); cam.data.type = "PERSP"; cam.data.sensor_width = 36; cam.data.lens = 18; cam.data.clip_start = .04
for o in list(sc.objects):
    if o.type == "LIGHT": o.location = Vector({"Key":(.5,.3,.7),"Rim":(-.8,-1.2,.5),"Fill":(0,.5,-.2)}[o.name]); o.data.energy *= .22; o.rotation_euler = (Vector((0,-.5,-.1))-o.location).to_track_quat("-Z","Y").to_euler()
PIV = np.array([0,6,-14.]); rx = np.array([[1,0,0],[0,math.cos(roll),-math.sin(roll)],[0,math.sin(roll),math.cos(roll)]]); import json
def rolled(p, k): return PIV*[0,1,1]*k+(rx if k else np.eye(3))@(p-PIV*[0,1,1]*k)
tmp = os.path.abspath(out)+"_f"; os.makedirs(tmp,exist_ok=True); fs = []; T = np.linspace(0,len(b["p"])-1,n).round().astype(int)
for j, i in enumerate(T):
    t = i/b["fps"]; h = b["hit"] or 9; w = min(1,max(0,t/max(h*.5,1e-3)))*(1-max(0,min(1,(t-h-.12)/.2))) if b["hit"] else 1 if roll else 0      # turns in and out of the wanted direction
    ro = roll*w; rx = np.array([[1,0,0],[0,math.cos(ro),-math.sin(ro)],[0,math.sin(ro),math.cos(ro)]]); M = rx@MV.turn(b["q"][i]); g = eye(rolled(b["p"][i],1)/100); e, d = eye(M[:,0]), eye(M[:,2]); R_ = A.holding("Right",g,d,e); L2 = A.holding("Left",g,d,e,-.128); k = b["two"][i]; free = A.holding("Left",eye(b["left"][i]/100),eye((.25,.35,.9)),eye((.95,.1,-.25))); W = {**free}; W["w"] = free["w"]*(1-k)+L2["w"]*k; W["D"] = L2["D"] if k > .5 else free["D"]
    D, P, _ = A.solve(dict(Right=R_,Left=W))
    for name, _, v in A.skin(D,P): arms[name].data.vertices.foreach_set("co",v.astype(np.float32).ravel()); arms[name].data.update()
    m = Matrix(np.stack([e,np.cross(d,e),d],1).tolist()).to_4x4(); m.translation = Vector(g)
    for o in sword: o.matrix_world = m
    c = b["cam"][i]; a = (0,0,0); cam.location = (.0,-c[3]/100*0,0); cam.rotation_euler = (math.radians(90+c[0]*.0),0,math.radians(180))
    if "side" in sys.argv: cam.location = (-1.7,-.5,.1); cam.rotation_euler = (Vector((0,-.5,-.1))-cam.location).to_track_quat("-Z","Y").to_euler()
    sc.render.filepath = os.path.join(tmp,f"{j:02d}.png"); bpy.ops.render.render(write_still=True); fs.append(sc.render.filepath); os.system(f"convert {fs[-1]} -gravity NorthWest -fill white -pointsize 20 -annotate +6+4 '{t:.2f}' {fs[-1]}")
os.system(f"montage {' '.join(fs)} -tile 4x -geometry 480x270+2+2 {out}")
