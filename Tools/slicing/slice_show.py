"""Builds the removable-parts and slicing test as one .blend, ready to render.
python slice_show.py <character.npz> <out.blend> [cycles]      needs bpy, numpy; put Tools/mouse and Tools/brawler on the path"""
import bpy, sys, os, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H,os.path.join(H,"..","mouse"),os.path.join(H,"..","brawler")]
import mouse_blender as mb, brawler_motion as mm, slicer as S, character as C
from mathutils import Matrix, Vector, Quaternion
from mathutils.geometry import delaunay_2d_cdt as cdt
npz, blend = sys.argv[1:3]; EEVEE = "cycles" not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Slice_Test"; sc.render.fps = 30
rig, col = mb.build(npz,sc,0,EEVEE); mm.apply(rig,"Brawler"); sc.frame_set(20); bpy.context.view_layer.update(); D, M = C.load(npz); P, SK, NAMES = C.posed(D,M,rig); pre = f"SK_Mouse_{M['name']}_"
MATS = {p["name"]:bpy.data.objects[pre+p["name"]].data.materials[0] for p in M["parts"]}; OL = mb.outline_mat(); JP = {b.name:(np.array(rig.matrix_world@b.head),np.array(rig.matrix_world@b.tail)) for b in rig.pose.bones}
for o in list(col.objects): bpy.data.objects.remove(o)
def cap_mat():
    """Cut face in flat cartoon rings: skin, flesh, core, bone. No blood."""
    m = bpy.data.materials.new("M_Cut_Flesh"); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"); L(e.outputs[0],o.inputs[0]); col = None
    for attr, stops in (("cut_depth",((0,"f0b48f"),(.0034,"fbe0c4"),(.0060,"d9525c"),(.0190,"c0404f"))),("cut_bone",((0,"f8eed8"),(.5,"f8eed8"),(.503,"7d2436"),(.5055,"000000")))):
        a = N.new("ShaderNodeAttribute"); a.attribute_name = attr; r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; E = r.color_ramp.elements; f = a.outputs["Fac"]
        if attr == "cut_bone": q = N.new("ShaderNodeMath"); q.inputs[1].default_value = .5; L(f,q.inputs[0]); f = q.outputs[0]
        else: q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; q.inputs[1].default_value = 10; L(f,q.inputs[0]); f = q.outputs[0]; stops = tuple((p*10,h) for p, h in stops)
        E[0].position, E[0].color = stops[0][0], (*mb.lin(stops[0][1]),1); E[1].position, E[1].color = stops[1][0], (*mb.lin(stops[1][1]),1)
        for p, h in stops[2:]: E.new(p).color = (*mb.lin(h),1)
        L(f,r.inputs[0])
        if col is None: col = r.outputs[0]
        else: g = N.new("ShaderNodeMath"); g.operation = "LESS_THAN"; g.inputs[1].default_value = .5055; L(f,g.inputs[0]); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; L(g.outputs[0],x.inputs[0]); L(col,x.inputs[6]); L(r.outputs[0],x.inputs[7]); col = x.outputs[2]
    L(col,e.inputs[0]); return m
