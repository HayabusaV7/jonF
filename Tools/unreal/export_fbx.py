"""Makes the Unreal files for one character, straight from her .npz: SK_<Name>.fbx with its arm shape keys, three clips, one texture sheet and a parts list.
python export_fbx.py <character.npz> <out folder>      needs bpy
The parts list also holds the size of her soft parts, see soft_spring.py. The game moves them live and ignores what the clips do to those four bones.
In Blender every part stays its own object. Unreal gets one skeletal mesh, and each point remembers which part it belongs to:
  UV0 place on her own texture, which may repeat   UV1 (part number + .5)/256, softness 0-1   UV2 ink line width in cm, box C   UV3 box A, box B
  Box = where that texture sits on the 1024 x 1024 sheet, in pixels: x, y (steps of 8) and width, height (up to 511). Cut pieces only keep 11 exact bits per number, so it is split:
  A = x/8*16 + width//32   B = y/8*16 + height//32   C = width%32*32 + height%32. The material puts it back together.
Material slots, always in this order: Skin Face Cloth Hair Metal Glow Mask Hidden. Hidden is skin that is fully under clothes. It is only used when something is cut.
Shape keys Arm_<L or R>_<Back, Side, Diagonal or Front>_<raise> and Arm_<L or R>_Up_180, and Arm_<L or R>_Roll... for an arm rolled around its length, put shoulders and armpits right when an arm goes up, see arm_keys.py. The game sets them."""
import bpy, sys, os, json, math, subprocess, numpy as np
T_ = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path[:0] = [os.path.join(T_,d) for d in ("slicing","shared","mouse","brawler")]
import layer_data, extras, mouse_blender as mb, brawler_motion as mm, character as C, slicer as S, jelly as JL, soft_spring as SS, arm_keys as AK, io_scene_fbx.export_fbx_bin as FB
from mathutils.bvhtree import BVHTree; from mathutils import Vector; from PIL import Image
npz, out = sys.argv[1:3]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; sc.unit_settings.scale_length = 1.0
rig, col = mb.build(npz,sc,0,False); D, M = C.load(npz); WHO = M["name"]; mm.ATT = 1. if WHO == "Brawler" else -1.; act = mm.apply(rig,WHO); FIG = AK.Figure(npz); NAMES = [b[0] for b in M["bones"]]
for o in list(col.objects):
    if o.type == "MESH": bpy.data.objects.remove(o)
