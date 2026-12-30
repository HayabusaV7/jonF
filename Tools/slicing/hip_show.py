"""Hip, backside and leg test on a finished, fully dressed character, plain and textured. Only the backside is soft, thighs give a few mm, the rest is firm.
Jogging, sitting down, backing into a wall, a foam ball, a foam dart, a padded paddle and two slices.
python hip_show.py <character.npz> <out folder> <list of frames or "all"> [cycles] [height in pixels] [stats]      also runs in Blender after --
Writes 0001a.jpg (plain) and 0001b.jpg (textured) and on, marks.json, and with stats stats.json. With stats, only the parts that hold a wanted frame are measured. Every part starts from rest, so frame ranges can be drawn in separate runs."""
import bpy, sys, os, math, json, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("shared","mouse","brawler")]
import jelly as JL, hips as HP, mouse_blender as mb, slicer as S, dressed as dr, hip_figure as hf, suit_figure as sf
from cut_look import cap_mat, mesh
from fall import simulate
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt as cdt
A_ = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]; npz, out = A_[:2]; WANT = None if A_[2] == "all" else set(eval(A_[2])); EEVEE = "cycles" not in A_; STATS = "stats" in A_; SIZE = next((int(a) for a in A_[3:] if a.isdigit()),1080); os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = "Hip_Test"; sc.render.fps = 30; rig, col = mb.build(npz,sc,0,EEVEE); F = dr.Dressed(npz,os.path.join(out,"_work.npz")); M = F.M0; PT = M["parts"]; NM = [p["name"] for p in PT]; K = F.K; pre = M.get("label",f"SK_Mouse_{M['name']}")+"_"
MATS = {p["name"]:bpy.data.objects[pre+p["name"]].data.materials[0] for p in PT}; MASKED = {p["name"] for p in PT if p["tex"] in M["mask"]}; [bpy.data.objects.remove(o) for o in list(col.objects)]
smooth = lambda t: float(np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))); side = sf.side
# ---------------------------------------------------------------- looks: the same as soft_show.py
def plain(name, h):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o, e, r = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeEmission"), N.new("ShaderNodeValToRGB"); c = np.array(mb.lin(h)); E = r.color_ramp.elements
    if EEVEE: d, s = N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0]); top = .95
    else: g, d = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = mb.LIGHT; L(g.outputs["Normal"],d.inputs[0]); L(d.outputs["Value"],r.inputs[0]); top = 1.
    fr, fg = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorMath"); fg.operation = "DOT_PRODUCT"; L(fr.outputs["Normal"],fg.inputs[0]); L(fr.outputs["Incoming"],fg.inputs[1]); q = N.new("ShaderNodeMath"); q.operation = "MULTIPLY_ADD"; q.inputs[1].default_value = .55; q.inputs[2].default_value = .45; L(fg.outputs["Value"],q.inputs[0])
    E[0].color = (*(c*.26),1); E[1].position = top; E[1].color = (*c,1); L(r.outputs[0],e.inputs[0]); L(q.outputs[0],e.inputs[1]); L(e.outputs[0],o.inputs[0]); return m
GRAY, GRAY2, GRAY3, GRAY4 = (plain("M_Plain"+a,h) for a, h in (("","c9c6c1"),("_Cloth","a9adb3"),("_Dark","6f747c"),("_Cut","8a7f7c"))); CUT = cap_mat(); PAIR = []
def paint(name, h, kind="cloth"): im = bpy.data.images.new("T_"+name,2,2); im.pixels = [c for _ in range(4) for c in (*[int(h[i:i+2],16)/255 for i in (0,2,4)],1)]; return mb.toon_mat("M_"+name,im,kind,EEVEE)
def twin(o, gray, keep=True): b = bpy.data.objects.new(o.name+"_Plain",o.data); sc.collection.objects.link(b); b.material_slots[0].link = "OBJECT"; b.material_slots[0].material = gray; b["gone"] = not keep; PAIR.append([o,b]); return o
def shade(n): return GRAY if n.endswith("_Flesh") or n.startswith(("Eyelids","Ear")) else GRAY3 if n.startswith(("Belt","Boot","Choker","Pouch","Top_Straps")) else GRAY2
def prop(name, v, t, mat, gray, ol=.0022, smooth_=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(),[],np.asarray(t).tolist()); me.polygons.foreach_set("use_smooth",[smooth_]*len(t)); me.materials.append(mat); me.materials.append(mb.outline_mat()); o = bpy.data.objects.new(name,me); sc.collection.objects.link(o)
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
def capsule(a, b, r, n=20, m=7, flat=1.):
    """A rounded bar. flat squashes it into a pad."""
    a, b = np.array(a,float), np.array(b,float); Rg = [(a,q) for q in np.linspace(-math.pi/2,0,m)]+[(b,q) for q in np.linspace(0,math.pi/2,m)]; V = np.concatenate([[c+np.array([0,0,r*math.sin(q)])+np.array([math.cos(k)*r*math.cos(q),math.sin(k)*r*math.cos(q),0]) for k in np.arange(n)*2*math.pi/n] for c, q in Rg]); T = []
    for i in range(len(Rg)-1):
        for k in range(n): p, q_, r_, s_ = i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k; T += [(p,q_,r_),(p,r_,s_)]
    return V*[1,flat,1], T
