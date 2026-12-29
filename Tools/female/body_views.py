import sys, bpy, math, numpy as np
from female_base import *
from mathutils import Vector
from PIL import Image
def part(name, fn, lo, hi, res, tris, col):
    v, t = solid(fn, lo, hi, res, tris); n = grad(fn, v); t = orient(v, t, n); me = bpy.data.meshes.new(name); me.from_pydata([(a,-c,b) for a,b,c in v.tolist()],[],t.tolist()); me.polygons.foreach_set("use_smooth",[True]*len(t)); me.materials.append(col); bpy.context.scene.collection.objects.link(bpy.data.objects.new(name,me)); return v, t
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30,.33,.38,1)
def mat(n, c): m = bpy.data.materials.new(n); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"]; q.inputs[0].default_value = (*c,1); q.inputs["Roughness"].default_value = .7; return m
clay, dark = mat("Clay",(.52,.50,.48)), mat("Under",(.115,.135,.175))
bra = lambda P: np.maximum(np.maximum(d_trunk(P)-.0040,-(d_trunk(P)+.005)),np.maximum(BUST_LOW-P[...,1],np.minimum(np.maximum(P[...,1]-np.where(P[...,2] > 0,y(.738)+.50*np.minimum(np.abs(P[...,0]),.07),y(.718)),np.abs(P[...,0])-.17*max(1,SH["ribs"]*1.08)),np.maximum(np.maximum(P[...,1]-y(.850),y(.72)-P[...,1]),np.abs(np.abs(P[...,0])-.066)-.0085))))
brief = lambda P: np.maximum(np.maximum(d_trunk(P)-.0040,-(d_trunk(P)+.005)),np.maximum(P[...,1]-y(.560),y(.474)-.036*np.exp(-(P[...,0]/.022)**2)+np.maximum(0,np.abs(P[...,0])-.034)*.74-P[...,1]))
B_ = part("body",d_body,(0,0,-.20),(.46,1.50,.22),.0052,42000,clay); part("hand",d_hand,(.18,.70,-.10),(.60,1.02,.12),.0030,6000,clay); part("head",d_head,(0,1.36,-.17*max(1,SH["ribs"]*1.08)),(.12,1.74,.12),.0028,12000,clay); part("ear",d_ear,(.05,1.48,-.08),(.13,1.68,.04),.0020,1600,clay); part("bra",bra,(0,BUST_LOW-.03,-.14),(.24,1.47,.24),.0036,9000,dark); part("brief",brief,(0,.76,-.19),(.20,.99,.12),.0036,7000,dark)
for e, r in ((3.0,(50,0,-38)),(.9,(60,0,130))): l = bpy.data.lights.new("s","SUN"); l.energy = e; l.angle = .15; ob = bpy.data.objects.new("s",l); ob.rotation_euler = [math.radians(a) for a in r]; sc.collection.objects.link(ob)
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"
def shot(yaw, pitch, tgt, scale, wh): a, q = math.radians(yaw), math.radians(pitch); d = Vector((math.sin(a)*math.cos(q),-math.cos(a)*math.cos(q),math.sin(q))); co.location = Vector(tgt)+d*5; co.rotation_euler = d.to_track_quat("Z","Y").to_euler(); c.ortho_scale = scale; sc.render.resolution_x, sc.render.resolution_y = wh; sc.render.filepath = "/tmp/v.png"; bpy.ops.render.render(write_still=True); return Image.open("/tmp/v.png").convert("RGB").copy()
s = Image.new("RGB",(2000,900)); [s.paste(shot(a,0,(0,0,.87),1.90,(400,900)),(i*400,0)) for i, a in enumerate((0,40,90,140,180))]; s.save("body.png")
if len(sys.argv) > 1:
    s = Image.new("RGB",(1500,1500))
    for j, p in enumerate((-28,0,30)):
        for i, a in enumerate((-40,0,40)): s.paste(shot(a if j else (a+180 if a == 0 else a),p,(0,0,1.20),1.10,(500,500)),(i*500,j*500))
    s.save("nine.png")
