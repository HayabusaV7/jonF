"""Materials for cut faces and simple cartoon materials for hard objects."""
import bpy, numpy as np, mouse_blender as mb
from mathutils import Vector
def cap_mat():
    """Cut face in flat cartoon rings: skin, flesh, core, bone. No blood."""
    m = bpy.data.materials.new("M_Cut_Flesh"); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"); L(e.outputs[0],o.inputs[0]); col = None
    for attr, stops in (("cut_depth",((0,"f0b48f"),(.0034,"fbe0c4"),(.0060,"d9525c"),(.0190,"c0404f"))),("cut_bone",((0,"f8eed8"),(.5,"f8eed8"),(.503,"7d2436"),(.5055,"000000")))):
        a = N.new("ShaderNodeAttribute"); a.attribute_name = attr; r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; E = r.color_ramp.elements; f = a.outputs["Fac"]
        if attr == "cut_bone": q = N.new("ShaderNodeMath"); q.inputs[1].default_value = .5; L(f,q.inputs[0]); f = q.outputs[0]
        else: q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY"; q.inputs[1].default_value = 10; L(f,q.inputs[0]); f = q.outputs[0]; stops = tuple((p*10,h) for p, h in stops)
        E[0].position, E[0].color = stops[0][0], (*mb.lin(stops[0][1]),1); E[1].position, E[1].color = stops[1][0], (*mb.lin(stops[1][1]),1)
        for p, h in stops[2:]: E.new(p).color = (*mb.lin(h),1)
        L(f,r.inputs[0])
        if col is None: col = r.outputs[0]
        else: g = N.new("ShaderNodeMath"); g.operation = "LESS_THAN"; g.inputs[1].default_value = .5055; L(f,g.inputs[0]); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; L(g.outputs[0],x.inputs[0]); L(col,x.inputs[6]); L(r.outputs[0],x.inputs[7]); col = x.outputs[2]
    L(col,e.inputs[0]); return m
def rings(name, stops, attr="cut_depth", repeat=None):
    """Flat color bands by distance from the edge, in meters. repeat: tree rings that many meters apart."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e, a, r, q = [N.new(k) for k in ("ShaderNodeOutputMaterial","ShaderNodeEmission","ShaderNodeAttribute","ShaderNodeValToRGB","ShaderNodeMath")]; a.attribute_name = attr
    q.operation = "PINGPONG" if repeat else "MULTIPLY"; q.inputs[1].default_value = repeat or 10; L(a.outputs["Fac"],q.inputs[0]); k = N.new("ShaderNodeMath"); k.operation = "DIVIDE"; k.inputs[1].default_value = repeat or 1; L(q.outputs[0],k.inputs[0]); L(k.outputs[0],r.inputs[0]); r.color_ramp.interpolation = "CONSTANT"; E = r.color_ramp.elements
    E[0].position, E[0].color = 0, (*mb.lin(stops[0][1]),1); E[1].position, E[1].color = stops[1][0]*(1 if repeat else 10), (*mb.lin(stops[1][1]),1)
    for p, h in stops[2:]: E.new(p*(1 if repeat else 10)).color = (*mb.lin(h),1)
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
def inside_mat(kind):
    return {"wood":lambda: rings("M_Cut_Wood",((0,"e2b77c"),(.45,"c99557"),(.80,"b37d43")),repeat=.018),"metal":lambda: rings("M_Cut_Metal",((0,"f4f7fb"),(.0030,"aab6c8"),(.0090,"8a97ad"))),"glass":lambda: rings("M_Cut_Glass",((0,"eafffb"),(.0030,"9adfd2"),(.0120,"6cc4b8"))),"stone":lambda: rings("M_Cut_Stone",((0,"b9b4ac"),(.0100,"8f8a84"),(.0400,"7b7670"))),"cloth":lambda: rings("M_Cut_Cloth",((0,"e6d3b5"),(.0020,"cdb690")))}[kind]()
def flat_toon(rgb):
    """Cartoon shading in one color, for objects built in the game's own code."""
    n = "M_Flat_%02x%02x%02x" % tuple(int(255*min(max(c,0),1)) for c in rgb); m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e, r, g, d, k = [N.new(x) for x in ("ShaderNodeOutputMaterial","ShaderNodeEmission","ShaderNodeValToRGB","ShaderNodeNewGeometry","ShaderNodeVectorMath","ShaderNodeMath")]; d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = mb.LIGHT; L(g.outputs["Normal"],d.inputs[0]); k.operation = "MULTIPLY_ADD"; k.inputs[1].default_value = k.inputs[2].default_value = .5; L(d.outputs["Value"],k.inputs[0]); L(k.outputs[0],r.inputs[0]); r.color_ramp.interpolation = "CONSTANT"; E = r.color_ramp.elements; c = np.array(rgb,float)
    E[0].color = (*(c*np.array([.42,.36,.55])),1); E[1].position = .40; E[1].color = (*(c*np.array([.68,.62,.76])),1); E.new(.60).color = (*c,1); L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
def mesh(p, name, mat, col, shift=(0,0,0), outline=True):
    """One cut part as a Blender object."""
    me = bpy.data.meshes.new(name); proud = p["n"]*.0003 if p.get("cap") and p["cap"] != "flesh" else 0      # cloth lies a hair above skin on the cut face, so they never flicker
    v = (p["v"]+np.asarray(shift)+proud).astype(np.float32); t = p["t"].astype(np.int32); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(len(t)*3); me.loops.foreach_set("vertex_index",t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start",np.arange(len(t),dtype=np.int32)*3); capped = p.get("cap"); me.polygons.foreach_set("use_smooth",np.full(len(t),bool(p.get("smooth")) and not capped)); me.uv_layers.new(name="UVMap").uv.foreach_set("vector",p["uv"].astype(np.float32).ravel()); me.update(calc_edges=True)
    if p.get("n") is not None and not capped: me.normals_split_custom_set_from_vertices(p["n"].tolist())
    if capped and p.get("depth") is not None:
        for k, a in (("cut_depth",p["depth"]),("cut_bone",p["bone"])): me.attributes.new(k,"FLOAT","POINT").data.foreach_set("value",np.asarray(a,np.float32))
    me.materials.append(mat); me.materials.append(mb.outline_mat()); ob = bpy.data.objects.new(name,me); col.objects.link(ob)
    if outline and p.get("ol",0) > 0 and not capped: s = ob.modifiers.new("Outline","SOLIDIFY"); s.thickness = p["ol"]*1.25; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_quality_normals = False
    return ob
