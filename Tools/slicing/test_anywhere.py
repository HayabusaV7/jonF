"""Random cuts through every model we have: any place, any angle.   python test_anywhere.py <cuts per model> <meshes.txt> <characters.glb/.npz ...>
Each cut must: finish, make at least two pieces when it goes through the model, and leave no hole."""
import bpy, sys, os, time, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H,os.path.join(H,"..","mouse"),os.path.join(H,"..","brawler")]
import slicer as S, models as M, people
from mathutils.geometry import delaunay_2d_cdt as cdt
def edges(P, T0):
    best = 9e9
    for off in (0,.13,.29,.41,.53,.67,.79,.91): _, i = np.unique(np.round(P/1e-5+off).astype(np.int64),axis=0,return_inverse=True); T = i.reshape(-1)[T0]; T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,0] != T[:,2])]; e = np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); _, c = np.unique(e,axis=0,return_counts=True); best = min(best,int((c%2).sum()))
    return best
def closed(parts): d = {}; [d.setdefault(S.surf(p),[]).append(p) for p in parts]; return {k:edges(*join(v)) for k, v in d.items()}
def join(ps): n = np.cumsum([0]+[len(p["v"]) for p in ps]); return np.concatenate([p["v"] for p in ps]), np.concatenate([p["t"]+a for p, a in zip(ps,n)])
def uncovered(chunks, co, no, whole):
    """Length of cut outline, in meters, that no cut face reaches. Returns it for closed parts and for parts that had gaps of their own."""
    lost = {}; total = 0
    for name in {S.surf(p) for p in whole}:
        seg = [q["v"][q["rim"]] for q in (S.split(p,co,no) for p in whole if S.surf(p) == name) if len(q["rim"])]
        if not seg: continue
        seg = np.concatenate(seg); L = np.linalg.norm(seg[:,1]-seg[:,0],axis=1); seg, L = seg[L > 1e-7], L[L > 1e-7]; total += L.sum(); caps = [p for c in chunks for p in c if p.get("cap") and S.surf(p) == name]
        if not caps: lost[name] = float(L.sum()); continue
        E = np.concatenate([p["v"][p["t"]] for p in caps]); E = np.concatenate([E[:,[0,1]],E[:,[1,2]],E[:,[2,0]]]); A, D = E[:,0], E[:,1]-E[:,0]; l2 = np.maximum((D**2).sum(1),1e-18); bad = 0.
        for k in range(0,len(seg),200):
            s_ = seg[k:k+200]
            for u in (.23,.52,.79):
                P = s_[:,0]*(1-u)+s_[:,1]*u; best = np.full(len(P),9.)
                for m in range(0,len(A),4000): a, d = A[m:m+4000], D[m:m+4000]; h = np.clip(((P[:,None]-a)*d).sum(2)/l2[m:m+4000],0,1); best = np.minimum(best,(((P[:,None]-a-h[...,None]*d)**2).sum(2)).min(1))
                miss = np.where(best > (3e-5)**2)[0]
                if len(miss):                            # two walls lying exactly on each other have no inside to fill, so they are not a gap
                    x, y = S.basis(no); f2 = lambda Q: np.stack([(Q-co)@x,(Q-co)@y],-1); sa, sb = f2(seg[:,0]), f2(seg[:,1]); d2 = f2(s_[miss,1])-f2(s_[miss,0]); d2 /= np.maximum(np.linalg.norm(d2,axis=1,keepdims=True),1e-12); nn = np.stack([-d2[:,1],d2[:,0]],1)*5e-5; p2 = f2(P[miss]); solid = S.inside(p2+nn,sa,sb)|S.inside(p2-nn,sa,sb); bad += L[k:k+200][miss[solid]].sum()/3
        if bad > 2e-6: lost[name] = float(bad)
    return lost, total
def run(name, parts, skel, par, n, seed=1):
    r = np.random.default_rng(seed); V, T = join(parts); messy = {k for k, v in closed(parts).items() if v}; size = np.ptp(V,axis=0); holes = crash = whole = 0; m_lost = m_tot = 0.; ms = []; pcs = []; fails = []
    for k in range(n):
        tri = V[T[r.integers(len(T))]]; tri2 = V[T[r.integers(len(T))]]; co = (tri.mean(0)+tri2.mean(0))/2; no = r.normal(size=3); no /= np.linalg.norm(no); S.FAILED.clear(); t = time.time()
        try: C = S.cut(parts,co,no,skel,cdt,None,max(.012,float(size.max())*.004),par)
        except Exception as e: crash += 1; fails.append((k,"crash "+repr(e)[:90])); continue
        ms.append(time.time()-t); pcs.append(len(C)); whole += len(C) < 2; lost, tot = uncovered(C,co,no,parts); real = {a:round(b*1000,2) for a, b in lost.items() if a not in messy and b > 5e-4}; m_lost += sum(b for a, b in lost.items() if a in messy); m_tot += tot
        if real: holes += 1; fails.append((k,real))
    ok = not crash and not holes; print(("ok " if ok else "BAD"),name.ljust(22),f"{len(parts)} parts, {len(T)} tris, {n} random cuts:",crash,"crashed,",holes,"with a gap,",whole,"uncut | up to",max(pcs or [0]),"pieces | %.0f ms"%(np.mean(ms)*1000),(f"| parts that are open by design: {sorted(messy)}" if messy else ""),fails[:4] if not ok else "",flush=True); return ok
PROPS = ("SM_Barrel_01","SM_Stool_01","SM_Table_01","SM_Mug_01","SM_Bottle_1_1","SM_Lantern_01","SM_Tavern_Post_L_Back","SM_Tavern_Beam_01","SM_Door","SM_Banner_01","SM_Guild_Board","SM_Bar","SM_Tavern_Wall_Back","SM_Tavern_Window_01","SM_Target_01","SK_Pistol")
if __name__ == "__main__":
    n = int(sys.argv[1]); bad = 0; L = M.level(sys.argv[2]); print(len(L),"level pieces, not closed:",[p["name"] for _, p in L if closed([p])[p["name"]]][:20])
    for a in PROPS if L else ():
        P = M.pick(L,a)
        if P: bad += not run(a,P,(),None,n*3)
    for f in sys.argv[3:]: P, sk, par = people.load(f); bad += not run(os.path.basename(f).split(".")[0],P,sk,par,n)
    raise SystemExit(bad)
