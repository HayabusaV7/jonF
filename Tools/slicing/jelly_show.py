"""Jelly test: jumping, being pressed and bumped, a blade going in and out, and torso cuts with pieces that keep wobbling.
python jelly_show.py <test_body.npz> <output folder> <frames to render, or all> [cycles] [width]      frames is a list such as [40,200]
Every frame is simulated in order, so leaving frames out only saves render time."""
import bpy, sys, os, math, json, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("shared","female","mouse","brawler")]
import female_blender as fb, mouse_blender as mb, brawler_motion as mm, slicer as S, jelly as JL
from character import RADIUS
from cut_look import cap_mat
from fall import simulate
from mathutils import Vector, Quaternion, Matrix
from mathutils.geometry import delaunay_2d_cdt as cdt
A_ = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]; npz, out = A_[:2]; WANT = None if A_[2] == "all" else set(eval(A_[2])); EEVEE = "cycles" not in A_; SIZE = int(A_[-1]) if A_[-1].isdigit() else 1080; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Jelly_Test"; sc.render.fps = 30; D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); HT = M["height"]; NAMES = [b[0] for b in M["bones"]]
rig, col = fb.build(npz,sc,0); mm.ATT = .5; mm.apply(rig,"Tester")
for o in list(col.objects):
    if o.type == "MESH": bpy.data.objects.remove(o)
PART = [dict(name=p["name"],v=D[f"{i}_v"].astype(float),t=D[f"{i}_t"].astype(int),wi=D[f"{i}_wi"],ww=D[f"{i}_ww"]/D[f"{i}_ww"].sum(1,keepdims=True)) for i, p in enumerate(M["parts"])]
_cache = {}
def bones_at(f):
    if f not in _cache: sc.frame_set(f); bpy.context.view_layer.update(); _cache[f] = (np.stack([np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in NAMES]),{n:(np.array(rig.pose.bones[n].head),np.array(rig.pose.bones[n].tail)) for n in NAMES})
    return _cache[f]
def skin_at(p, f): A = np.einsum("nk,nkij->nij",p["ww"],bones_at(f)[0][p["wi"]]); return np.einsum("nij,nj->ni",A[:,:3,:3],p["v"])+A[:,:3,3]
W0 = np.zeros((len(PART[0]["v"]),len(NAMES)));  np.add.at(W0,(np.arange(len(W0))[:,None],PART[0]["wi"]),PART[0]["ww"]); SOFT = JL.softness(PART[0]["v"],W0,NAMES,HT); ARM = W0[:,[i for i, n in enumerate(NAMES) if "Arm" in n or "Hand" in n or "Shoulder" in n]].sum(1)
# ---------------------------------------------------------------- looks
def paint(name, h, kind="cloth"): im = bpy.data.images.new("T_"+name,2,2); im.pixels = [c for _ in range(4) for c in (*[int(h[i:i+2],16)/255 for i in (0,2,4)],1)]; return mb.toon_mat("M_"+name,im,kind,EEVEE)
MAT = {"Body_Flesh":None,"Top":None,"Shorts":paint("Shorts","2d3646"),"Ball":paint("Ball","f08a3c"),"Rod":paint("Rod","4a5260","metal"),"Bag":paint("Bag","b5483a"),"Blade":paint("Blade","dfe8f2","metal"),"Grip":paint("Grip","5a3626"),"Slit":paint("Slit","c0404f")}
CUT = cap_mat(); OL = mb.outline_mat()
def grid(name, h, line, kind="cloth", n=20):
    """Skin or cloth with a drawn grid, 4 cm squares, so dents and ripples are easy to see."""
    c, l = [np.array([int(q[i:i+2],16)/255 for i in (0,2,4)]) for q in (h,line)]; a = np.ones((n,n,4),np.float32); a[...,:3] = c; a[0,:,:3] = l; a[:,0,:3] = l; im = bpy.data.images.new("T_"+name,n,n); im.pixels.foreach_set(a.ravel()); im.pack(); m = mb.toon_mat("M_"+name,im,kind,EEVEE); return m
