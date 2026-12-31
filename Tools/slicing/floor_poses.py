"""Floor poses for any finished, dressed character: kneel, crawl, sit and lie down. She stays fully dressed, and the floor flattens what rests on it.
python floor_poses.py <character.npz> <out.png> [name,name]      draws each pose from the front corner and from the side. "quick" for a fast draft. Needs bpy and Pillow
Another script can use POSES and settle(F, name) with a Dressed figure from dressed.py."""
import os, sys, math, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("shared","mouse","brawler")]
import hips as HP, dressed as dr, suit_figure as sf
side = sf.side; FLOOR = HP.Slab((-3,-3,-1),(3,3,0)); BACK = 164                   # BACK: the foot lies on its upper side, toes to the rear
FLAT = lambda x, y, e=(.6,1,.2), h=(.1,-1,0), c=6, z=.050: side(x,y,z,e,h,(0,0,-1),c)          # a hand flat on the floor
def make(**k): return dict(dr.make(**{a:b for a, b in k.items() if a != "down"}),down=k.get("down","knee"))
# meters for a 1.57 m woman. down: what carries her: knee, seat or belly. Feet with a pitch near BACK lie on their upper side
POSES = {
 "kneel":      make(hip=[0,.040,-.618],turn=[3,0,0],spine=[-2,0,0],head=[2,0,0],lf=[.075,.115,.060,-4,BACK],rf=[.075,.115,.060,-4,BACK],toe=[BACK,BACK],knee=[0,-1,-.3],l=side(.115,-.130,.245,(1,.5,.1),(-.30,-1,-.12),(0,.1,-1),12),r=side(.115,-.130,.245,(1,.5,.1),(-.30,-1,-.12),(0,.1,-1),12),lw=[1],rw=[1],rest=[1,1]),
 "kneel_wide": make(hip=[0,.040,-.640],turn=[5,0,0],spine=[-3,0,0],head=[2,0,0],lf=[.150,.150,.060,-14,BACK],rf=[.150,.150,.060,-14,BACK],toe=[BACK,BACK],knee=[0,-1,-.2],lk=[.75,0,0],rk=[.75,0,0],l=side(.190,-.150,.235,(1,.5,.1),(.10,-1,-.15),(0,.1,-1),12),r=side(.190,-.150,.235,(1,.5,.1),(.10,-1,-.15),(0,.1,-1),12),lw=[1],rw=[1],rest=[1,1]),
 "crawl":      make(hip=[0,.040,-.452],turn=[88,0,0],spine=[-4,0,0],head=[-52,0,0],lf=[.090,.480,.060,0,BACK],rf=[.090,.480,.060,0,BACK],toe=[BACK,BACK],knee=[0,-1,-.6],l=FLAT(.150,-.370),r=FLAT(.150,-.370),lw=[1],rw=[1]),
 "crawl_low":  make(hip=[0,.060,-.570],turn=[107,0,0],spine=[-4,0,0],head=[-70,0,0],lf=[.110,.700,.060,0,BACK],rf=[.110,.700,.060,0,BACK],toe=[BACK,BACK],knee=[0,-.6,-1],l=side(.110,-.545,.048,(1,.3,-2.5),(-.2,-1,0),(0,0,-1),8),r=side(.110,-.545,.048,(1,.3,-2.5),(-.2,-1,0),(0,0,-1),8),lw=[1],rw=[1]),
 "prone":      make(hip=[0,.040,-.770],turn=[88,0,0],spine=[-20,0,0],head=[-22,26,8],lf=[.095,.820,.070,6,BACK],rf=[.095,.820,.070,6,BACK],toe=[BACK,BACK],knee=[0,-.2,-1],l=side(-.010,-.560,.050,(1,-.1,.1),(-1,-.10,0),(0,0,-1),8),r=side(-.040,-.600,.085,(1,-.1,.1),(-1,-.10,0),(0,0,-1),8),lw=[1],rw=[1],down="belly"),
 "prone_up":   make(hip=[0,.040,-.765],turn=[86,0,0],spine=[-44,0,0],head=[-26,0,0],lf=[.080,.360,.440,0,95],rf=[.080,.400,.440,0,80],toe=[95,80],knee=[0,.3,-1],l=side(.050,-.520,.060,(1,.8,-.4),(-.6,-1,0),(0,0,-1),10),r=side(.050,-.520,.060,(1,.8,-.4),(-.6,-1,0),(0,0,-1),10),lw=[1],rw=[1],down="belly"),
 "sit_cross":  make(hip=[0,.040,-.735],turn=[-10,0,0],spine=[8,0,0],head=[4,0,0],lf=[-.040,-.300,.075,40,10],rf=[.030,-.225,.075,40,10],toe=[0,0],knee=[0,-.5,.5],lk=[1.2,0,0],rk=[1.2,0,0],l=FLAT(.250,.220,(.6,1,.2),(.7,.6,0)),r=FLAT(.250,.220,(.6,1,.2),(.7,.6,0)),lw=[1],rw=[1],down="seat"),
 "sit_side":   make(hip=[0,.040,-.735],turn=[-6,-16,5],spine=[6,24,-8],head=[2,14,3],lf=[-.120,-.300,.070,-55,30],rf=[.330,.115,.065,50,70],toe=[30,70],knee=[0,-1,.1],lk=[.7,0,.35],rk=[-.10,0,.35],l=FLAT(.270,.100,(.6,1,.2),(.9,.2,0)),r=side(.020,-.240,.270,(1,.5,.1),(-.3,-1,-.1),(0,.1,-1),14),lw=[1],rw=[1],down="seat"),
 "sit_knee":   make(hip=[0,.040,-.735],turn=[-10,0,0],spine=[10,-10,0],head=[2,-14,0],lf=[.110,-.330,.082,6,0],rf=[.020,-.330,.070,60,20],toe=[0,0],knee=[0,-1,1],rk=[1.4,.6,-.8],l=side(.170,-.330,.420,(1,.4,.4),(-.1,-.7,-.7),(0,.5,-.8),16),r=FLAT(.240,.200,(.6,1,.2),(.7,.6,0)),lw=[1],rw=[1],down="seat")}