SLOT = ["Skin","Face","Cloth","Hair","Metal","Glow","Mask","Hidden"]; KIND = lambda k: "Face" if k == "Face" else "Hair" if k.startswith("Hair") else "Skin" if k in ("Skin","EarIn") or k.startswith("Skin") else "Glow" if k == "Glow" else "Metal" if k in ("Brass","Steel","Plate","Iron") else "Cloth"
sc.frame_set(20); bpy.context.view_layer.update(); P, SK, _ = C.posed(D,M,rig); NM = [p["name"] for p in P]; body = [i for i in range(len(P)) if S.surf(P[i]) == "Body"]
# ---------------------------------------------------------------- one texture sheet
EXTRA = extras.load(D,M); tex = {k:D["T_"+k] for k in M["tex"]+[k for k in ("Fray","Bone") if EXTRA and "T_"+k in D]}; up = lambda q: -(-q//8)*8
for W, H in ((1024,1024),(2048,1024),(2048,2048),(4096,2048),(4096,4096))[:5 if M.get("fine") else 1]:                     # a character painted in fine grain may use a bigger sheet: the smallest one that fits
    x = y = h = 0; rect = {}
    for k in sorted(tex,key=lambda k: -tex[k].shape[0]):
        a = tex[k]; assert max(a.shape[:2]) < 512, k
        if x+8+a.shape[1]+2 > W: x, y, h = 0, y+h, 0
        rect[k] = (x+8,y+8,a.shape[1],a.shape[0]); x = up(x+8+a.shape[1]+2); h = max(h,up(8+a.shape[0]+2))
    if y+h <= H: break
assert y+h <= H; A = np.zeros((H,W,4),np.uint8)
for k, (a, b, w, hh) in rect.items(): t = tex[k]; t = np.concatenate([t,np.full((*t.shape[:2],1),255,np.uint8)],2) if t.shape[2] == 3 else t; A[b-2:b+hh+2,a-2:a+w+2] = np.pad(t,((2,2),(2,2),(0,0)),"wrap")
Image.fromarray(A).save(os.path.join(out,f"T_{WHO}_Sheet.png"))
# ---------------------------------------------------------------- softness, and skin that clothes cover completely
off = np.cumsum([0]+[len(P[i]["v"]) for i in body]); first, inv, BT = JL.weld(np.concatenate([D[f"{i}_v"] for i in body]),np.concatenate([P[i]["t"]+o for i, o in zip(body,off)])); BX = np.concatenate([P[i]["v"] for i in body])[first]; BW = np.concatenate([P[i]["w"] for i in body])[first]; good = (BT[:,0] != BT[:,1])&(BT[:,1] != BT[:,2])&(BT[:,0] != BT[:,2]); J = JL.Jelly(BX,BT[good],JL.human_softness(BW,NAMES),**JL.HUMAN); soft = np.where(J.soft > .03,J.soft,0)
over = [i for i, n in enumerate(NM) if n.startswith(("Top_D0","Pants_D0","Shirt_D0","Underwear"))]; torn = {m["of"]:e for m, e in EXTRA if m.get("state") == 2}
def worn_out(k):                                            # a garment as it looks badly torn, in the same pose. Skin that a tear can show must stay drawn
    e = torn.get(NM[k])
    if e is None: return P[k]["v"], P[k]["t"]
    names = [b[0] for b in M["bones"]]; W_ = rig.matrix_world; m = np.stack([np.array(W_@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in names]); A = sum(e["ww"][:,c,None,None]*m[e["wi"][:,c]] for c in range(4)); return np.einsum("nij,nj->ni",A[:,:3,:3],e["v"].astype(float))+A[:,:3,3], e["t"]
B = [BVHTree.FromPolygons(v.tolist(),t.tolist()) for v, t in map(worn_out,over)]
def covered(v, n, t, trees):
    m = np.array([any(b.ray_cast(Vector(p-q*.003),Vector(q),.05)[0] is not None or b.find_nearest(Vector(p),.010)[0] is not None for b in trees) for p, q in zip(v,n)]).astype(float); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])
    for _ in range(2): a = m.copy(); np.minimum.at(a,e[:,0],m[e[:,1]]); m = a
    return m > 0
hid = covered(BX,J.N,BT[good],B); arm_ = np.zeros(len(FIG.first),bool)
for b in FIG.sh.b.values(): arm_[b["i"][b["m"] > .10]] = True                                                                # the armpit comes out from under a sleeveless top when she reaches up, so it stays drawn
pit = np.zeros(len(FIG.V),bool); pit[FIG.skin_ix] = arm_[FIG.inv]
for j, i in enumerate(body): hid[inv[off[j]:off[j+1]][pit[FIG.at(i)]]] = False
if torn:                                                   # and what any view can reach through a tear, with two rows of triangles around it for when she bends
    rows = [(torn[NM[k]]["v"].astype(float),torn[NM[k]]["t"]) if NM[k] in torn else (D[f"{k}_v"].astype(float),P[k]["t"]) for k in over]; SHUT = BVHTree.FromPolygons(np.concatenate([v for v, _ in rows]).tolist(),np.concatenate([t+o for (_, t), o in zip(rows,np.cumsum([0]+[len(v) for v, _ in rows]))]).tolist()); WAYS = np.random.default_rng(1).normal(size=(90,3)); WAYS /= np.linalg.norm(WAYS,axis=1,keepdims=True)
    def shown(v, t, ask):
        """Points of the triangles in ask that are in sight past the torn clothes, at rest, with a margin."""
        m = np.zeros(len(v),bool)
        for k in np.where(ask)[0]:
            a, b, c = v[t[k]]; n = np.cross(b-a,c-a); n /= max(np.linalg.norm(n),1e-12)
            for q in ((a+b+c)/3,(4*a+b+c)/6,(a+4*b+c)/6,(a+b+4*c)/6):
                if any(SHUT.ray_cast(Vector(q+n*.0004),Vector(d),4.)[0] is None for d in WAYS[WAYS@n > .10]): m[t[k]] = True; break
        for _ in range(2): m[t[m[t].any(1)]] = True
        return m
    XR = np.concatenate([D[f"{i}_v"].astype(float) for i in body])[first]; hid &= ~shown(XR,BT,hid[BT].all(1))
