"""Looks at a dressed character from 60 sides in many poses and reports every spot where underwear can be seen: standing, hops, deep squat, walk, run, lunge, sitting, arms up.
python check_cover.py <character.npz> [more .npz]      needs bpy. Exits 1 on a problem. Every build already checks the standing pose, see cover.py. (SAFE-2, PHY-6)"""
import bpy, sys, os, math, tempfile, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]+[os.path.join(H,"..",d) for d in ("mouse","brawler","slicing")]
import mouse_blender as mb, brawler_motion as mm, character as C, cover, dressed as dr, hip_figure as hf
HOPS = {"idle":20,"hop, going down":74,"hop, in the air":85,"hop, landing":97,"second hop":116,"twist":174}; ARMS = {"arms out":40,"arms up":77,"arms in front":108}
def walk(ph):                                              # one leg forward, one back, heel up
    s = 1 if ph < .5 else -1; f, b = [.075,-.215,.0785,4,-6], [.075,.250,.110,4,30]; return dr.make(hip=[0,0,-.052],turn=[6,-6*s,0],spine=[-1,12*s,0],head=[-4,-6*s,0],lf=f if s > 0 else b,rf=b if s > 0 else f,l=hf.EASY(.10*s),r=hf.EASY(-.10*s))
KNOWN = ("squat, bones only","running, bones only")        # past a right angle, plain bone weights fold the groin over itself, skin and cloth alike. Shown as a note: the corrected hips fix it, and the game leaves out covered underwear
KNOWN_ONE = {"Scout":{"sitting, bones only":2}}            # one character, one pose, at most this many spots. The corrected hips cover it as well
POSES = {"walk, left foot first":walk(0),"walk, right foot first":walk(.6),**{k:hf.POSES[k] for k in ("squat","lunge","sitting","kneeling","running")}}
def frames(path):
    """(pose name, parts) for every pose. Hops, arms and "bones only" use the plain rig, the others the corrected hips and shoulders of dressed.py."""
    D, M = C.load(path); name = M["name"]
    for move, F in ((None,HOPS),(mm.Stretch(**mm.STRETCH.get(name,{})),ARMS)):
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rig, _ = mb.build(path,sc,0,False); part = lambda: [(p["name"],p["v"],p["t"]) for p in C.posed(D,M,rig)[0]]; bpy.context.view_layer.update()
        if not move: yield "standing", part()
        mm.MOVE = move; mm.apply(rig,name,range(-30,max(F.values())+1)); mm.MOVE = None
        for k, f in F.items(): sc.frame_set(f); bpy.context.view_layer.update(); yield k, part()
    G = dr.Dressed(path,os.path.join(tempfile.mkdtemp(),"work.npz"))
    W = [(D[f"{i}_v"].astype(float),D[f"{i}_wi"],D[f"{i}_ww"].astype(float),D[f"{i}_t"].astype(int)) for i in range(len(M["parts"]))]; names = [p["name"] for p in M["parts"]]
    for k, p in POSES.items():
        G.start(p); yield k+", bones only", [(n,sum((w[:,j]/w.sum(1))[:,None]*(np.einsum("nij,nj->ni",G.D[b[:,j]],v-G.H[b[:,j]])+G.P[b[:,j]]) for j in range(4)),t) for n, (v, b, w, t) in zip(names,W)]
        G.step(p); yield k, [(n,v,w[3]) for n, v, w in zip(names,G.points(),W)]
if __name__ == "__main__":
    bad = 0
    for path in sys.argv[1:]:
        print(path); own = KNOWN_ONE.get(C.load(path)[1]["name"],{})
        for k, P in frames(path):
            o = {n:p for n, p in cover.seen(P).items() if len(p)}; known = k in KNOWN or sum(map(len,o.values())) <= own.get(k,0); bad += bool(o) and not known; print("ok  " if not o else "note" if known else "BAD ",k.ljust(36),"; ".join(f"{n} {len(p)} spots, first at {np.round(p[0],3).tolist()}" for n, p in o.items()),flush=True)
    raise SystemExit(int(bad > 0))
