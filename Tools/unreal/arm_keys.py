"""Shoulders and armpits for Unreal. Unreal only knows plain skinning, so the correction of Tools/shared/shoulder.py is baked into shape keys: rest + keys, plainly skinned, gives the corrected skin.
How far each key is on depends on three numbers per arm:
  raise   0 hanging, 90 level, 180 straight up
  turn    0 when the arm goes straight out to the side, 90 when it goes straight ahead, below 0 when it goes back
  roll    how far the upper arm is rolled around its own length, compared with the shortest way up from hanging
Raise and turn come from bone positions only, roll from how far two bones have turned since rest, so the axes of a bone never matter.
key_weights() here and AJfFighter::DriveArms are the same sums. Change both or neither.
python arm_keys.py <character.npz>      prints how close keys come to shoulder.py, in millimeters"""
import os, sys, math, numpy as np
T_ = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path[:0] = [os.path.join(T_,d) for d in ("slicing","shared")]
import character as C, shoulder as SH, jelly as JL
START, FULL = SH.START, SH.FULL
WAYS, AZ = ("Back","Side","Diagonal","Front"), (-55,6,45,84)      # the ways an arm can go, and how many degrees each is turned from straight sideways to the front
RAISE = dict(Back=(50,70,90,110,180),Side=(60,75,90,130,150,170,180),Diagonal=(50,70,90,130,150,170,180),Front=(50,70,90,110,130,150,170,180))            # degrees of raise with a key of their own. Straight up is the same for all, so it is one key
ROLL_WAYS, ROLL_AZ, ROLL_RAISE = ("Side","Front"), (6,84), (60,100,150)                                                       # a rolled arm adds these on top, once by the sine of the roll and once by 1 minus its cosine
KEYS = [(w,a) for w in WAYS for a in RAISE[w][:-1]]+[("Up",180)]; ROLLS = [(f"Roll{k}_{w}",a) for k in ("Sin","Cos") for w in ROLL_WAYS for a in ROLL_RAISE]
NAMES = {S:[f"Arm_{S[0]}_{w}_{a:03d}" for w, a in KEYS+ROLLS] for S in ("Left","Right")}
SKIP = ("Hair","Ear","Tail","Head","Eye","Eyelids","Horn","Earring","Pants","Boot","Antenna","Map")                                            # these never touch a shoulder
def ease(a, b, x): t = min(max((x-a)/(b-a),0),1); return t*t*(3-2*t)
# ---------------------------------------------------------------- the two numbers, from bone positions
def frame(spine, neck, left, right):
    """Chest axes as rows: left, back, up. The two collarbone roots are used and not the arm joints, because those move when a collarbone lifts."""
    z = neck-spine; z = z/np.linalg.norm(z); x = left-right; x = x-z*(x@z); x = x/np.linalg.norm(x); return np.stack([x,np.cross(z,x),z])
def chest_dir(P, H, ix, S):
    """Direction of the upper arm as the chest at rest would see it, x counted outward."""
    q = [ix[n] for n in ("Spine2","Neck","LeftShoulder","RightShoulder")]; now, rest = frame(*P[q]), frame(*H[q]); d = P[ix[S+"ForeArm"]]-P[ix[S+"Arm"]]; u = rest.T@(now@(d/np.linalg.norm(d))); return u*[1 if S == "Left" else -1,1,1]
def between(x, at):
    """How much of each neighbor: 1 at its own place, falling in a straight line to 0 at the next."""
    x = min(max(x,at[0]),at[-1]); return [max(1-abs(x-k)/abs(at[i+(1 if x > k else -1)]-k),0) if x != k else 1. for i, k in enumerate(at)]
def roll(D, P, H, ix, S):
    """How far the upper arm is rolled, in radians. Counted the same way round for both arms."""
    c, a, e = (ix[S+b] for b in ("Shoulder","Arm","ForeArm")); d = P[e]-P[a]; d = d/np.linalg.norm(d); T = D[a]@(SH.arc(D[c]@(H[e]-H[a]),d)@D[c]).T; return math.atan2(d@np.array([T[2,1]-T[1,2],T[0,2]-T[2,0],T[1,0]-T[0,1]]),np.trace(T)-1)*(1 if S == "Left" else -1)
