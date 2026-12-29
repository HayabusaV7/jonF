"""Rigid-body falling for cut pieces, on simple hulls."""
import bpy, math, numpy as np
from mathutils import Vector, Quaternion
def hull(P_, ctr):
    import bmesh; bm = bmesh.new(); [bm.verts.new((v-ctr)*.985) for v in P_]; r = bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.delete(bm,geom=[g for g in set(r["geom_interior"]+r["geom_unused"]) if isinstance(g,bmesh.types.BMVert)],context="VERTS"); me = bpy.data.meshes.new("hull"); bm.to_mesh(me); bm.free(); return me
def simulate(sc, chunks, slide, frames, solo=False):
    """Blender's rigid bodies on simple hulls. Returns a list of (location, rotation) for every chunk and frame."""
    s2 = bpy.data.scenes.new("sim"); bpy.context.window.scene = s2; objs = []; ctrs = []
    with bpy.context.temp_override(scene=s2,view_layer=s2.view_layers[0]):
        bpy.ops.rigidbody.world_add(); w = s2.rigidbody_world; w.collection = bpy.data.collections.new("rb"); w.point_cache.frame_start = 0; w.point_cache.frame_end = frames; w.substeps_per_frame = 20; w.solver_iterations = 30; w.effector_weights.gravity = 1
        def add(o, kind): s2.collection.objects.link(o); w.collection.objects.link(o); s2.view_layers[0].update(); return o.rigid_body
        f = bpy.data.objects.new("floor",bpy.data.meshes.new("floor")); f.data.from_pydata([(x,y,z) for x in (-9,9) for y in (-9,9) for z in (-1,0)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); r = add(f,0); r.type = "PASSIVE"; r.collision_shape = "CONVEX_HULL"; r.use_margin = True; r.collision_margin = .001; r.friction = .8; r.restitution = .1; r.collision_collections = [i < 3 for i in range(20)]
        for i, c in enumerate(chunks):
            soft = ("Hair","Tail"); ctr = None; Q = [p["v"] for p in c if p["name"].split("_")[0] not in soft and not p.get("cap")] or [p["v"] for p in c]; V = np.concatenate(Q); ctr = (V.min(0)+V.max(0))/2; ctrs.append(ctr); o = bpy.data.objects.new(f"c{i}",hull(V[::3] if len(V) > 900 else V,ctr)); o.location = ctr; o.rotation_mode = "QUATERNION"; r = add(o,1)
            r.type = "ACTIVE"; r.collision_shape = "CONVEX_HULL"; r.collision_margin = .002; r.use_margin = True; r.mass = max(1,50*np.prod(np.ptp(V,axis=0))/.35); r.friction = .75; r.restitution = .08; r.linear_damping = .05; r.angular_damping = .12; r.collision_collections = [k == (min(i,1) if solo else 0) for k in range(20)]; objs.append(o)
            v0, spin, rel = slide[i][:3]; piv = slide[i][3] if len(slide[i]) > 3 else None; r.kinematic = True; r.keyframe_insert("kinematic",frame=0); n = 10 if piv is None else 26; heel = np.array([ctr[0],V[:,1].min() if piv == "toe" else ctr[1],V[:,2].min()+.004])
            if piv == "toe":                             # legs are frozen stiff, so they tip over their toes like a felled tree
                th, om = .012, .10; y_, z_ = V[:,1]-heel[1], V[:,2]-heel[2]; far = z_ > .25; stop = next((a for a in np.arange(1.45,2.0,.004) if (y_[far]*math.sin(a)+z_[far]*math.cos(a)).min() < .002),math.pi/2)
                for q in range(0,frames+1):
                    if q >= rel:
                        for _ in range(10): om += 9.81/(ctr[2]*1.33)*math.sin(th)/300; th += om/300
                        if th > stop: th = stop; om = -om*.18 if om > .5 else 0
                    rq = Quaternion((1,0,0),th if q >= rel else 0); o.location = Vector(heel)+rq@Vector(ctr-heel); o.rotation_quaternion = rq; o.keyframe_insert("location",frame=q); o.keyframe_insert("rotation_quaternion",frame=q)
            elif rel is not None:                          # pushed along the blade first, then let go
                for q in range(0,rel+1): t = max(0,(q-(rel-n))/n); t = t*t*n/30/2; rq = Quaternion(Vector(spin).normalized(),Vector(spin).length*t) if any(spin) else Quaternion(); o.location = Vector(ctr)+Vector(v0)*t if piv is None else Vector(heel)+rq@Vector(ctr-heel); o.rotation_quaternion = rq; o.keyframe_insert("location",frame=q); o.keyframe_insert("rotation_quaternion",frame=q)
                r.kinematic = False; r.keyframe_insert("kinematic",frame=rel+1)
        out = []
        for q in range(0,frames+1): s2.frame_set(q); dg = bpy.context.evaluated_depsgraph_get(); out.append([(np.array(o.evaluated_get(s2.view_layers[0].depsgraph).matrix_world.translation),o.evaluated_get(s2.view_layers[0].depsgraph).matrix_world.to_quaternion()) for o in objs])
    bpy.context.window.scene = sc; bpy.data.scenes.remove(s2); return ctrs, out