def grid_uv(v, t): v = np.asarray(v); a = np.arctan2(v[:,0],-v[:,1]-.02)*.15/.04; q = np.stack([a,v[:,2]/.04],1)[np.asarray(t)]; w = 2*math.pi*.15/.04; q[...,0] += np.where(q[...,0]-q[...,0].max(1,keepdims=True) < -w/2,w,0); return q
def obj(name, v, t, mat, ol=.0022, smooth=True, cap=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(),[],np.asarray(t).tolist()); me.polygons.foreach_set("use_smooth",[smooth]*len(t)); me.materials.append(mat); me.materials.append(OL); o = bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    if uv is not None: me.uv_layers.new(name="UVMap").uv.foreach_set("vector",np.asarray(uv,np.float32).ravel())
    if cap is not None:
        for k, a in (("cut_depth",cap[0]),("cut_bone",cap[1])): me.attributes.new(k,"FLOAT","POINT").data.foreach_set("value",np.asarray(a,np.float32))
    if ol: s = o.modifiers.new("Outline","SOLIDIFY"); s.thickness = ol*1.25; s.offset = 1; s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False; s.use_quality_normals = False
    return o
MAT["Body_Flesh"] = grid("Clay","d6c6b8","a58f82","skin"); MAT["Top"] = grid("Top","2f7f8c","1f5b66"); MAT["Shorts"] = grid("Shorts","36435a","232c3c"); PLAIN = paint("Clay_Plain","d6c6b8","skin")
for k in ("Hands_Flesh","Head_Flesh","Ears_Flesh"): MAT[k] = PLAIN
def put(o, v): o.data.vertices.foreach_set("co",np.asarray(v,np.float32).ravel()); o.data.update()
def capsule(a, b, r, n=20, m=7):
    a, b = np.array(a,float), np.array(b,float); d = (b-a)/np.linalg.norm(b-a) if np.linalg.norm(b-a) > 1e-9 else np.array([0,0,1.]); x = np.cross(d,[.3,.9,.1]); x /= np.linalg.norm(x); y = np.cross(d,x); R = [(a,q) for q in np.linspace(-math.pi/2,0,m)]+[(b,q) for q in np.linspace(0,math.pi/2,m)]; V = np.concatenate([[c+d*r*math.sin(q)+(x*math.cos(k)+y*math.sin(k))*r*math.cos(q) for k in np.arange(n)*2*math.pi/n] for c, q in R]); T = []
    for i in range(len(R)-1):
        for k in range(n): p, q_, r_, s_ = i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k; T += [(p,q_,r_),(p,r_,s_)]
    return V, T
def place(o, loc, quat=None): o.location = Vector(loc); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = quat or Quaternion()
def aim(d, up=(0,0,1)): return Vector(d).to_track_quat("Z","Y")
def blade_parts():
    L, w, t = .66, .024, .0042; V = [(-w,0,0),(0,t,0),(w,0,0),(0,-t,0),(-w*.82,0,L*.86),(0,t*.8,L*.86),(w*.82,0,L*.86),(0,-t*.8,L*.86),(0,0,L)]; T = [(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7),(4,5,8),(5,6,8),(6,7,8),(7,4,8),(0,2,1),(0,3,2)]; g, gt = capsule((0,0,-.03),(0,0,-.20),.016,10,4); q, qt = capsule((-.085,0,-.012),(.085,0,-.012),.014,10,4); return [obj("SM_Test_Blade",np.array(V)-[0,0,L],T,MAT["Blade"],.002,False),obj("SM_Test_Blade_Grip",g-[0,0,L],gt,MAT["Grip"],.002),obj("SM_Test_Blade_Guard",q-[0,0,L],qt,MAT["Rod"],.002)]      # the tip is the origin
def hide(os_, h):
    for o in os_: o.hide_render = h
