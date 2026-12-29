"""Blender side of the female base: builds the parts and skeleton, and poses her in the weight and balance stances."""
import bpy, json, math, numpy as np
from mathutils import Matrix, Vector
def clay(name, c):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"]; q.inputs[0].default_value = (*c,1); q.inputs["Roughness"].default_value = .7; return m
def build(npz, scene, x=0.0, tag="", pose=None):
    D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); pre = f"SK_{M['name']}{tag}"; col = bpy.data.collections.new(pre); scene.collection.children.link(col); ad = bpy.data.armatures.new(pre+"_Rig"); rig = bpy.data.objects.new(pre+"_Rig",ad); col.objects.link(rig); rig.location.x = x; ad.display_type = "STICK"
    if bpy.context.window: bpy.context.window.scene = scene
    vl = scene.view_layers[0]; vl.objects.active = rig
    with bpy.context.temp_override(scene=scene,view_layer=vl,active_object=rig,object=rig,selected_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        for n, p, a, b in M["bones"]:
            e = ad.edit_bones.new(n); e.head, e.tail = a, b
            if p: e.parent = ad.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
    mats = {"Clay":clay("M_Clay",(.52,.49,.47)),"Under":clay("M_Clay_Underwear",(.115,.135,.175)),"Glow":clay("M_Enchant_Glow",(.10,.75,1.0))}; e = mats["Glow"].node_tree.nodes["Principled BSDF"]; e.inputs["Emission Color"].default_value = (.10,.75,1.0,1); e.inputs["Emission Strength"].default_value = 2.5; names = [b[0] for b in M["bones"]]
    for i, p in enumerate(M["parts"]):
        v, t = D[f"{i}_v"], D[f"{i}_t"]; me = bpy.data.meshes.new(f"{pre}_{p['name']}"); me.from_pydata(v.tolist(),[],t.tolist()); me.polygons.foreach_set("use_smooth",[True]*len(t)); me.materials.append(mats[p["mat"]]); ob = bpy.data.objects.new(me.name,me); col.objects.link(ob); ob.parent = rig; ob["slice_inside"] = p.get("inside","unchecked"); wi, ww = D[f"{i}_wi"], D[f"{i}_ww"]
        for b in np.unique(wi[ww > 1e-4]):
            g = ob.vertex_groups.new(name=names[b]); q = np.round(np.where(wi == b,ww,0).sum(1),3)
            for val in np.unique(q[q > 0]): g.add(np.where(q == val)[0].tolist(),float(val),"REPLACE")
        a = ob.modifiers.new("Armature","ARMATURE"); a.object = rig
    for k, a in M.get("shape",{}).items(): rig["body_"+k] = "none" if a is None else a       # the dials that made her, so she can be rebuilt
    if pose: stance(rig,pose)
    return rig, col
R = lambda ax, a: np.array(Matrix.Rotation(a,3,Vector(ax)))
X, Y, Z = (1,0,0),(0,1,0),(0,0,1); unit = lambda v: v/max(np.linalg.norm(v),1e-9)
def frame(d, pole): d = unit(d); s = unit(np.cross(d,pole)); return np.stack([d,s,np.cross(d,s)],1)
def arc(a, b): a, b = unit(a), unit(b); c = np.cross(a,b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else R(c/s,math.atan2(s,a@b))
def ik(a, tgt, l1, l2, pole): v = tgt-a; d = min(np.linalg.norm(v),(l1+l2)*.9992); u = unit(v); p = unit(pole-u*(pole@u)); c = np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1); return a+u*l1*c+p*l1*math.sqrt(1-c*c), a+u*d
# hip shift, hip drop, hip tilt (+ = her left side higher), body turn, ribs tilt, head tilt, head turn | left foot, right foot (sideways, forward, toe-out) | left, right wrist (target, elbow direction, hand direction, finger curl)
SIDE = ((.250,.010,.790),(.7,.8,0),(.05,-.12,-1.),.30); HIP = ((.150,.030,.905),(1.,.55,.15),(-.55,.30,-.75),.40)
STANCES = {
 "1_Even":       dict(hip=(0,0,0,0,0,0,0),feet=((.112,0,.10),(-.112,0,.10)),arms=(SIDE,SIDE)),
 "2_Left_Leg":   dict(hip=(.066,-.004,.115,.10,-.17,-.10,.10),feet=((.085,0,.10),(-.155,-.055,.38)),arms=(SIDE,HIP)),
 "3_Right_Leg":  dict(hip=(-.066,-.004,-.115,-.10,.17,.10,-.25),feet=((.165,-.050,.38),(-.085,0,.10)),arms=(HIP,SIDE)),
 "4_Relaxed":    dict(hip=(.050,-.006,.080,.22,-.11,.06,-.12),feet=((.095,.010,.15),(-.150,-.095,.45)),arms=(((.180,-.020,.800),(.8,.8,0),(-.25,-.20,-.9),.45),SIDE)),
 "5_Contrapposto":dict(hip=(-.074,-.006,-.140,-.38,.23,-.09,.42),feet=((.120,-.120,.30),(-.095,.015,.25)),arms=(SIDE,HIP))}
def stance(rig, name):
    s = STANCES[name]; bones = list(rig.data.bones); idx = {b.name:i for i, b in enumerate(bones)}; par = [idx[b.parent.name] if b.parent else -1 for b in bones]; H = np.array([b.head_local for b in bones],float); TL = np.array([b.tail_local for b in bones],float); RS = [np.array(b.matrix_local.to_3x3()) for b in bones]; n = len(bones); D = [None]*n; P = [None]*n; st = {}
    hx, hz, tilt, turn, ribs, htilt, hturn = s["hip"]; g = lambda k: float(rig.get("body_"+k,1.0)); kh = H[idx["Neck"]][2]/1.2905; hx, hz = hx*kh, hz*kh; wide = max(g("hips"),g("thighs")*.99,1)-1; loc = {"Spine":R(Y,-tilt*-.35)@R(Z,-turn*.25),"Spine1":R(Y,-ribs*.45)@R(Z,-turn*.30),"Spine2":R(Y,-ribs*.55)@R(X,-.05)@R(Z,-turn*.30),"Neck":R(Y,-(htilt)*.5)@R(Z,hturn*.4),"Head":R(Y,-(htilt)*.6)@R(Z,hturn*.6)}
    for i, b in enumerate(bones):
        p = par[i]
        if p < 0: P[i] = H[i]+np.array([hx,0,hz]); D[i] = R(Z,turn)@R(Y,-tilt); continue
        P[i] = P[p]+D[p]@(H[i]-H[p]); D[i] = D[p]@loc.get(b.name,np.eye(3))
        for k, (S_, sg) in enumerate((("Left",1),("Right",-1))):
            if b.name == S_+"UpLeg":
                kn, an = idx[S_+"Leg"], idx[S_+"Foot"]; fx, fy, out = s["feet"][k]; A = np.array([fx*kh*(1+wide*.6),H[an][1]+fy*kh,H[an][2]]); pole = R(Z,sg*out*.8+turn*.4)@np.array([0,-1,0.]); K_, A2 = ik(P[i],A,np.linalg.norm(H[kn]-H[i]),np.linalg.norm(H[an]-H[kn]),pole); r0 = np.array([0,-1,0.])
                D[i] = frame(K_-P[i],pole)@frame(H[kn]-H[i],r0).T; st[S_+"shin"] = frame(A2-K_,pole)@frame(H[an]-H[kn],r0).T; st[S_+"ft"] = R(Z,sg*out)
            elif b.name == S_+"Leg": D[i] = st[S_+"shin"]
            elif b.name == S_+"Foot": D[i] = st[S_+"ft"]
            elif b.name == S_+"Arm":
                el, wr = idx[S_+"ForeArm"], idx[S_+"Hand"]; tg, pl, hd, cu = s["arms"][k]; m = np.array([sg,1,1.]); hip = idx["Hips"]; base = (np.array(tg)*kh+np.array([wide*.17*kh+(g("arms")-1)*.03,0,0]))*m; T_ = P[hip]+D[hip]@(base-H[hip]) if tg[0] < .2 else base+(P[idx["Spine2"]]-H[idx["Spine2"]])*np.array([1,1,.6]); pole = D[idx["Spine2"]]@(np.array(pl)*m); E, Wr = ik(P[i],T_,np.linalg.norm(H[el]-H[i]),np.linalg.norm(H[wr]-H[el]),pole); r0 = np.array([sg*.3,1.,0.])
                D[i] = frame(E-P[i],pole)@frame(H[el]-H[i],r0).T; st[S_+"fa"] = arc(D[i]@(H[wr]-H[el]),Wr-E)@D[i]; st[S_+"h"] = arc(st[S_+"fa"]@(TL[wr]-H[wr]),D[idx["Spine2"]]@(np.array(hd)*m))@st[S_+"fa"]; st[S_+"cu"] = cu
            elif b.name == S_+"ForeArm": D[i] = st[S_+"fa"]
            elif b.name == S_+"Hand": D[i] = st[S_+"h"]
            elif b.name.startswith(S_+"Hand"):
                h = idx[S_+"Hand"]; al = unit(TL[h]-H[h]); th = unit(H[idx[S_+"HandIndex1"]]-H[idx[S_+"HandPinky1"]]); nr = unit(np.cross(al,th)*sg); D[i] = D[p]@R(unit(np.cross(al,-nr)),st[S_+"cu"]*(.35 if "Thumb" in b.name else .8))
    for i, b in enumerate(bones):
        pb = rig.pose.bones[b.name]; pb.rotation_mode = "QUATERNION"; L = (D[par[i]].T if par[i] >= 0 else np.eye(3))@D[i]; pb.rotation_quaternion = Matrix((RS[i].T@L@RS[i]).tolist()).to_quaternion()
        if par[i] < 0: pb.location = (RS[i].T@(P[i]-H[i])).tolist()
