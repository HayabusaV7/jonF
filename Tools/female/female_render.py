"""Background Blender: builds the female base and her five balance stances in a new file and renders them.
blender -b --factory-startup -P female_render.py -- <this folder> <blend to write> <output folder>"""
import bpy, sys, os, math
src, blend, out = sys.argv[sys.argv.index("--")+1:][:3]; sys.path.insert(0,src); import female_blender as fb
from mathutils import Vector
os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Female_Base"; f = os.path.join(src,"female_base.npz")
rig, col = fb.build(f,sc,0); poses = [fb.build(f,sc,3+i*.82,"_"+k,k) for i, k in enumerate(fb.STANCES)]
for n, e, r in (("L_Key",3.0,(50,0,-38)),("L_Fill",.9,(60,0,130))): l = bpy.data.lights.new(n,"SUN"); l.energy = e; l.angle = .15; o = bpy.data.objects.new(n,l); o.rotation_euler = [math.radians(a) for a in r]; sc.collection.objects.link(o)
w = bpy.data.worlds.new("W_Clay"); sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (.30,.33,.38,1); sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32; sc.view_settings.view_transform = "Standard"
c = bpy.data.cameras.new("Cam_Base"); co = bpy.data.objects.new("Cam_Base",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"
def shot(name, yaw, pitch, tgt, scale, wh): a, q = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(a)*math.cos(q),-math.cos(a)*math.cos(q),math.sin(q))); co.location = Vector(tgt)+d*5; co.rotation_euler = d.to_track_quat("Z","Y").to_euler(); c.ortho_scale = scale; sc.render.resolution_x, sc.render.resolution_y = wh; sc.render.filepath = os.path.join(out,name); bpy.ops.render.render(write_still=True)
def show(k):
    for o in col.objects: o.hide_render = k != "base"
    for _, p in poses:
        for o in p.objects: o.hide_render = k != "poses"
show("poses"); shot("st.png",0,0,(4.64,0,.80),4.2,(2000,870)); show("base")
for i, a in enumerate((0,40,90,140,180)): shot(f"b_{i}.png",a,0,(0,0,.795),1.72,(400,900))
for j, p in enumerate((-28,0,30)):
    for i, a in enumerate((-40,0,40)): shot(f"n_{j}{i}.png",180 if (j == 0 and a == 0) else a,p,(0,0,1.11),1.0,(500,500))
for o in bpy.data.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=blend,check_existing=False); print("DONE",flush=True)