def ground(F, q):
    """Lowers a pose until feet, knees, seat or belly rest on the floor."""
    p = {k:np.array(v) for k, v in q.items() if k != "down"}; K = F.K; ix = F.ix; F.slabs = [FLOOR]; knee = F.H[ix["LeftLeg"]][2]; pants = F.no["Pants_D0"]; v0 = F.V[pants]
    for _ in range(6):
        F.target(p)
        for c, k in (("l","L"),("r","R")):
            z = min(F.skin(F.no[n])[:,2].min() for n in F.no if n.startswith(f"Boot_{k}"))
            if p[c+"f"][2] < .2: p[c+"f"][2] += (.001-z)/K
        Q = F.skin(pants)[:,2]; m = {"knee":np.abs(v0[:,2]-knee) < .10*K,"seat":v0[:,2] > knee+.18*K,"belly":v0[:,2] > knee+.10*K}[q["down"]]; low = Q[m].min()
        p["hip"][2] += ({"knee":.001,"seat":-.018,"belly":-.008}[q["down"]]-low)/K
    return F.fit(dict(p,plant=np.array([-1,-1]),kneel=np.array([0,0]))) if p["rest"].any() else p
def settle(F, name, seconds=1.):
    """Straight into a pose, then time for the soft parts to rest."""
    p = ground(F,POSES[name]); F.start(p)
    for _ in range(int(seconds*30)): F.step(p)
    return p
def lift(parts, pts):
    """A pouch or a buckle that would reach into the floor lies on it instead, as one hard piece."""
    out = list(pts)
    for g in ("Pouch_01","Pouch_02","Belt_Buckle","Belt_Compass","Hammer","Belt_Hammer"):
        ix = [i for i, p in enumerate(parts) if p["name"].startswith(g)]; low = min((out[i][:,2].min() for i in ix),default=1)
        if low < .001:
            for i in ix: out[i] = out[i]+[0,0,.001-low]
    return out
