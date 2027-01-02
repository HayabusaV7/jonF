"""Checks every character head against the owner's reference sheet. Exits 1 if a jaw or chin drifts too far.
A head that the owner asked to match its own drawings is checked against its own outline in anime_head.py.
Needs numpy, scipy, scikit-image, fast-simplification and Pillow. Add each new character to HEADS."""
import subprocess, sys
from pathlib import Path
TOOLS = Path(__file__).resolve().parent.parent
#        folder, module that holds _head() and CHIN, who uses it, her own outline in anime_head.OUTLINES or None for the shared sheet
HEADS = [("mouse","body","Thief, Ranger",None),("girl","sculpt","Orange-haired adventurer",None),("female","female_base","Female base body",None),("scout","body","Scout, against her own drawings","scout"),("brawler","body","Brawler, against her own drawings","brawler"),("smith","body","Smith, against her own drawings","smith"),("seer","body","Seer, against her own drawings","seer"),("singer","body","Singer, against her own drawings","singer")]
LIMIT = 1.0                                             # percent of head height, average, chin tip to eye line
CODE = """
import sys; sys.path[:0] = [%r, %r]
import numpy as np, importlib, anime_head as ah; o = %r; FRONT = ah.OUTLINES[o]['FRONT'] if o else ah.FRONT
m = importlib.import_module(%r); H = 1.815-m.CHIN; X = np.linspace(0,.11,441); Z = np.linspace(-.13,.11,241); miss = []
for u in np.linspace(.03,.45,40):
    y = m.CHIN+u*H; p = np.stack(np.meshgrid(X,[y],Z,indexing="ij"),-1)[:,0].astype(np.float32); d = m._head(p) < 0
    if u < .10: d &= ~((p[...,2] < .012)&(p[...,0] < (.046 if o else .031)))      # leave the neck out
    x = np.where(d.any(1))[0]; miss.append(abs(X[x.max()]-np.interp(u,*zip(*FRONT))*H)/H*100)
print(np.mean(miss), np.max(miss))
"""
bad = False
for folder, module, who, own in HEADS:
    r = subprocess.run([sys.executable,"-c",CODE % (str(TOOLS/folder),str(TOOLS/"shared"),own,module)],capture_output=True,text=True,cwd=TOOLS/folder)
    if r.returncode: print(f"FAIL  {who}: {r.stderr.strip().splitlines()[-1]}"); bad = True; continue
    a, w = map(float,r.stdout.split()); ok = a <= LIMIT; bad |= not ok; print(f"{'ok  ' if ok else 'FAIL'}  {who}: average miss {a:.2f}%, worst {w:.2f}%")
sys.exit(bad)
