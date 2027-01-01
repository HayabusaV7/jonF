"""Measures every clip: python check.py [brawler,smith,scout] [names]. Feet that slide while planted, what sinks into the floor, hands that go through the body, sudden jumps, and whether it starts and ends in idle."""
import sys, math, numpy as np, rig, acts
from scipy.spatial import cKDTree
def inside(V, S, N, tr):
    """How deep points V are behind a surface S with normals N, in meters."""
    d, i = tr.query(V,distance_upper_bound=.08); ok = d < .08; i = np.minimum(i,len(S)-1); h = -((V-S[i])*N[i]).sum(1); return np.where(ok&(np.abs(h) > d*.55),h,0)
def run(A, c, step=3):
    F = c.frames(); ix = A.ix; al = list(enumerate(A.parts)); out = dict(low=(0,""),hand=(0,0,""),slide=0.,jump=(0,0,""))
    for f, (D, P) in enumerate(F):
        if f and f < len(F):
            a = np.degrees(np.arccos(np.clip((np.einsum("nii->n",np.einsum("nji,njk->nik",F[f-1][0],D))-1)/2,-1,1))); i = max((i for i in range(A.n) if "Jiggle" not in A.names[i]),key=lambda i: a[i]); out["jump"] = max(out["jump"],(round(float(a[i])),round(f/30,2),A.names[i]))
            for S in ("Left","Right"):
                k = ix[S+"ToeBase"]; p0, p1 = F[f-1][1][k], P[k]
                if max(p0[2],p1[2]) < A.H[k][2]+.006 and c.name != "Walk": out["slide"] = max(out["slide"],float(np.linalg.norm((p1-p0)[:2])*1000))
                elif c.name == "Walk" and .10 < (f/30/c.sec+(.5 if S == "Right" else 0))%1 < .33: out["slide"] = max(out["slide"],abs(float((p1-p0)[1]*1000-c.speed*1000/30)))
        if f%step: continue
        for i, n in al:
            if n.startswith(("Hair","Tail","Underwear","Ear","Skel","Bone","Flesh_In")): continue
            z = A.points(i,D,P)[:,2].min()*1000
            if z < out["low"][0]: out["low"] = (round(float(z)),n,round(f/30,2))
        A.D, A.P = D, P; S, N, tr = A.shell()
        for i, n in al:
            if n.startswith("Hand_") and n.endswith("Flesh"): d = inside(A.points(i,D,P)[::2],S,N,tr); q = (round(float(d.max()*1000)),round(f/30,2),n); out["hand"] = max(out["hand"],q)
    lo, h0 = F[0]; s = A.world(*A.local(*F[0])); b = acts.stand(A); A.solve(b); e = max(np.degrees(np.arccos(np.clip((np.trace(A.D[i].T@F[j][0][i])-1)/2,-1,1))) for j in (0,-1) for i in range(A.n) if "Jiggle" not in A.names[i]) if c.name != "Walk" else 0; out["idle"] = round(float(e),1); out["slide"] = round(out["slide"],1); return out
if __name__ == "__main__":
    want = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    for w in (sys.argv[1] if len(sys.argv) > 1 else "brawler,smith,scout").split(","):
        A = rig.Actor(w)
        for n, c in acts.clips(A).items():
            if not want or n in want: print(f"{w:8s}{n:13s}",run(A,c),flush=True)
