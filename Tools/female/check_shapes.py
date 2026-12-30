"""Rolls many random women of every body type and checks each one: adult figure, right height, one clean piece, no merging thighs, hands clear of the hips, a real fold and line at the backside, soft weights in the right place.
Also checks every backside size and the ends of its shape dials on the base.
python check_shapes.py [seeds per type, default 4]"""
import subprocess, sys, os
from pathlib import Path
import body_shape as bs
CODE = """
import numpy as np
from female_base import *
from scipy.ndimage import label
bad = []; X = np.arange(0,.60,.004); Z = np.arange(-.24,.26,.004)
def cut(fn, h): return fn(np.stack(np.meshgrid(X,[h],Z,indexing='ij'),-1)[:,0].astype(np.float32)) < 0
def half(fn, u): m = np.where(cut(fn,float(y(u))).any(1))[0]; return X[m].max() if len(m) else 0
waist, hips, chest = half(d_torso,.668), half(d_trunk,.520), half(d_torso,.775)
if HEADS < 6: bad.append('under 6 heads tall')
if SH['height'] < 1.5: bad.append('too short')
if waist > hips*.80 or waist > chest*.93: bad.append('waist not clearly narrower than hips and ribs')
if BUST['size'] < .70 and (SH['height'] < 1.62 or HEADS < 6.8): bad.append('small bust on a figure that is not clearly grown')
Y = np.arange(.0,TOP+.02,.008); G = np.stack(np.meshgrid(np.arange(0,.62,.008),Y,np.arange(-.25,.26,.008),indexing='ij'),-1).astype(np.float32); f = np.minimum(np.minimum(d_body(G),d_hand(G)),d_head(G)) < 0
if f[-1].any() or f[:,:,0].any() or f[:,:,-1].any(): bad.append('leaves the sampling box')
n = int((np.bincount(label(f)[0].ravel())[1:] > 3).sum())             # 1 to 3 cells is a fingertip on a coarse grid
if n != 1: bad.append(f'{n} loose pieces')
for u in (.44,.40,.36,.30,.25,.20,.12):
    if cut(d_trunk,float(y(u)))[0].any(): bad.append(f'legs merge at height {u}')
h = J['Hand']; t = np.where(cut(d_trunk,float(h[1])).any(1))[0]
if h[0]-.03 < X[t].max()+.015: bad.append('hand touches the hip')
top = Y[np.where(f.any((0,2)))[0].max()]
if abs(top-TOP) > .012: bad.append('height is off by %.3f' % (top-TOP))
back = lambda u, x: -Z[np.where(cut(d_trunk,float(y(u)) if u < 2 else u-2)[int(round(x/.004))])[0].min()]                      # how far back the skin is, at a height and a distance from the middle line
gx, gy = float(GC[0]), float(GC[1])+2; full = back(gy,gx)
if full-back(gy,0) < .006: bad.append('no line between the two sides')
if full-back(.640,gx*.6) < .014: bad.append('no curve from the lower back')
if full-back(FOLD_Y-.030+2,gx) < .004: bad.append('no fold above the thigh')
if full > .245: bad.append('backside leaves the safe depth')
q = np.stack([c[(np.abs(d_trunk(G)) < .006)] for c in np.moveaxis(G,-1,0)],1); gw = glute_weight(q); w = skin(q.astype(float)); j = w[:,BI['Jiggle_Glute_L']]+w[:,BI['Jiggle_Glute_R']]
if gw.max() < .549 or j.max() > .5501: bad.append('soft weight of the backside is not .55 at its fullest')
if j[(q[:,2] > -.034)|(q[:,1] < FOLD_Y-.012)|(q[:,1] > y(.605))].max() > .001: bad.append('soft weight on the front, the leg or the back')
if gw[np.linalg.norm(q-(GC-V(0,0,GR[2]-.004)),axis=1) < .035].min() < .52: bad.append('soft weight misses the fullest part')
print('BAD:'+'|'.join(bad)); print('%.3f %.3f %.3f' % (waist/hips,chest/hips,HEADS))
"""
def check(k):
    r = subprocess.run([sys.executable,"-c",CODE],cwd=Path(__file__).resolve().parent,env=dict(os.environ,JONF_BODY=k),capture_output=True,text=True); o = r.stdout.strip("\n").split("\n")
    return (o[-2][4:] if r.returncode == 0 and len(o) > 1 else "crashed: "+r.stderr[-300:]), o[-1]
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4; fails = 0
    for t in bs.TYPES:
        for k in [t]+[f"{t}:{s}" for s in range(1,n+1)]: bad, info = check(k); fails += bool(bad); print("BAD " if bad else "ok  ",k.ljust(12),"waist/hips, shoulders/hips, heads:",info,bad,flush=True)
    import json, tempfile
    for n, g, d, w, o, u in [(f"size_{a:g}",a,None,None,None,None) for a in (.66,.7,.85,1.2,1.4,1.45)]+[(f"shape_{a}{b}{c}{e}{'_xl' if g > 1 else '_s'}",g,a,b,(.82,1.22)[c],e) for g in (.7,1.4) for a in (0,1) for b in (0,1) for c in (0,1) for e in (0,1)]:
        k = {a:b for a, b in dict(type="petite",glutes=g,glute_drop=d,glute_width=w,glute_out=o,glute_top=u).items() if b is not None}
        with tempfile.NamedTemporaryFile("w",suffix=".json",delete=False) as f: json.dump(k,f)
        bad, info = check(f.name); os.unlink(f.name); fails += bool(bad); print("BAD " if bad else "ok  ",n.ljust(16),"waist/hips, shoulders/hips, heads:",info,bad,flush=True)
    a, b = bs.parse("any:7"), bs.parse("any:7"); same = a == b; print("same seed, same woman:",same); raise SystemExit(bool(fails) or not same)