FOLLOW = {}; FULL = JL.Follow(BX,np.concatenate([p["v"] for p in P])); so = (soft[FULL.I]*FULL.w).sum(1); k = 0; RIGID = ("Hair","Ear","Tail","Head","Eye","Boot","Horn","Hand","Glove","Antenna","Map","Cape")
# ---------------------------------------------------------------- one mesh
V, F, U0, U1, U2, U3, N, SM, WI, WW, parts = [[] for _ in range(11)]; base = 0; off_ = np.cumsum([0]+[len(D[f"{i}_v"]) for i in range(len(P))])
for i, p in enumerate(P):
    v, t, uv = D[f"{i}_v"].astype(float), p["t"], p["uv"]; n_ = len(v); s = so[k:k+n_]; k += n_
    if p["name"].startswith(RIGID): s = np.zeros(n_)
    if i in body: g = inv[off[body.index(i)]:off[body.index(i)+1]]; s = soft[g]; h_ = hid[g[t]].all(1)
    elif p["name"].startswith("Underwear"): h_ = covered(p["v"],JL.Jelly(p["v"],t,np.zeros(n_)).N,t,[b for b, q in zip(B,over) if not NM[q].startswith("Underwear")])[t].any(1); h_ = h_ if not torn else h_&~shown(v,t,h_)[t].any(1)
    else: h_ = np.zeros(len(t),bool)
    if any(q in p["name"] for q in ("Buckle","Stud","Pouch","Pocket","Charm","Compass")): s = np.full(n_,s.mean())
    a, b, w, hh = rect[p["tex"]]; u = uv; box = (a//8*16+w//32,b//8*16+hh//32,w%32*32+hh%32); kind = "Mask" if p["tex"] in M["mask"] else KIND(p["tex"])
    fn = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); vn = np.zeros((n_,3)); [np.add.at(vn,t[:,c],fn) for c in range(3)]; vn = D[f"{i}_n"].astype(float) if f"{i}_n" in D else vn; vn /= np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); fn /= np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12)
    V.append(v); F.append(t+base); base += n_; U0.append(u); U1.append(np.stack([np.full(t.shape,(i+.5)/256),1-s[t]],-1)); U2.append(np.stack([(np.full(t.shape,p["ol"]*62.) if f"{i}_ink" not in D else p["ol"]*62.*D[f"{i}_ink"][t]),np.full(t.shape,1.-box[2])],-1)); U3.append(np.stack([np.full(t.shape,float(box[0])),np.full(t.shape,1.-box[1])],-1)); N.append(vn[t] if p["smooth"] else np.repeat(fn[:,None],3,1)); SM.append(np.where(h_,7,SLOT.index(kind))); WI.append(FIG.wi[FIG.at(i)]); WW.append(FIG.w3[FIG.at(i)]); c = tex[p["tex"]][...,:3].reshape(-1,3).mean(0)
    host = next((q for q in ("Tail","Ear_L","Ear_R","Choker","Belt") if p["name"].startswith(q+"_") and q in NM and p["name"] != q),None) if i not in body else None
    parts.append(dict(name=p["name"],kind=kind,body=i in body,flesh=p["name"].endswith("_Flesh"),smooth=bool(p["smooth"]),color=[int(q) for q in c],host=NM.index(host) if host else -1))