# ---------------------------------------------------------------- stage and camera
l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; SUN = o = bpy.data.objects.new("L_Sun",l); sc.collection.objects.link(o); w = bpy.data.worlds.new("W_Stage"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0,0,0,1) if EEVEE else (*mb.lin("4f7079"),1)
def flat(name, a, b, toon):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; N.clear(); L = t.links.new; o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = (*mb.lin(a),1); r.color_ramp.elements[1].color = (*mb.lin(b),1)
    if toon: r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[1].position = .3; d = N.new("ShaderNodeBsdfDiffuse"); s = N.new("ShaderNodeShaderToRGB"); L(d.outputs[0],s.inputs[0]); L(s.outputs[0],r.inputs[0])
    else: c = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L(c.outputs["Generated"],x.inputs[0]); L(x.outputs[1],r.inputs[0])
    L(r.outputs[0],e.inputs[0]); L(e.outputs[0],o.inputs[0]); return m
def plane(n, v, m, shadow): me = bpy.data.meshes.new(n); me.from_pydata(v,[],[(0,1,2,3)]); me.materials.append(m); o = bpy.data.objects.new(n,me); o.visible_shadow = shadow; sc.collection.objects.link(o); return o
if EEVEE:
    BACK = flat("M_Stage_Back","5f8288","1f3342",False)
    for n, loc, rot, m in (("SM_Stage_Floor",(0,0,0),(0,0,0),flat("M_Stage_Floor","1c2a36","35505c",True)),("SM_Stage_Back",(0,9,6),(math.pi/2,0,0),BACK),("SM_Stage_Front",(0,-9,6),(math.pi/2,0,math.pi),BACK),("SM_Stage_Left",(-9,0,6),(math.pi/2,0,math.pi/2),BACK),("SM_Stage_Right",(9,0,6),(math.pi/2,0,-math.pi/2),BACK)): o = plane(n,[(-12,-12,0),(12,-12,0),(12,12,0),(-12,12,0)],m,n.endswith("Floor")); o.location = loc; o.rotation_euler = rot
def solid_color(name, h): m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o, e = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*mb.lin(h),1); t.links.new(e.outputs[0],o.inputs[0]); return m
LINES = [plane("SM_Floor_Line_%02d" % i,[(-1.6,y,.0015),(1.6,y,.0015),(1.6,y+.03,.0015),(-1.6,y+.03,.0015)],solid_color("M_Floor_Line_%02d" % i,"6f97a1"),False) for i, y in enumerate(np.arange(-5.5,5.6,.5))]          # floor lines show that she really moves forward
sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = round(SIZE*8/9/2)*2, SIZE; sc.render.engine = "BLENDER_EEVEE" if EEVEE else "CYCLES"; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
if EEVEE: sc.eevee.taa_render_samples = 8
else: sc.cycles.samples = 5; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 60
LIT = [] if EEVEE else [q for m in bpy.data.materials if m.use_nodes for q in m.node_tree.nodes if q.type == "VECT_MATH" and q.operation == "DOT_PRODUCT" and (Vector(q.inputs[1].default_value)-mb.LIGHT).length < 1e-4]          # cycles has no light rig, its materials hold the light direction
N_ = [0]; MARK = []; LOG = []; t0 = time.time(); SKIP = [False]
wanted = lambda: WANT is None or N_[0] in WANT
def shoot(cam):
    if wanted():
        mb.camera(sc,*cam); SUN.rotation_euler = (-(Matrix.Rotation(math.radians(cam[2]),3,"Z")@mb.LIGHT)).to_track_quat("-Z","Y").to_euler()      # the light turns with the camera, so her back is lit too
        for q in LIT: q.inputs[1].default_value = Matrix.Rotation(math.radians(cam[2]),3,"Z")@mb.LIGHT
        for k, tag in ((1,"a"),(0,"b")):                  # a: plain, b: textured
            for a in PAIR: a[k].hide_render = bool(a[k].get("gone",False)); a[1-k].hide_render = True
            sc.render.filepath = os.path.join(out,"%04d%s.jpg" % (N_[0],tag)); bpy.ops.render.render(write_still=True)
    if N_[0]%50 == 0: print("frame",N_[0],round(time.time()-t0),"s",flush=True)
