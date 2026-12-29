"""Turns any model into parts the slicer can cut: files from Blender (.glb, .blend objects), the game's own level pieces, or a character .npz."""
import numpy as np, re
#   What a hard object looks like inside. First match wins.
INNER = (("glass",("Bottle","Glass","Window_")),("metal",("Hoop","Band","Rail_Light","Chain","Lantern","Handle","Rod","Pistol","Barrel_Ring")),("cloth",("Banner","Rug","Notice","Foam")),("wood",("Table","Stool","Barrel","Mug","Beam","Post","Door","Shelf","Bar_","Board","Bench")),("stone",("Wall","Floor","Footing","Tower","Pier")))
def inner(name): return next((k for k, w in INNER if any(a in name for a in w)),"stone")
def weld(v, t, *extra):
    """Joins points that sit in the same place, so an edge split for shading does not count as a gap."""
    _, f, i = np.unique(np.round(v/1e-5).astype(np.int64),axis=0,return_index=True,return_inverse=True); t = i.reshape(-1)[t]; ok = (t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2]); return v[f], t[ok], ok, [None if e is None else e[f] for e in extra]
def hard(name, v, t, color=(.5,.5,.5), kind=None):
    v, t, _, _ = weld(np.asarray(v,float),np.asarray(t)); return dict(name=name,tex=None,color=color,ol=.0022,smooth=False,v=v,t=t,uv=np.zeros((len(t),3,2)),w=np.ones((len(v),1)),n=None,inner=kind or inner(name))
def level(path):
    """Reads what Clay/tests/export_meshes.ts prints. Y-up becomes Z-up."""
    D = {}
    for l in open(path,encoding="utf8"):
        if "@@MESH;" in l: n, chain, col, txt = l.rstrip("\r\n").split("@@MESH;")[1].split(";",3); D.setdefault(int(n),[chain,col,[]])[2].append(txt)
    o = []
    for n in sorted(D): chain, col, txt = D[n]; a, b = "".join(txt).split("|"); v = np.array(a.split(","),float).reshape(-1,3)/1e5; o.append((chain,hard(chain.split("/")[-1],np.stack([v[:,0],-v[:,2],v[:,1]],1),np.array(b.split(","),int).reshape(-1,3),tuple(map(float,col.split(","))))))
    return o
def pick(parts, start): return [dict(p) for c, p in parts if p["name"] == start or p["name"].startswith(start+"_")]
def from_blender(objs, names=None, flesh=False):
    """Any Blender meshes in their current pose. names: bone names, for weights."""
    import bpy; dg = bpy.context.evaluated_depsgraph_get(); out = []
    for ob in objs:
        e = ob.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = np.array(ob.matrix_world); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",v); v = v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; k = len(me.loop_triangles); t = np.empty(k*3,int); L = np.empty(k*3,int); mi = np.empty(k,int); me.loop_triangles.foreach_get("vertices",t); me.loop_triangles.foreach_get("loops",L); me.loop_triangles.foreach_get("material_index",mi); t = t.reshape(-1,3)
        uv = np.zeros((len(me.loops),2)); 
        if me.uv_layers: a = np.empty(len(me.loops)*2); me.uv_layers.active.data.foreach_get("uv",a); uv = a.reshape(-1,2)
        uv = uv[L].reshape(-1,3,2); w = None
        if names:
            g = {x.index:names.index(x.name) for x in ob.vertex_groups if x.name in names}; w = np.zeros((len(v),len(names)))
            for vx in ob.data.vertices:
                for q in vx.groups:
                    if q.group in g: w[vx.index,g[q.group]] = q.weight
            w /= np.maximum(w.sum(1,keepdims=True),1e-9)
        else: w = np.ones((len(v),1))
        smooth = bool(len(me.polygons) and me.polygons[0].use_smooth)
        for m in np.unique(mi): s = mi == m; u, i = np.unique(t[s],return_inverse=True); V, T, ok, (W,) = weld(v[u],i.reshape(-1,3),w[u]); out.append(dict(name=ob.name+("_Flesh" if flesh and not ob.name.endswith("_Flesh") else ""),mat=ob.material_slots[m].material if len(ob.material_slots) else None,tex=None,ol=.002,smooth=smooth,v=V,t=T,uv=uv[s][ok],w=W,n=None))
        e.to_mesh_clear()
    return out
BONES = ((r"UpLeg$|Thigh",.0170),(r"Leg$|Calf",.0140),(r"ForeArm$",.0095),(r"Arm$",.0120),(r"Hips$|Spine\d*$",.0190),(r"Neck$",.0145))
def skeleton(rig, names):
    o = []
    for n in names:
        r = next((r for p, r in BONES if re.search(p,n)),None)
        if r: b = rig.pose.bones[n]; o.append((np.array(rig.matrix_world@b.head),np.array(rig.matrix_world@b.tail),r))
    return o
def parents(rig, names): return [names.index(rig.data.bones[n].parent.name) if rig.data.bones[n].parent and rig.data.bones[n].parent.name in names else -1 for n in names]
