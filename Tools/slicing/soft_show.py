"""Soft-body test on a finished character, plain and textured side by side. Only the chest and backside are soft, the rest of her is firm.
python soft_show.py <character.npz> <out folder> <list of frames or "all"> [cycles] [height in pixels]      also runs in Blender after --"""
import bpy, sys, os, math, json, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("shared","mouse","brawler")]
import jelly as JL, shoulder as SH, mouse_blender as mb, brawler_motion as mm, slicer as S, character as C
from cut_look import cap_mat, mesh
from fall import simulate
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt as cdt
A_ = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]; npz, out = A_[:2]; WANT = None if A_[2] == "all" else set(eval(A_[2])); EEVEE = "cycles" not in A_; SIZE = int(A_[-1]) if A_[-1].isdigit() else 1080; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Soft_Test"; sc.render.fps = 30
rig, col = mb.build(npz,sc,0,EEVEE); D, M = C.load(npz); WHO = M["name"]; mm.apply(rig,WHO); NAMES = [b[0] for b in M["bones"]]; pre = M.get("label",f"SK_Mouse_{WHO}")+"_"; HT = float(D["12_v"][:,2].max()); K = HT/1.57
MATS = {p["name"]:bpy.data.objects[pre+p["name"]].data.materials[0] for p in M["parts"]}; MASKED = {p["name"] for p in M["parts"] if p["tex"] in M["mask"]}
for o in list(col.objects):
    if o.type == "MESH": bpy.data.objects.remove(o)
# ---------------------------------------------------------------- where the skeleton puts everything
RAW = [(D[f"{i}_v"].astype(float),D[f"{i}_wi"],D[f"{i}_ww"]/D[f"{i}_ww"].sum(1,keepdims=True)) for i in range(len(M["parts"]))]; _c = {}
def bones_at(f):
    if f not in _c: sc.frame_set(int(f),subframe=f-int(f)); bpy.context.view_layer.update(); _c[f] = np.stack([np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in NAMES])
    return _c[f]
def at(i, f): v, wi, ww = RAW[i]; A = np.einsum("nk,nkij->nij",ww,bones_at(f)[wi]); return np.einsum("nij,nj->ni",A[:,:3,:3],v)+A[:,:3,3]
sc.frame_set(20); bpy.context.view_layer.update(); P, SK, _ = C.posed(D,M,rig); NM = [p["name"] for p in P]; FL = [i for i, n in enumerate(NM) if n.endswith("_Flesh")]
off = np.cumsum([0]+[len(P[i]["v"]) for i in FL]); first, inv, T = JL.weld(np.concatenate([RAW[i][0] for i in FL]),np.concatenate([P[i]["t"]+o for i, o in zip(FL,off)])); T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2])]
SHO = SH.Shoulders(NAMES,[b[2] for b in M["bones"]],[b[3] for b in M["bones"]],np.concatenate([RAW[i][0] for i in FL])[first],np.concatenate([P[i]["w"] for i in FL])[first],T); _s = {}          # shoulders and armpits. Clothes ride on the skin there
WEAR = {i:SHO.wear(RAW[i][0],P[i]["w"],P[i]["t"],n.split("_")[0] in ("Pauldron","Pouch") or any(k in n for k in ("Buckle","Stud","Rivet","Rune"))) for i, n in enumerate(NM) if i not in FL and n.split("_")[0] not in ("Hair","Ear","Tail","Head","Eye","Eyelids","Horn","Earring","Pants","Boot")}
BELOW = SHO.under({i:(RAW[i][0],P[i]["t"]) for i, q in WEAR.items() if q and not NM[i].startswith(("Underwear","Jacket_Cuff","Wrap","Glove","Enchant","Apron"))})          # skin that must stay under clothes
def skin(f):
    if f not in _s: A = bones_at(f); SHO.pose(A[:,:3,:3],np.einsum("nij,nj->ni",A[:,:3,:3],SHO.H)+A[:,:3,3]); _s.clear(); _s[f] = SHO.skin(np.concatenate([at(i,f) for i in FL])[first])
    return _s[f].copy()