def part(title, length):
    """Starts a part of the video. Returns False if none of its frames are asked for."""
    MARK.append((N_[0]+1,title)); go = WANT is None or bool(WANT&set(range(N_[0]+1,N_[0]+length+1)))
    if not go: N_[0] += length
    return go
def log(kind, **k): m = F.moved(); LOG.append(dict(f=N_[0],part=len(MARK)-1,kind=kind,soft=round(m["soft"],2),firm=round(m["firm"],2),thigh=round(float(np.linalg.norm(F.J.u,axis=1)[(F.J.soft > .05)&(F.J.soft < .15)&(F.X0[F.sub][:,2] < F.hips.zc)].max()*1000),2),**{a:round(float(b),2) for a, b in k.items()}))
# ---------------------------------------------------------------- her body. Skin and underwear fully under other clothes are not drawn while she is whole
REST = [dict(p,v=F.D0[f"{i}_v"].astype(float),t=F.D0[f"{i}_t"].astype(int),uv=F.D0[f"{i}_uv"].reshape(-1,3,2).astype(float),n=F.D0[f"{i}_n"].astype(float) if f"{i}_n" in F.D0 else None) for i, p in enumerate(PT)]
def covered(v, n, t, over):
    B = [BVHTree.FromPolygons(REST[k]["v"].tolist(),REST[k]["t"].tolist()) for k in over]; m = np.array([any(b.ray_cast(Vector(p-q*.003),Vector(q),.05)[0] is not None or b.find_nearest(Vector(p),.010)[0] is not None for b in B) for p, q in zip(v,n)]).astype(float); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e = np.concatenate([e,e[:,::-1]])
    for _ in range(2): a = m.copy(); np.minimum.at(a,e[:,0],m[e[:,1]]); m = a
    return m > 0
ov = lambda *k: [i for i, n in enumerate(NM) if n in k]; hid = covered(F.X0,F.F0[:,:,2],F.F[0],ov("Top_D0","Pants_D0","Underwear_Top","Underwear_Bottom","Top","Boot_L_D0","Boot_R_D0"))
for b in F.sh.b.values(): hid[b["i"][b["m"] > .10]] = False       # the armpit comes out from under a sleeveless top when she reaches up
BODY = {}
for i, p in enumerate(REST):
    q = dict(p)
    if i in F.fl: k = hid[F.at[i][p["t"]]].all(1); q["t"], q["uv"] = p["t"][~k], p["uv"][~k]
    elif p["name"].startswith("Underwear"): c = covered(p["v"],JL.Jelly(p["v"],p["t"],np.zeros(len(p["v"]))).N,p["t"],ov("Top_D0","Pants_D0","Top")); k = c[p["t"]].any(1); q["t"], q["uv"] = p["t"][~k], p["uv"][~k]
    if len(q["t"]): BODY[i] = o = twin(mesh(q,"Live_"+p["name"],MATS[p["name"]],sc.collection),shade(p["name"]),p["name"] not in MASKED); o["masked"] = p["name"] in MASKED
PANTS = NM.index("Pants_D0"); ALL = [None]
def draw(cam, kind="move", **k):
    N_[0] += 1
    if wanted() or STATS:
        ALL[0] = P = F.points()
        if wanted(): [put(o,P[i]) for i, o in BODY.items()]
        if STATS: log(kind,**{a:(b(P) if callable(b) else b) for a, b in k.items()})
    shoot(cam)
