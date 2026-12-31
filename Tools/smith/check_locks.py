"""Checks that no lock of hair pokes through another. In every view each lock should be one connected field, as on her lock map.
python check_locks.py smith.npz [out.png]      looks from 7 sides and from above. Horns are left out, as on the sheet. Specks under 30 pixels do not count. A piece that is cut off by a lock on top of it is normal. A piece that comes out through another lock is a fault. Exits 1 if it finds one"""
import sys, json, os, numpy as np; from pathlib import Path; from numba import njit; from scipy import ndimage as nd
T_ = str(Path(__file__).resolve().parent.parent)+"/"; os.environ["JONF_BODY"] = T_+"smith/smith.json"; sys.path[:0] = [T_+d for d in ("smith","brawler","female","shared","mouse")]
@njit(cache=False)
def paint(X, Y, Z, T, ids, W, H):
    B = np.full((H,W),-1e9); I = np.full((H,W),-1)
    for k in range(len(T)):
        a, b, c = T[k]; x0, y0, x1, y1, x2, y2 = X[a], Y[a], X[b], Y[b], X[c], Y[c]; d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d) < 1e-9: continue
        for i in range(max(0,int(np.ceil(min(y0,y1,y2)))),min(H-1,int(np.floor(max(y0,y1,y2))))+1):
            for j in range(max(0,int(np.ceil(min(x0,x1,x2)))),min(W-1,int(np.floor(max(x0,x1,x2))))+1):
                u = ((x1-j)*(y2-i)-(x2-j)*(y1-i))/d; v = ((x2-j)*(y0-i)-(x0-j)*(y2-i))/d; w = 1-u-v
                if u >= 0 and v >= 0 and w >= 0:
                    z = u*Z[a]+v*Z[b]+w*Z[c]
                    if z > B[i,j]: B[i,j] = z; I[i,j] = ids[k]
    return I, B
def load(f):
    z = np.load(f); M = json.loads(bytes(z["meta"]).decode()); V, T, I, N = [], [], [], []; k = 0
    for i, p in enumerate(M["parts"]):
        n = p["name"]
        if not n.startswith(("Hair","Head","Ear")): continue
        v, t = z[f"{i}_v"].astype(float), z[f"{i}_t"].astype(int); V.append(np.stack([v[:,0],v[:,2],-v[:,1]],1)); T.append(t+k); I.append(np.full(len(t),len(N))); N.append(n); k += len(v)
    return np.concatenate(V), np.concatenate(T), np.concatenate(I), N, M["locks"]
VIEWS = (("front",0),("45",45),("left",90),("135",135),("back",180),("225",225),("right",270),("top",None))
def views(f, S=1500):
    V, T, I, N, L = load(f); top = max(V[np.unique(T[I == k]),1].max() for k, n in enumerate(N) if n.startswith("Hair")); mid = top-.17
    for name, yaw in VIEWS:
        if yaw is None: X, Y, Z = V[:,0], V[:,2]+.03, V[:,1]; yy = 330+Y*S
        else: a = np.radians(yaw); X, Z = V[:,0]*np.cos(a)-V[:,2]*np.sin(a), V[:,2]*np.cos(a)+V[:,0]*np.sin(a); yy = 330-(V[:,1]-mid)*S
        I_, B_ = paint(330+X*S,yy,Z,T,I,660,660); yield name, I_, B_, N, L
def count(f):
    """Returns (locks in several pieces only because a neighbor lies on top, pieces that poke through a neighbor, pictures, names, colors)."""
    over, poke, pics = [], [], {}
    for name, m, z, N, L in views(f):
        pics[name] = m; P = [(np.roll(m,s,a),np.roll(z,s,a)) for s, a in ((1,0),(-1,0),(1,1),(-1,1))]; near = np.zeros(m.shape,bool); edge = np.zeros(m.shape,bool); hair = np.array([n in L for n in N]+[False])
        for q, y in P: e = (q != m)&hair[m]&hair[q]; edge |= e; near |= e&(np.abs(y-z) < .0012)          # an edge without a step in depth: two locks run into each other there
        for k in np.unique(m):
            if k < 0 or N[k] not in L: continue
            l, n = nd.label(m == k,np.ones((3,3))); s = nd.sum(m == k,l,range(1,n+1)); big = [q for q in range(n) if s[q] >= 30]
            if len(big) < 2: continue
            for q in sorted(big,key=lambda q: -s[q])[1:]: b = l == q+1; r = (near&b).sum()/max((edge&b).sum(),1); (poke if r > .30 else over).append((name,N[k],int(s[q]),round(float(r),2)))
    return over, poke, pics, N, L
if __name__ == "__main__":
    over, poke, pics, N, L = count(sys.argv[1]); print(f"{len(L)} locks in 8 views: {len(poke)} pieces poke through a neighbor. {len(over)} more pieces are parts of a lock that runs on under one that lies on top of it")
    for b in poke: print("   pokes through:",*b)
    if "-v" in sys.argv: [print("   runs under:",*b) for b in over]
    if len(sys.argv) > 2 and sys.argv[2] != "-v":
        from PIL import Image; P = []
        for n, m in pics.items(): c = np.array([[int(L[q][i:i+2],16) for i in (0,2,4)] if q in L else (110,110,110) if q.startswith("Hair") else (205,170,120) if q.startswith("Horn") else (208,208,208) for q in N]+[(232,226,222)],np.uint8); im = c[m]; e = (m != np.roll(m,1,0))|(m != np.roll(m,1,1)); im[e] = (20,20,20); P.append(im)
        Image.fromarray(np.vstack([np.hstack(P[:4]),np.hstack(P[4:])])).save(sys.argv[2])
    sys.exit(bool(poke))