# ---------------------------------------------------------------- stage and camera
l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; o = bpy.data.objects.new("L_Sun",l); o.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(o); w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0,0,0,1) if EEVEE else (*mb.lin("4f7079"),1)
def flat(name, a, b, toon):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
if EEVEE:
    for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flat("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,7,6),(math.pi/2,0,0),flat("M_Stage_Back","5f8288","1f3342",False)),("SM_Stage_Left",(-9,0,6),(math.pi/2,0,math.pi/2),flat("M_Stage_Left","5f8288","1f3342",False)),("SM_Stage_Right",(9,0,6),(math.pi/2,0,-math.pi/2),flat("M_Stage_Right","5f8288","1f3342",False))): o = obj(n,[(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],[(0,1,2),(0,2,3)],m,0,False); o.location = loc; o.rotation_euler = rot; o.visible_shadow = n.endswith("Floor")
sc.view_settings.view_transform = "Standard"; sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.render.engine = "BLENDER_EEVEE" if EEVEE else "CYCLES"; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
if EEVEE: sc.eevee.taa_render_samples = 8
else: sc.cycles.samples = 5; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 60
N = [0]; MARK = []; t0 = time.time()
def shoot(cam):
    N[0] += 1
    if J is not None and "stats" in A_ and N[0]%3 == 0 and N[0] < 597: m = np.linalg.norm(J.u,axis=1); print("f",N[0],"max %.3f mean %.4f" % (m.max(),m.mean()),flush=True)
    if WANT is None or N[0] in WANT: mb.camera(sc,*cam); sc.render.filepath = os.path.join(out,"%04d.jpg" % N[0]); bpy.ops.render.render(write_still=True)
    if N[0]%100 == 0: print("frame",N[0],round(time.time()-t0),"s",flush=True)
# ---------------------------------------------------------------- the living body
BODY = [obj("SK_Test_"+p["name"],p["v"],p["t"],MAT[p["name"]],.0014,uv=grid_uv(p["v"],p["t"])) for p in PART]; X0 = skin_at(PART[0],20); FOL = [None]+[JL.Follow(X0,skin_at(p,20),p["name"] in ("Head_Flesh","Ears_Flesh")) for p in PART[1:]]
J = None
def under(skin, nrm, T, cloths):
    """1 where cloth lies straight out from the skin, 0 elsewhere. The two rows nearest an edge count as open."""
    from mathutils.bvhtree import BVHTree; B = [BVHTree.FromPolygons(v.tolist(),t.tolist()) for v, t in cloths]
    m = np.array([any(b.ray_cast(Vector(p-n*.004),Vector(n),.045)[0] is not None or b.find_nearest(Vector(p),.013)[0] is not None for b in B) for p, n in zip(skin,nrm)]).astype(float); e = np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])
    for _ in range(2): n = m.copy(); np.minimum.at(n,e[:,0],m[e[:,1]]); m = n
    return m[:,None]
TUCK = under(X0,JL.Jelly(X0,PART[0]["t"],SOFT).N,PART[0]["t"],[(skin_at(p,20),p["t"]) for p in PART if p["name"] in ("Top","Shorts")])*.0150
def shown():
    """Skin fully under cloth is not drawn while she is whole. It is still there: cuts use the full skin."""
    t = PART[0]["t"]; t = t[~(TUCK[t,0] > 0).all(1)]; o = obj("SK_Test_Body_Shown",PART[0]["v"],t,MAT["Body_Flesh"],.0014,uv=grid_uv(PART[0]["v"],t)); bpy.data.objects.remove(BODY[0]); BODY[0] = o; print("skin faces drawn",len(t),"of",len(PART[0]["t"]))
shown()
def start(f, **k): global J; J = JL.Jelly(skin_at(PART[0],f),PART[0]["t"],SOFT,**k)
def body(f, dt=1/30, lean=None):
    X = [skin_at(p,f) for p in PART]
    if lean is not None: X = [x+np.outer(np.clip(x[:,2]/HT,0,1.2)**1.6,lean) for x in X]
    J.step(X[0],dt); put(BODY[0],J.points()-J.N*TUCK); [put(o,x+g(J.u)) for o, x, g in zip(BODY[1:],X[1:],FOL[1:])]
