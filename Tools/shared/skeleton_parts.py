"""Simple stylized bones inside a body: twelve closed, labeled parts that nobody sees until a blade opens the body. No Blender needed.
python skeleton_parts.py <character.npz>      adds or renews Bone_Skull, Bone_Spine, Bone_Ribs, Bone_Pelvis and Bone_Arm, Leg, Hand, Foot _L and _R in the file. Nothing that is already in it changes
Built from the rig and the skin, so it fits every body. Shafts run exactly along the lines that the cutter uses and are as thick as the rings it paints on a cut face (RADIUS in Tools/slicing/character.py), so stub and ring line up.
Every point hangs fully on one bone, so a bone never bends. Everything stays at least 2 mm under the skin.
Kept like the damage states: meta "extra" and arrays that start with x. export_fbx.py puts them at the end of the parts list and writes their numbers into "bones_inside"."""
import json, sys, numpy as np; from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent.parent/d) for d in ("slicing","shared")]; import character as C, slice_ready
R = dict(C.RADIUS); CREAM = ("f6ead2","5a4550")          # bone, and the dark of the eye holes
unit = lambda a: a/max(np.linalg.norm(a),1e-12)
class Part:
    def __init__(s, names): s.v, s.t, s.b, s.ix, s.k, s.dark = [], [], [], {n:i for i, n in enumerate(names)}, 0, []
    def put(s, v, t, bone):
        v, t = np.asarray(v,float), np.asarray(t,int); a = v[t]; t = t if np.einsum("ij,ij->i",a[:,0]-v.mean(0),np.cross(a[:,1]-v.mean(0),a[:,2]-v.mean(0))).sum() > 0 else t[:,::-1]; s.v.append(v); s.t.append(t+s.k); s.b.append(np.full(len(v),s.ix[bone])); s.k += len(v)
    def tube(s, P, r, bone, m=7, flat=1., up=None):
        """Rings along a line, closed at both ends. flat: how flat it is across up."""
        P = np.asarray(P,float); r = np.broadcast_to(np.asarray(r,float),len(P)); T = np.gradient(P,axis=0); V = []; a = up if up is not None else np.array([0,0,1.]) if abs(unit(P[-1]-P[0])[2]) < .8 else np.array([0,1.,0])
        for p, d, q in zip(P,T,r): d = unit(d); x = unit(np.cross(d,a)); y = np.cross(d,x); c = np.arange(m)/m*2*np.pi; V.append(p+q*(np.cos(c)[:,None]*x+np.sin(c)[:,None]*y*flat))
        n = len(P); V = np.concatenate(V+[P[:1],P[-1:]]); F = [q for i in range(n-1) for j in range(m) for q in ((i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m),(i*m+j,(i+1)*m+(j+1)%m,(i+1)*m+j))]; F += [(n*m,(j+1)%m,j) for j in range(m)]+[(n*m+1,(n-1)*m+j,(n-1)*m+(j+1)%m) for j in range(m)]; s.put(V,F,bone)
    def shaft(s, a, b, r, bone, knob=(1.55,1.45), m=7):
        """A long bone: exactly r thick in the middle, a rounded head at both ends."""
        x = np.array([0,.02,.055,.12,.20,.5,.80,.88,.945,.98,1.]); k = np.array([.45,knob[0]*.92,knob[0],1.18,1.,1.,1.,1.18,knob[1],knob[1]*.92,.45]); s.tube(a+(b-a)*x[:,None],r*k,bone,m)
    def ball(s, c, r, bone, n=8, m=5, ax=np.eye(3), shape=None):
        V = [[0,0,1.]]+[[np.sin(p)*np.cos(q),np.sin(p)*np.sin(q),np.cos(p)] for p in np.linspace(0,np.pi,m+1)[1:-1] for q in np.arange(n)/n*2*np.pi]+[[0,0,-1.]]; V = np.array(V); V = shape(V) if shape else V; k = m-1; F = [(0,1+j,1+(j+1)%n) for j in range(n)]+[q for i in range(k-1) for j in range(n) for q in ((1+i*n+j,1+(i+1)*n+j,1+(i+1)*n+(j+1)%n),(1+i*n+j,1+(i+1)*n+(j+1)%n,1+i*n+(j+1)%n))]+[(1+k*n,1+(k-1)*n+(j+1)%n,1+(k-1)*n+j) for j in range(n)]; s.put(np.asarray(c)+(V*np.asarray(r))@np.asarray(ax),F,bone)
    def done(s): return np.concatenate(s.v), np.concatenate(s.t), np.concatenate(s.b)
