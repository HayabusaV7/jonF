"""Test props for the Unreal slash level: a plain test sword in four parts, and the yard. Every piece is its own labeled mesh.  python export_props.py <out folder>"""
import bpy, sys, os, math
out = sys.argv[1]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mesh(name, V, F, uv=1.0):
    me = bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.update(); u = me.uv_layers.new(name="UV0"); n = [p.normal.copy() for p in me.polygons]
    for p in me.polygons:
        a = max(range(3),key=lambda i: abs(n[p.index][i])); ax = [i for i in range(3) if i != a]
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; u.data[l].uv = (c[ax[0]]/uv,c[ax[1]]/uv)
    me.materials.append(bpy.data.materials.new("M")); o = bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o
def box(x, y, z, w, d, h):
    a, b, c = w/2, d/2, h; V = [(x+i*a,y+j*b,z+k*c) for k in (0,1) for j in (-1,1) for i in (-1,1)]; return V, [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
def join(*parts):
    V, F = [], []
    for v, f in parts: F += [tuple(i+len(V) for i in q) for q in f]; V += v
    return V, F
def tube(r0, r1, z0, z1, n=8, sy=1.):
    V = [(r*math.cos(a),r*sy*math.sin(a),z) for r, z in ((r0,z0),(r1,z1)) for a in [2*math.pi*i/n for i in range(n)]]; return V, [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
# sword: the blade runs along +Z, the edge along X, the grip is at the origin
w, t, L, T = .022, .0045, .80, .93; V = [(-w,0,.03),(0,-t,.03),(w,0,.03),(0,t,.03),(-w*.8,0,L),(0,-t*.8,L),(w*.8,0,L),(0,t*.8,L),(0,0,T)]; F = [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,8),(5,6,8),(6,7,8),(7,4,8),(0,3,2,1)]
P = [mesh("SM_Test_Sword_Blade",V,F),mesh("SM_Test_Sword_Guard",*join(box(0,0,0,.19,.030,.030),box(0,0,-.008,.052,.044,.046))),mesh("SM_Test_Sword_Grip",*tube(.0155,.0135,-.175,0,8,.78)),mesh("SM_Test_Sword_Pommel",*join(tube(.014,.025,-.195,-.18,8),tube(.025,.014,-.213,-.195,8)))]
# yard
P += [mesh("SM_Yard_Post",*join(box(0,0,.22,.32,.32,2.7),box(0,0,0,.52,.52,.22),box(0,0,2.92,.52,.52,.22))),mesh("SM_Yard_Beam",*box(0,0,0,1.0,.28,.24)),mesh("SM_Yard_Banner",[(-.36,-.006,0),(.36,-.006,0),(.36,-.006,-1.35),(0,-.006,-1.65),(-.36,-.006,-1.35),(-.36,.006,0),(.36,.006,0),(.36,.006,-1.35),(0,.006,-1.65),(-.36,.006,-1.35)],[(4,3,2,1,0),(5,6,7,8,9),(0,1,6,5),(1,2,7,6),(2,3,8,7),(3,4,9,8),(4,0,5,9)]),mesh("SM_Yard_Floor_Tile",*box(0,0,-.10,2.0,2.0,.10)),mesh("SM_Yard_Wall",*join(box(0,0,0,4.0,.30,1.1),box(0,0,1.1,4.1,.40,.14)))]
for o in P:
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.export_scene.fbx(filepath=os.path.join(out,o.name+".fbx"),use_selection=True,object_types={"MESH"},mesh_smooth_type="FACE",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"Yard_And_Test_Sword.blend"),check_existing=False); print(len(P),"props")