CUT = cap_mat()
def mesh(p, tag, parent, origin):
    me = bpy.data.meshes.new(f"{pre}{p['name']}{tag}"); v = (p["v"]-origin).astype(np.float32); t = p["t"].astype(np.int32); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(len(t)*3); me.loops.foreach_set("vertex_index",t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start",np.arange(len(t),dtype=np.int32)*3)
    capped = p.get("cap"); me.polygons.foreach_set("use_smooth",np.full(len(t),bool(p["smooth"]) and not capped)); me.uv_layers.new(name="UVMap").uv.foreach_set("vector",p["uv"].astype(np.float32).ravel()); me.update(calc_edges=True)
    if p["n"] is not None and not capped: me.normals_split_custom_set_from_vertices(p["n"].tolist())
    if capped == "flesh":
        for k, a in (("cut_depth",p["depth"]),("cut_bone",p["bone"])): me.attributes.new(k,"FLOAT","POINT").data.foreach_set("value",a.astype(np.float32))
    me.materials.append(CUT if capped == "flesh" else MATS[p.get("src",p["name"]) if capped else p["name"]]); me.materials.append(OL); ob = bpy.data.objects.new(me.name,me); COL.objects.link(ob); ob.parent = parent
    if p["ol"] > 0 and not capped: s = ob.modifiers.new("Outline","SOLIDIFY"); s.thickness = p["ol"]*1.25; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_quality_normals = False
    return ob
def group(name): 
    global COL; COL = bpy.data.collections.new(name); sc.collection.children.link(COL); return COL
def empty(name, loc=(0,0,0)): e = bpy.data.objects.new(name,None); e.empty_display_size = .05; e.location = loc; COL.objects.link(e); return e
def show(c, a, b):                                       # visible only between frames a and b
    for o in c.objects:
        if o.type != "MESH": continue
        for f, h in ((0,True),(a,False),(b,True)): o.hide_render = h; o.hide_viewport = h; o.keyframe_insert("hide_render",frame=f); o.keyframe_insert("hide_viewport",frame=f)
def key(o, f, loc=None, quat=None, interp="BEZIER"):
    if loc is not None: o.location = loc; o.keyframe_insert("location",frame=f)
    if quat is not None: o.rotation_mode = "QUATERNION"; o.rotation_quaternion = quat; o.keyframe_insert("rotation_quaternion",frame=f)
limb = lambda *k: [NAMES.index(n) for n in NAMES if any(n.startswith(a) for a in k)]
along = lambda b, f: (JP[b][0]+(JP[b][1]-JP[b][0])*f, JP[b][1]-JP[b][0])
# ---------------------------------------------------------------- 1 the outfit comes off, layer by layer
WEAR = (("Jacket",("Jacket",),(0,.55,.10)),("Belt",("Belt","Pouch"),(-.62,-.10,-.05)),("Top",("Top",),(.62,-.10,.10)),("Trousers",("Pants",),(-.62,.10,-.05)),("Boots",("Boot",),(.62,-.05,.0)),("Wraps",("Wrap",),(.0,-.30,.0)),("Choker",("Choker",),(0,-.10,.45)))
T0, STEP = 24, 20; c1 = group("Test_1_Removable_Layers"); root = empty("Layers_Body")
place = {"Jacket":(.92,.10,.12),"Top":(.88,-.02,-.33),"Belt":(-.86,0,.33),"Trousers":(-.92,.05,-.02),"Boots":(.92,0,.0),"Wraps":(0,-.15,.80),"Choker":(-.88,0,.33)}
G = {n:empty("Layer_"+n) for n, _, _ in WEAR}; own = lambda q: next((n for n, k, _ in WEAR if q.split("_")[0] in k),None)
for p in P: mesh(p,"",G[own(p["name"])] if own(p["name"]) else root,np.zeros(3))
for i, (n, _, _) in enumerate(WEAR):
    a = T0+i*STEP; key(G[n],a,(0,0,0)); key(G[n],a+16,place[n]); back = T0+len(WEAR)*STEP+34+(len(WEAR)-1-i)*6; key(G[n],back,place[n]); key(G[n],back+14,(0,0,0))
END1 = T0+len(WEAR)*STEP+34+len(WEAR)*6+22; show(c1,1,END1)
# ---------------------------------------------------------------- 2 the body comes apart at the joints
def take(chunks, co, no, only, biggest=False):
    o = []; top = max(chunks,key=lambda c: sum(len(p["t"]) for p in c if p["name"] in ("Torso_Flesh",)))
    for c in chunks:
        if biggest and c is not top: o.append(c); continue
        n = sum(p["w"][:,only].sum() for p in c if not p.get("cap")); hit = any(((p["v"]-co)@no > 0).any() and ((p["v"]-co)@no < 0).any() for p in c) and n > 100
        if not hit: o.append(c); continue
        o += S.cut(c,co,no,SK,cdt,only)
    return o
ch = [P]
for b, f, k in (("Neck",.45,("Neck","Head")),("LeftArm",.42,("LeftArm","LeftForeArm","LeftHand")),("RightArm",.42,("RightArm","RightForeArm","RightHand")),("LeftForeArm",.12,("LeftForeArm","LeftHand")),("RightForeArm",.12,("RightForeArm","RightHand")),("LeftUpLeg",.36,("LeftUpLeg","LeftLeg","LeftFoot","LeftToe")),("RightUpLeg",.36,("RightUpLeg","RightLeg","RightFoot","RightToe")),("LeftLeg",.10,("LeftLeg","LeftFoot","LeftToe")),("RightLeg",.10,("RightLeg","RightFoot","RightToe")),("Spine",.75,("Spine","Neck","Head","Left","Right"))):
    co, no = along(b,f); only = limb(*k)
    if b == "Spine": only = [i for i in limb("Spine","Neck","Head","Jiggle_Bust","LeftShoulder","RightShoulder","LeftArm","RightArm","LeftFore","RightFore","LeftHand","RightHand")]
    if b == "Neck": only += limb("Jiggle_Ear","Jiggle_Side","Jiggle_Back","Jiggle_Pony")
    ch = take(ch,co,no,only,b == "Spine")
c2 = group("Test_2_Body_Parts"); A2 = END1; core = np.array([0,0,.93]); print("body pieces:",[(len(c),"open %d" % S.open_edges(c)[0]) for c in ch])
for i, c in enumerate(ch):
    ctr = np.concatenate([p["v"] for p in c if p["name"].endswith("_Flesh")] or [p["v"] for p in c]).mean(0); e = empty(f"Body_Piece_{i+1:02d}",ctr); d = ctr-core; off = np.array([d[0]*.85,-.02,d[2]*.42+.36])
    for p in c: mesh(p,f"_P{i+1:02d}",e,ctr)
    key(e,A2+16,ctr); key(e,A2+40,ctr+off); key(e,A2+92,ctr+off); key(e,A2+112,ctr)
END2 = A2+124; show(c2,A2,END2)
# ---------------------------------------------------------------- 3 slices with physics
def hull(P_, ctr):
    import bmesh; bm = bmesh.new(); [bm.verts.new((v-ctr)*.985) for v in P_]; r = bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[g for g in set(r["geom_interior"]+r["geom_unused"]) if isinstance(g,bmesh.types.BMVert)],context="VERTS"); me = bpy.data.meshes.new("hull"); bm.to_mesh(me); bm.free(); return me