def key_weights(u, r=0.):
    a = SH.raised(u); az = math.degrees(math.atan2(-u[1],u[0])); az = 180. if az < -135 else az; on = ease(START,FULL,a); o = []; up = 0          # the correction fades in, and is always a mix of the nearest keys
    for w, name in zip(between(az,AZ),WAYS): q = between(a,RAISE[name]); o += [on*w*x for x in q[:-1]]; up += on*w*q[-1]
    return np.array(o+[up]+[on*s*w*x for s in (math.sin(r),1-math.cos(r)) for w in between(az,ROLL_AZ) for x in between(a,ROLL_RAISE)])
def way(name, deg):
    """The path the arm takes on its way up, seen from the chest, x outward. The elbow stays a little in front of the shoulder on the side path and a little outside it on the front path."""
    z = math.radians(dict(zip(WAYS,AZ))[name]); a = math.radians(deg); return np.array([math.sin(a)*math.cos(z),-math.sin(a)*math.sin(z),-math.cos(a)])
# ---------------------------------------------------------------- one character: all points, her bones, plain skinning and the correction
def clean(wi, ww):
    """The weights Unreal will really use: under 1 percent is dropped on import, the FBX carries three decimals."""
    w = ww/ww.sum(1,keepdims=True); w = np.where(w < .0105,0,w); w /= w.sum(1,keepdims=True); return np.round(w,3)
