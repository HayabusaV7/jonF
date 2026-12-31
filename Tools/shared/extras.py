"""Extra meshes in a character's .npz that nobody sees at first: damage states (damage.py) and bones (skeleton_parts.py).
They sit in meta "extra" and in arrays that start with x, so every older tool overlooks them. export_fbx.py puts them at the end of the parts list, states first, then bones."""
import json, re, subprocess, sys, numpy as np; from pathlib import Path
def store(path, extra, keep=lambda m: False, tex=None):
    """Writes extras into the file. keep: which of the extras already there stay."""
    D = dict(np.load(path)); M = json.loads(bytes(D["meta"]).decode()); old = [(m,{k:D[f"x{i}_{k}"] for k in ("v","t","n","wi","ww","ink","uv","tx") if f"x{i}_{k}" in D}) for i, m in enumerate(M.get("extra",[])) if keep(m)]; D = {k:a for k, a in D.items() if not re.match(r"x\d+_",k)}; new = [(e["meta"],{k:a for k, a in e.items() if k != "meta"}) for e in extra]
    allx = sorted(old+new,key=lambda e: (e[0].get("bone") is not None,)); M["extra"] = [m for m, _ in allx]
    for i, (_, e) in enumerate(allx): D.update({f"x{i}_{k}":a for k, a in e.items()})
    D.update(tex or {}); D["meta"] = np.frombuffer(json.dumps(M).encode(),np.uint8); np.savez_compressed(path,**D); return allx
def load(D, M):
    """[(what it is, its arrays)] in the order in which they are exported."""
    return [(m,{k:D[f"x{i}_{k}"] for k in ("v","t","n","wi","ww","ink","uv","tx")}) for i, m in enumerate(M.get("extra",[]))]
def finish(path):
    """Last step of a build: torn clothes, then bones, then the helper bones of the forearms. In processes of their own, because the tearing needs bpy."""
    for tool in ("damage.py","skeleton_parts.py","hands.py"): subprocess.run([sys.executable,str(Path(__file__).resolve().parent/tool),str(path)],check=True)