def spot(x, z, side="front"):
    """A point on the skin and the way it faces. side: front looks along Y, side looks along X."""
    p, n = J.points(), J.N.copy(); far = np.where(ARM > .3,9,0)[:,None] if side != "arm" else np.where(ARM < .7,9,0)[:,None]; p = p+far*[0,0,1]; side = "right" if side == "arm" else side; k = np.where((np.abs(p[:,0]-x) < .014)&(np.abs(p[:,2]-z) < .014))[0] if side == "front" else np.where((np.abs(p[:,1]-x) < .014)&(np.abs(p[:,2]-z) < .014))[0]; i = k[p[k,1].argmin() if side == "front" else (p[k,0].argmax() if side == "left" else p[k,0].argmin())]; return p[i].copy(), n[i].copy()
smooth = lambda t: float(np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)))
def mark(t): MARK.append((N[0]+1,t))
# 1 jumping and turning
mark("Jump and turn"); start(50)
for i in range(156): body(50+i); shoot(((0,0,.88),4.1,-26+20*i/156,68,.04,"Cam"))
# 2 pressed by a test ball
mark("Pressed by a test ball"); start(20); bv, bt = capsule((0,0,0),(0,0,.0001),.072,26,10); ball = obj("SM_Test_Ball",bv,bt,MAT["Ball"]); rv, rt = capsule((0,0,.07),(0,0,.80),.012,10,4); rod = obj("SM_Test_Ball_Rod",rv,rt,MAT["Rod"])
for (x, z, sd, deep, ang) in ((.030,.592*HT,"front",.066,-68),(-.010,.632*HT,"left",.056,-12),(.0,.728*HT,"arm",.040,40),(.095,.425*HT,"front",.060,-64)):
    for _ in range(3): body(20); shoot(((.05 if sd == "left" else -.10 if sd == "arm" else 0,-.08 if sd == "front" else 0,z),1.75,ang,68,.05,"Cam"))
    p, n = spot(x,z,sd); n = n*[1,1,.35]; n /= np.linalg.norm(n)
    for i in range(38):
        away = .20*(1-smooth(i/7))+(-deep*smooth((i-6)/6) if i < 21 else -deep+(deep+.30)*smooth((i-21)/3)); c = p+n*(.072+away)+np.cross(n,[0,0,1])*.012*math.sin(i*.55)*(8 < i < 21); q = aim(n); place(ball,c); place(rod,c,q); J.press_ball(c,.072); body(20); shoot(((.05 if sd == "left" else -.10 if sd == "arm" else 0,-.08 if sd == "front" else 0,z),1.75,ang,68,.05,"Cam"))
hide([ball,rod],True)
# 3 bumped by a heavy bag
mark("Bumped by a heavy bag"); start(20); gv, gt = capsule((0,0,-.40),(0,0,.40),.150,26,9); bag = obj("SM_Test_Bag",gv,gt,MAT["Bag"],.003); cv, ct = capsule((0,0,.5),(0,0,1.6),.010,8,3); chain = obj("SM_Test_Bag_Chain",cv,ct,MAT["Rod"]); FY = float(X0[(np.abs(X0[:,2]-.72*HT) < .06)&(ARM < .2)][:,1].min()); PIV = np.array([.02,FY-.150+.085,2.75]); th, om = .98, 0.; Lb = 1.72; ln, lv = np.zeros(3), np.zeros(3)
for i in range(96):
    for _ in range(6):
        om += -9.81/Lb*math.sin(th)*(1/180)*1.5; th += om/180
        if th < 0 and om < 0: lv = lv+np.array([0,-om*Lb*.24,0]); J.hit([0,FY,.64*HT],np.array([0,-om*Lb*.55,0]),.16); om *= -.40; th = 0.
        lv += (-ln*95-lv*4.2)/180; ln = ln+lv/180
    d = np.array([0,-math.sin(th),-math.cos(th)]); c = PIV+d*Lb; q = aim(-d); place(bag,c,q); place(chain,c,q); J.press_bar(c-d*.40,c+d*.40,.150); body(20,lean=ln); shoot(((0,-.22,.98),3.7,-66,68,.05,"Cam"))
