"""Plain gray stage for the suit test body: soft light, plain backdrop, two grays. Works in bpy with Cycles and in Blender with EEVEE."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
lin = lambda h: tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def gray(name, h, rough=.75, quick=False):
    """quick: soft sky light is worked out in the material (brighter facing up and toward the camera), so video frames need few samples and stay free of grain."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; q = t.nodes["Principled BSDF"]; q.inputs[0].default_value = (*lin(h),1); q.inputs["Roughness"].default_value = rough; q.inputs["Specular IOR Level"].default_value = .25
    if quick:
        q.inputs["Specular IOR Level"].default_value = 0; g, x, d, a, c = (t.nodes.new("ShaderNode"+k) for k in ("NewGeometry","SeparateXYZ","VectorMath","Math","Math")); L = t.links.new; d.operation = "DOT_PRODUCT"; L(g.outputs["Normal"],x.inputs[0]); L(g.outputs["Normal"],d.inputs[0]); L(g.outputs["Incoming"],d.inputs[1])
        a.operation = c.operation = "MULTIPLY_ADD"; L(x.outputs[2],a.inputs[0]); a.inputs[1].default_value = .11; a.inputs[2].default_value = .13; L(d.outputs["Value"],c.inputs[0]); c.inputs[1].default_value = .16; L(a.outputs[0],c.inputs[2]); q.inputs["Emission Color"].default_value = (*lin(h),1); L(c.outputs[0],q.inputs["Emission Strength"])
    return m
class Stage:
    def __init__(s, w, h, eevee=False, samples=16, quick=False, floor=True):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.sc = sc = bpy.context.scene; sc.name = "Suit_Test"; sc.render.fps = 30; r = sc.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 94; sc.view_settings.view_transform = "Standard"
        if eevee: r.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16
        else: r.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = not quick; sc.cycles.max_bounces = 0 if quick else 3; r.use_persistent_data = True
        W = bpy.data.worlds.new("W_Stage"); sc.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (*lin("a9b0ba"),1); W.node_tree.nodes["Background"].inputs[1].default_value = .55
        s.suns = [s.sun("L_Key",2.4,.02 if quick else .12)]+([] if quick else [s.sun("L_Fill",.45,.6)]); s.mats = {k:gray("M_"+k.capitalize(),h,r,quick) for k, h, r in (("skin","cfccc8",.75),("suit","8b93a1",.75),("wall","a4aab2",.9))}; s.obs = {}
        if floor: s.mesh("SM_Floor",[(-90,-90,0),(90,-90,0),(90,90,0),(-90,90,0)],[(0,1,2,3)],"wall",False)
        c = bpy.data.cameras.new("Cam"); s.cam = bpy.data.objects.new("Cam",c); sc.collection.objects.link(s.cam); sc.camera = s.cam
    def sun(s, n, e, a): l = bpy.data.lights.new(n,"SUN"); l.energy = e; l.angle = a; o = bpy.data.objects.new(n,l); s.sc.collection.objects.link(o); return o
    def mesh(s, n, v, t, mat, smooth=True): me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(v).tolist(),[],np.asarray(t).tolist()); me.polygons.foreach_set("use_smooth",[smooth]*len(t)); me.materials.append(s.mats[mat]); o = bpy.data.objects.new(n,me); s.sc.collection.objects.link(o); s.obs[n] = o; return o
    def figure(s, F, tag=""):
        """Draws the figure. Skin that is fully under the suit is not drawn."""
        for i, (n, v) in enumerate(zip(F.pn,F.parts())):
            k = f"{n}{tag}"; t = F.F[i]
            if k not in s.obs:
                o = s.mesh(k,v,t[~F.hidden[t].all(1)] if i == 0 else t,"suit" if n == "Suit" else "skin")
                if n == "Suit": h = len(v)//2; o.data.polygons.foreach_set("use_smooth",((t < h).all(1)|(t >= h).all(1)).tolist())        # a crisp hem
            else: o = s.obs[k]; o.data.vertices.foreach_set("co",np.asarray(v,np.float32).ravel()); o.data.update()
    def look(s, target, dist, ang, up=.04, lens=70, flip=1):
        """ang: 0 front, + walks round to her left. The light goes along, so every side reads the same. flip=-1 lights her from the right."""
        a = math.radians(ang); t = Vector(target); s.cam.location = t+Vector((math.sin(a)*dist,-math.cos(a)*dist,up*dist)); s.cam.rotation_euler = (t-s.cam.location).to_track_quat("-Z","Y").to_euler(); s.cam.data.lens = lens; M = Matrix.Rotation(a,3,"Z")
        for o, d in zip(s.suns,((-.62*flip,-.62,.62),(.8*flip,-.5,.15))): o.rotation_euler = (-(M@Vector(d))).to_track_quat("-Z","Y").to_euler()
    def shot(s, path): s.sc.render.filepath = path; bpy.ops.render.render(write_still=True)
