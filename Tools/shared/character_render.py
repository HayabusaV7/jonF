"""Background Blender: builds a character in her own file, then renders stills and the physics clip.
blender -b --factory-startup -P character_render.py -- <folder with the .npz and these scripts> <blend to write> <output folder> <npz name> <height in meters> <hip side, 1 or -1>   add "stills" to skip the video"""
import bpy, sys, os, math, time
src, blend, out = sys.argv[sys.argv.index("--")+1:][:3]; who, tall, hip = (sys.argv[sys.argv.index("--")+4:]+["brawler","1.57","1"][len(sys.argv)-sys.argv.index("--")-4:])[:3]; K = float(tall)/1.57; sys.path[:0] = [src]+[os.path.join(src,"..",d) for d in ("mouse","brawler")]; import mouse_blender as mb, brawler_motion as mm
os.makedirs(os.path.join(out,"frames"),exist_ok=True); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; import json, numpy as np; NAME = json.loads(bytes(np.load(os.path.join(src,who+".npz"))["meta"]).decode())["name"]; sc.name = NAME; mm.ATT = float(hip)
rig, col = mb.build(os.path.join(src,who+".npz"),sc,0,True); mm.apply(rig,NAME)
l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; key = bpy.data.objects.new("L_Sun",l); key.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(key)
w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (0,0,0,1)
def flat(name, a, b, toon=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flat("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,7,6),(math.pi/2,0,0),flat("M_Stage_Back","5f8288","1f3342"))): me = bpy.data.meshes.new(n); me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)]); me.materials.append(m); o = bpy.data.objects.new(n,me); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)
sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.fps = 30; sc.frame_start, sc.frame_end = 0, 239; sc.eevee.taa_render_samples = 24
def shot(name, wh, fmt="PNG"): sc.render.resolution_x, sc.render.resolution_y = wh; sc.render.image_settings.file_format = fmt; sc.render.filepath = os.path.join(out,name); bpy.ops.render.render(write_still=True)
sc.frame_set(20); rig.rotation_euler.z = math.radians(-14); mb.camera(sc,(.02,0,.86*K),5.0*K,0,85,.0,"Cam_"+NAME); bpy.ops.wm.save_as_mainfile(filepath=blend,check_existing=False); shot("hero.png",(1200,1800))
for i, a in enumerate((0,-38,-90,180)): rig.rotation_euler.z = math.radians(a); mb.camera(sc,(0,0,.88*K),5.2*K,0,85,.02,"Cam_"+NAME); shot(f"d_{i}.png",(480,900))
for i, a in enumerate((-4,-34,-78)): rig.rotation_euler.z = math.radians(a); mb.camera(sc,(-.03 if hip == "-1" else .03,0,1.40*K+.02),1.45*K**.5,0,85,.0,"Cam_"+NAME); shot(f"f_{i}.png",(700,760))
print("stills",round(time.time()-t0),flush=True)
if "stills" in sys.argv: raise SystemExit
rig.rotation_euler.z = 0; sc.eevee.taa_render_samples = 8; sc.render.image_settings.quality = 92; n = 0
for f in range(0,240): sc.frame_set(f); mb.camera(sc,(0,0,.98*K),5.4*K,-20*math.cos(f/240*2*math.pi),70,.02,"Cam_"+NAME); shot(f"frames/{n:04d}.jpg",(1080,1080),"JPEG"); n += 1
for g in range(0,184): f = 54+g*.5; sc.frame_set(int(f),subframe=f-int(f)); mb.camera(sc,(0,0,1.12*K),3.9*K,20-40*g/184,70,.02,"Cam_"+NAME); shot(f"frames/{n:04d}.jpg",(1080,1080),"JPEG"); n += 1
print("video",round(time.time()-t0),flush=True)
