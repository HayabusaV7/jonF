"""One picture that shows a character's body without her outfit, so ripples, dents and seams cannot hide. Underwear always stays on (SAFE-2).
python body_check.py <character.npz> <out.png>      needs bpy. Row 1: plain gray with light from the side. Row 2: the same views with her skin. Row 3: arms up, a crouch, one step of a walk, a hand and the feet."""
import json, math, os, sys, tempfile, numpy as np, bpy, bmesh
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H_]+[os.path.join(H_,"..",d) for d in ("mouse","brawler","slicing")]
import mouse_blender as mb, dressed as dr, hip_figure as hf, suit_figure as sf, jelly as JL, sheet_measure as sm
from mathutils import Matrix
from PIL import Image, ImageDraw, ImageFont
npz, out = sys.argv[1:3]; D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); NM = [p["name"] for p in M["parts"]]; KEEP = [i for i, n in enumerate(NM) if n.endswith("_Flesh") or n.startswith(("Underwear","Eye"))]; NAME = M["name"]
SMOOTH = [i for i in KEEP if NM[i].endswith("_Flesh") and not NM[i].startswith(("Head","Ear","Hand"))]
work = tempfile.mkdtemp(); _, _, chin, HH, _ = sm.head(npz); TALL = chin+HH
def stage(gray):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True; sc.render.engine = "CYCLES"; sc.cycles.samples = 40 if gray else 16; sc.cycles.use_denoising = gray; sc.cycles.transparent_max_bounces = 24; sc.render.threads_mode, sc.render.threads = "FIXED", 2
    if gray:
        w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.17,.19,.23,1)
        for e, q in ((3.4,(66,0,-66)),(.55,(60,0,125))): l = bpy.data.lights.new("s","SUN"); l.energy = e; l.angle = .04; o = bpy.data.objects.new("s",l); o.rotation_euler = [math.radians(x) for x in q]; sc.collection.objects.link(o)
    return sc
def clay(name, c): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c,1); b.inputs["Roughness"].default_value = .5; return m
def shoot(sc, name, at, size, w, h):
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = size*max(w,h)/h; o = bpy.data.objects.new("c",c); o.location = (at[0],-6,at[1]); o.rotation_euler = (math.pi/2,0,0); sc.collection.objects.link(o); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = w, h; p = os.path.join(work,name+".png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True); return Image.open(p).convert("RGBA")
VIEWS = (("Front",0),("Front left",-42),("Left side",-90),("Back",180),("Back left",-140))
def standing(gray):
    sc = stage(gray); rig, col = mb.build(npz,sc,0,False); pre = col.name+"_"; a, b = clay("Clay",(.56,.56,.57)), clay("Under",(.10,.16,.25)); o_ = []
    def turn(n, R): p = rig.pose.bones[n]; q = p.bone.matrix_local.to_3x3(); p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (q.inverted()@R@q).to_quaternion()
    ax = lambda d, k: Matrix.Rotation(math.radians(d),3,k); B = {x[0]:np.array(x[3])-np.array(x[2]) for x in M["bones"]}
    for s, S in ((1,"Left"),(-1,"Right")): h = B[S+"Hand"]/np.linalg.norm(B[S+"Hand"]); tw = lambda d: ax(-s*d,h); turn(S+"UpLeg",ax(-s*2.6,"Y")); turn(S+"Foot",ax(s*8,"Z")@ax(s*2.6,"Y")); turn(S+"Arm",ax(s*9,"Y")); turn(S+"ForeArm",tw(35)@ax(-s*4,"Y")); turn(S+"Hand",tw(35))
    for o in col.objects:
        if o.type != "MESH": continue
        n = o.name[len(pre):]; o.hide_render = NM.index(n) not in KEEP or (gray and n.startswith("Eye"))
        if gray: o.material_slots[0].material = b if n.startswith("Underwear") else a
        for m in o.modifiers:
            if m.type == "SOLIDIFY" and gray: m.show_render = False
        if gray and n in ("Head_Flesh","Eyelids") and "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])          # the game turns the normals of the face, here the true shape shows
    for n, t in VIEWS: rig.rotation_euler.z = math.radians(t); o_.append((n,shoot(sc,f"{n}{gray}".replace(" ",""),(0,TALL*.5),TALL*1.06,760,1240)))
    return o_
def posed():
    """The poses go through the same hip and shoulder corrections as the game."""
    G = dr.Dressed(npz,os.path.join(work,"d.npz")); E = hf.EASY; f, b = [.075,-.215,.0785,4,-6], [.075,.250,.110,4,30]; up = sf.side(.24,.02,1.62,(1,.2,.1),(0,0,1),(0,-1,0),14)
    P = {"Arms up":(dr.make(l=up,r=up),0),"Crouch":(hf.POSES["squat"],-35),"One step":(dr.make(hip=[0,0,-.052],turn=[6,-6,0],spine=[-1,12,0],head=[-4,-6,0],lf=f,rf=b,l=E(.10),r=E(-.10)),-55)}; o_ = []
    for n, (p, t) in P.items():
        G.start(p); G.step(p); Q = G.points(); sc = stage(True); a, u = clay("Clay",(.56,.56,.57)), clay("Under",(.10,.16,.25)); R = np.array(Matrix.Rotation(math.radians(t),3,"Z")); hi = 0
        off = np.cumsum([0]+[len(Q[i]) for i in SMOOTH]); V0 = np.concatenate([D[f"{i}_v"] for i in SMOOTH]).astype(float); T = np.concatenate([D[f"{i}_t"]+k for i, k in zip(SMOOTH,off)]); first, inv, T = JL.weld(V0,T); sets = [("Body",np.concatenate([Q[i] for i in SMOOTH])[first],T,a)]+[(NM[i],Q[i],D[f"{i}_t"],u if NM[i].startswith("Under") else a) for i in KEEP if i not in SMOOTH and not NM[i].startswith("Eye")]
        for k, v, tr, m in sets:
            v = np.asarray(v)@R.T; tr = np.asarray(tr); tr = tr[(tr[:,0] != tr[:,1])&(tr[:,1] != tr[:,2])&(tr[:,0] != tr[:,2])]; me = bpy.data.meshes.new(k); me.from_pydata(v.tolist(),[],tr.tolist()); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.0002); bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=.0006); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free(); me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool)); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(k,me)); hi = max(hi,v[:,2].max())
        o_.append((n,shoot(sc,n.replace(" ",""),(0,max(hi,1.15)*.5),max(hi,1.15)*1.10,760,1000)))
    return o_