def cloth(i, f): skin(f); return SHO.dress(WEAR.get(i),at(i,f))
IX = {i:inv[off[k]:off[k+1]] for k, i in enumerate(FL)}
for i, p in enumerate(P): p["v"] = skin(20)[IX[i]] if i in IX else cloth(i,20)
SOFT = JL.human_softness(np.concatenate([P[i]["w"] for i in FL])[first],NAMES); X0 = skin(20); BIG = JL.body_size(np.concatenate([P[i]["w"] for i in FL])[first],NAMES,M.get("shape")); J0 = JL.Jelly(X0,T,SOFT,**JL.HUMAN); ARM = np.concatenate([P[i]["w"][:,[k for k, n in enumerate(NAMES) if "Arm" in n or "Hand" in n or "Shoulder" in n]].sum(1) for i in FL])[first]
print("soft skin points",int((SOFT > .3).sum()),"of",len(SOFT),flush=True)
HARD = lambda n: n.split("_")[0] in ("Pouch","Choker") or any(k in n for k in ("Buckle","Stud","Pocket")); FOL = {i:None if n.split("_")[0] in ("Hair","Ear","Tail","Head","Eye","Eyelids","Boot") else JL.Follow(X0,P[i]["v"],HARD(n)) for i, n in enumerate(NM) if i not in FL}
# ---------------------------------------------------------------- looks
def plain(name, h):
    """Smooth gray, no texture, no ink lines."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e, r = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"), N.new("ShaderNodeValToRGB"); c = np.array(mb.lin(h)); E = r.color_ramp.elements
    if EEVEE: d, s = N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0]); top = .95
    else: g, d = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = mb.LIGHT; L(g.outputs["Normal"],d.inputs[0]); L(d.outputs["Value"],r.inputs[0]); top = 1.
    fr, fg = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"); fg.operation = "DOT_PRODUCT"; L(fr.outputs["Normal"],fg.inputs[0]); L(fr.outputs["Incoming"],fg.inputs[1]); q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = .55; q.inputs[2].default_value = .45; L(fg.outputs["Value"],q.inputs[0])
    E[0].color = (*(c*.26),1); E[1].position = top; E[1].color = (*c,1); L(r.outputs[0],e.inputs[0]); L(q.outputs[0],e.inputs[1]); L(e.outputs[0],o.inputs[0]); return m
GRAY = plain("M_Plain","c9c6c1"); GRAY2 = plain("M_Plain_Cloth","a9adb3"); GRAY3 = plain("M_Plain_Dark","6f747c"); GRAY4 = plain("M_Plain_Cut","8a7f7c"); CUT = cap_mat()
def paint(name, h, kind="cloth"): im = bpy.data.images.new("T_"+name,2,2); im.pixels = [c for _ in range(4) for c in (*[int(h[i:i+2],16)/255 for i in (0,2,4)],1)]; return mb.toon_mat("M_"+name,im,kind,EEVEE)
PAIR = []                                                 # (textured object, plain twin). The twin shares the mesh, so both always move alike
def twin(o, gray, keep=True):
    b = bpy.data.objects.new(o.name+"_Plain",o.data); sc.collection.objects.link(b); b.material_slots[0].link = "OBJECT"; b.material_slots[0].material = gray; b["gone"] = not keep; PAIR.append([o,b]); return o
def shade(n): return GRAY if n.endswith("_Flesh") or n.startswith(("Eyelids","Ear")) else GRAY3 if n.startswith(("Belt","Boot","Choker","Pouch","Top_Straps")) else GRAY2
def prop(name, v, t, mat, gray, ol=.0022, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(),[],np.asarray(t).tolist()); me.polygons.foreach_set("use_smooth",[smooth]*len(t)); me.materials.append(mat); me.materials.append(mb.outline_mat()); o = bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    if ol: s = o.modifiers.new("Outline","SOLIDIFY"); s.thickness = ol*1.25; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_quality_normals = False
    return twin(o,gray)
def put(o, v): o.data.vertices.foreach_set("co",np.asarray(v,np.float32).ravel()); o.data.update()
def gone(os_, h):
    for a in PAIR:
        if a[0] in os_: a[0]["gone"] = h; a[1]["gone"] = h or a[0].get("masked",False)
def drop(os_):
    for a in [a for a in PAIR if a[0] in os_]: PAIR.remove(a); bpy.data.objects.remove(a[1]); bpy.data.objects.remove(a[0])
def place(o, loc, quat=None):
    for q in next(a for a in PAIR if a[0] is o): q.location = Vector(loc); q.rotation_mode = "QUATERNION"; q.rotation_quaternion = quat or Quaternion()
def capsule(a, b, r, n=20, m=7):
    a, b = np.array(a,float), np.array(b,float); d = np.array([0,0,1.]); x, y = np.eye(3)[:2]; R = [(a,q) for q in np.linspace(-math.pi/2,0,m)]+[(b,q) for q in np.linspace(0,math.pi/2,m)]; V = np.concatenate([[c+d*r*math.sin(q)+(x*math.cos(k)+y*math.sin(k))*r*math.cos(q) for k in np.arange(n)*2*math.pi/n] for c, q in R]); F = []
    for i in range(len(R)-1):
        for k in range(n): p, q_, r_, s_ = i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k; F += [(p,q_,r_),(p,r_,s_)]
    return V, F
def knife():
    L, w, t = .20, .015, .0022; V = [(-w,0,0),(0,t,0),(w,0,0),(0,-t,0),(-w*.9,0,L*.72),(0,t*.8,L*.72),(w*.9,0,L*.72),(0,-t*.8,L*.72),(w*.55,0,L)]; F = [(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7),(4,5,8),(5,6,8),(6,7,8),(7,4,8),(0,2,1),(0,3,2)]; tip = np.array([w*.55,0,L]); g, gt = capsule((0,0,-.02),(0,0,-.10),.012,12,4); q, qt = capsule((-.0001,0,-.004),(.0001,0,-.004),.020,12,4); q = q*[1,.7,.4]
    return [prop("SM_Test_Knife",np.array(V)-tip,F,paint("Blade","dfe8f2","metal"),GRAY,.0014,False),prop("SM_Test_Knife_Grip",g-tip,gt,paint("Grip","5a3626"),GRAY3,.0014),prop("SM_Test_Knife_Guard",q-tip,qt,paint("Guard","4a5260","metal"),GRAY3,.0014)]      # the tip is the origin
# ---------------------------------------------------------------- stage and camera
l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; SUN = o = bpy.data.objects.new("L_Sun",l); o.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o); w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0,0,0,1) if EEVEE else (*mb.lin("4f7079"),1)
def flat(name, a, b, toon):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
if EEVEE:
    WALL = flat("M_Stage_Back","5f8288","1f3342",False)
    for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flat("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,9,6),(math.pi/2,0,0),WALL),("SM_Stage_Front",(0,-9,6),(math.pi/2,0,math.pi),WALL),("SM_Stage_Left",(-9,0,6),(math.pi/2,0,math.pi/2),WALL),("SM_Stage_Right",(9,0,6),(math.pi/2,0,-math.pi/2),WALL)): me = bpy.data.meshes.new(n); me.from_pydata([(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[],[(0,1,2,3)]); me.materials.append(m); o = bpy.data.objects.new(n,me); o.location = loc; o.rotation_euler = rot; o.visible_shadow = n.endswith("Floor"); sc.collection.objects.link(o)
sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = round(SIZE*8/9/2)*2, SIZE; sc.render.engine = "BLENDER_EEVEE" if EEVEE else "CYCLES"; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
if EEVEE: sc.eevee.taa_render_samples = 8
else: sc.cycles.samples = 5; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 60
N_ = [0]; MARK = []; t0 = time.time()
def shoot(cam):
    N_[0] += 1
    if "stats" in A_ and J is not None: m = np.linalg.norm(J.u,axis=1)*1000; print("f",N_[0],"soft %.1f firm %.1f mm" % (m[SOFT > .5].max(),m[SOFT < .05].max()),flush=True)
    if WANT is None or N_[0] in WANT:
        mb.camera(sc,*cam); SUN.rotation_euler = (-(Matrix.Rotation(math.radians(cam[2]),3,"Z")@mb.LIGHT)).to_track_quat("-Z","Y").to_euler()      # the light turns with the camera, so her back is lit too
        for k, tag in ((1,"a"),(0,"b")):                  # a: plain, b: textured
            for a in PAIR: a[k].hide_render = bool(a[k].get("gone",False)); a[1-k].hide_render = True
            sc.render.filepath = os.path.join(out,"%04d%s.jpg" % (N_[0],tag)); bpy.ops.render.render(write_still=True)
    if N_[0]%100 == 0: print("frame",N_[0],round(time.time()-t0),"s",flush=True)
def mark(t): MARK.append((N_[0]+1,t))
# ---------------------------------------------------------------- her body. Skin and underwear that sit fully under other clothes are not drawn while she is whole
def covered(v, n, t, over):
    B = [BVHTree.FromPolygons(P[k]["v"].tolist(),P[k]["t"].tolist()) for k in over]; m = np.array([any(b.ray_cast(Vector(p-q*.003),Vector(q),.05)[0] is not None or b.find_nearest(Vector(p),.010)[0] is not None for b in B) for p, q in zip(v,n)]).astype(float); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])
    for _ in range(2): a = m.copy(); np.minimum.at(a,e[:,0],m[e[:,1]]); m = a
    return m > 0
OVER = [i for i, n in enumerate(NM) if n in ("Top_D0","Pants_D0","Underwear_Top","Underwear_Bottom","Top")]; hid = covered(X0,J0.N,T,OVER); 
for b in SHO.b.values(): hid[b["i"][b["m"] > .10]] = False       # the armpit comes out from under a sleeveless top when she reaches up
BODY = {}
for i, p in enumerate(P):
    q = dict(p)
    if i in FL: k = hid[IX[i][p["t"]]].all(1); q["t"], q["uv"] = p["t"][~k], p["uv"][~k]
    elif p["name"].startswith("Underwear"): c = covered(p["v"],JL.Jelly(p["v"],p["t"],np.zeros(len(p["v"]))).N,p["t"],[a for a, n in enumerate(NM) if n in ("Top_D0","Pants_D0","Top")]); k = c[p["t"]].any(1); q["t"], q["uv"] = p["t"][~k], p["uv"][~k]
    if len(q["t"]): BODY[i] = o = twin(mesh(q,"Live_"+p["name"],MATS[p["name"]],sc.collection),shade(p["name"]),p["name"] not in MASKED); o["masked"] = p["name"] in MASKED
J = None
def start(f): global J; J = JL.Jelly(skin(f),T,SOFT,**dict(JL.HUMAN,size=BIG))
def body(f, dt=1/30, lean=None):
    b = (lambda x: x) if lean is None else (lambda x: x+np.outer(np.clip(x[:,2]/HT,0,1.2)**1.6,lean)); J.step(b(skin(f)),dt); Y = J.points()
    C_ = {i:b(cloth(i,f))+(FOL[i](J.u) if FOL[i] else 0) for i in range(len(NM)) if i not in IX and (i in BODY or WEAR.get(i))}; Y = SHO.tuck(BELOW,Y,C_)
    for i, o in BODY.items(): put(o,Y[IX[i]] if i in IX else C_[i])
def spot(x, z, back=False):
    """A point on the skin and the way it faces. Looks at her from the front, or from behind."""
    p = J.points(); k = np.where((np.abs(p[:,0]-x) < .012)&(np.abs(p[:,2]-z) < .012)&(ARM < .3))[0]; i = k[p[k,1].argmax() if back else p[k,1].argmin()]; return p[i].copy(), J.N[i].copy(), i
smooth = lambda t: float(np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)))
# 1 hops and a twist, seen all the way round
mark("Hops and a twist"); start(50)
for i in range(156): body(50+i); shoot(((0,0,.86*K),4.4*K,-32+190*smooth(i/155),68,.04,"Cam"))
# 2 and 3 a foam ball bounces off her, at normal speed and then slowed down
fv, ft = capsule((0,0,-.0001),(0,0,.0001),.062,26,10); foam = prop("SM_Test_Foam_Ball",fv,ft,paint("Foam","f08a3c"),GRAY3)
def bounce(title, x, z, back, deep, cam, slow, n1, n2):
    for speed, last, extra in ((1,n1,""),(slow,n2,", slowed down %dx" % slow)):
        mark(title+extra); start(20); dt = 1/30/speed
        for _ in range(2): body(20,dt)
        p, n, _ = spot(x,z,back); d = -n*[1,1,.25]; d /= np.linalg.norm(d); r = .062; v0 = 7.; Tc = .050; tin = .055 if speed > 1 else .10; ln, lv = np.zeros(3), np.zeros(3); sub = max(1,round(8/speed))
        for i in range(last):
            for q in range(sub):                         # small steps, so a fast ball never skips through
                t = (i+(q+1)/sub)*dt-tin; s_ = t*v0 if t < 0 else deep*math.sin(math.pi*t/Tc) if t < Tc else -(t-Tc)*v0*.42; c = p-d*r+d*s_-np.array([0,0,4.9*max(t-Tc,0)**2])+ln*.6
                J.press_ball(c,r+.009)                   # the extra is the thickness of her clothes
                if 0 < t < Tc: lv = lv+d*[1,1,0]*1.1*dt/sub/Tc*.55
                lv += (-ln*110-lv*9)*dt/sub; ln = ln+lv*dt/sub; J.step(skin(20)+np.outer(np.clip(X0[:,2]/HT,0,1.2)**1.6,ln),dt/sub,max(4,10//sub)) if q < sub-1 else body(20,dt/sub,ln)
            place(foam,c); shoot(cam)
gone([foam],False)
bounce("Foam ball, front",.060,.735*HT,False,.040,((0,-.04,.71*HT),2.05*K,56,68,.04,"Cam"),6,34,120)
bounce("Foam ball, back",-.080,.512*HT,True,.034,((0,.02,.585*HT),2.05*K,-122,68,.05,"Cam"),6,34,110)
gone([foam],True)
# 4 a knife leans on the skin, the skin gives way
def slit(p, n, open_): x = np.cross([0,0,1.],n); x /= np.linalg.norm(x); y = np.cross(n,x); a = np.arange(12)/12*2*math.pi; V = [p+x*(.0007+.0016*open_)*math.sin(k)+y*.015*math.cos(k)+n*.0010 for k in a]+[p+n*.0010]; return np.array(V), [(12,i,(i+1)%12) for i in range(12)]
mark("Knife: skin presses in, then gives, slowed down 3x"); start(20); KN = knife(); mk = None; l.use_shadow = False                      # her raised arm would hide the dent
for _ in range(2): body(20,1/90)
p, n, i0 = spot(-.028,.612*HT); d = -n*[1,1,.2]; d /= np.linalg.norm(d); q = Vector(d).to_track_quat("Z","Y")@Quaternion((0,0,1),math.pi/2); DEEP = .030; ti, tp, th = 14, 46, 10; cut_, out_ = ti+tp+th, ti+tp+th+50
for i in range(out_+44):
    s_ = -.16*(1-smooth(i/ti)) if i < ti else DEEP*smooth((i-ti)/tp)*(1+.03*math.sin(i*.9)) if i < cut_ else DEEP+.040*smooth((i-cut_+1)/4) if i < out_ else DEEP+.040-.30*smooth((i-out_)/26)
    tip = p+d*s_; [place(o,tip,q) for o in KN]
    if ti <= i < cut_: J.dent(p,d*max(s_,0),.020)
    if i == cut_: J.hit(p,-d*.55,.030); J.hit(p,d*.35,.075)                                        # it splits, the skin jumps back around the blade
    if out_ <= i < out_+9: J.dent(p,-d*.007*math.sin(math.pi*(i-out_)/9),.012)                       # clings to the blade a little on the way out
    body(20,1/90)
    if i >= cut_:
        v, t = slit(J.points()[i0],J.N[i0],1-smooth((i-out_-6)/14)*.6)
        if mk is None: mk = prop("SM_Test_Mark",v,t,paint("Slit","b8404c"),GRAY3,0,False)
        put(mk,v)
    shoot(((-.02,-.09,.590*HT),.92*K,-70,68,.10,"Cam"))
drop([mk]); gone(KN,True); gone(list(BODY.values()),True); l.use_shadow = True
# 5 a slice through the torso with the whole outfit on
def cut_test(title, co, no, move, frames, cam):
    mark(title); co, no = np.array(co,float), np.array(no,float); no /= np.linalg.norm(no); Cs = S.cut(P,co,no,SK,cdt); print(title,[(len(c),S.open_edges(c)[0]) for c in Cs],flush=True); ctr, tr = simulate(sc,Cs,[move(i,c,co,no) for i, c in enumerate(Cs)],frames); PC = []; made = []
    from mathutils.kdtree import KDTree; kd = KDTree(len(X0)); [kd.insert(p,i) for i, p in enumerate(X0)]; kd.balance()
    for ci, (c, ce) in enumerate(zip(Cs,ctr)):
        F = [p for p in c if S.surf(p) == "Body"] or c[:1]; n = np.cumsum([0]+[len(p["v"]) for p in F]); V = np.concatenate([p["v"] for p in F]); f, iv, T2 = JL.weld(V,np.concatenate([p["t"]+a for p, a in zip(F,n)])); ok = (T2[:,0] != T2[:,1])&(T2[:,1] != T2[:,2])&(T2[:,0] != T2[:,2]); so = np.array([SOFT[kd.find(p)[1]] for p in V[f]]); dist = np.abs((V[f]-co)@no); j = JL.Jelly(V[f],T2[ok],so,**JL.HUMAN); sg = 1 if ((V[f]-co)@no).mean() > 0 else -1; kick = np.outer(np.exp(-(dist/.05)**2)*.30,no*sg); R_ = []
        for p in c:
            k = next((a for a, q in enumerate(F) if q is p),None); cap = p.get("cap"); src = p.get("src",p["name"]); o = twin(mesh(dict(p,v=p["v"]),f"Cut_{ci+1:02d}_{p['name']}",CUT if cap == "flesh" else MATS[src if cap else p["name"]],sc.collection),GRAY4 if cap == "flesh" else shade(src if cap else p["name"]),p["name"] not in MASKED); made.append(o); base = np.empty(len(p["v"])*3,np.float32); o.data.vertices.foreach_get("co",base); base = base.reshape(-1,3)-ce
            R_.append((o,base,iv[n[k]:n[k+1]] if k is not None else None,None if k is not None or p["name"].split("_")[0] in ("Hair","Ear","Tail","Head","Eye","Eyelids","Boot") else JL.Follow(V[f],p["v"],HARD(p["name"]))))
        PC.append((j,V[f]-ce,R_,kick))
    for i in range(14+frames):
        q = max(i-14,0)
        if i == 22: [setattr(a[0],"v",a[0].v+a[3]) for a in PC]
        for (j, X, R_, _), st in zip(PC,tr[q]):
            R = np.array(st[1].to_matrix())
            if i >= 14: j.step(X@R.T+st[0],1/30)
            for o, v, ix, fo in R_: put(o,v@R.T+st[0]+(j.u[ix] if ix is not None else fo(j.u) if fo else 0))
        shoot(cam)
    drop(made)
flatv = lambda no, v: np.array(v,float)-no*(np.array(v,float)@no); legs = lambda c: any(p["name"].startswith("Leg_Shin") for p in c); torso = lambda c: any(p["name"] == "Torso_Flesh" for p in c)
def m_diag(i, c, co, no): return ((0,0,0),(1,0,0),44,"toe") if legs(c) else (tuple(flatv(no,(0,0,-1))*2.2),(0,.7,0),16) if torso(c) else ((-1.0 if np.mean([p["v"][:,0].mean() for p in c]) < 0 else 1.0,.75,-.1),(.8,.4,.5),14)      # loose pieces go clear of where the legs land
cut_test("Cut",(0,0,.655*HT),(.62,0,1),m_diag,96,((.16,.05,.44*HT),5.0*K,12,68,.22,"Cam"))
json.dump([MARK,N_[0]],open(os.path.join(out,"marks.json"),"w")); print("DONE",N_[0],MARK,round(time.time()-t0),"s",flush=True)
