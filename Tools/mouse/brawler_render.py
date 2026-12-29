"""Background Blender: builds the Brawler plus a plain clay body check in a new file, then renders both.
blender -b --factory-startup -P brawler_render.py -- <this folder> <blend to write> <output folder>"""
import bpy, sys, os, math, time
src, blend, out = sys.argv[sys.argv.index("--")+1:][:3]; sys.path.insert(0,src); import mouse_blender as mb, mouse_motion as mm
os.makedirs(os.path.join(out,"frames"),exist_ok=True); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Mouse_Brawler"
rig, col = mb.build(os.path.join(src,"mouse_2.npz"),sc,0,True); mm.apply(rig,"Brawler"); body, bcol = mb.build(os.path.join(src,"mouse_0.npz"),sc,3.,True)
clay = bpy.data.materials.new("M_Clay_Check"); clay.use_nodes = True; q = clay.node_tree.nodes["Principled BSDF"]; q.inputs[0].default_value = (.50,.47,.45,1); q.inputs["Roughness"].default_value = .7
clay2 = clay.copy(); clay2.name = "M_Clay_Underwear"; clay2.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.115,.135,.175,1)
for o in bcol.objects:
    if o.type != "MESH": continue
    if "Outline" in o.modifiers: o.modifiers.remove(o.modifiers["Outline"])
    for i in range(len(o.data.materials)): o.data.materials[i] = clay2 if 'Underwear' in o.name else clay
    if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])
    if "Iris" in o.name or "Eyelids" in o.name: o.hide_render = o.hide_viewport = True
def sun(n, e, rot, a): l = bpy.data.lights.new(n,"SUN"); l.energy = e; l.angle = a; o = bpy.data.objects.new(n,l); o.rotation_euler = rot; sc.collection.objects.link(o); return o
key = sun("L_Sun",3.3,(-mb.LIGHT).to_track_quat("-Z","Y").to_euler(),.02); c1 = sun("L_Clay_Key",3.2,(math.radians(48),0,math.radians(-40)),.12); c2 = sun("L_Clay_Fill",.8,(math.radians(65),0,math.radians(120)),.3)
w = bpy.data.worlds.new("W_Stage"); sc.world = w; bg = w.node_tree.nodes["Background"].inputs[0]
def flat(name, a, b, toon=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
stage = []
for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flat("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,7,6),(math.pi/2,0,0),flat("M_Stage_Back","5f8288","1f3342"))): me = bpy.data.meshes.new(n); me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)]); me.materials.append(m); o = bpy.data.objects.new(n,me); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); stage.append(o)
sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.fps = 30; sc.frame_start, sc.frame_end = 0, 239; sc.eevee.taa_render_samples = 16
def look(which):
    d = which == "dressed"; key.hide_render = not d; c1.hide_render = c2.hide_render = d; bg.default_value = (0,0,0,1) if d else (.30,.33,.38,1)
    for o in col.objects: o.hide_render = not d
    for o in bcol.objects: o.hide_render = d or "Iris" in o.name or "Eyelids" in o.name
    for o in stage: o.hide_render = not d
def shot(name, wh, fmt="PNG"): sc.render.resolution_x, sc.render.resolution_y = wh; sc.render.image_settings.file_format = fmt; sc.render.filepath = os.path.join(out,name); bpy.ops.render.render(write_still=True)
look("dressed"); sc.frame_set(20); mb.camera(sc,(0,0,.98),6.0,0,85,.03,"Cam_Brawler"); bpy.ops.wm.save_as_mainfile(filepath=blend,check_existing=False); print("saved",round(time.time()-t0),flush=True)
for i, a in enumerate((0,-38,-90,180)): rig.rotation_euler.z = math.radians(a); shot(f"d_{i}.png",(480,900))
for i, a in enumerate((0,-35,-78)): rig.rotation_euler.z = math.radians(a); mb.camera(sc,(0,0,1.53),1.75,0,85,.0,"Cam_Brawler"); shot(f"f_{i}.png",(700,760))
rig.rotation_euler.z = 0; look("clay")
for i, a in enumerate((0,-38,-90,180)): body.rotation_euler.z = math.radians(a); mb.camera(sc,(3,0,.98),6.0,0,85,.03,"Cam_Brawler"); shot(f"c_{i}.png",(480,900))
for o in bcol.objects:
    if "Hair" in o.name and "Cap" not in o.name: o.hide_render = True
for i, a in enumerate((0,-35,-90)): body.rotation_euler.z = math.radians(a); mb.camera(sc,(3,0,1.53),1.75,0,85,.0,"Cam_Brawler"); shot(f"h_{i}.png",(700,760))
print("stills",round(time.time()-t0),flush=True); look("dressed"); sc.eevee.taa_render_samples = 8; sc.render.image_settings.quality = 92; n = 0
for f in range(0,240): sc.frame_set(f); mb.camera(sc,(0,0,1.05),6.6,-20*math.cos(f/240*2*math.pi),70,.03,"Cam_Brawler"); shot(f"frames/{n:04d}.jpg",(1080,1080),"JPEG"); n += 1
for g in range(0,184): f = 54+g*.5; sc.frame_set(int(f),subframe=f-int(f)); mb.camera(sc,(0,0,1.22),4.6,20-40*g/184,70,.02,"Cam_Brawler"); shot(f"frames/{n:04d}.jpg",(1080,1080),"JPEG"); n += 1
print("video",round(time.time()-t0),flush=True)
