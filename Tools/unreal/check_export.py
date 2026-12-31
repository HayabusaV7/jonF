"""Reads a finished export back in and checks what the game relies on. python check_export.py <out folder> <Name>      needs bpy
Part numbers in the mesh and in the parts list agree, damage states and bones come last, bones hang on one bone each, and no skin or underwear that is left out (slot Hidden) can be seen, whole or badly torn."""
import bpy, json, sys, os, numpy as np; from mathutils import Vector; from mathutils.bvhtree import BVHTree
out, who = sys.argv[1:3]; J = json.load(open(os.path.join(out,f"{who}_Parts.json"))); N = [p["name"] for p in J["parts"]]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=os.path.join(out,f"SK_{who}.fbx"),use_anim=False)
o = max((o for o in bpy.data.objects if o.type == "MESH"),key=lambda o: len(o.data.vertices)); me = o.data; me.calc_loop_triangles(); get = lambda c, a, n, t=float: (lambda x: (c.foreach_get(a,x),x)[1])(np.zeros(len(c)*n,t)); M = np.array(o.matrix_world); V = get(me.vertices,"co",3).reshape(-1,3)@M[:3,:3].T+M[:3,3]; V = V*(.01 if V[:,2].max() > 3 else 1); T = get(me.loop_triangles,"vertices",3,np.int32).reshape(-1,3); L = get(me.loop_triangles,"loops",3,np.int32).reshape(-1,3); S = get(me.loop_triangles,"material_index",1,np.int32); U = get(me.uv_layers[1].data,"uv",2).reshape(-1,2); part = np.round(U[L[:,0],0]*256-.5).astype(int); bad = []
if part.max() != len(N)-1 or len(np.unique(part)) != len(N): bad.append(f"mesh has parts up to {part.max()}, the list has {len(N)}")
print(len(N),"parts,",len(T),"triangles, whole outfit",int(np.isin(part,[i for i, n in enumerate(N) if not n.endswith(("_D1","_D2")) and not n.startswith("Bone_")]).sum()))
D = J.get("damage",{}); bones = J.get("bones_inside",[]); late = [i for d in D.values() for i in d[1:]]+bones
if late and sorted(late) != list(range(len(N)-len(late),len(N))): bad.append("states and bones are not the last parts")
for g, (a, b, c) in D.items():
    if not (N[a].endswith("_D0") and N[b] == N[a][:-1]+"1" and N[c] == N[a][:-1]+"2") or any(J["parts"][x][k] != J["parts"][a][k] for x in (b,c) for k in ("garment","role","on")): bad.append(f"{g}: wrong numbers or layer")
for i in bones:
    v = np.unique(T[part == i]); w = [len([g for g in me.vertices[int(k)].groups if g.weight > .01]) for k in v[::7]]
    if max(w) != 1: bad.append(f"{N[i]} hangs on more than one bone")
g = np.random.default_rng(1).normal(size=(90,3)); g /= np.linalg.norm(g,axis=1,keepdims=True); hid = np.where((S == 7)&(part < len(N)-len(late)))[0]
for st in (0,2):
    off = set(late)|({d[0] for d in D.values()} if st else set()); off -= {d[2] for d in D.values()} if st else set(); keep = ~np.isin(part,list(off)); B = BVHTree.FromPolygons(V.tolist(),T[keep].tolist()); seen = {}
    for k in hid:
        a, b, c = V[T[k]]; n = np.cross(b-a,c-a); n /= max(np.linalg.norm(n),1e-12); p = (a+b+c)/3+n*.0004
        for d in g:
            if d@n > .12 and B.ray_cast(Vector(p),Vector(d),6.)[0] is None: seen[N[part[k]]] = seen.get(N[part[k]],0)+1; break
    print("state",st,": left out",len(hid),"triangles, of these in sight",seen or 0)
    if seen: bad.append(f"state {st}: skin that is not drawn can be seen: {seen}")
print("\n".join("BAD "+b for b in bad) or "export ok"); sys.exit(bool(bad))