FLOOR = lambda P: min(v[:,2].min() for v in P)*1000
inside = lambda b: lambda P: max([0]+[float((((pt-P[i][ix])*n).sum(1)).max())*1000 for i in range(len(P)) if NM[i] != "Eyelids" for pt, n, ix in b.faces(P[i],.30)])           # how deep anything she wears or is made of reaches into a bench or wall, in mm
UP_ = F.sole_up/K; ARMS = lambda o=.275, f=-.045, z=.905: side(o,f,z,(.75,.8,.0),(-.02,-.30,-1),(-1,.10,0),46); foot = lambda x, y, t=6: [x,y,.0785+UP_,t,0]
make = lambda **k: dr.make(**{**dict(lf=foot(.100,.012,8),rf=foot(.112,-.015,12),l=ARMS(),r=ARMS()),**k}); STAND = make(hip=[0,0,-.006+UP_])
def keyed(keys, i):
    for (a, x), (b, y) in zip(keys,keys[1:]):
        if i <= b: return sf.mix(x,y,smooth((i-a)/max(b-a,1)))
    return keys[-1][1]
# ---------------------------------------------------------------- 1 jogging, seen from behind and then from the side
T_, SPEED, DUTY = .70, 1.95, .38; SW = ((0,None),(.30,(.36,.40,82)),(.58,(-.06,.33,40)),(.84,(-.36,.150,-4)),(1,None)); TOE = F.H[F.ix["LeftToeBase"]]-F.H[F.ix["LeftFoot"]]
def rolled(y, a):                                          # where the ankle is when the heel lifts by a degrees and the ball of the foot stays put
    return y+TOE[1]/K-(sf.R(sf.X,math.radians(a))@TOE)[1]/K, .0785+UP_+TOE[2]/K-(sf.R(sf.X,math.radians(a))@TOE)[2]/K
def leg(ph):
    """Ankle y and z seen from the hips, foot pitch, toe pitch. ph: 0 to 1, the foot lands at 0."""
    ph %= 1; dist = SPEED*T_
    if ph < DUTY: s = ph/DUTY; a = 50*smooth((s-.42)/.58); return (*rolled(-.27+dist*ph,a),a,0.)
    s = (ph-DUTY)/(1-DUTY); y0, z0 = rolled(-.27+dist*DUTY,50); kn = [(0,(y0,z0,50)),*SW[1:4],(1,(-.27,.0785+UP_,0))]; t = [k[0] for k in kn]; v = np.array([k[1] for k in kn],float); d = np.gradient(v,t,axis=0); d[0] = [SPEED*T_*(1-DUTY)*.9,.55,120]; d[-1] = [SPEED*T_*(1-DUTY)*.8,-.10,0]; i = min(int(np.searchsorted(t,s,side="right"))-1,len(t)-2); h = t[i+1]-t[i]; u = (s-t[i])/h
    q = v[i]*(1+2*u)*(1-u)**2+d[i]*h*u*(1-u)**2+v[i+1]*u*u*(3-2*u)+d[i+1]*h*u*u*(u-1); return q[0], q[1], q[2], q[2]*smooth(s/.25)*(1-.0)
def jog(t):
    ph = t/T_; Y0 = 3.2-SPEED*t; a, b = leg(ph), leg(ph+.5); c = math.cos(2*math.pi*(ph-.05)); arm = lambda f: np.array(side(.205,.120,1.030,(.45,1,.25),(.0,-.80,.30),(-1,0,0),70))*(1-f)+np.array(side(.150,-.215,1.105,(.8,.7,-.5),(-.15,-.45,.9),(-1,.2,0),70))*f
    return make(hip=[.012*math.sin(2*math.pi*(ph+.06)),Y0,-.052+UP_-.026*math.cos(4*math.pi*(ph-.17))],turn=[10,-6*c,-2.5*math.sin(2*math.pi*(ph+.06))],spine=[-1,13*c,3*math.sin(2*math.pi*(ph+.06))],head=[-7,-7*c,0],lf=[.062,Y0+a[0],a[1],2,a[2]],rf=[.062,Y0+b[0],b[1],2,b[2]],toe=[a[3],b[3]],plant=[-1,-1],l=arm(.5-.5*c),r=arm(.5+.5*c),load=[.5+.4*(ph%1 < DUTY)-.4*((ph+.5)%1 < DUTY),.5-.4*(ph%1 < DUTY)+.4*((ph+.5)%1 < DUTY)],tail=[12,0])