hide([bag,chain],True)
# 4 a blade goes in and out
mark("Stabbed: half speed"); BL = blade_parts()
def slit(p, n, up): x = np.cross(up,n); x /= np.linalg.norm(x); y = np.cross(n,x); a = np.arange(10)/10*2*math.pi; V = [p+x*.0035*math.sin(k)+y*.022*math.cos(k)+n*.0012 for k in a]+[p+n*.0012]; return np.array(V), [(10,i,(i+1)%10) for i in range(10)]
for (x, z, ang, tall, last) in ((-.030,.600*HT,-52,.0,96),(.100,.430*HT,-52,.0,84)):
    start(20)
    for _ in range(3): body(20)
    p, n = spot(x,z); d = -n*[1,1,.3]; d /= np.linalg.norm(d); q = aim(d)@Quaternion((0,0,1),math.pi/2); side = np.array([0,0,1.]); mk = None; hide(BL,False); i0 = int(np.linalg.norm(J.points()-p,axis=1).argmin())
    for i in range(last):
        out_ = last-34; s_ = -.34+.34*smooth(i/12) if i < 13 else .024*(i-12)/3 if i < 16 else .024+.10*smooth((i-15)/4) if i < out_ else .124-.60*smooth((i-out_)/14); wob = 0 if i < 16 or i > out_ else .012*math.exp(-(i-16)/12)*math.sin((i-16)*1.1)
        tip = p+d*s_+side*wob; [place(o,tip,q) for o in BL]
        if 13 <= i < 16: J.press_ball(tip-d*.013,.013); J.grip(p,.030,d*.016*(i-12)/3,.35)                      # skin holds, dents
        if i == 16: J.hit(p,-d*.9,.050); J.hit(p,d*2.1,.105)                                                       # it gives way and snaps back
        if 16 < i < out_: J.grip(p,.012,side*wob,.5)
        if out_ <= i < out_+7: J.grip(p,.030,-d*.026*(i-out_+1)/7,.45)                                             # clings to the blade on the way out
        if i == out_+7: J.hit(p,d*1.4,.055); J.hit(p,-d*1.9,.105)
        if i >= out_+7:
            P_, N_ = J.points()[i0], J.N[i0]; v, t = slit(P_,N_,np.array([0,0,1.])); mk = mk or obj("SM_Test_Mark",v,t,MAT["Slit"],0,False); put(mk,v)
        body(20,1/60); shoot(((0,-.10,z),1.75,ang,68,.05,"Cam"))
    if mk: bpy.data.objects.remove(mk)
hide(BL,True); hide(BODY,True)
# 5 torso cuts; the pieces keep wobbling
SK = [(np.array(a),np.array(b),dict(RADIUS)[k]) for n, (a, b) in bones_at(20)[1].items() for k in [n.replace("Left","").replace("Right","")] if k in dict(RADIUS)]
def whole(): 
    o = []
    for p in PART: w = np.zeros((len(p["v"]),len(NAMES))); np.add.at(w,(np.arange(len(w))[:,None],p["wi"]),p["ww"]); o.append(dict(name=p["name"],v=skin_at(p,20),t=p["t"],uv=grid_uv(p["v"],p["t"]),w=w,n=None,ol=.0022,smooth=True,**({"surf":"Body"} if p["name"] == "Body_Flesh" else {})))
    return o
