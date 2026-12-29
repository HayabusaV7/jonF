import bpy, sys, math
sys.path.insert(0,"."); import mouse_blender as mb
from mathutils import Vector
from PIL import Image
paint = len(sys.argv) > 1 and sys.argv[1] == "paint"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 10; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 40; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.78,.78,.78,1)
rig, col = mb.build("mouse_0.npz",sc,0,False)
wm = bpy.data.materials.new("White"); wm.use_nodes = True; N = wm.node_tree.nodes; N.clear(); e = N.new("ShaderNodeEmission"); o_ = N.new("ShaderNodeOutputMaterial"); e.inputs[0].default_value = (1,1,1,1); wm.node_tree.links.new(e.outputs[0],o_.inputs[0])
for o in col.objects:
    if o.type != "MESH": continue
    n = o.name.split("Body_")[-1]; o.hide_render = not (n.startswith("Head_Flesh") or n.startswith("Neck") or n.startswith("Eye"))
    if not paint and n.startswith(("Head","Neck")): o.data.materials[0] = wm
    if "Outline" in o.modifiers: o.modifiers["Outline"].thickness = .0055
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"; c.ortho_scale = .56; sc.render.resolution_x = sc.render.resolution_y = 400; s = Image.new("RGB",(2000,2000)); t = Vector((0,.01,1.515))
for j, p in enumerate((-34,-16,0,18,36)):
    for i, y in enumerate((88,38,0,-38,-88)):
        a, q = math.radians(y), math.radians(p); d = Vector((math.sin(a)*math.cos(q),-math.cos(a)*math.cos(q),math.sin(q))); co.location = t+d*3; co.rotation_euler = d.to_track_quat("Z","Y").to_euler(); sc.render.filepath = "/tmp/s.png"; bpy.ops.render.render(write_still=True); s.paste(Image.open("/tmp/s.png").convert("RGB"),(i*400,j*400))
s.save("sheet25.png")