def close():
    sc = stage(True); rig, col = mb.build(npz,sc,0,False); pre = col.name+"_"; a = clay("Clay",(.56,.56,.57)); B = {x[0]:np.array(x[2]) for x in M["bones"]}; o_ = []
    for o in col.objects:
        if o.type != "MESH": continue
        n = o.name[len(pre):]; o["keep"] = n; o.material_slots[0].material = a
        for m in o.modifiers:
            if m.type == "SOLIDIFY": m.show_render = False
    h = B["LeftHandMiddle1"]
    for n, t, at, z in (("Hand",-78,h,.24),("Feet",-38,(B["LeftFoot"]+B["RightFoot"])/2-[0,.05,0],.46)): [setattr(o,"hide_render",not o["keep"].startswith(("Hand_L","Arm_Fore_L") if n == "Hand" else ("Leg_","Torso"))) for o in col.objects if o.type == "MESH"]; rig.rotation_euler.z = math.radians(t); q = np.array(Matrix.Rotation(math.radians(t),3,"Z"))@at; o_.append((n,shoot(sc,n,(q[0],q[2] if n == "Hand" else .11),z,760,1000 if n == "Hand" else 1000)))
    return o_
F = lambda n, b=True: ImageFont.truetype("DejaVuSans%s.ttf" % ("-Bold" if b else ""),n); rows = [standing(True),standing(False),posed()+close()]; W, G_ = 560, 20; X0 = 60; w_ = X0*2+W*5+G_*4; hs = [round(im.height*W/im.width) for im in (r[0][1] for r in rows)]; C = Image.new("RGB",(w_,170+sum(hs)+3*110),(66,73,84)); d = ImageDraw.Draw(C); d.text((X0,40),f"{NAME}: body without her outfit",font=F(58),fill="white"); y = 140
for t, r, h in zip(("Plain gray, light from the side","With her skin","Poses, hand and feet"),rows,hs):
    d.text((X0,y),t,font=F(36,False),fill=(214,220,228)); y += 54
    for i, (n, im) in enumerate(r): x = X0+i*(W+G_); d.rounded_rectangle((x,y,x+W,y+h),16,fill=(92,100,112)); q = im.resize((W,round(im.height*W/im.width)),Image.LANCZOS); C.paste(q,(x,y),q); d.text((x+16,y+h-50),n,font=F(32),fill="white")
    y += h+44
C.crop((0,0,w_,y)).save(out,optimize=True); print(out,C.size)