if part("Jogging, from behind and from the side",104):
    F.slabs = []; F.start(jog(0))
    for i in range(12): F.step(jog(i/30-.4),1/30)
    for i in range(104): p = jog(i/30); F.step(p); draw(((0,float(p["hip"][1]),.80*K),3.9*K,172-88*smooth((i-34)/36),68,.05,"Cam"),"jog",floor=FLOOR)
# ---------------------------------------------------------------- 2 sitting down on a bench and getting up
box = lambda n, b, h, g: prop(n,*b.mesh(),paint(n[3:],h),g,.003,False)
BEN = HP.Slab((-.55,.06,0),(.55,.46,.43*K)); SM_B = box("SM_Test_Bench",BEN,"9a7448",GRAY3); gone([SM_B],True)
if part("Sitting down and getting up",150):
    gone([SM_B],False); F.slabs = [BEN]; ft = dict(lf=foot(.100,-.215,8),rf=foot(.100,-.215,8)); HANDS = lambda x, y, z: dict(l=side(x,y,z,(1,.45,.1),(-.22,-1,-.20),(0,.1,-1),14),r=side(x,y,z,(1,.45,.1),(-.22,-1,-.20),(0,.1,-1),14),lw=[1],rw=[1]); tl = lambda a: [a,-22]
    UPR = make(hip=[0,-.215,-.006+UP_],tail=tl(16),**ft); BENT = make(hip=[0,.030,-.185],turn=[36,0,0],spine=[5,0,0],head=[-22,0,0],tail=tl(4),l=side(.200,-.200,.900,(.8,.9,0),(-.05,-.55,-.8),(-1,.1,0),24),r=side(.200,-.200,.900,(.8,.9,0),(-.05,-.55,-.8),(-1,.1,0),24),**ft)
    SEAT = F.fit(make(hip=[0,.235,-.330],turn=[4,0,0],spine=[2,0,0],head=[2,0,0],tail=tl(46),rest=[1,1],**ft,**HANDS(.165,-.060,.600)),(BEN,.003)); TOUCH = F.fit(make(hip=[0,.215,-.300],turn=[22,0,0],spine=[4,0,0],head=[-14,0,0],tail=tl(30),l=side(.200,-.150,.930,(.8,.9,0),(-.05,-.75,-.5),(-1,.1,0),24),r=side(.200,-.150,.930,(.8,.9,0),(-.05,-.75,-.5),(-1,.1,0),24),**ft),(BEN,.003))
    HANDW = dict(SEAT); keys = ((0,UPR),(6,UPR),(24,BENT),(37,TOUCH),(50,SEAT),(92,SEAT),(106,TOUCH),(122,BENT),(142,UPR),(150,UPR)); F.start(UPR)
    keys = tuple((a,p) for a, p in keys)
    def seat_pose(i):
        """One smooth move down, so she arrives on the bench with some speed and does not float onto it."""
        if 24 < i <= 37: return sf.mix(BENT,TOUCH,((i-24)/13)**1.35)
        return keyed(keys,i)
    for i in range(150): F.step(seat_pose(i)); draw(((0,.02,.70*K),3.75*K,118-34*smooth((i-20)/90),68,.10,"Cam"),"bench",into=inside(BEN),flat=lambda P: F.flattened*1000,floor=FLOOR)
    gone([SM_B],True)
# ---------------------------------------------------------------- 3 backing into a wall and off again
back0 = float(F.X0[(F.glute["L"] > .5),1].max()); WX = back0+F.pad+.060; WAL = HP.Slab((-1.3,WX,0),(.24,WX+.30,1.75*K)); SM_W = box("SM_Test_Wall",WAL,"8d8f97",GRAY3); gone([SM_W],True)
if part("Backing into a wall and off again",120):
    gone([SM_W],False); F.slabs = [WAL]; tl = [6,-84]; w_ = lambda y, a, z=0.: make(hip=[0,y,-.010+UP_-z],turn=[a,0,0],spine=[2,0,0],head=[-a*.5,0,0],tail=tl,lf=foot(.100,-.075,8),rf=foot(.112,-.095,12),l=ARMS(.285,-.10,.915),r=ARMS(.285,-.10,.915)); IN = .060+.016
    A0, A1, A2 = w_(-.045,4), w_(IN,17,.030), w_(IN-.006,15,.028); keys = ((0,A0),(10,A0),(26,A1),(34,A2),(66,A2),(84,A0),(120,A0)); F.start(A0)
    for i in range(120):
        p = keyed(keys,i) if not 10 < i <= 26 else sf.mix(A0,A1,((i-10)/16)**1.5); F.step(p); draw(((0,.06,.74*K),3.5*K,83,68,.05,"Cam"),"wall",into=inside(WAL),flat=lambda P: F.flattened*1000,floor=FLOOR)
    gone([SM_W],True)
