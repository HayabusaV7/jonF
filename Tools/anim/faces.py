"""All faces of one character as pictures, for preview.py. Made once and kept in .cache. In a process of its own, because every character brings her own painter.
python faces.py brawler <out.npz>"""
import os, sys, numpy as np
T = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path.insert(0,os.path.join(T,"shared")); import expressions as E
pt = E.Painter(os.path.join(T,sys.argv[1])); o = {}
for n in E.EYES:
    for lid in range(1 if "shut" in E.EYES[n] else 3): o.update({f"{n}_{lid}_{k}":a for k, a in pt.pictures(E.look(n,None,lid)).items()})
for m in E.MOUTHS: o["M_"+m] = pt.pictures(E.look("Normal",m) if m != "Own" else {})["Face"]
P = pt.paint; _, tall, _, y0 = P.FR; up = lambda y: P.HC[1]+(y-P.HC0[1])*P.HS; o["split"] = np.array(1-(up((pt.who.LOOK.get("fine") or {}).get("split",1.6325))-y0)/tall); np.savez(sys.argv[2],moods=np.array([(k,*v) for k, v in E.MOODS.items()]),**o)