class Figure:
    def __init__(s, npz):
        D, M = C.load(npz); s.D, s.M = D, M; s.names = [b[0] for b in M["bones"]]; s.ix = {n:i for i, n in enumerate(s.names)}; s.par = [s.ix[b[1]] if b[1] else -1 for b in M["bones"]]; s.H = np.array([b[2] for b in M["bones"]],float); s.T = np.array([b[3] for b in M["bones"]],float); n = len(s.names); parts = M["parts"]; s.pn = [p["name"] for p in parts]
        V = [D[f"{i}_v"].astype(float) for i in range(len(parts))]; s.off = np.cumsum([0]+[len(v) for v in V]); s.V = np.concatenate(V); s.wi = np.concatenate([D[f"{i}_wi"] for i in range(len(parts))]).astype(int); s.w3 = clean(s.wi,np.concatenate([D[f"{i}_ww"] for i in range(len(parts))]).astype(float)); s.ww = s.w3/s.w3.sum(1,keepdims=True); s.W = np.zeros((len(s.V),n)); np.add.at(s.W,(np.arange(len(s.V))[:,None],s.wi),s.ww)
        s.tri = [D[f"{i}_t"].astype(int) for i in range(len(parts))]; s.at = lambda i: slice(s.off[i],s.off[i+1]); s.fl = [i for i, q in enumerate(s.pn) if q.endswith("_Flesh")]; s.skin_ix = np.concatenate([np.arange(s.off[i],s.off[i+1]) for i in s.fl]); o = np.cumsum([0]+[len(V[i]) for i in s.fl]); first, s.inv, t = JL.weld(s.V[s.skin_ix],np.concatenate([s.tri[i]+a for i, a in zip(s.fl,o)])); s.first = s.skin_ix[first]
        t = t[(t[:,0] != t[:,1])&(t[:,1] != t[:,2])&(t[:,0] != t[:,2])]; s.tri_skin = t; s.sh = SH.Shoulders(s.names,s.H,s.T,s.V[s.first],s.W[s.first],t)
        s.wear = {i:s.sh.wear(V[i],s.W[s.at(i)],s.tri[i],q.split("_")[0] in ("Pauldron","Pouch") or any(k in q for k in ("Buckle","Stud","Rivet","Rune","Clasp"))) for i, q in enumerate(s.pn) if i not in s.fl and q.split("_")[0] not in SKIP}; s.wear = {i:o for i, o in s.wear.items() if o is not None}
    def pose(s, left, right, base=None, roll=(0,0)):
        """Every bone's turn since rest and where its head is, with the upper arms pointing along left and right (seen from the chest, x outward). None leaves an arm at rest. The collarbones lift along. roll: degrees around the upper arm, counted the same way round for both."""
        n = len(s.names); D = np.stack([np.eye(3)]*n) if base is None else base[0].copy(); P = s.H.copy() if base is None else base[1].copy(); Q = D[s.ix["Spine2"]]
        for S, g, u, tw in (("Left",1,left,roll[0]),("Right",-1,right,roll[1])):
            if u is None: continue
            c, a, e = (s.ix[S+b] for b in ("Shoulder","Arm","ForeArm")); chain = [i for i in range(n) if s.names[i].startswith((S+"Hand",S+"ForeArmTwist")) or i in (a,e)]; old = {i:(D[i].copy(),P[i].copy()) for i in chain}
            m = np.array([g,1,1.]); d = Q@(np.asarray(u,float)*m); D[c] = Q@SH.collar(np.asarray(u,float),g); P[a] = P[c]+D[c]@(s.H[a]-s.H[c]); r0 = s.H[e]-s.H[a]; D[a] = SH.turn(d,g*math.radians(tw))@SH.arc(D[c]@r0,d)@D[c]
            for i in chain[1:]: p = s.par[i]; P[i] = P[p]+D[p]@(s.H[i]-s.H[p]); D[i] = D[p]@(old[p][0].T@old[i][0])                   # elbow, hand and fingers keep their bend
        return D, P
    def plain(s, pose, v=None): D, P = pose; v = s.V if v is None else v; o = np.zeros_like(v); [np.add(o,s.ww[:,k:k+1]*(np.einsum("nij,nj->ni",D[s.wi[:,k]],v-s.H[s.wi[:,k]])+P[s.wi[:,k]]),out=o) for k in range(s.wi.shape[1])]; return o
    def pose_of(s, rig):
        """The pose a Blender rig is in now."""
        A = np.stack([np.array(rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in s.names]); return A[:,:3,:3],np.einsum("nij,nj->ni",A[:,:3,:3],s.H)+A[:,:3,3]
    def right(s, pose):
        """What shoulder.py makes of this pose, for every point of skin, clothes and gear."""
        p = s.plain(pose); s.sh.pose(*pose); q = s.sh.skin(p[s.first]); o = p.copy(); o[s.skin_ix] = q[s.inv]
        for i, w in s.wear.items(): o[s.at(i)] = s.sh.dress(w,p[s.at(i)])
        return o
    def blended(s, pose): return np.einsum("nk,nkij->nij",s.ww,pose[0][s.wi])
    def weights(s, pose): return {S:key_weights(chest_dir(pose[1],s.H,s.ix,S),roll(*pose,s.H,s.ix,S)) for S in ("Left","Right")}
    def fit(s, S, poses, at, K):
        """Least squares: the moves of keys number at that bring rest + keys closest to shoulder.py over all these poses. poses: way, raise, roll in degrees, how much it counts."""
        J, G, Wt = [], [], []
        for w, a, r, much in poses:
            u = way(w,a); p = s.pose(u if S == "Left" else None,u if S == "Right" else None,roll=(r,r)); q = key_weights(u,math.radians(r)); v = s.V.copy()
            for nm, x in zip(NAMES[S],q):
                if x and nm in K: v += x*K[nm]
            J.append(s.blended(p).astype(np.float32)); G.append(((s.right(p)-s.plain(p,v))*much).astype(np.float32)); Wt.append(q[at]*much)
        use = np.where(np.max([np.abs(g).max(1) for g in G],0) > 1e-5)[0]; n, m = len(use), len(at); A = np.zeros((n,3*m,3*m),np.float32); B = np.zeros((n,3*m))
        for j, w, g in zip(J,Wt,G):
            j = j[use].astype(float); jj = np.einsum("nki,nkj->nij",j,j); jg = np.einsum("nki,nk->ni",j,g[use].astype(float)); on = np.where(w != 0)[0]
            for a in on:
                B[:,3*a:3*a+3] += w[a]*jg
                for b in on: A[:,3*a:3*a+3,3*b:3*b+3] += (w[a]*w[b]*jj).astype(np.float32)
        i = np.arange(3*m); A[:,i,i] += 2e-3; k = np.concatenate([np.linalg.solve(A[c:c+500].astype(float),B[c:c+500,:,None])[...,0] for c in range(0,n,500)]).reshape(n,m,3)
        for a, x in enumerate(at): d = np.zeros_like(s.V); d[use] = k[:,a]; d[np.linalg.norm(d,axis=1) < 1e-4] = 0; K[NAMES[S][x]] = d
    def keys(s):
        """The shape keys, as moves from the rest shape. They are fitted to many poses at once, so the poses between two keys are right too, not only the poses with a key. First the arm as it swings up, then what a roll adds."""
        K = {}; n = len(KEYS); up = [(w,a,0,1.) for w in ("Side","Front") for a in range(40,181,5)]+[("Diagonal",a,0,.7) for a in range(50,181,10)]+[("Back",a,0,.7) for a in range(50,111,10)]
        for S in ("Left","Right"): s.fit(S,up,np.arange(n),K); s.fit(S,[(w,a,r,1.) for w in ("Side","Front") for a in (50,65,80,100,125,150) for r in (-60,-30,30,60)]+[("Back",60,r,.5) for r in (-45,45)],np.arange(n,n+len(ROLLS)),K)
        return K
    def normals(s, v):
        """Smooth normals. The skin counts as one closed mesh, so no seam shows between two body parts."""
        o = np.zeros_like(v); f, inv = s.first, s.inv; sets = [(v[f],s.tri_skin,s.skin_ix,inv)]+[(v[s.at(i)],s.tri[i],np.arange(s.off[i],s.off[i+1]),None) for i in s.wear]
        for p, t, at, iv in sets:
            c = np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]); n = np.stack([sum(np.bincount(t[:,k],c[:,a],len(p)) for k in range(3)) for a in range(3)],1); n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); o[at] = n if iv is None else n[iv]
        return o
    def key_normals(s, K):
        """How far each key turns the normals, for the cartoon shading and the ink line. Also counted at rest."""
        n0 = s.normals(s.V); o = {}
        for S in ("Left","Right"):
            for nm, (w, a) in zip(NAMES[S],KEYS):
                u = way("Side" if w == "Up" else w,a); p = s.pose(u if S == "Left" else None,u if S == "Right" else None); n = s.normals(s.right(p)); on = np.abs(K[nm]).max(1) > 0; d = np.zeros_like(n); q = np.linalg.solve(s.blended(p)[on],n[on][...,None])[...,0]; d[on] = q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9)-n0[on]; o[nm] = d
            for nm in NAMES[S][len(KEYS):]: on = np.abs(K[nm]).max(1) > 0; d = np.zeros_like(n0); d[on] = (s.normals(s.V+K[nm]*.5)-n0)[on]*2; o[nm] = d
        return o
    def keyed(s, pose, K, w=None):
        """What Unreal will show: rest shape plus keys, plainly skinned."""
        w = s.weights(pose) if w is None else w; v = s.V.copy()
        for S in ("Left","Right"):
            for nm, q in zip(NAMES[S],w[S]):
                if q != 0: v += q*K[nm]
        return s.plain(pose,v)
