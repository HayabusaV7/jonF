"""Still sheets of the suit test body, plain gray.
python pose_sheet.py sizes <out.png>     five sizes with no support: front, three-quarter, side
python pose_sheet.py hips <out.png>      five backside sizes: back, three-quarter back, side, from the waist to the feet
python pose_sheet.py shapes <out.png>    six backside shapes at one size, same views
python pose_sheet.py poses <out.png>     seven poses, after gravity, arms and the floor have shaped her
Add "quick" for a fast draft. Needs bpy and Pillow. Bodies are built on first use in the current folder."""
import sys, os, json, subprocess, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import suit_figure as sf, suit_stage as ss
from PIL import Image, ImageDraw, ImageFont
kind, out = sys.argv[1:3]; QUICK = "quick" in sys.argv; INK, BACK = (28,33,40), (214,218,223)
SIZES = (("Small",.65,dict(height=1.70,heads=7.1)),("Medium",.80,{}),("Full",1.0,{}),("Large",1.2,{}),("Extra large",1.4,{}))
HIPS = (("Small",.70),("Medium",.85),("Full",1.0),("Large",1.2),("Extra large",1.4))
SHAPES = (("Base","all shape dials at their default",{}),("High and round","drop 0, top 1",dict(glute_drop=0,glute_top=1)),("Low and sloped","drop 1, top 0",dict(glute_drop=1,glute_top=0)),("Narrow","width 0",dict(glute_width=0)),("Wide","width 1",dict(glute_width=1)),("Flatter","out 0.82",dict(glute_out=.82)),("Further back","out 1.22",dict(glute_out=1.22)))
def lower(name, dials):
    """A body with a supported chest, for sheets of the hips and legs."""
    f = f"hips_{name}.npz"
    if not os.path.exists(f): j = f[:-3]+"json"; json.dump(dict(dials,type="petite"),open(j,"w")); subprocess.run([sys.executable,os.path.join(H,"suit_body.py"),"bra",f],env=dict(os.environ,JONF_BODY=j,JONF_SUPPORT=""),check=True)
    return f
def body(b, own):
    f = "suit_%03d.npz" % round(b*100)
    if not os.path.exists(f): j = f[:-3]+"json"; json.dump(dict(own,type="petite",bust=b),open(j,"w")); subprocess.run([sys.executable,os.path.join(H,"suit_body.py"),f],env=dict(os.environ,JONF_BODY=j),check=True)
    return f
def font(n):
    for p in ("DejaVuSans-Bold.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","arialbd.ttf"):
        try: return ImageFont.truetype(p,n)
        except OSError: pass
    return ImageFont.load_default(n)
def text(d, x, y, t, n, c=INK): d.text((x,y),t,font=font(n),fill=c,anchor="mm")
def shot(S, F, tgt, dist, ang, up, lens=70): p = os.path.abspath("_cell.jpg"); S.look(tgt,dist,ang,up,lens); S.shot(p); return Image.open(p).convert("RGB")
if kind in ("hips","shapes"):
    cells = [(n,f"size {g:g}",lower("%03d" % round(g*100),dict(glutes=g))) for n, g in HIPS] if kind == "hips" else [(n,t,lower(n.lower().replace(" ","_"),dict(d,glutes=1.2))) for n, t, d in SHAPES]
    W, Hh, G, L, TOP = 380, 620, 14, 190, 200; I = Image.new("RGB",(L+len(cells)*(W+G)+G,TOP+3*(Hh+G)+G),BACK); d = ImageDraw.Draw(I); text(d,I.width/2,54,"Backside and legs, five sizes" if kind == "hips" else 'Backside shapes, all at size 1.2 (large)',44)
    for r, t in enumerate(("Back","Three-\nquarter\nback","Side")): d.multiline_text((L/2,TOP+r*(Hh+G)+Hh/2),t,font=font(28),fill=INK,anchor="mm",align="center")
    for c, (n, t, f) in enumerate(cells):
        F = sf.Figure(f); F.start(sf.POSES["overhead"]).settle(sf.POSES["overhead"],.2); S = ss.Stage(W,Hh,samples=16,quick=QUICK); S.figure(F); K = F.K; x = L+c*(W+G); text(d,x+W/2,126,n,32); text(d,x+W/2,166,t,20)       # arms are up, out of the picture, so nothing hides the hips
        for r, a in enumerate((180,140,90)): I.paste(shot(S,F,(0,.02*K,.520*K),4.0*K,a,.02,120),(x,TOP+r*(Hh+G)))
        I.save(out); print(n,flush=True)