class Skin:
    """How far it is to the skin, for rays from inside."""
    def __init__(s, D, M):
        I = [i for i, p in enumerate(M["parts"]) if p["name"].endswith("_Flesh") and not p["name"].startswith("Ear")]; o = np.cumsum([0]+[len(D[f"{i}_v"]) for i in I]); s.v = np.concatenate([D[f"{i}_v"].astype(float) for i in I]); s.t = np.concatenate([D[f"{i}_t"].astype(int)+a for i, a in zip(I,o)]); s.head = D[f"{next(i for i in I if M['parts'][i]['name'] == 'Head_Flesh')}_v"].astype(float); s.a, b, c = (s.v[s.t[:,k]] for k in range(3)); s.e, s.f = b-s.a, c-s.a; s.n = np.cross(s.e,s.f)
    def out(s, p, d):
        """Distance from p along d to the first skin that is left from inside."""
        d = unit(np.asarray(d,float)); h = np.cross(d,s.f); det = (s.e*h).sum(1); ok = (np.abs(det) > 1e-14)&(s.n@d > 0); i = np.where(ok,1/np.where(ok,det,1),0); q = p-s.a; u = (q*h).sum(1)*i; k = np.cross(q,s.e); w = k@d*i; z = (k*s.f).sum(1)*i; z = z[ok&(u >= -1e-6)&(w >= -1e-6)&(u+w <= 1+1e-6)&(z > 0)]; return float(z.min()) if len(z) else .0
def socket(q, c, r, k):
    """Two eye holes and a nose hole: small dark dishes that lie on the skull."""
    for x, z, w, h, m in ((-.36,-.40,.0165,.0150,9),(.36,-.40,.0165,.0150,9),(0,-.72,.0060,.0085,5)):
        d = unit(np.array([x,-np.sqrt(max(1-x*x-z*z,.05)),z])); low = np.clip(-d[2]-.25,0,1)*np.clip(-d[1],0,1); p = c+d*r*[1-.42*low,1,1]; n = unit(d/r); a = unit(np.cross(n,[0,0,1.])); b = np.cross(a,n); g = np.arange(m)/m*2*np.pi; ring = lambda f, o: p+n*o+(np.cos(g)[:,None]*a*w+np.sin(g)[:,None]*b*h)*f*k; V = np.concatenate([ring(1.,-.006),ring(1.,.0012),[p+n*.0012,p-n*.006]]); F = [t for j in range(m) for t in ((j,(j+1)%m,m+(j+1)%m),(j,m+(j+1)%m,m+j),(m+j,m+(j+1)%m,2*m),((j+1)%m,j,2*m+1))]; q.dark.append((q.k,q.k+len(V))); q.put(V,F,"Head")
