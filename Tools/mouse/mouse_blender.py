"""Builds the mouse woman inside Blender from mouse_N.npz. Every part is its own labeled, skinned mesh with a live outline modifier."""
import bpy, json, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
LIGHT = Vector((-.36,-.82,.46)).normalized()
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16) > 10 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))
def outline_mat():
    m = bpy.data.materials.get("M_Mouse_Outline")
    if m: return m
    m = bpy.data.materials.new("M_Mouse_Outline"); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new
    o,mx,tr,em,ge,lp,a1 = [N.new(k) for k in ("ShaderNodeOutputMaterial","ShaderNodeMixShader","ShaderNodeBsdfTransparent","ShaderNodeEmission","ShaderNodeNewGeometry","ShaderNodeLightPath","ShaderNodeMath")]
    em.inputs[0].default_value = (*lin("1a0c18"),1); a1.operation = "SUBTRACT"; a1.use_clamp = True; L(lp.outputs["Is Camera Ray"],a1.inputs[0]); L(ge.outputs["Backfacing"],a1.inputs[1])
    L(a1.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); m.use_backface_culling = True; m.surface_render_method = "DITHERED"; return m
def toon_mat(name, img, kind, eevee, mask=False):          # kind may name its own shade colors: "face:peach" is lit like a face and shaded like "peach"
    kind, _, own = kind.partition(":")
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Linear" if img.get("fine") else "Closest"; em = N.new("ShaderNodeEmission")
    if eevee and kind != "face":
        df = N.new("ShaderNodeBsdfDiffuse"); sr = N.new("ShaderNodeShaderToRGB"); L(df.outputs[0],sr.inputs[0]); src = sr.outputs[0]; e = (.10,.40)
    else:
        ge = N.new("ShaderNodeNewGeometry"); dp = N.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; dp.inputs[1].default_value = LIGHT; L(ge.outputs["Normal"],dp.inputs[0]); src = dp.outputs["Value"]; e = (-.35,.12) if kind != "face" else (-.6,-.25)
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; E = r.color_ramp.elements; sh = {"skin":("b98a9e","dcb0b4"),"face":("dcb0b4","f1d6d2"),"metal":("6d5f86","b9b0cc"),"hair":("b9767a","e0b0a0"),"glow":("ffffff","ffffff"),"lilac":("a197ad","c8becd"),"peach":("d6b1a4","ecd1c4"),"soft":("bfa49c","e2cfc6"),"gold":("c98c5c","e3b98c")}.get(own or kind,("6f5f8c","a596b8"))
    E[0].color = (*lin(sh[0]),1); E[1].position = max(e[0],0.0); E[1].color = (*lin(sh[1]),1); q = E.new(max(e[1],.001)); q.color = (1,1,1,1)
    if e[0] < 0:   # ramps start at zero, so shift the value up
        ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .5; ad.inputs[2].default_value = .5; L(src,ad.inputs[0]); src = ad.outputs[0]; E[1].position = e[0]*.5+.5; E[2].position = e[1]*.5+.5
    L(src,r.inputs[0]); mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1; L(tx.outputs[0],mu.inputs[6]); L(r.outputs[0],mu.inputs[7]); L(mu.outputs[2],em.inputs[0])
    if mask:
        mx, tr, gt = N.new("ShaderNodeMixShader"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; L(tx.outputs[1],gt.inputs[0]); L(gt.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs[0]); m.surface_render_method = "DITHERED"
    else: L(em.outputs[0],o.inputs[0])
    return m
def build(npz, scene, x=0.0, eevee=True):
    D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); V = M["name"]; pre = M.get("label",f"SK_Mouse_{V}"); col = bpy.data.collections.new(pre); scene.collection.children.link(col)
    ad = bpy.data.armatures.new(pre+"_Rig"); rig = bpy.data.objects.new(pre+"_Rig",ad); col.objects.link(rig); rig.location.x = x; ad.display_type = "STICK"; rig.show_in_front = True
    bpy.context.window.scene = scene if bpy.context.window else scene; vl = scene.view_layers[0]; vl.objects.active = rig
    with bpy.context.temp_override(scene=scene,view_layer=vl,active_object=rig,object=rig,selected_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        for n, par, a, b in M["bones"]:
            e = ad.edit_bones.new(n); e.head, e.tail = a, b; e.use_deform = True
            if par: e.parent = ad.edit_bones[par]
        bpy.ops.object.mode_set(mode="OBJECT")
    mats = {}
    for k in M["tex"]:
        A = D["T_"+k]; h, w = A.shape[:2]; im = bpy.data.images.new(f"T_Mouse_{V}_{k}",w,h,alpha=True); px = np.ones((h,w,4),np.float32); px[...,:A.shape[2]] = A[::-1]/255.; im.pixels.foreach_set(px.ravel()); im.pack(); im.alpha_mode = "CHANNEL_PACKED"
        if M.get("fine"): im["fine"] = True
        mats[k] = toon_mat(f"M_Mouse_{V}_{k}",im,M["shades"][k] if k in M.get("shades",{}) else "face" if k in ("Face","Lids","Iris") else "hair" if k.startswith("Hair") else "skin" if k in ("Skin","EarIn") else "glow" if k == "Glow" else "metal" if k in ("Brass","Steel","Plate") else "cloth",eevee,k in M["mask"])
    ol = outline_mat(); names = [b[0] for b in M["bones"]]
    for i, p in enumerate(M["parts"]):
        v, t, uv = D[f"{i}_v"], D[f"{i}_t"], D[f"{i}_uv"]; me = bpy.data.meshes.new(f"{pre}_{p['name']}"); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(len(t)*3); me.loops.foreach_set("vertex_index",t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start",np.arange(len(t),dtype=np.int32)*3)
        me.polygons.foreach_set("use_smooth",np.full(len(t),p["smooth"])); u = me.uv_layers.new(name="UVMap"); u.uv.foreach_set("vector",uv.ravel()); me.update(calc_edges=True)
        if f"{i}_n" in D: me.normals_split_custom_set_from_vertices(D[f"{i}_n"].tolist())
        me.materials.append(mats[p["tex"]]); me.materials.append(ol); ob = bpy.data.objects.new(me.name,me); col.objects.link(ob); ob.parent = rig; ob["slice_inside"] = p.get("inside","unchecked"); wi, ww = D[f"{i}_wi"], D[f"{i}_ww"]
        for b in np.unique(wi[ww > 1e-4]):
            g = ob.vertex_groups.new(name=names[b]); W = np.where(wi == b,ww,0).sum(1); q = np.round(W,3)
            for val in np.unique(q[q > 0]): g.add(np.where(q == val)[0].tolist(),float(val),"REPLACE")
        a = ob.modifiers.new("Armature","ARMATURE"); a.object = rig
        if p["ol"] > 0: s = ob.modifiers.new("Outline","SOLIDIFY"); s.thickness = p["ol"]*1.25; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_quality_normals = False
        if p["ol"] > 0 and f"{i}_ink" in D:                  # where the line may not be, see shared/ink.py
            g = ob.vertex_groups.new(name="Ink"); g.add(np.where(D[f"{i}_ink"] > .5)[0].tolist(),1.,"REPLACE"); s.vertex_group = "Ink"; s.thickness_vertex_group = .12
    return rig, col
def camera(scene, target, dist, ang=0, lens=85, up=.03, name="Cam"):
    c = bpy.data.objects.get(name) or bpy.data.objects.new(name,bpy.data.cameras.new(name))
    if c.name not in scene.collection.objects: scene.collection.objects.link(c)
    a = math.radians(ang); t = Vector(target); c.location = t+Vector((math.sin(a)*dist,-math.cos(a)*dist,up*dist)); c.rotation_euler = (t-c.location).to_track_quat("-Z","Y").to_euler(); c.data.lens = lens; scene.camera = c; return c