# ---------------------------------------------------------------- damage states and bones, always last, so every other part keeps its number
def split(k): a, b, w, hh = rect[k]; return a//8*16+w//32, b//8*16+hh//32, w%32*32+hh%32
BEND = []                                                  # how the arm keys move a torn garment: like the spot of the whole one that it was cut from
for m, e in EXTRA:
    i = len(parts); v, t, n_ = e["v"].astype(float), e["t"].astype(int), len(e["v"]); box = np.array([split(m["tex"]),split("Fray") if "Fray" in rect else (0,0,0)],float)[e["tx"].astype(int)][:,None].repeat(3,1); s = np.zeros(n_); color = tex[m["tex"]][...,:3].reshape(-1,3).mean(0)
    if m.get("of"):
        j = NM.index(m["of"]); q0, q1 = off_[j], off_[j+1]; v0, t0 = D[f"{j}_v"].astype(float), P[j]["t"]; T0 = BVHTree.FromPolygons(v0.tolist(),t0.tolist()); hit = [T0.find_nearest(Vector(p)) for p in v]; tri = t0[[h[2] for h in hit]]; at_ = np.array([h[0] for h in hit]); a, b, c = (v0[tri[:,x]] for x in range(3)); g = np.cross(b-a,c-a); g2 = np.maximum((g*g).sum(1),1e-18); y = (np.cross(at_-a,c-a)*g).sum(1)/g2; z = (np.cross(b-a,at_-a)*g).sum(1)/g2; bw = np.clip(np.stack([1-y-z,y,z],1),0,1); bw /= bw.sum(1,keepdims=True); s = np.zeros(n_) if m["of"].startswith(RIGID) else (so[q0:q1][tri]*bw).sum(1); BEND.append((tri+q0,bw))
    else: BEND.append(None)
    V.append(v); F.append(t+base); base += n_; U0.append(e["uv"].reshape(-1,3,2)); U1.append(np.stack([np.full(t.shape,(i+.5)/256),1-s[t]],-1)); U2.append(np.stack([m["ol"]*62.*e["ink"][t],1.-box[...,2]],-1)); U3.append(np.stack([box[...,0],1.-box[...,1]],-1)); N.append(e["n"][t]); SM.append(np.full(len(t),SLOT.index(KIND(m["tex"])))); WI.append(np.pad(e["wi"].astype(int),((0,0),(0,FIG.wi.shape[1]-4)))); WW.append(AK.clean(WI[-1],np.pad(e["ww"].astype(float),((0,0),(0,FIG.wi.shape[1]-4))))); parts.append(dict(name=m["name"],kind=KIND(m["tex"]),body=False,flesh=False,smooth=bool(m["smooth"]),color=[int(q) for q in color],host=-1))