def simulate(chunks, slide, frames, hold, solo, slow):
    """Blender's rigid bodies on simple hulls. Returns a list of (location, rotation) for every chunk and frame."""
    s2 = bpy.data.scenes.new("sim"); bpy.context.window.scene = s2; objs = []; ctrs = []
    with bpy.context.temp_override(scene=s2,view_layer=s2.view_layers[0]):
        bpy.ops.rigidbody.world_add(); w = s2.rigidbody_world; w.collection = bpy.data.collections.new("rb"); w.point_cache.frame_start = 0; w.point_cache.frame_end = frames; w.substeps_per_frame = 20; w.solver_iterations = 30; w.effector_weights.gravity = 1
        def add(o, kind): s2.collection.objects.link(o); w.collection.objects.link(o); s2.view_layers[0].update(); return o.rigid_body
        f = bpy.data.objects.new("floor",bpy.data.meshes.new("floor")); f.data.from_pydata([(x,y,z) for x in (-9,9) for y in (-9,9) for z in (-1,0)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); r = add(f,0); r.type = "PASSIVE"; r.collision_shape = "CONVEX_HULL"; r.use_margin = True; r.collision_margin = .001; r.friction = .8; r.restitution = .1; r.collision_collections = [i < 3 for i in range(20)]
        for i, c in enumerate(chunks):
            soft = ("Hair","Tail"); ctr = None; Q = [p["v"] for p in c if p["name"].split("_")[0] not in soft and not p.get("cap")] or [p["v"] for p in c]; V = np.concatenate(Q); ctr = (V.min(0)+V.max(0))/2; ctrs.append(ctr); o = bpy.data.objects.new(f"c{i}",hull(V[::3] if len(V) > 900 else V,ctr)); o.location = ctr; o.rotation_mode = "QUATERNION"; r = add(o,1)
            r.type = "ACTIVE"; r.collision_shape = "CONVEX_HULL"; r.collision_margin = .002; r.use_margin = True; r.mass = max(1,50*np.prod(np.ptp(V,axis=0))/.35); r.friction = .75; r.restitution = .08; r.linear_damping = .05; r.angular_damping = .12; r.collision_collections = [k == (min(i,1) if solo else 0) for k in range(20)]; objs.append(o)
            v0, spin, rel = slide[i][:3]; piv = slide[i][3] if len(slide[i]) > 3 else None; r.kinematic = True; r.keyframe_insert("kinematic",frame=0); n = 10 if piv is None else 26; heel = np.array([ctr[0],V[:,1].min() if piv == "toe" else ctr[1],V[:,2].min()+.004])
            if piv == "toe":                             # legs are frozen stiff, so they tip over their toes like a felled tree
                th, om = .012, .10; y_, z_ = V[:,1]-heel[1], V[:,2]-heel[2]; far = z_ > .25; stop = next((a for a in np.arange(1.45,2.0,.004) if (y_[far]*math.sin(a)+z_[far]*math.cos(a)).min() < .002),math.pi/2)
                for q in range(0,frames+1):
                    if q >= rel:
                        for _ in range(10): om += 9.81/(ctr[2]*1.33)*math.sin(th)/300; th += om/300
                        if th > stop: th = stop; om = -om*.18 if om > .5 else 0
                    rq = Quaternion((1,0,0),th if q >= rel else 0); o.location = Vector(heel)+rq@Vector(ctr-heel); o.rotation_quaternion = rq; o.keyframe_insert("location",frame=q); o.keyframe_insert("rotation_quaternion",frame=q)
            elif rel is not None:                          # pushed along the blade first, then let go
                for q in range(0,rel+1): t = max(0,(q-(rel-n))/n); t = t*t*n/30/2; rq = Quaternion(Vector(spin).normalized(),Vector(spin).length*t) if any(spin) else Quaternion(); o.location = Vector(ctr)+Vector(v0)*t if piv is None else Vector(heel)+rq@Vector(ctr-heel); o.rotation_quaternion = rq; o.keyframe_insert("location",frame=q); o.keyframe_insert("rotation_quaternion",frame=q)
                r.kinematic = False; r.keyframe_insert("kinematic",frame=rel+1)
        for q in range(0,frames+1): w.time_scale = 1; 
        out = []
        for q in range(0,frames+1): s2.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); out.append([(np.array(o.evaluated_get(s2.view_layers[0].depsgraph).matrix_world.translation),o.evaluated_get(s2.view_layers[0].depsgraph).matrix_world.to_quaternion()) for o in objs])
    bpy.context.window.scene = sc; bpy.data.scenes.remove(s2); return ctrs, out
