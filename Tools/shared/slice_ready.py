"""Built into every model we make: a part that cannot be sliced stops the build. (CHR-3)
stamp(parts) checks that every part is a closed shape and notes what its cut face looks like: flesh, cloth, metal, wood, stone, glass, hair or glow."""
import numpy as np, re
FLAT = re.compile(r"Eyelids|Iris|_Inner$|Decal")          # painted-on pieces that are meant to be flat
_BODY = re.compile(r"(^|_)(Torso|Neck|Arm|Leg)(_\w+)?_Flesh$")
KIND = (("flesh",r"_Flesh$"),("cloth",r"Map_Band_(\d+|Tail)$|Map_Tube_\d+_Cap_Low$"),("metal",r"Hair_Bead|Clasp|Compass|_Cap_Top$"),("wood",r"Map_Tube"),("glow",r"Glow|Enchant|Rune_Glow"),("hair",r"Hair"),("bone",r"Horn|^Bone_"),("metal",r"Buckle|Rivet|Stud|Iron|Knee|Pauldron|Hammer_Head|Ring|Earring|Charm|Rune|Plate|Barrel_Metal|Band"),("wood",r"Handle|Haft"))
def open_edges(v, t):
    best = None
    for off in (0,.13,.29,.41,.53,.67,.79,.91):
        _, i = np.unique(np.round(np.asarray(v,float)/1e-5+off).astype(np.int64),axis=0,return_inverse=True); T = i.reshape(-1)[t]; T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2])]; e = np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); _, c = np.unique(e,axis=0,return_counts=True); k = int((c%2).sum()); best = k if best is None else min(best,k)
        if k == 0: break
    return best
def kind(name): return next((k for k, p in KIND if re.search(p,name)),"cloth")
def stamp(parts):
    """parts: list of (name, points, triangles). Returns {name: what is inside}. Stops the build if a part has a hole."""
    G = {}; bad = []
    for n, v, t in parts: G.setdefault("Body" if _BODY.search(n) else n,[]).append((np.asarray(v),np.asarray(t)))
    for n, L in G.items():
        if FLAT.search(n): continue
        k = np.cumsum([0]+[len(v) for v, _ in L]); o = open_edges(np.concatenate([v for v, _ in L]),np.concatenate([t+a for (_, t), a in zip(L,k)]))
        if o: bad.append(f"{n} ({o} open edges)")
    if bad: raise SystemExit("NOT SLICEABLE, close these parts: "+", ".join(bad))
    return {n:("flat" if FLAT.search(n) else kind(n)) for n, _, _ in parts}
