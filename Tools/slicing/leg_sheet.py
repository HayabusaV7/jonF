"""Picture sheet of the suit test body: how hips and legs change shape in nine poses, from behind and from the side. Smooth gray, always covered.
python leg_sheet.py <suit_body.npz> <out.png>        add "quick" for a fast draft. Needs bpy and Pillow. Build the body first with suit_body.py"""
import sys, os, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import hip_figure as hf, suit_stage as ss, bpy
from PIL import Image, ImageDraw, ImageFont
npz, out = sys.argv[1:3]; QUICK = "quick" in sys.argv; INK, BACK = (28,33,40), (214,218,223)
font = lambda n: next((ImageFont.truetype(p,n) for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","C:/Windows/Fonts/arialbd.ttf") if os.path.exists(p)),None) or ImageFont.load_default(n)
#        pose       title                            note                                       main view, second view, distance
CELLS = (("standing","Standing relaxed","Soft fold under each side",168,62,3.55),("one_leg","Weight on one leg","That side higher and firmer",172,62,3.55),("shoulder","Looking over the shoulder","From behind",166,62,3.55),
         ("step_up","Stepping up on a block","Front hip stretches smooth",138,74,3.25),("lunge","Lunge","Front stretched, back lifted",134,74,3.25),("running","Running stride","Push off from the toes",128,74,3.50),
         ("squat","Deep squat","The fold is gone, one round shape",112,66,2.75),("sitting","Sitting on a bench","Flat where it rests, no gap",116,72,2.75),("kneeling","Kneeling on one knee","Knee and toes on the floor",134,70,2.85))
W, W2, Hh, G, TOP, CAP = 470, 470, 640, 18, 130, 104; CW = W+W2; I = Image.new("RGB",(3*(CW+G)+G,TOP+3*(Hh+CAP+G)+G),BACK); d = ImageDraw.Draw(I); d.text((I.width/2,64),"How hips and legs change shape with the pose",font=font(58),fill=INK,anchor="mm"); F = hf.HipFigure(npz); S = ss.Stage(W,Hh,samples=16,quick=QUICK)
for i, (n, t, note, a1, a2, dist) in enumerate(CELLS):
    t0 = time.time(); F.pose(n); S.figure(F); print(n,{k:round(v,1) for k, v in F.moved().items()},"hand through body",F.through(),"lowest point %.1f mm" % (min(p[:,2].min() for p in F.parts())*1000),"pressed flat %.1f mm" % (F.flattened*1000),{k:{a:round(b) for a, b in v.items()} for k, v in F.hips.state.items()},round(time.time()-t0),"s",flush=True)
    for k in [k for k in S.obs if k.startswith("SM_Prop")]: bpy.data.objects.remove(S.obs.pop(k))
    for b in F.slabs: S.mesh("SM_Prop",*b.mesh(),"wall",False)
    Q = np.concatenate([p for p in F.parts()]); lo, hi = Q.min(0), Q.max(0); c = (lo+hi)/2; x, y = G+(i%3)*(CW+G), TOP+(i//3)*(Hh+CAP+G); top = hi[2]
    for j, a in enumerate((a1,a2)): S.look((c[0],c[1],top*.5),max(dist,2.32*top),a,.07); S.shot(os.path.abspath("_cell.jpg")); I.paste(Image.open("_cell.jpg").convert("RGB"),(x+j*W,y+CAP))
    d.text((x+CW/2,y+34),t,font=font(40),fill=INK,anchor="mm"); d.text((x+CW/2,y+78),note,font=font(26),fill=(70,78,90),anchor="mm"); I.save(out)
if os.path.exists("_cell.jpg"): os.remove("_cell.jpg")
print("DONE",out,I.size)