def flash(co, no, a, wide):                              # the blade's path, seen for a few frames
    m = bpy.data.materials.get("M_Slash") or bpy.data.materials.new("M_Slash"); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); e, o = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = (.75,.97,1,1); e.inputs[1].default_value = 1.6; m.node_tree.links.new(e.outputs[0],o.inputs[0])
    x = np.array([1,0,0.])-no*no[0]; x /= np.linalg.norm(x); y = np.cross(no,x); th = np.linspace(0,math.pi,25); L = [co+x*math.cos(q)*wide-y*math.sin(q)*wide*.55*np.sign(y[1] or 1) for q in th]; I = [co+(p-co)*(1-.24*math.sin(q)) for p, q in zip(L,th)]; V = [tuple(p) for p in L+I]; n = len(L)
    me = bpy.data.meshes.new("SM_Slash"); me.from_pydata(V,[],[(i,i+1,n+i+1,n+i) for i in range(n-1)]); me.materials.append(m); ob = bpy.data.objects.new(f"SM_Slash_{a}",me); COL.objects.link(ob)
    for f, h in ((0,True),(a,False),(a+4,True)): ob.hide_render = h; ob.hide_viewport = h; ob.keyframe_insert("hide_render",frame=f); ob.keyframe_insert("hide_viewport",frame=f)