assert len(parts) <= 256, "a part number must fit in 8 bits"
V, F, U0, U1, U2, U3, N, SM, WI, WW = [np.concatenate(a) for a in (V,F,U0,U1,U2,U3,N,SM,WI,WW)]
me = bpy.data.meshes.new("SK_"+WHO); me.vertices.add(len(V)); me.vertices.foreach_set("co",V.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set("vertex_index",F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(len(F),dtype=np.int32)*3); me.polygons.foreach_set("material_index",SM.astype(np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(F),bool))
for n, u in (("UV0",U0),("UV1",U1),("UV2",U2),("UV3",U3)): me.uv_layers.new(name=n).uv.foreach_set("vector",u.astype(np.float32).ravel())
for s in SLOT: me.materials.append(bpy.data.materials.new("M_JF_"+s))
me.update(calc_edges=True); me.normals_split_custom_set(N.reshape(-1,3).tolist()); ob = bpy.data.objects.new("SK_"+WHO,me); sc.collection.objects.link(ob); ob.parent = rig; ob.modifiers.new("Armature","ARMATURE").object = rig
for b, n in enumerate(NAMES):
    w = np.where(WI == b,WW,0).sum(1); q = np.round(w,3); g = ob.vertex_groups.new(name=n)
    for val in np.unique(q[q > 0]): g.add(np.where(q == val)[0].tolist(),float(val),"REPLACE")
# ---------------------------------------------------------------- shape keys for raised arms, with normals that show no seam between body parts
KEYS = FIG.keys(); KN = FIG.key_normals(KEYS)
if EXTRA:
    ride = lambda d: np.concatenate([d]+[np.zeros((len(e["v"]),3)) if h is None else (d[h[0]]*h[1][...,None]).sum(1) for (_, e), h in zip(EXTRA,BEND)]); KFIG = KEYS; KEYS = {n:ride(d) for n, d in KEYS.items()}; KN = {n:ride(d) for n, d in KN.items()}
else: KFIG = KEYS
ob.shape_key_add(name="Basis",from_mix=False)
for n, d in KEYS.items(): ob.shape_key_add(name=n,from_mix=False).data.foreach_set("co",(V+d).astype(np.float32).ravel())
_diff, _next = FB.shape_difference_exclude_similar, iter(KEYS)
def with_normals(a, b): co, no, ix = _diff(a,b); d = KN[next(_next)]; return co,d[ix].astype(np.float64),ix                        # the exporter asks for the keys in order, once
FB.shape_difference_exclude_similar = with_normals
rig.name = "Armature"; rig.data.name = "Armature"
def fbx(name, anim):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in ((rig,) if anim else (rig,ob))]; bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=os.path.join(out,name+".fbx"),use_selection=True,object_types={"ARMATURE"} if anim else {"ARMATURE","MESH"},add_leaf_bones=False,bake_anim=anim,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0,mesh_smooth_type="OFF",use_tspace=False,primary_bone_axis="Y",secondary_bone_axis="X",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE")
rig.data.pose_position = "REST"; bpy.context.view_layer.update(); fbx("SK_"+WHO,False); rig.data.pose_position = "POSE"
FB.shape_difference_exclude_similar = _diff
# ---------------------------------------------------------------- clips: a breathing idle that loops, the hop, and the arm stretch
KEEP = {}; pb = rig.pose.bones
for f in range(0,241): sc.frame_set(f if f < 240 else 0); KEEP[f] = [(b.location.copy(),b.rotation_quaternion.copy()) for b in pb]
def clip(name, frames):
    rig.animation_data.action = bpy.data.actions.new(name); prev = {}
    for i, f in enumerate(frames):
        for b, (l, q) in zip(pb,KEEP[f]):
            q = q.copy(); 
            if b.name in prev and prev[b.name].dot(q) < 0: q.negate()
            prev[b.name] = q; b.location = l; b.rotation_quaternion = q; b.keyframe_insert("location",frame=i); b.keyframe_insert("rotation_quaternion",frame=i)
    sc.frame_start, sc.frame_end = 0, len(frames)-1; fbx(name,True)
clip(f"AN_{WHO}_Idle",list(range(0,51))+list(range(49,-1,-1))); clip(f"AN_{WHO}_Hop",list(range(50,241)))
REST0 = KEEP[0]; mm.MOVE = mm.Stretch(**mm.STRETCH[WHO]); rig.animation_data.action = None; mm.apply(rig,WHO,range(-30,mm.Stretch.LAST+1)); mm.MOVE = None; IDLE = KEEP; KEEP = {}
for f in range(mm.Stretch.LAST+1):                         # hair and tail ease in from the idle and back into it, so nothing jumps when the clips change
    sc.frame_set(f); k = 1-min(max(min(f/8,(mm.Stretch.LAST-f)/14),0),1); k = k*k*(3-2*k); KEEP[f] = [(b.location.lerp(l,k),b.rotation_quaternion.slerp(q,k)) for b, (l, q) in zip(pb,REST0)]