def build(D, M):
    names = [b[0] for b in M["bones"]]; H = {b[0]:np.array(b[2],float) for b in M["bones"]}; T = {b[0]:np.array(b[3],float) for b in M["bones"]}; S = Skin(D,M); k = H["Neck"][2]/1.42; O = {}
    # skull: a round case, a jaw, two sockets
    h = S.head; top = h[:,2].max(); chin = H["Head"][2]-.0; c = np.array([0,(h[h[:,2] > top-.13][:,1].min()+h[h[:,2] > top-.13][:,1].max())/2,top-.092*k]); r = np.array([S.out(c,(1,0,0)),min(S.out(c,(0,1,0)),S.out(c,(0,-1,0))),S.out(c,(0,0,1))])-.011
    def face(V): f = np.clip(-V[:,1],0,1); low = np.clip(-V[:,2]-.25,0,1); V = V.copy(); V[:,0] *= 1-.42*low*f; return V
    q = Part(names); q.ball(c,r,"Head",16,10,shape=face); socket(q,c,r,k); fr = -S.out(c-[0,0,r[2]*.55],(0,-1,0))+c[1]+.012; j = np.array([0,(fr+c[1])/2,c[2]-r[2]*1.02]); jl = [np.array([np.sin(a)*r[0]*.62,c[1]-np.cos(a)*(c[1]-fr)*.86,c[2]-r[2]*(1.18-.42*abs(np.sin(a))**2)]) for a in np.linspace(-1.45,1.45,9)]; q.tube(jl,[.006*k,.0075*k]+[.0085*k]*5+[.0075*k,.006*k],"Head",5); O["Bone_Skull"] = q
    q = Part(names)                                         # spine: one tube per bone with a wave for the vertebrae
    for n in ("Hips","Spine","Spine1","Spine2","Neck"): a, b = H[n], T[n]; m = max(2,round(np.linalg.norm(b-a)/.026)); x = np.linspace(0,1,2*m+1); w = np.where(np.arange(2*m+1)%2 == 0,.80,1.); w[[0,-1]] = .72; x = x*(1.16 if n == "Neck" else 1.); q.tube(a+(b-a)*x[:,None],R[n]*w,n,7)
    O["Bone_Spine"] = q; q = Part(names); lo, hi = H["Spine1"][2]+.025*k, T["Spine2"][2]-.030*k          # ribs: hoops that follow the trunk from the spine to the breastbone
    for i, z in enumerate(np.linspace(lo,hi,6)):
        n = "Spine2" if z > H["Spine2"][2] else "Spine1"; a = np.array([0,np.interp(z,[H[n][2],T[n][2]],[H[n][1],T[n][1]]),z]); wide = min(S.out(a,(1,0,0)),.150*k)-.013; back = S.out(a,(0,1,0))-.013; front = min(S.out(a,(0,-1,0))-.016,.078*k)
        for g in (1,-1):
            P = []
            for u in np.linspace(.035,.955 if i > 1 else .74 if i else .60,9): A = u*np.pi; y, x = np.cos(A), np.sin(A); p = a+[g*wide*np.sign(x)*abs(x)**.85,(back if y > 0 else front)*y,-.030*k*u+.004]; d = p-a; L = S.out(a,d)-.0085; P.append(a+unit(d)*min(np.linalg.norm(d),max(L,.01)))
            q.tube(P,[.0030*k]+[.0044*k]*7+[.0034*k],n,5)
    a, b = np.array([0,H["Spine2"][1]-min(S.out(H["Spine2"]+[0,0,.02],(0,-1,0))-.014,.080*k),lo+.045*k]), np.array([0,0,hi-.018*k]); b[1] = H["Spine2"][1]-min(S.out(np.array([0,H["Spine2"][1],b[2]]),(0,-1,0))-.012,.074*k); q.tube(a+(b-a)*np.array([0,.1,.5,.9,1])[:,None],np.array([.004,.0085,.0095,.013,.007])*k,"Spine2",6,.42,np.array([0,1.,0])); O["Bone_Ribs"] = q
    q = Part(names); c = H["Hips"]; w = abs(H["LeftUpLeg"][0]); q.tube(c+(T["Hips"]-c)*np.array([-.45,-.25,.2,.6,.95])[:,None],R["Hips"]*np.array([.35,.80,1.,1.,.7]),"Hips",7,.75,np.array([0,1.,0]))
    for g in (1,-1):                                        # pelvis: two wings and a ring in front
        q.ball(c+[g*w*.58,.004,.016*k],np.array([.045,.015,.054])*k,"Hips",9,6,np.array([[np.cos(.45),g*-np.sin(.45),0],[g*np.sin(.45),np.cos(.45),0],[0,0,1]])@np.array([[1,0,g*-.30],[0,1,0],[g*.30,0,1]])); j_ = H[("Left" if g > 0 else "Right")+"UpLeg"]; P = [j_+[-g*.004,-.004,.004],c+[g*w*.62,-.034*k,-.052*k],c+[g*w*.28,-.046*k,-.058*k],c+[g*.002,-.048*k,-.054*k]]; q.tube(P,[.010*k,.0085*k,.0075*k,.0070*k],"Hips",6); q.ball(j_+[-g*.006*k,0,.006*k],.0225*k,"Hips",8,5); q.tube([j_+[-g*.004,.002,.010*k],c+[g*w*.72,.004,-.012*k]],[.013*k,.015*k],"Hips",6)
    O["Bone_Pelvis"] = q
    for s_, L in (("L","Left"),("R","Right")):
        g = 1 if L == "Left" else -1; q = Part(names); a, e, d = H[L+"Arm"], H[L+"ForeArm"], H[L+"Hand"]; q.shaft(H[L+"Shoulder"],T[L+"Shoulder"],R["Shoulder"],L+"Shoulder",(1.25,1.35),6); p = a+[-g*.040*k,0,-.045*k]; p[1] = p[1]+min(S.out(p,(0,1,0))-.0095,.075*k)
        q.ball(p,np.array([.030,.0060,.046])*k,L+"Shoulder",8,5); q.shaft(a,e,R["Arm"],L+"Arm"); q.shaft(e,d,R["ForeArm"],L+"ForeArm",(1.55,1.35)); O["Bone_Arm_"+s_] = q
        q = Part(names)
        for f in ("Thumb","Index","Middle","Ring","Pinky"):
            t = .92 if f == "Pinky" else 1.
            if f != "Thumb": o = d+(H[f"{L}Hand{f}1"]-d)*.20; q.shaft(o,H[f"{L}Hand{f}1"],.0036*k*t,L+"Hand",(1.25,1.35),5)
            for i in (1,2,3): n = f"{L}Hand{f}{i}"; q.tube(H[n]+(T[n]-H[n])*np.array([.04,.14,.5,.86,.97])[:,None],np.array([.0022,.0043,.0032,.0038,.0020])*k*t*(1-.10*(i-1)),n,5)
        for x, y in ((-.010,0),(.010,0)): q.ball(d+unit(np.cross(unit(T[L+"Hand"]-d),(0,0,1.)))*x*k+unit(T[L+"Hand"]-d)*.004,np.array([.0085,.0070,.0070])*k,L+"Hand",6,4)
        O["Bone_Hand_"+s_] = q; q = Part(names); a, e, d = H[L+"UpLeg"], H[L+"Leg"], H[L+"Foot"]; q.shaft(a,e,R["UpLeg"],L+"UpLeg",(1.40,1.45),8); q.shaft(e,d,R["Leg"],L+"Leg",(1.55,1.25),8); kn = e.copy(); kn[1] -= min(S.out(e,(0,-1,0))-.010,.040*k); q.ball(kn,np.array([.015,.0065,.017])*k,L+"UpLeg",7,4); O["Bone_Leg_"+s_] = q
        q = Part(names); f, t = H[L+"Foot"], T[L+"Foot"]; q.shaft(f,t,R["Foot"],L+"Foot",(1.25,1.2),6); hl = f+[0,min(S.out(f+[0,0,-.030*k],(0,1,0))-.016,.040*k),0]; hl[2] = max(f[2]-.046*k,.020); q.ball(hl,np.array([.0135,.018,.0145])*k,L+"Foot",7,5); q.tube([f+[0,.002,-.004*k],(f+hl)/2,hl],[.0085*k,.0095*k,.0105*k],L+"Foot",6)
        for i in range(5): x = (i-2)*.0145*k; o = t+[x,.0,0]; u = T[L+"ToeBase"]-t; q.tube([o,o+u*.30,o+u*.62,o+u*(.95-.10*abs(i-1.5))],np.array([.0034,.0048,.0040,.0026])*k,L+"ToeBase",5)
        O["Bone_Foot_"+s_] = q
    dark = lambda q, t: np.any([(t[:,0] >= a)&(t[:,0] < b) for a, b in q.dark],0) if q.dark else np.zeros(len(t),bool)
    out = []
    for n, q in O.items():                                  # nothing may come closer to the skin than 2 mm
        v, t, b = q.done(); from scipy.spatial import cKDTree
        if not hasattr(build,"key") or build.key is not S: build.key = S; nv = np.zeros_like(S.v); [np.add.at(nv,S.t[:,c_],S.n) for c_ in range(3)]; _, w1, w2 = np.unique(np.round(S.v,6),axis=0,return_index=True,return_inverse=True); g = np.zeros((len(w1),3)); np.add.at(g,w2.reshape(-1),nv); build.kd = cKDTree(S.v[w1]); build.nn = g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); build.vv = S.v[w1]
        moved = 0
        for _ in range(12):
            _, i = build.kd.query(v); m = build.nn[i]; dist = ((v-build.vv[i])*m).sum(1); bad = dist > -.0022
            if not bad.any(): break
            v[bad] -= m[bad]*(dist[bad]+.0030)[:,None]; moved = max(moved,int(bad.sum()))
        a, e, c_ = (v[t[:,x]] for x in range(3)); fn = np.cross(e-a,c_-a); vn = np.zeros_like(v); [np.add.at(vn,t[:,x],fn) for x in range(3)]; vn /= np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12); wi = np.zeros((len(v),4),np.int16); wi[:,0] = b; ww = np.zeros((len(v),4),np.float32); ww[:,0] = 1
        out.append(dict(v=v.astype(np.float32),t=t.astype(np.int32),n=vn.astype(np.float32),wi=wi,ww=ww,ink=np.ones(len(v),np.float32),uv=np.stack([np.full(len(t)*3,.5),np.where(dark(q,t),.25,.75).repeat(3)],1).astype(np.float32),tx=np.zeros(len(t),np.uint8),meta=dict(name=n,bone=True,tex="Bone",ol=.0009,smooth=True))); o = slice_ready.open_edges(v,t); _, i = build.kd.query(v); print(f"{n:14s} {len(t):5d} triangles, open edges {o}, pushed in {moved} points, closest to the skin {-(((v-build.vv[i])*build.nn[i]).sum(1)).max()*1000:.1f} mm"); assert not o, n
    return out
if __name__ == "__main__":
    import extras; D = np.load(sys.argv[1]); M = json.loads(bytes(D["meta"]).decode()); X = build(D,M); px = np.zeros((16,16,3),np.uint8); px[:8] = [int(CREAM[0][i:i+2],16) for i in (0,2,4)]; px[8:] = [int(CREAM[1][i:i+2],16) for i in (0,2,4)]; extras.store(sys.argv[1],X,lambda m: not m.get("bone"),{"T_Bone":px}); print("bones:",len(X),"parts,",sum(len(x["t"]) for x in X),"triangles")