def compare(F, K, pose, area):
    r = F.right(pose); e = np.linalg.norm(F.keyed(pose,K)-r,axis=1)*1000; b = np.linalg.norm(F.plain(pose)-r,axis=1)*1000; sk = np.zeros(len(e),bool); sk[F.skin_ix] = True; return [f(q[area&m]) for m in (sk,~sk) for q in (e,b) for f in (np.mean,np.max)],e
if __name__ == "__main__":
    F = Figure(sys.argv[1]); K = F.keys(); area = np.max([np.abs(d).max(1) for d in K.values()],0) > 5e-4; print(F.M["name"],"points in the area",int(area.sum()),"moved per key",{k:int((np.abs(d).max(1) > 0).sum()) for k, d in K.items()}); print("way and raise       | skin mean  worst (plain mean worst) | clothes mean worst (plain mean worst)")
    show = lambda t, p: (lambda r, e: print(f"{t:18s} | {r[0]:5.2f} {r[1]:6.2f}  ({r[2]:5.2f} {r[3]:6.2f}) | {r[4]:5.2f} {r[5]:6.2f}  ({r[6]:5.2f} {r[7]:6.2f})  points over 6 mm {int((e > 6).sum()):4d}, worst at {F.pn[int(np.searchsorted(F.off,e.argmax(),'right')-1)]}",flush=True))(*compare(F,K,p,area))
    for w in WAYS[1:]+WAYS[:1]:
        for a in range(40,111 if w == "Back" else 181,10): u = way(w,a); show(f"{w} {a}",F.pose(u,u))
    for w in ("Side","Front"):
        for a in (60,90,130):
            for r in (-45,20,45): u = way(w,a); show(f"{w} {a} roll {r}",F.pose(u,u,roll=(r,r)))
