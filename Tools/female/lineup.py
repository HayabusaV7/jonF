"""Plain gray line-up of body types and random bodies. python lineup.py out.png petite athletic curvy:3 ...   (needs bpy)"""
import subprocess, sys, os, math
out, kinds = sys.argv[1], sys.argv[2:]; import body_shape as bs
for k in kinds: subprocess.run([sys.executable,"export_base.py"],env=dict(os.environ,JONF_BODY=k),check=True)
import bpy, female_blender as fb; from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; n = len(kinds); st = ("2_Left_Leg","3_Right_Leg")
for i, k in enumerate(kinds):
    f = bs.label(bs.parse(k)).lower()+".npz"
    for r, z in ((0,0),(1,-2.15),(2,-4.30)): rig, _ = fb.build(f,sc,i*.95,"" if r == 0 else f"_{r}",st[i%2] if r == 0 else "1_Even"); rig.location.z = z; rig.rotation_euler.z = (0,-math.radians(50),math.pi)[r]
sc.render.engine = "CYCLES"; sc.cycles.samples = 14; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30,.33,.38,1)
for e, q in ((3.0,(50,0,-38)),(.9,(60,0,130))): l = bpy.data.lights.new("s","SUN"); l.energy = e; l.angle = .15; o = bpy.data.objects.new("s",l); o.rotation_euler = [math.radians(a) for a in q]; sc.collection.objects.link(o)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"; W, H = n*.95, 6.45; c.ortho_scale = max(W,H); co.location = ((n-1)*.95/2,-9,-1.2); co.rotation_euler = (math.pi/2,0,0); sc.render.resolution_x, sc.render.resolution_y = int(W*330), int(H*330); sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
