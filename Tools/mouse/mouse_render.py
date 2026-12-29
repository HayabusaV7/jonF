"""Run by background Blender: builds all three looks in a new file, then renders the line-up, close-ups and the physics clip.
blender -b --factory-startup -P mouse_render.py -- <folder with this script> <blend to write> <output folder> <still|video>"""
import bpy, sys, os, math, time
src, blend, out, what = sys.argv[sys.argv.index("--")+1:]; sys.path.insert(0,src); import mouse_blender as mb, mouse_motion as mm
os.makedirs(out,exist_ok=True); t0 = time.time(); LOOK = (("1","Thief",-1.02),("2","Brawler",0.),("3","Ranger",1.02))
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Mouse_Concepts"
    rigs = [mb.build(os.path.join(src,f"mouse_{k}.npz"),sc,x,True)[0] for k, n, x in LOOK]
    for r, (k, n, x) in zip(rigs,LOOK): mm.apply(r,n); print("motion",n,round(time.time()-t0,1),flush=True)
    s = bpy.data.lights.new("L_Sun","SUN"); s.energy = 3.3; s.angle = .02; o = bpy.data.objects.new("L_Sun",s); o.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o)
    w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.node_tree and w.node_tree.nodes["Background"].inputs[0].__setattr__("default_value",(0,0,0,1))
    def flat(name, a, b, toon=False):
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT" if toon else "LINEAR"; r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
        if toon: d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0]); r.color_ramp.elements[1].position = .3
        else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
        L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
    def plane(name, loc, rot, size, mat): me = bpy.data.meshes.new(name); me.from_pydata([(-size,-size,0),(size,-size,0),(size,size,0),(-size,size,0)],[],[(0,1,2,3)]); me.materials.append(mat); ob = bpy.data.objects.new(name,me); ob.location = loc; ob.rotation_euler = rot; sc.collection.objects.link(ob); return ob
    plane("SM_Stage_Floor",(0,0,0),(0,0,0),12,flat("M_Stage_Floor","1c2a36","35505c",True)); plane("SM_Stage_Back",(0,7,6),(math.pi/2,0,0),12,flat("M_Stage_Back","5f8288","1f3342"))
    sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.fps = 30; sc.frame_start, sc.frame_end = 0, 239; sc.eevee.taa_render_samples = 16; sc.eevee.use_shadows = True; sc.render.film_transparent = False; return sc, rigs
if what == "still":
    sc, rigs = setup(); mb.camera(sc,(0,0,.98),7.6,0,60,.03,"Cam_Lineup"); sc.frame_set(20); bpy.ops.wm.save_as_mainfile(filepath=blend,check_existing=False); print("saved",flush=True)
else: bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; rigs = [bpy.data.objects[f"SK_Mouse_{n}_Rig"] for _, n, _ in LOOK]
def still(name, wh): sc.render.resolution_x, sc.render.resolution_y = wh; sc.render.image_settings.file_format = "PNG"; sc.render.filepath = os.path.join(out,name); bpy.ops.render.render(write_still=True); print(name,round(time.time()-t0,1),flush=True)
def only(k):
    for i, r in enumerate(rigs):
        for o in r.users_collection[0].objects: o.hide_render = k is not None and i != k
if what == "still":
    still("Mouse_Lineup.png",(1920,1080))
    for i, (k, n, x) in enumerate(LOOK):
        only(i); mb.camera(sc,(x,0,1.50),2.35,[18,-18,14][i],85,.02,"Cam_Face"); still(f"Mouse_{n}_Face.png",(900,900))
        for j, a in enumerate((0,90,180)): mb.camera(sc,(x,0,.98),6.0,a,85,.03,"Cam_Turn"); still(f"turn_{i}_{j}.png",(420,840))
    only(None); sc.camera = bpy.data.objects["Cam_Lineup"]
else:
    c = mb.camera(sc,(0,0,.98),7.6,0,60,.03,"Cam_Lineup"); sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.eevee.taa_render_samples = 8; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92; os.makedirs(os.path.join(out,"frames"),exist_ok=True)
    for f in range(0,240): sc.frame_set(f); mb.camera(sc,(0,0,1.05),7.6,-16*math.cos(f/240*2*math.pi),60,.03,"Cam_Lineup"); sc.render.filepath = os.path.join(out,"frames",f"a_{f:04d}.jpg"); bpy.ops.render.render(write_still=True)
    for g in range(0,184):
        f = 54+g*.5; sc.frame_set(int(f),subframe=f-int(f)); mb.camera(sc,(0,0,1.26),6.0,18-36*g/184,72,.02,"Cam_Lineup"); sc.render.filepath = os.path.join(out,"frames",f"b_{g:04d}.jpg"); bpy.ops.render.render(write_still=True)
    print("video",round(time.time()-t0,1),flush=True)