elif kind == "sizes":
    W, Hh, G, L, TOP = 420, 470, 14, 190, 190; I = Image.new("RGB",(L+5*(W+G)+G,TOP+3*(Hh+G)+G),BACK); d = ImageDraw.Draw(I); text(d,I.width/2,52,"Natural shape with no support, five sizes",44)
    for r, t in enumerate(("Front","Three-\nquarter","Side")): d.multiline_text((L/2,TOP+r*(Hh+G)+Hh/2),t,font=font(28),fill=INK,anchor="mm",align="center")
    for c, (n, b, own) in enumerate(SIZES):
        F = sf.Figure(body(b,own)); p = sf.make(); F.start(p).settle(p,.7); print(n,F.moved(),"volume",np.round(F.volume(),2),"through",F.through(),flush=True); S = ss.Stage(W,Hh,samples=16,quick=QUICK); S.figure(F); K = F.K; x = L+c*(W+G); text(d,x+W/2,118,n,32); text(d,x+W/2,156,f"size {b:g}"+(f", {own['height']:.2f} m tall" if own else ""),22)
        for r, a in enumerate((0,42,90)): I.paste(shot(S,F,(0,-.02*K,1.190*K),1.66*K,a,.02),(x,TOP+r*(Hh+G)))
        I.save(out)
else:
    #        name       title                          angle  look-at height  distance  up
    CELLS = (("standing","Standing relaxed",28,.775,3.32,.05),("crossed","Arms crossed under the chest",22,1.10,1.95,.03),("overhead","Arms raised overhead",24,1.24,2.45,.02),("leaning","Leaning, hands on knees",62,.66,2.95,.05),
             ("lying","Lying on her back",62,.10,3.05,.30),("back","Arms pulled back",30,1.08,2.05,.03),("turned","Turned away, looking back",146,.775,3.32,.05))
    F = sf.Figure(body(1.0,{})); W, Hh, G, TOP, CAP = 560, 640, 16, 110, 62; I = Image.new("RGB",(4*(W+G)+G,TOP+2*(Hh+CAP+G)+G),BACK); d = ImageDraw.Draw(I); text(d,I.width/2,56,"How the body changes shape with the pose",46); S = None
    for i, (n, t, a, z, dist, up) in enumerate(CELLS):
        t0 = time.time(); F.run(n); print(n,F.moved(),"volume",np.round(F.volume(),2),"through",F.through(),round(time.time()-t0),"s",flush=True); w = W*2+G if n == "lying" else W
        if S is None: S = ss.Stage(W,Hh,samples=16,quick=QUICK)
        S.sc.render.resolution_x = w; S.figure(F); q, c = F.P[0], F.P[F.ix["Spine2"]]; k = i if i < 4 else (0 if n == "lying" else i-3); x, y = G+k*(W+G), TOP+(i//4)*(Hh+CAP+G); I.paste(shot(S,F,((q[0]+c[0])/2,(q[1]+c[1])/2-(.26 if n == "lying" else 0),z*F.K),dist*F.K,a,up),(x,y+CAP)); text(d,x+w/2,y+CAP/2,t,30); I.save(out)
if os.path.exists("_cell.jpg"): os.remove("_cell.jpg")
print("DONE",out,I.size)