# ---------------------------------------------------------------- 4 a foam ball and a small fast dart, at normal speed and slowed down
fv, ft_ = capsule((0,0,-.0001),(0,0,.0001),.062,26,10); foam = prop("SM_Test_Foam_Ball",fv,ft_,paint("Foam","f08a3c"),GRAY3); dv, dt_ = capsule((0,0,-.085),(0,0,-.013),.013,14,6); dart = prop("SM_Test_Foam_Dart",dv,dt_,paint("Dart","3f9be0"),GRAY3,.0014); gone([foam,dart],True)
HOLD = make(hip=[0,0,-.008+UP_],spine=[0,0,0],tail=[34,-62],wag=[.015],l=ARMS(.300,-.10,.955),r=ARMS(.300,-.10,.955))
def spot(x, z, d):
    """The skin point that a thing flying along d would meet first near height z."""
    q = F.Xs+(0 if np.isscalar(F.lean) else F.lean); e = np.asarray(d,float); e = e/np.linalg.norm(e); s_ = np.cross([0,0,1.],e); s_ /= np.linalg.norm(s_); c = np.where((np.abs(q[:,2]-z) < .010)&(np.abs((q-F.P[F.ix["Hips"]])@s_-x) < .010)&(F.arm < .2))[0]; return q[c[(q[c]@e).argmin()]].copy(), e
def bounce(title, thing, r, x, z, d, deep, v0, Tc, back, cam, slow, n1, n2, kick):
    for speed, last, extra in ((1,n1,""),(slow,n2,", slowed down %dx" % slow)):
        if not part(title+extra,last): continue
        gone([thing],False); F.slabs = []; F.start(HOLD); dt = 1/30/speed; [F.step(HOLD) for _ in range(3)]; p, e = spot(x*K,z*K,d); q = Vector(e).to_track_quat("Z","Y"); tin = .055 if speed > 1 else .10; ln, lv = np.zeros(3), np.zeros(3); sub = max(1,round(8/speed)); r_ = r+F.pad*.75
        path = lambda t: p-e*r_+e*(t*v0 if t < 0 else deep*math.sin(math.pi*t/Tc) if t < Tc else -(t-Tc)*v0*back)-np.array([0,0,4.9*max(t-Tc,0)**2])
        for i in range(last):
            t = (i+1)*dt-tin
            if 0 < t < Tc+dt: lv = lv+e*[1,1,0]*kick*dt/Tc
            lv += (-ln*110-lv*9)*dt; ln = ln+lv*dt; F.leanv = ln; hold = lambda J, k: J.press_ball(path(i*dt+k*dt-tin)+ln*.6,r_); F.step(HOLD,dt,touch=hold,parts=sub,lean=ln,still=True); c = path(t)+ln*.6; c[2] = max(c[2],r); F.bars = [(c,c,r)] if r > .02 else [(c,c-e*.06,r)]; place(thing,c,q); draw(cam,title.split(",")[0],gap=lambda P: (min(np.linalg.norm(P[PANTS]-c,axis=1).min(),np.linalg.norm(F.Q-c,axis=1).min())-r)*1000,t=t*1000)
        gone([thing],True); F.bars = ()