def cut_test(title, co, no, move, frames, cam):
    mark(title); co, no = np.array(co,float), np.array(no,float); no /= np.linalg.norm(no); C = S.cut(whole(),co,no,SK,cdt); print(title,[(len(c),S.open_edges(c)[0]) for c in C],flush=True); legs = [np.mean([p["v"][:,2].mean() for p in c]) for c in C]; sl = [move(i,c,co,no,legs) for i, c in enumerate(C)]; ctr, tr = simulate(sc,C,sl,frames); PC = []
    from mathutils.kdtree import KDTree; kd = KDTree(len(X0)); [kd.insert(p,i) for i, p in enumerate(X0)]; kd.balance()
    for c, ce in zip(C,ctr):
        F = [p for p in c if S.surf(p) == "Body"] or c[:1]; n = np.cumsum([0]+[len(p["v"]) for p in F]); V = np.concatenate([p["v"] for p in F]); T = np.concatenate([p["t"]+a for p, a in zip(F,n)]); f, inv, T2 = JL.weld(V,T); ok = (T2[:,0] != T2[:,1])&(T2[:,1] != T2[:,2])&(T2[:,0] != T2[:,2]); so = np.array([SOFT[kd.find(p)[1]] for p in V[f]]); dist = np.abs((V[f]-co)@no); so = np.maximum(so,.55*np.exp(-(dist/.030)**2)); j = JL.Jelly(V[f],T2[ok],so); sg = 1 if ((V[f]-co)@no).mean() > 0 else -1; kick = (no*sg*.5+np.cross(no,[0,1,0])*1.3)*(np.exp(-(dist/.080)**2)*np.clip(so*1.5,0,1))[:,None]
        P = []
        for p in c:
            k = next((a for a, q in enumerate(F) if q is p),None); cap = p.get("cap"); o = obj("SK_Cut_"+p["name"],p["v"],p["t"],CUT if cap == "flesh" else MAT[p.get("src",p["name"])],0 if cap else .0022,not cap,(p["depth"],p["bone"]) if cap == "flesh" else None,p["uv"]); P.append((o,p["v"]-ce,inv[n[k]:n[k+1]] if k is not None else None,None if k is not None else JL.Follow(V[f],p["v"],p["name"].startswith(("Head","Ears")))))
        PC.append((j,V[f]-ce,P,kick))
    for i in range(14+frames):
        q = max(i-14,0)
        if i == 22: [setattr(a[0],"v",a[0].v+a[3]) for a in PC]                    # the wobble starts as the pieces part
        for (j, X, P, _), st in zip(PC,tr[q]):
            R = np.array(st[1].to_matrix())
            if i >= 14: j.step(X@R.T+st[0],1/30); u = j.u
            else: u = np.zeros_like(X)
            for o, v, ix, fo in P: put(o,v@R.T+st[0]+(u[ix] if ix is not None else fo(u)))
        shoot(cam)
    for _, _, P, _ in PC: [bpy.data.objects.remove(a[0]) for a in P]
low = lambda c: any((p["v"][:,2] < .3).any() for p in c); flatv = lambda no, v: np.array(v,float)-no*(np.array(v,float)@no); has = lambda c: any(p["name"] == "Head_Flesh" for p in c)
def m_waist(i, c, co, no, z): return ((0,0,0),(1,0,0),44,"toe") if low(c) else ((1.15,-.35,0),(.55,.30,.25),16) if has(c) else ((.2,-.3,0),(.8,0,.5),15)
def m_diag(i, c, co, no, z): return ((0,0,0),(1,0,0),46,"toe") if low(c) else (tuple(flatv(no,(0,0,-1))*2.2),(0,.7,0),16) if has(c) else ((-.3,-.3,0),(.8,.3,.4),15)
cut_test("Cut: waist",(0,0,.612*HT),(0,0,1),m_waist,92,((.25,.05,.66),4.4,-16,68,.24,"Cam"))
cut_test("Cut: diagonal",(0,0,.665*HT),(.62,0,1),m_diag,100,((.25,.05,.66),4.4,14,68,.24,"Cam"))
json.dump([MARK,N[0]],open(os.path.join(out,"marks.json"),"w")); print("DONE",N[0],MARK,round(time.time()-t0),"s",flush=True)