clip(f"AN_{WHO}_Stretch",list(range(mm.Stretch.LAST+1)))
# ---------------------------------------------------------------- how close the keys come to shoulder.py in the real clips
area = np.max([np.abs(d).max(1) for d in KFIG.values()],0) > 5e-4
for n in ("Idle","Hop","Stretch"):
    a = rig.animation_data.action = bpy.data.actions[f"AN_{WHO}_{n}"]; R_ = []
    for f in range(0,int(a.frame_range[1])+1,6): sc.frame_set(f); bpy.context.view_layer.update(); R_.append(AK.compare(FIG,KFIG,FIG.pose_of(rig),area)[0])
    R_ = np.array(R_); print(WHO,n,"keys against shoulder.py, mm: skin mean %.2f worst %.2f (without keys %.2f %.2f), clothes mean %.2f worst %.2f (without keys %.2f %.2f)" % tuple(g for c in range(0,8,2) for g in (R_[:,c].mean(),R_[:,c+1].max())),flush=True)
ALL_ = [p["name"] for p in parts]; HURT = {} if not EXTRA else {"damage":{},"bones_inside":[i for i, (m, _) in enumerate(EXTRA,len(NM)) if m.get("bone")]}          # damage: part numbers of a garment whole, torn, badly torn. bones_inside: hidden until the body is cut
WORN, ROWS = layer_data.layers(M["parts"],M.get("layers")); [p.update(a) for p, a in zip(parts,WORN)]; [p.update(WORN[NM.index(m["of"])] if m.get("of") else dict(garment="",role="",on=-1)) for p, (m, _) in zip(parts[len(NM):],EXTRA)]                     # how her clothes are worn, so they can come apart layer by layer
for m, _ in EXTRA:
    if m.get("state") == 1: HURT["damage"].setdefault(WORN[NM.index(m["of"])]["garment"],[NM.index(m["of"]),ALL_.index(m["name"]),ALL_.index(m["name"][:-1]+"2")])
FACE = os.path.join(out,f"{WHO}_Face.json"); subprocess.run([sys.executable,os.path.join(T_,"shared","expressions.py"),os.path.dirname(os.path.abspath(npz)),"--game",out],check=True)      # her faces. In a process of its own, because it loads her builder
LOOK = json.load(open(FACE,encoding="utf-8")); I_ = np.array([D[f"{i}_v"].astype(float).mean(0) for i, p in enumerate(P) if p["name"] in ("Eye_L_Iris","Eye_R_Iris")]); UP_ = int(np.ptp(V,0).argmax())
LOOK["eye"] = [round(float(np.abs(I_[:,0]).mean()*100),3),round(float(I_[:,UP_].mean()*100),3)]                      # where her eyes are on the finished body. The head is painted before it gets its final size
json.dump(LOOK,open(FACE,"w"),indent=1)
json.dump(dict(**({"fine":True} if M.get("fine") else {}),face=LOOK,name=WHO,layers=ROWS,sheet=[W,H],skin=[int(c) for c in D["T_Skin"][...,:3].reshape(-1,3).mean(0)],parts=parts,bones=[dict(name=k,radius=r*100) for k, r in C.RADIUS],soft=SS.areas(D,M),**HURT),open(os.path.join(out,f"{WHO}_Parts.json"),"w"),indent=1)
print(WHO,"points",len(V),"triangles",len(F),"hidden",int((SM == 7).sum()),"soft points",int((so > .1).sum()),"sheet",W,H,{f:os.path.getsize(os.path.join(out,f))//1024 for f in sorted(os.listdir(out)) if WHO in f})