bounce("Foam ball",foam,.062,.080,.800,(.18,-1,-.04),.036,7.,.050,.42,((0,.08,.80*K),2.5*K,106,68,.05,"Cam"),5,30,100,.5)
bounce("Foam dart on the thigh",dart,.013,.092,.610,(-.35,-1,-.03),.007,13.,.026,.22,((0,.08,.70*K),2.5*K,106,68,.05,"Cam"),6,24,84,.10)
# ---------------------------------------------------------------- 5 a padded paddle, the size of a hand, presses and lets go
if part("Padded paddle presses and lets go",100):
    pv, pt = capsule((0,0,-.030),(0,0,.030),.042,24,8,.36); hv, ht = capsule((0,0,-.060),(0,0,-.200),.011,14,5); PAD = [prop("SM_Test_Paddle",pv,pt,paint("Paddle","d8556a"),GRAY3),prop("SM_Test_Paddle_Grip",hv,ht,paint("Paddle_Grip","5a3626"),GRAY3)]; F.slabs = []; F.start(HOLD); [F.step(HOLD) for _ in range(3)]; p, e = spot(.030*K,.815*K,(-.80,-.62,0)); s_ = np.cross([0,0,1.],e); th = .042*.36
    dirs = np.array([s_*.62+np.array([0,0,-.78]),e,np.cross(s_*.62+np.array([0,0,-.78]),e)]).T; Rm = np.stack([np.cross(e,-dirs[:,0]),e,-dirs[:,0]],1); Rm = Rm/np.linalg.norm(Rm,axis=0); Rm[:,0] *= np.sign(np.linalg.det(Rm)); q = Matrix(Rm.tolist()).to_quaternion(); ax, wd = Rm[:,2], Rm[:,0]; r_ = th+F.pad*.75
    def press(i): return -.20*(1-smooth(i/22)) if i < 22 else .030*smooth((i-22)/18) if i < 40 else .030 if i < 58 else .030-.26*((i-58)/16)**1.4 if i < 74 else -.23
    for i in range(100):
        at = lambda x: p-e*r_+e*press(x)
        def hold(J, k):
            c = at(i-1+k)
            for w_x in (-.026,0,.026): J.press_bar(c+wd*w_x-ax*(.030+.022*(w_x == 0)),c+wd*w_x+ax*(.030+.022*(w_x == 0)),r_)
        F.step(HOLD,1/30,touch=hold,parts=2,still=True); c = at(i); F.bars = [(c+wd*x-ax*(.030+.022*(x == 0)),c+wd*x+ax*(.030+.022*(x == 0)),th) for x in (-.026,0,.026)]; [place(o,c,q) for o in PAD]; draw(((0,.02,.80*K),2.5*K,184,68,.05,"Cam"),"paddle",dent=press(i)*1000,gap=lambda P: (min(float(hf.round_(P[PANTS],a,b)[1].min()) for a, b, _ in F.bars)-th)*1000)
    drop(PAD); F.bars = ()
