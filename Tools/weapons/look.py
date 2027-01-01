"""Shared by the weapon and first person tools: the painted materials of the world, preview pictures and the export to Unreal."""
import bpy, os, sys, math, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"..","world")); from kit import Mesh, R, closed
# texture, dark and light paint, worn edge, roughness, metal. Goes to Unreal as MI_Weapon_<name>, made from M_JF_World
MATS = {"Blade":("Metal","59677c","a9b9cc","f6fbff",.24,.85),"Dark_Steel":("Metal","23242e","4b4e5e","a7adbd",.42,.8),"Brass":("Metal","7a4a1e","c98a3a","ffdf98",.30,.9),"Grip":("Cloth","2a1a1c","5a3430","9c6a52",.62,0),"Cord":("Cloth","123a40","2f6a6c","7fc4bc",.7,0),
        "Skin":("Plaster","a8664a","dd9c78","f4bf9c",.62,0),"Glove":("Cloth","2b1d1f","5b3a34","a87a5c",.58,0),"Bracer":("Cloth","4a2620","8a4c34","c98a5c",.52,0),"Sleeve":("Cloth","1b2b3a","3a5570","7f9cb4",.92,0),"Cloth_Red":("Cloth","6a2028","b04038","e07a66",.95,0),"Cloth_Linen":("Cloth","8a7a5c","cdbb94","ece0bf",.95,0),"Cloth_Teal":("Cloth","143a42","2f7076","7fc4bc",.95,0),"Leather":("Cloth","4a2620","7e4430","b0704a",.6,0),"Oak":("Wood","5a3524","9c6138","d39a5c",.5,0)}
GLOW = {"@Crystal":("56e6e0",5.)}
lin = lambda h: tuple(((c/12.92) if c <= .04045 else ((c+.055)/1.055)**2.4) for c in (int(h[i:i+2],16)/255 for i in (0,2,4)))+(1,)
def material(k, tex):
    n = "M_Weapon_"+k.strip("@"); m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); o = N.new("ShaderNodeOutputMaterial")
    if k in GLOW: e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = lin(GLOW[k][0]); e.inputs[1].default_value = GLOW[k][1]; L(e.outputs[0],o.inputs[0]); return m
    tx, dk, lt, ed, ro, me = MATS[k]; b = N.new("ShaderNodeBsdfPrincipled"); L(b.outputs[0],o.inputs[0]); v = N.new("ShaderNodeVertexColor"); v.layer_name = "Col"; sp = N.new("ShaderNodeSeparateColor"); L(v.outputs[0],sp.inputs[0]); i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(tex,f"T_World_{tx}.png"),check_existing=True); i.image.colorspace_settings.name = "Non-Color"; s2 = N.new("ShaderNodeSeparateColor"); L(i.outputs[0],s2.inputs[0])
    def mix(a, b_, f, mode="MIX"):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = mode
        for s, q in ((0,f),(6,a),(7,b_)):
            if isinstance(q,(tuple,float,int)): x.inputs[s].default_value = q
            else: L(q,x.inputs[s])
        return x.outputs[2]
    def ma(op, a, b_=0., c=0.):
        x = N.new("ShaderNodeMath"); x.operation = op; x.use_clamp = True
        for s, q in enumerate((a,b_,c)):
            if isinstance(q,(int,float)): x.inputs[s].default_value = q
            else: L(q,x.inputs[s])
        return x.outputs[0]
    f = ma("ADD",ma("MULTIPLY_ADD",sp.outputs[0],.7,-.35),s2.outputs[0]); c = mix(mix(lin(dk),lin(lt),f),lin(ed),ma("MULTIPLY",sp.outputs[1],.7)); c = mix(c,sp.outputs[2],1.,"MULTIPLY"); L(c,b.inputs["Base Color"]); b.inputs["Roughness"].default_value = ro; b.inputs["Metallic"].default_value = me; return m
def obj(name, me, mat, tex, col=None):
    me.materials.clear(); me.materials.append(material(mat,tex)); o = bpy.data.objects.new(name,me); (col or bpy.context.scene.collection).objects.link(o); o["material"] = mat; return o
def stage(sc, samples=32, wh=(1280,720)):
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = wh; w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = lin("3a4664"); w.node_tree.nodes["Background"].inputs[1].default_value = .9
    for n, c, e, s, at in (("Key","ffd2a0",95,.5,(-1.2,-1.6,1.6)),("Rim","8fb4ff",120,.6,(1.6,1.4,1.2)),("Fill","ffb070",25,1.,(.5,-2,-.6))):
        q = bpy.data.lights.new(n,"AREA"); q.color = lin(c)[:3]; q.energy = e; q.size = s; o = bpy.data.objects.new(n,q); o.location = at; o.rotation_euler = (-Vector(at)).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o)
    cam = bpy.data.objects.new("Cam",bpy.data.cameras.new("Cam")); cam.data.clip_start = .01; sc.collection.objects.link(cam); sc.camera = cam; return cam
def shot(sc, cam, a, b, path, lens=50, roll=0., ortho=None):
    cam.location = a; q = (Vector(b)-Vector(a)).to_track_quat("-Z","Y"); cam.rotation_euler = q.to_euler(); cam.data.lens = lens; cam.data.type = "ORTHO" if ortho else "PERSP"; cam.data.ortho_scale = ortho or 1.
    if roll: cam.rotation_euler = (q.to_matrix()@R("Z",roll)).to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
def export(objects, folder):
    os.makedirs(folder,exist_ok=True)
    for o in objects:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=os.path.join(folder,o.name+".fbx"),use_selection=True,object_types={"MESH"},mesh_smooth_type="OFF",colors_type="SRGB",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE")
