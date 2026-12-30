"""Plain gray line-up of body types and random bodies, always in the covered top and underwear that export_base.py builds. Needs bpy.
python lineup.py out.png petite athletic curvy:3 ...   working check: posed front, three-quarter and back rows
python lineup.py --sheet out.png [kinds]               labeled sheet for the owner: front, three-quarter and back rows, same scale, one floor line per row. No kinds = every type
Add --keep to reuse bodies that are already exported. Only do that when no dial or shape changed."""
import subprocess, sys, os, math
args = [a for a in sys.argv[1:] if not a.startswith("--")]; SHEET, KEEP = "--sheet" in sys.argv, "--keep" in sys.argv; import body_shape as bs
out, kinds = os.path.abspath(args[0]), args[1:] or list(bs.TYPES); bodies = [bs.parse(k) for k in kinds]; files = [(bs.label(b).lower()+".npz") for b in bodies]
for k, f in zip(kinds,files):
    if not (KEEP and os.path.exists(f)): subprocess.run([sys.executable,"export_base.py"],env=dict(os.environ,JONF_BODY=k),check=True)
import bpy, female_blender as fb
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; n = len(kinds); st = ("2_Left_Leg","3_Right_Leg")
COL, ROW, PX = (.86,2.30,400) if SHEET else (.95,2.15,330)          # column and row size in meters, pixels per meter
rows = ((0,"1_Even"),(-math.radians(50),"1_Even"),(math.pi,"1_Even")) if SHEET else ((0,None),(-math.radians(50),"1_Even"),(math.pi,"1_Even"))
for i, f in enumerate(files):
    for r, (turn, pose) in enumerate(rows): rig, _ = fb.build(f,sc,i*COL,"" if r == 0 else f"_{r}",pose or st[i%2]); rig.location.z = -r*ROW; rig.rotation_euler.z = turn
sc.render.engine = "CYCLES"; sc.cycles.samples = 14; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30,.33,.38,1)
for e, q in ((3.0,(50,0,-38)),(.9,(60,0,130))): l = bpy.data.lights.new("s","SUN"); l.energy = e; l.angle = .15; o = bpy.data.objects.new("s",l); o.rotation_euler = [math.radians(a) for a in q]; sc.collection.objects.link(o)
top = 1.96 if SHEET else 2.025; W, H = n*COL, len(rows)*ROW                              # top: how far above the first floor line the picture starts
c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera = co; c.type = "ORTHO"; c.ortho_scale = max(W,H); co.location = ((n-1)*COL/2,-9,top-H/2); co.rotation_euler = (math.pi/2,0,0)
sc.render.resolution_x, sc.render.resolution_y = int(W*PX), int(H*PX); sc.render.filepath = out; bpy.ops.render.render(write_still=True)
if SHEET:
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(out).convert("RGB"); d = ImageDraw.Draw(im); INK = (22,27,36); font = lambda s, b=True: ImageFont.truetype("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf",s)
    for r in range(len(rows)):
        Y = round((top+r*ROW)*PX)+2; d.line([(24,Y),(im.width-24,Y)],fill=(92,99,112),width=3)
        for i, b in enumerate(bodies):
            name = b["type"].capitalize()+(f" {b['seed']}" if b["seed"] is not None else ""); x = round((i+.5)*COL*PX); d.text((x,Y+14),name,INK,font(50),anchor="ma"); d.text((x,Y+72),f"{b['height']:.2f} m",INK,font(38,False),anchor="ma")
    im.save(out)
