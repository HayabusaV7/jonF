"""Pictures of clips in rows, to check them. python sheet.py brawler Yawn,Wave out.png [n=8] [az=-25] [size=2.0]. Also prints how far feet slide and what reaches into the floor."""
import sys, numpy as np, rig, acts, preview as pv
from PIL import Image, ImageDraw
if __name__ == "__main__":
    who, names, out = sys.argv[1:4]; o = dict(a.split("=") for a in sys.argv[4:]); n = int(o.get("n",8)); az = float(o.get("az",-25)); size = float(o.get("size",2.)); up = float(o.get("z",.85)); W = (int(o.get("w",230)),int(o.get("h",330))); A = rig.Actor(who); L = pv.Look(A); import expressions as E
    C = acts.clips(A); names = [x for x in (C if names == "all" else names.split(",")) if x in C]; I = Image.new("RGB",(n*W[0],len(names)*W[1])); d = ImageDraw.Draw(I); t0, t1 = float(o.get("from",0)), float(o.get("to",-1))
    for r, nm in enumerate(names):
        c = C[nm]; F = c.frames(); N = len(F)-1; e = c.sec if t1 < 0 else t1
        for i in range(n):
            t = t0+(e-t0)*i/(n if nm == "Walk" else n-1); f = min(round(t*30),N); D, P = F[f]; mood = [m for s, m in c.faces if s <= t+1e-6][-1]; st = pv.Stage(pv.Cam((0,float(o.get("y",0)),up*A.K),az,size*A.K,W,ss=2)); L.draw(st,D,P,mood=(*E.MOODS[mood],0)); I.paste(st.done(),(i*W[0],r*W[1])); d.text((i*W[0]+6,r*W[1]+4),f"{nm} {t:.2f} {mood}",fill="white")
    I.save(out)
