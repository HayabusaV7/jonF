"""Finds runaway parts: python check_parts.py <character.npz>
Every part must be a closed shape, and no piece of clothing may stick out from the body further than its own kind allows. A slab that shoots out of a waist or a sheet that hangs in the air fails here."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
FREE = {"Hair_Bundle": .23, "Belt_Float": .12, "Cape": .26, "Map_": .32, "Hair": .18, "Antenna": .30, "Pouch": .12, "Shirt": .085, "Ear": .20, "Tail": .46, "Pants_Pocket": .10, "Apron": .10, "Hammer": .16, "Horn": .10}          # how far these may stand off, in meters. Everything else: .08
OWN = {"Seer":{"Hair_Back":.30,"Hair_Loose":.24}}          # one character whose pieces may stand off further: her hair hangs to the middle of her back, where her waist curves in
def check(npz):
    D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); P = M["parts"]; bad = []; B = np.concatenate([D[f"{i}_v"] for i, p in enumerate(P) if p["name"].endswith("_Flesh")]); T = cKDTree(B)
    for i, p in enumerate(P):
        v, t = D[f"{i}_v"], D[f"{i}_t"]; _, k = np.unique(np.round(v,6),axis=0,return_inverse=True); t = k.reshape(-1)[t]; t = t[(t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2])]; e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); u, c = np.unique(np.sort(e,1),axis=0,return_counts=True)
        if p["name"].endswith("_Flesh") or p["name"].startswith("Eye"): continue          # the skin is one closed shape cut into named regions, eyes and lids are pictures on it
        if (c%2).any(): bad.append(f"{p['name']}: {int((c%2).sum())} open edges")
        lim = next((x for n, x in (*OWN.get(M["name"],{}).items(),*FREE.items()) if p["name"].startswith(n)),.08); d = T.query(v)[0].max()
        if d > lim: bad.append(f"{p['name']}: stands {d*100:.1f} cm off the body, {lim*100:.0f} allowed")
    return bad
if __name__ == "__main__":
    b = check(sys.argv[1]); print("\n".join(b) or "every part is closed and stays with the body"); sys.exit(bool(b))