def stage(npz, quick=False):
    """A floor, a light and the character's own parts, ready to be moved point by point."""
    import bpy, json, mouse_blender as mb
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rig, col = mb.build(npz,sc,0,True); F = dr.Dressed(npz,os.path.join(tempfile.mkdtemp(),"w.npz")); M = F.M0; pre = M.get("label",f"SK_Mouse_{M['name']}")+"_"; obs = [bpy.data.objects[pre+p["name"]] for p in M["parts"]]
    for o in obs: o.parent = None; [o.modifiers.remove(m) for m in list(o.modifiers) if m.type == "ARMATURE"]; [o.data.attributes.remove(a) for a in [o.data.attributes.get("custom_normal")] if a and not o.name.endswith(("Head_Flesh","Eyelids"))]
    l = bpy.data.lights.new("L_Sun","SUN"); l.energy = 3.3; l.angle = .02; k = bpy.data.objects.new("L_Sun",l); k.rotation_euler = (-mb.LIGHT).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(k); w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*mb.lin("6f9198"),1)
    fm = bpy.data.materials.new("M_Floor"); fm.use_nodes = True; t = fm.node_tree; N = t.nodes; N.clear(); o, e, r, d, s = (N.new("ShaderNode"+n) for n in ("OutputMaterial","Emission","ValToRGB","BsdfDiffuse","ShaderToRGB")); r.color_ramp.interpolation = "CONSTANT"; r.color_ramp.elements[0].color = (*mb.lin("27404a"),1); r.color_ramp.elements[1].color = (*mb.lin("4d737c"),1); r.color_ramp.elements[1].position = .3; [t.links.new(a,b) for a, b in ((d.outputs[0],s.inputs[0]),(s.outputs[0],r.inputs[0]),(r.outputs[0],e.inputs[0]),(e.outputs[0],o.inputs[0]))]
    me = bpy.data.meshes.new("SM_Floor"); me.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]); me.materials.append(fm); sc.collection.objects.link(bpy.data.objects.new("SM_Floor",me)); sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.eevee.taa_render_samples = 4 if quick else 16; sc.render.image_settings.file_format = "PNG"
    return sc, F, M, obs
def show(M, obs, pts): P = lift(M["parts"],pts); [(o.data.vertices.foreach_set("co",np.asarray(v,np.float32).ravel()),o.data.update()) for o, v in zip(obs,P)]; return P
if __name__ == "__main__":
    import bpy, json, time, mouse_blender as mb
    from PIL import Image, ImageDraw, ImageFont
    npz, out = sys.argv[1:3]; QUICK = "quick" in sys.argv; want = [n for a in sys.argv[3:] for n in a.split(",") if n in POSES] or list(POSES); sc, F, M, obs = stage(npz,QUICK); W, Hh = (420,360) if QUICK else (760,640); sc.render.resolution_x, sc.render.resolution_y = W, Hh
    font = ImageFont.truetype(next(f for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","C:/Windows/Fonts/arialbd.ttf") if os.path.exists(f)),24); cols = 3; I = Image.new("RGB",(cols*(W+10),-(-len(want)//cols)*(2*Hh+50)),(24,20,28)); dr_ = ImageDraw.Draw(I); tmp = os.path.join(tempfile.mkdtemp(),"c.png")
    for i, n in enumerate(want):
        t0 = time.time(); settle(F,n,.4 if QUICK else 1.); P = show(M,obs,F.points()); body = np.concatenate([v for v, q in zip(P,M["parts"]) if not q["name"].startswith(("Hair","Tail"))]); lo, hi = body.min(0), body.max(0); c = (lo+hi)/2; size = max(np.linalg.norm((hi-lo)[:2]),(hi-lo)[2]*1.25); x, y = i%cols*(W+10), i//cols*(2*Hh+50); dr_.text((x+W/2,y+22),n,font=font,fill=(255,214,140),anchor="mm")
        for j, a in enumerate((-38,-90)): mb.camera(sc,(c[0],c[1],c[2]*1.05),max(size,.9)*2.75,a,85,.22 if j == 0 else .06,"Cam_Poses"); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); I.paste(Image.open(tmp).convert("RGB"),(x,y+44+j*Hh))
        print(n,"lowest: %s %.1f mm" % min(((q["name"],v[:,2].min()*1000) for v, q in zip(P,M["parts"]) if not q["name"].startswith(("Hair","Tail"))),key=lambda a: a[1]),{k:{a:round(b) for a, b in v.items()} for k, v in F.hips.state.items()},"hand through body",F.through(),round(time.time()-t0),"s",flush=True); I.save(out)