def slice_test(num, name, co, no, only, slide, start, frames=95, solo=False):
    co, no = np.array(co,float), np.array(no,float); no /= np.linalg.norm(no); cs = S.cut(P,co,no,SK,cdt,only); cs.sort(key=lambda c: -np.mean([((p["v"]-co)@no).mean() for p in c if p["name"].endswith("_Flesh")] or [0]) if only is None else -sum(len(p["t"]) for p in c)); gr = group(f"Test_{num}_{name}"); print(name,"chunks:",[(len(c),"open %d" % S.open_edges(c)[0],round(float(np.mean([p["v"][:,2].mean() for p in c])),2)) for c in cs],flush=True)
    sl = [slide(i,c,co,no) for i, c in enumerate(cs)]; ctrs, out = simulate(cs,sl,frames,0,solo,1); pre0 = 14
    for i, c in enumerate(cs):
        e = empty(f"{name}_Piece_{i+1:02d}",ctrs[i])
        for p in c: mesh(p,f"_{name}_{i+1:02d}",e,ctrs[i])
        for f, st in enumerate(out): key(e,start+pre0+f,Vector(st[i][0]),st[i][1])
        for fc in e.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    flash(co,no,start+pre0-3,.62); show(gr,start,start+pre0+frames); return start+pre0+frames, cs
flat = lambda no, v: np.array(v,float)-no*(np.array(v,float)@no)
legs = lambda c: any(p["name"].startswith("Leg_Shin") for p in c)
torso = lambda c: any(p["name"] == "Torso_Flesh" for p in c)
def waist(i, c, co, no): return ((0,0,0),(-1.15,0,.12),38,"toe") if legs(c) else ((1.15,-.35,0),(.55,.30,.25),16) if torso(c) else ((-.1,-.3,0),(.8,0,.5),15)
def diag(i, c, co, no): return ((0,0,0),(-1.15,0,-.12),40,"toe") if legs(c) else (tuple(flat(no,(0,0,-1))*2.2),(0,.7,0),16) if torso(c) else ((-.35 if np.mean([p["v"][:,0].mean() for p in c]) < 0 else .3,-.35,-.1),(.8,.4,.5),14)
def off(i, c, co, no): return ((0,0,0),(0,0,0),None) if i == 0 else ((-.9,-.7,.9),(1.5,2.0,.6),12)
E3, k3 = slice_test(3,"Slice_Waist",(0,0,.965),(0,0,1),None,waist,END2)
E4, k4 = slice_test(4,"Slice_Diagonal",(0,0,1.03),(.62,0,1),None,diag,E3)
co, no = along("RightArm",.45); E5, k5 = slice_test(5,"Slice_Arm",co,no,limb("RightArm","RightForeArm","RightHand"),off,E4,70,True)
# ---------------------------------------------------------------- stage
l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; o = bpy.data.objects.new("L_Sun",l); o.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o)
w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0,0,0,1) if EEVEE else (.10,.15,.19,1)
def flatm(name, a, b, toon):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
if EEVEE:
    for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flatm("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,7,6),(math.pi/2,0,0),flatm("M_Stage_Back","5f8288","1f3342",False))): me = bpy.data.meshes.new(n); me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)]); me.materials.append(m); o = bpy.data.objects.new(n,me); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)
c = bpy.data.objects.new("Cam_Test",bpy.data.cameras.new("Cam_Test")); sc.collection.objects.link(c); sc.camera = c
def cam(f, tgt, dist, ang, up, lens): a = math.radians(ang); t = Vector(tgt); c.location = t+Vector((math.sin(a)*dist,-math.cos(a)*dist,up*dist)); c.rotation_mode = "QUATERNION"; c.rotation_quaternion = (t-c.location).to_track_quat("-Z","Y"); c.data.lens = lens; c.keyframe_insert("location",frame=f); c.keyframe_insert("rotation_quaternion",frame=f); c.data.keyframe_insert("lens",frame=f)
for a, b, v in ((1,END1-1,((0,0,.86),5.2,0,.04,68)),(END1,END2-1,((0,0,1.18),5.4,-8,.05,66)),(END2,E3-1,((.25,.1,.70),4.7,-14,.24,66)),(E3,E4-1,((.25,.1,.70),4.7,12,.24,66)),(E4,E5-1,((-.15,0,.82),4.2,-20,.16,68))): cam(a,*v); cam(b,v[0],v[1]*.94,v[2]+7,v[3],v[4])
for ob in (c,c.data):
    for fc in ob.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
sc.frame_start, sc.frame_end = 1, E5-1; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x = sc.render.resolution_y = 1080
if EEVEE: sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 8
else: sc.render.engine = "CYCLES"; sc.cycles.samples = 5; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 60
print("segments",END1,END2,E3,E4,E5); sc["segments"] = [END1,END2,E3,E4,E5]; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend),check_existing=False,compress=True)