# ---------------------------------------------------------------- 6 slices. The soft parts of every piece keep wobbling while it falls
def cut_test(title, pose, co, no, only, move, frames, cam, solo=False):
    if not part(title,14+frames): return
    F.slabs = []; F.start(pose); [F.step(pose) for _ in range(6)]; P, SK = F.slices(F.points()); co, no = np.array(co,float), np.array(no,float); no /= np.linalg.norm(no); on = None if only is None else [i for i, n in enumerate(F.names0) if n.startswith(only) and "Leg" in n or n.startswith(only+"Foot") or n.startswith(only+"Toe")]; Cs = S.cut(P,co,no,SK,cdt,on); print(title,[(len(c),S.open_edges(c)[0]) for c in Cs],flush=True); gone(list(BODY.values()),True); ctr, tr = simulate(sc,Cs,[move(i,c,co,no) for i, c in enumerate(Cs)],frames,solo); PC = []; made = []
    from mathutils.kdtree import KDTree; X0 = F.Q; kd = KDTree(len(X0)); [kd.insert(p,i) for i, p in enumerate(X0)]; kd.balance()
    for ci, (c, ce) in enumerate(zip(Cs,ctr)):
        L = [p for p in c if S.surf(p) == "Body"] or c[:1]; n = np.cumsum([0]+[len(p["v"]) for p in L]); V = np.concatenate([p["v"] for p in L]); f, iv, T2 = JL.weld(V,np.concatenate([p["t"]+a for p, a in zip(L,n)])); ok = (T2[:,0] != T2[:,1])&(T2[:,1] != T2[:,2])&(T2[:,0] != T2[:,2]); so = np.array([F.soft[kd.find(p)[1]] for p in V[f]]); dist = np.abs((V[f]-co)@no); j = JL.Jelly(V[f],T2[ok],so,**JL.HUMAN); sg = 1 if ((V[f]-co)@no).mean() > 0 else -1; kick = np.outer(np.exp(-(dist/.05)**2)*.30,no*sg)*(np.clip(so*2+.35,0,1))[:,None]; R_ = []
        for p in c:
            k = next((a for a, q in enumerate(L) if q is p),None); cap = p.get("cap"); src = p.get("src",p["name"]); o = twin(mesh(dict(p,v=p["v"]),f"Cut_{ci+1:02d}_{p['name']}",CUT if cap == "flesh" else MATS[src if cap else p["name"]],sc.collection),GRAY4 if cap == "flesh" else shade(src if cap else p["name"]),p["name"] not in MASKED); made.append(o); base = np.empty(len(p["v"])*3,np.float32); o.data.vertices.foreach_get("co",base); base = base.reshape(-1,3)-ce+(p["n"]*.004 if cap == "flesh" else 0)          # the cut flesh lies 4 mm above the cut trouser cloth, so its rings stay visible
            hard = p["name"].startswith(("Pouch","Choker")) or any(a in p["name"] for a in ("Buckle","Stud","Pocket")); R_.append((o,base,iv[n[k]:n[k+1]] if k is not None else None,None if k is not None or p["name"].split("_")[0] in ("Hair","Ear","Tail","Head","Eye","Eyelids","Boot") else JL.Follow(V[f],p["v"],hard)))
        PC.append((j,V[f]-ce,R_,kick))
    for i in range(14+frames):
        q = max(i-14,0); N_[0] += 1; low = 9.; wob = []
        if i == 22: [setattr(a[0],"v",a[0].v+a[3]) for a in PC]
        for (j, X_, R_, _), st in zip(PC,tr[q]):
            Rm = np.array(st[1].to_matrix())
            if i >= 14: j.step(X_@Rm.T+st[0],1/30)
            wob.append(float(np.linalg.norm(j.u,axis=1).max()*1000)); fl = max(0,-(X_@Rm.T+st[0]+j.u)[:,2].min())*0
            for o, v, ix, fo in R_: V_ = v@Rm.T+st[0]+(j.u[ix] if ix is not None else fo(j.u) if fo else 0); low = min(low,V_[:,2].min()) if fo or ix is not None else low; V_[:,2] = np.maximum(V_[:,2],.0008); put(o,V_)        # soft parts flatten on the floor
        if STATS: LOG.append(dict(f=N_[0],part=len(MARK)-1,kind="cut",wobble=[round(a,1) for a in wob],floor=round(low*1000,1),at=[[round(float(a),2) for a in st[0]] for st in tr[q]]))
        shoot(cam)
    drop(made); gone(list(BODY.values()),False)
flatv = lambda no, v: np.array(v,float)-no*(np.array(v,float)@no); has = lambda c, *k: any(p["name"].startswith(k) for p in c)
GUARD = make(hip=[0,0,-.008+UP_],tail=[34,-50],l=side(.170,-.225,1.130,(.8,.35,-.9),(-.10,-.25,1.),(-1,.2,0),70),r=side(.150,-.245,1.110,(.8,.35,-.9),(-.10,-.25,1.),(-1,.2,0),70))
# the cut slopes down to her right, so it passes under the belt pouch and the tail stays whole
def m_hips(i, c, co, no): return (tuple(flatv(no,(0,0,-1))*2.6),(0,-.25,0),16) if has(c,"Head") else ((0,0,0),(1,0,0),46,"toe") if has(c,"Leg_Shin","Boot") else ((-.5 if np.mean([p["v"][:,0].mean() for p in c]) < 0 else .5,.4,-.1),(.5,.3,.3),14)
def m_thigh(i, c, co, no): return ((0,0,0),(-.15,.9,0),30,1) if has(c,"Head") else ((0,0,0),(.8,.15,0),22,1) if has(c,"Boot") else ((.4,.4,-.1),(.5,.3,.3),14)
cut_test("Slice across the hips",GUARD,(0,0,.812*K),(-.36,0,1),None,m_hips,86,((-.42,.05,.50*K),5.0*K,150,68,.18,"Cam"))
cut_test("Slice through one thigh",GUARD,(F.H[F.ix["LeftUpLeg"]][0],0,.640*K),(.42,0,-1),"Left",m_thigh,86,((.62,-.05,.50*K),5.5*K,28,68,.18,"Cam"),True)
json.dump([MARK,N_[0]],open(os.path.join(out,"marks.json"),"w")); STATS and json.dump(LOG,open(os.path.join(out,"stats.json"),"w")); os.path.exists(os.path.join(out,"_work.npz")) and os.remove(os.path.join(out,"_work.npz")); print("DONE",N_[0],MARK,round(time.time()-t0),"s",flush=True)
