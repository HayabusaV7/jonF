"""Video test on the plain suit body: arms up, leaning, arms pressing in from the sides, and a flat wall. Gray figure, nothing exaggerated.
python squeeze_show.py <suit_body.npz> <out folder> <list of frames or "all"> [cycles] [height in pixels] [stats]      also runs in Blender after --
python squeeze_show.py title <out folder> <video.mp4>      puts the titles on and joins the frames (needs Pillow and ffmpeg)
Each part starts from rest, so frame ranges can be drawn in separate runs. Writes 0001.jpg and on, marks.json and, with stats, stats.json."""
import sys, os, json, math, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); A_ = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
if A_[0] == "title":
    import subprocess, tempfile; from PIL import Image, ImageDraw, ImageFont
    src, dst = A_[1:3]; M, n = json.load(open(os.path.join(src,"marks.json"))); tmp = tempfile.mkdtemp()
    for i in range(1,n+1):
        I = Image.open(os.path.join(src,"%04d.jpg" % i)).convert("RGB"); w, h = I.size; d = ImageDraw.Draw(I); s = round(h*.040); f = ImageFont.truetype("DejaVuSans-Bold.ttf",s); t = [q for a, q in M if a <= i][-1]; d.rectangle((0,0,w,round(s*2.1)),fill=(214,218,223)); d.text((w/2,s*1.05),t,font=f,fill=(28,33,40),anchor="mm"); I.save(os.path.join(tmp,"%04d.jpg" % i),quality=95)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate","30","-i",os.path.join(tmp,"%04d.jpg"),"-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",dst],check=True); print("DONE",dst,n,"frames"); sys.exit()
import suit_figure as sf, suit_stage as ss
npz, out = A_[:2]; WANT = None if A_[2] == "all" else set(eval(A_[2])); EEVEE = "cycles" not in A_; SIZE = next((int(a) for a in A_[3:] if a.isdigit()),1080); STATS = "stats" in A_; os.makedirs(out,exist_ok=True)
F = sf.Figure(npz); K = F.K; S = ss.Stage(round(SIZE*8/9/2)*2,SIZE,EEVEE,samples=6,quick=True); side = sf.side; st = sf.make(); ease = lambda t: t*t*(3-2*t)
# ---------------------------------------------------------------- the poses she passes through
OUT = side(.500,-.075,1.260,(.1,1,-.35),(1,-.05,-.05),(0,-.2,-1),12); T_ = sf.make(spine=[-2,0,0],l=OUT,r=OUT)               # arms go up and down past the sides, not through the chest
UP = sf.POSES["overhead"]; BOW = sf.make(hip=[0,.105,-.022],turn=[50,0,0],spine=[16,0,0],head=[-18,0,0],l=side(.170,-.300,.700,(.7,.9,0),(0,0,-1),(-1,.1,0),18),r=side(.170,-.300,.700,(.7,.9,0),(0,0,-1),(-1,.1,0),18),lw=[1],rw=[1])
HALF = sf.make(hip=[0,.045,-.008],turn=[20,0,0],spine=[7,0,0],head=[-8,0,0],l=side(.270,-.200,.790,(.8,.8,0),(.05,-.1,-1),(-1,.1,0),18),r=side(.270,-.200,.790,(.8,.8,0),(.05,-.1,-1),(-1,.1,0),18),lw=[1],rw=[1])
READY = side(.110,-.255,.985,(.8,.5,-.5),(-.35,-.70,.05),(-.8,.3,-.4),16); PRESS = side(.055,-.275,.985,(.60,-.10,-1),(-.35,-.70,.10),(-.8,.3,-.4),16); IN, SQ = (sf.make(l=a,r=a,head=[3,0,0]) for a in (READY,PRESS))
WALL = -.400                                               # how far in front of her the wall stands, in meters
def lean(deg, hands=1., turn=0.):
    a = math.radians(deg); L = (.856-.0785); arm = side(.285,WALL+.027,1.430,(1,.25,-.75),(.10,0,1),(0,-1,0),3); down = sf.ARM_DOWN; p = sf.make(hip=[0,-L*math.sin(a),-L*(1-math.cos(a))-.004],turn=[deg,0,0],spine=[-deg*.30,0,0],head=[-deg*2.0,turn,0]); p["l"] = p["r"] = np.array(arm)*hands+np.array(down)*(1-hands); p["lw"] = p["rw"] = np.array([hands]); return p
#        title                                length  keys: (frame, pose)                                                    camera: look-at height, distance, angle, up     wall
SHOW = (("Arms up and back down",             122, ((6,st),(24,T_),(44,UP),(62,UP),(80,T_),(98,st)),                                          (1.230,2.92,24,.02),0),
        ("Leaning forward and back up",       124, ((6,st),(23,HALF),(42,BOW),(66,BOW),(83,HALF),(100,st)),                                        (.960,2.95,66,.04),0),
        ("Arms press in, then let go",        118, ((4,st),(24,IN),(44,SQ),(68,SQ),(84,IN),(104,st)),                         (1.165,1.98,14,.05),0),
        ("Into a flat wall and back off",     150, ((4,lean(0,0)),(28,lean(4)),(58,lean(17.4,1,72)),(84,lean(17.4,1,72)),(108,lean(4)),(130,lean(0,0))), (1.170,2.02,90,.02),1))
S.mesh("SM_Wall",[(x,WALL+y,z) for x in (-1.2,.36) for y in (0,-.10) for z in (0,2.1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(1,5,7,3),(0,2,6,4)],"wall",False); n = 0; MARK = []; LOG = []; t0 = time.time()
for title, length, keys, cam, wall in SHOW:
    MARK.append((n+1,title)); go = range(n+1,n+length+1); n += length
    if WANT is not None and not STATS and not WANT&set(go): continue
    F.start(keys[0][1]); S.obs["SM_Wall"].hide_render = not wall; walls = [((0,WALL,0),(0,1,0))] if wall else []
    for i, fr in enumerate(go):
        p = keys[-1][1]
        for (a, x), (b, y) in zip(((0,keys[0][1]),)+keys,keys):
            if i <= b: p = sf.mix(x,y,ease((i-a)/max(b-a,1))) if b > a else y; break
        F.step(p,walls=walls); z, d, ang, up = cam; q = [fr]
        if STATS: m = F.moved(); v = np.linalg.norm(F.J.v,axis=1)[F.J.soft > .5]; ys = F.Xs[:,1].copy(); q += [m["soft"],m["firm"],*F.volume(),float(v.max()*1000),*(F.through() if i%4 == 0 else (0,0)),float(min(f[:,1].min() for f in F.parts())-WALL)*1000 if wall else 0]; LOG.append(q)
        if WANT is None or fr in WANT: S.figure(F); S.look((0,-.24 if wall else -.03,z*K),d*K,ang,up,flip=-1 if wall else 1); S.shot(os.path.join(out,"%04d.jpg" % fr))
        if fr%60 == 0: print("frame",fr,round(time.time()-t0),"s",flush=True)
json.dump([MARK,n],open(os.path.join(out,"marks.json"),"w"))
if STATS: json.dump(LOG,open(os.path.join(out,"stats.json"),"w"))
print("DONE",n,MARK,round(time.time()-t0),"s",flush=True)
