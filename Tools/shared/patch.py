"""Takes only the named parts out of a new build and puts them into the approved file. Everything else stays as it is, to the last point.
python patch.py <approved.npz> <new build.npz> Hand_ Glove_ Wrap_      names are the start of a part's name. Bones and torn states of those parts come along
Use it after every edit. An approved character is never replaced as a whole."""
import sys, os, json, numpy as np; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import hands
def patch(old, new, starts):
    hands.add(old)                                          # an older file gets its forearm helpers first, with its own weights
    a, b = dict(np.load(old)), dict(np.load(new)); A, B = (json.loads(bytes(x["meta"]).decode()) for x in (a,b)); an, bn = [p["name"] for p in A["parts"]], [p["name"] for p in B["parts"]]; xa, xb = [m["name"] for m in A.get("extra",[])], [m["name"] for m in B.get("extra",[])]; assert an == bn and xa == xb, "the parts are not the same ones, so this needs a full build"
    assert [q[0] for q in A["bones"]] == [q[0] for q in B["bones"]][:len(A["bones"])], "bones changed their order"
    hit = lambda n: n.startswith(tuple(starts)) or n.startswith("Bone_") and n[5:].startswith(tuple(starts)); moved = [p[0] for p, q in zip(A["bones"],B["bones"]) if not np.allclose(p[2:],q[2:],atol=1e-6)]; done = []
    for pre, names in (("",an),("x",xa)):
        for i, n in enumerate(names):
            for k in [k for k in b if k.startswith(f"{pre}{i}_")]:
                if hit(n): a[k] = b[k]
            if hit(n): done.append(n)
    if not A.get("extra") is None: A["extra"] = [B["extra"][i] if hit(n) else m for i, (n, m) in enumerate(zip(xa,A["extra"]))]
    A["parts"] = [B["parts"][i] if hit(n) else p for i, (n, p) in enumerate(zip(an,A["parts"]))]; A["bones"] = B["bones"]
    a["meta"] = np.frombuffer(json.dumps(A).encode(),np.uint8); np.savez_compressed(old,**a); print(os.path.basename(old),"took",", ".join(done),"| moved bones:",len(moved),"| untouched parts:",len(an)+len(xa)-len(done))
if __name__ == "__main__": patch(sys.argv[1],sys.argv[2],sys.argv[3:])
