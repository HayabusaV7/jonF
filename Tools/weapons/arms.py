"""Jon's own arms, as the player sees them: a strong man's arms made from our base rig, with fingerless gloves, bracers and rolled sleeves. Every piece is its own closed, labeled mesh.
  python arms.py <out folder> <folder with the world textures> [shots]
Writes SK_Jon_Arms.fbx, Jon_Arms.npz for grip.py and film.py, and Jon_Arms.blend. Bones have the same names as on every character, without the body. Only the forearm hangs on the root instead of the upper arm, because the game stretches the upper arm."""
import bpy, bmesh, sys, os, json, math, random, numpy as np
from mathutils import Vector, Matrix
H_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H_,os.path.join(H_,"..","shared")]; import look as K, hands as HD; from look import Mesh, R
SIZE = 1.85/1.57                                              # he is 1.85 m tall
def base():
    """Both arms of the base body as one welded skin each, made longer and stronger. Returns bones and, per side, points, faces and weights by bone."""
    D = np.load(os.path.join(H_,"..","female","female_base.npz")); M = json.loads(bytes(D["meta"]).decode()); nm = [p["name"] for p in M["parts"]]; all_ = [b[0] for b in M["bones"]]; B = {b[0]:(np.array(b[2],float),np.array(b[3],float),b[1]) for b in M["bones"]}
    keep = [n for n in all_ if n.startswith("Right") and ("Arm" in n or "Hand" in n)]; at = B["RightArm"][0]; P = lambda p: (np.asarray(p,float)-at)*SIZE; bones = [["Root",None,[0,0,0],[0,.1,0]]]
    V, T, W = [], [], []
    for p in ("Arm_Upper_R_Flesh","Arm_Fore_R_Flesh","Hand_R_Flesh"):
        i = nm.index(p); v, t, wi, ww = P(D[f"{i}_v"]), D[f"{i}_t"], D[f"{i}_wi"], D[f"{i}_ww"]; w = np.zeros((len(v),len(all_))); np.add.at(w,(np.arange(len(v))[:,None],wi),ww); T.append(t+sum(map(len,V))); V.append(v); W.append(w)
    V, T, W = np.concatenate(V), np.concatenate(T), np.concatenate(W); _, first, inv = np.unique(np.round(V/2e-5).astype(int),axis=0,return_index=True,return_inverse=True); inv = inv.ravel(); V, W, T = V[first], W[first], inv[T]; T = T[(T[:,0] != T[:,1])&(T[:,1] != T[:,2])&(T[:,2] != T[:,0])]
    names = keep+["RightForeArmTwist1","RightForeArmTwist2"]; X = np.zeros((len(V),len(names)))
    for j, n in enumerate(all_): X[:,names.index(n) if n in names else names.index("RightArm")] += W[:,j]
    h = {n:P(B[n][0]) for n in keep}; tl = {n:P(B[n][1]) for n in keep}; e, w = h["RightForeArm"], h["RightHand"]; f = X[:,names.index("RightForeArm")].copy()
    for n, q in zip(("RightForeArm","RightForeArmTwist1","RightForeArmTwist2"),HD.weights((V-e)@(w-e)/((w-e)@(w-e)))): X[:,names.index(n)] = f*q
    # stronger: every point moves away from the middle of its bone. The forearm bulges below the elbow, the fingers get thick
    def fat(n, p):
        a, b = (h["RightForeArm"],h["RightHand"]) if "ForeArm" in n else (h[n],tl[n]); d = b-a; t = np.clip((p-a)@d/(d@d),0,1); q = a+t[:,None]*d
        k = 1.24+.22*np.exp(-((t-.45)/.28)**2) if n == "RightArm" else 1.17+.27*np.exp(-((t-.24)/.20)**2) if "ForeArm" in n else np.full(len(t),1.10) if n == "RightHand" else np.full(len(t),1.17 if "Thumb" in n else 1.15); return q+(p-q)*k[:,None]
    s = X.sum(1,keepdims=True); X /= s; V = sum(X[:,[j]]*fat(n,V) for j, n in enumerate(names))
    sides = {}
    for S, m in (("Right",1),("Left",-1)):
        c = np.array([m,1,1.]); nn = [n.replace("Right",S) for n in names]; sides[S] = (V*c,T if m > 0 else T[:,::-1],X,nn)
        for n in keep: bones.append([n.replace("Right",S),"Root" if n in ("RightArm","RightForeArm") else B[n][2].replace("Right",S),(h[n]*c).tolist(),(tl[n]*c).tolist()])
        for k, (a, b) in enumerate(((.40,.60),(.70,.90))): bones.append([f"{S}ForeArmTwist{k+1}",S+"ForeArm",((e+(w-e)*a)*c).tolist(),((e+(w-e)*b)*c).tolist()])
    return bones, sides
def normals(V, T): F = np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); N = np.zeros_like(V); [np.add.at(N,T[:,k],F) for k in range(3)]; return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def smooth(V, T, keep, n=2, k=.5):
    """Evens out points so leather does not show every dent of the skin. keep: which points stay."""
    E = np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); E = np.concatenate([E,E[:,::-1]]); V = V.copy()
    for _ in range(n): s = np.zeros_like(V); c = np.zeros(len(V)); np.add.at(s,E[:,0],V[E[:,1]]); np.add.at(c,E[:,0],1); V = np.where(keep[:,None],V,V+(s/np.maximum(c,1)[:,None]-V)*k)
    return V
def cut(V, T, W, *lines):
    """Cuts the faces along lines, so a hem runs clean instead of from corner to corner. lines: (a number per point, where to cut). Returns points, faces, weights and the numbers."""
    Q = [np.asarray(a,float).copy() for a, _ in lines]
    for n, (_, at) in enumerate(lines):
        d = Q[n]-at; near = np.abs(d) < 1e-9; d[near] = 1e-9; new = {}; F = []; V, W = list(V), list(W); q = [list(x) for x in Q]; d = list(d)
        def mid(a, b):
            k = (min(a,b),max(a,b))
            if k not in new:
                a, b = k; f = d[a]/(d[a]-d[b]); new[k] = len(V); V.append(V[a]+(V[b]-V[a])*f); W.append(W[a]+(W[b]-W[a])*f); [x.append(x[a]+(x[b]-x[a])*f) for x in q]; q[n][-1] = at; d.append(0.)
            return new[k]
        for t in np.asarray(T).tolist():
            s = [d[i] > 0 for i in t]
            if all(s) or not any(s): F.append(t); continue
            k = next(k for k in range(3) if s[k] != s[k-1] and s[k] != s[(k+1)%3]); a, b, c = t[k], t[(k+1)%3], t[(k+2)%3]; x, y = mid(a,b), mid(a,c); F += [[a,x,y],[x,b,c],[x,c,y]]
        V, W, T, Q = np.array(V), np.array(W), np.array(F), [np.array(x) for x in q]
    return V, T, W, Q
def boxuv(V, N, s=1.6): a = np.abs(N).argmax(1); ix = np.array([(1,2),(0,2),(0,1)])[a]; return np.stack([V[np.arange(len(V)),ix[:,0]],V[np.arange(len(V)),ix[:,1]]],1)*s
class Piece:
    def __init__(s, name, mat): s.name, s.mat, s.V, s.F, s.U, s.C, s.S, s.W = name, mat, [], [], [], [], [], []
    def add(s, V, F, U, C, S, W): b = len(s.V); s.V += [tuple(v) for v in V]; s.F += [tuple(int(i)+b for i in f) for f in F]; s.U += U; s.C += C; s.S += S; s.W += list(W)
def within(T, a, lo=-9., hi=9.): return ((a >= lo-1e-7)&(a <= hi+1e-7))[T].all(1)
def shell(pc, V, T, W, faces, out, thick, tint=.5, rim=.8, rnd=random.Random(1), wave=None, even=2):
    """A closed piece of clothing over some of the skin's faces. out: how far its outside lies from the skin, a number or one per point."""
    T = T[faces]; N = normals(V,T); E = np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); key = {tuple(e) for e in E.tolist()}; B = [e for e in E.tolist() if (e[1],e[0]) not in key]; rims = {i for e in B for i in e}; used = np.unique(T); ren = {int(v):i for i, v in enumerate(used)}; o = np.broadcast_to(np.asarray(out,float),len(V)).copy()
    if wave is not None: o = o+wave
    edge = np.zeros(len(V),bool); edge[list(rims)] = True; O = smooth(V+N*o[:,None],T,edge,even); I = O-N*thick; n = len(used); P = np.concatenate([O[used],I[used]]); F = [[ren[i] for i in t] for t in T.tolist()]; F2 = [[ren[i]+n for i in t[::-1]] for t in T.tolist()]; Q = [[ren[b],ren[a],ren[a]+n,ren[b]+n] for a, b in B]
    FF = F+F2+Q; uv = boxuv(np.concatenate([V[used],V[used]]),np.concatenate([N[used],N[used]])); U, C = [], []
    for k, f in enumerate(FF):
        q = k >= 2*len(F); t = tint+.10*rnd.uniform(-1,1)*(k < len(F))
        for i in f: src = int(used[i%n]); U.append(tuple(uv[i])); C.append((t,rim if q else (.35 if src in rims and i < n else 0.),.55 if i >= n else 1.,1.))
    pc.add(P,FF,U,C,[k < 2*len(F) for k in range(len(FF))],np.concatenate([W[used],W[used]])); return O, N, B
def solid(pc, M, V, W, rigid=None):
    """A hard bit from the kit: it takes the weights of the skin closest to its middle, so it never bends."""
    P = np.array(M.V); w = W[np.linalg.norm(V-P.mean(0),axis=1).argmin()] if rigid is None else rigid; pc.add(M.V,M.F,M.U,M.C,M.S,[w]*len(P))
def main():
    out, tex = [os.path.abspath(a) for a in sys.argv[1:3]]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bones, sides = base(); PC = []; rnd = random.Random(5); h = {b[0]:np.array(b[2]) for b in bones}; t_ = {b[0]:np.array(b[3]) for b in bones}
    for S, (V, T, W, nn) in sides.items():
        L = S[0]; ix = {n[len(S):]:i for i, n in enumerate(nn)}; e, w = h[S+"ForeArm"], h[S+"Hand"]; d = w-e; t = (V-e)@d/(d@d); a = h[S+"Arm"]; ua = (V-a)@(e-a)/((e-a)@(e-a)); fc = lambda m: m[T].all(1); arm = W[:,ix["Arm"]]; hand = 1-arm-W[:,ix["ForeArm"]]-W[:,ix["ForeArmTwist1"]]-W[:,ix["ForeArmTwist2"]]
        far = sum(W[:,ix[f"Hand{f}{k}"]] for f in ("Index","Middle","Ring","Pinky") for k in (2,3))+W[:,ix["HandThumb3"]]
        N = normals(V,T); p = Piece(f"Jon_Arm_{L}_Flesh","Skin"); uv = boxuv(V,N,1.2); nail = np.zeros(len(V))
        E = np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); key = {tuple(x) for x in E.tolist()}; B = [x for x in E.tolist() if (x[1],x[0]) not in key]; top = V[[i for x in B for i in x]].mean(0); VV = np.concatenate([V,[top]]); cap = [[b,a_,len(V)] for a_, b in B]; FF = T.tolist()+cap; C = []; U = []      # the open end at the shoulder is closed
        bone = np.maximum(0,1-np.abs(t-1)/.05)*0
        for f in FF:
            for i in f: j = min(i,len(V)-1); C.append((.50+.12*(far[j] > .5)-.10*(W[j,ix["Arm"]] > .9),0.,1.,1.)); U.append(tuple(uv[j]))
        p.add(VV,FF,U,C,[True]*len(FF),np.concatenate([W,[W[np.linalg.norm(V-top,axis=1).argmin()]]])); PC.append(p)
        # glove: leather over the palm, open at the fingers, with a cuff that the bracer covers
        g = (far < .42)&((hand > .5)|(t > .86)); p = Piece(f"Jon_Glove_{L}","Glove"); V2, T2, W2, (f2, t2) = cut(V,T,W,(far,.42),(t,.84)); shell(p,V2,T2,W2,within(T2,f2,hi=.42)&within(T2,t2,lo=.84),.0026,.0020,.42,.7,rnd,even=1); PC.append(p)
        # knuckles and back of the hand
        pl = Piece(f"Jon_Knuckles_{L}","Dark_Steel"); Hn = HD.Hand({b[0]:i for i, b in enumerate(bones)},np.array([b[2] for b in bones]),np.array([b[3] for b in bones]),S); al, pa, th = Hn.along, Hn.palm, Hn.thumb
        for f, sz in (("Index",1.),("Middle",1.06),("Ring",1.),("Pinky",.86)):
            k = h[S+f"Hand{f}1"]; r = k-pa*.05; q = V[g]; hit = q[((np.linalg.norm(np.cross(q-k,-pa),axis=1)) < .006)&((q-k)@-pa > 0)]; up = max(((hit-k)@-pa).max() if len(hit) else .012,.008); M = Mesh(7); m = Matrix(np.stack([al,np.cross(-pa,al),-pa],1).tolist()); c = k-pa*(up+.0042)-al*.002
            bm = bmesh.new(); bmesh.ops.create_cube(bm,size=1.)
            for v in bm.verts: z = v.co.z > 0; v.co = Vector((v.co.x*.0200*sz*(.62 if z else 1),v.co.y*.0168*sz*(.58 if z else 1),v.co.z*.0062))
            M.take(bm,c,m,(),.6,1.); M.C = [(.62,.55 if i%3 == 0 else .15,1,1) for i in range(len(M.C))]; solid(pl,M,V,W,W[np.linalg.norm(V-k,axis=1).argmin()]*0+np.eye(W.shape[1])[ix["Hand"]])
        PC.append(pl)
        # bracer: thick leather, higher at the outside, with three steel splints and two straps
        br = (t > .30)&(t < .905); p = Piece(f"Jon_Bracer_{L}","Bracer"); V2, T2, W2, (t2, _) = cut(V,T,W,(t,.30),(t,.915)); O, Nb, _ = shell(p,V2,T2,W2,within(T2,t2,.30,.915),.0072,.0036,.5,.9,rnd,even=4); O = O[:len(V)]; PC.append(p); sp = Piece(f"Jon_Splints_{L}","Dark_Steel"); st = Piece(f"Jon_Straps_{L}","Glove"); bk = Piece(f"Jon_Buckles_{L}","Brass"); ax = d/np.linalg.norm(d); back = -pa-ax*(-pa@ax); back /= np.linalg.norm(back); side = np.cross(ax,back)
        def skin_at(tt, ang, lift):
            """A point over the bracer: tt along the forearm, ang degrees around it from the back of the hand."""
            r = back*math.cos(math.radians(ang))+side*math.sin(math.radians(ang)); c = e+d*tt; q = O[br]-c; z = np.abs(q@ax) < .010; q = q[z]; rr = np.linalg.norm(q-np.outer(q@ax,ax),axis=1); co = (q@r)/np.maximum(rr,1e-9); i = np.argsort(-co)[:5]; return c+r*(rr[i].max()+lift), r
        for ang, a0, a1 in ((0,.37,.87),(33,.43,.83),(-33,.43,.83)):
            n = 7; VV, FF = [], []
            for i in range(n):
                tt = a0+(a1-a0)*i/(n-1); c, r = skin_at(tt,ang,.0006); s_ = np.cross(ax,r); wd = (.0078 if ang == 0 else .0062)*(.55 if i in (0,n-1) else 1); VV += [c+s_*wd-r*.002,c+s_*wd*.72+r*.0030,c-s_*wd*.72+r*.0030,c-s_*wd-r*.002]
            for i in range(n-1):
                for k in range(4): x, y = i*4+k, i*4+(k+1)%4; FF.append((x,y,y+4,x+4))
            FF += [(3,2,1,0),tuple(n*4-4+k for k in range(4))]
            vol = sum(np.dot(VV[f[0]],np.cross(VV[f[k]],VV[f[k+1]])) for f in FF for k in range(1,len(f)-1)); FF = FF if vol > 0 else [f[::-1] for f in FF]; near = [np.linalg.norm(V-q,axis=1).argmin() for q in VV]; sp.add(VV,FF,[(VV[i]@ax*3,VV[i]@side*3) for f in FF for i in f],[(.55,.55 if i%4 in (1,2) else .1,1,1) for f in FF for i in f],[False]*len(FF),W[near])
        for tt in (.44,.79):
            n = 20; VV = []
            for i in range(n):
                for q, lift in ((-.0062,-.001),(-.0055,.0034),(.0055,.0034),(.0062,-.001)): c, r = skin_at(tt,360*i/n,lift+.0016); VV.append(c+ax*q)
            FF = [(i*4+k,i*4+(k+1)%4,(i+1)%n*4+(k+1)%4,(i+1)%n*4+k) for i in range(n) for k in range(4)]; vol = sum(np.dot(VV[f[0]]-e,np.cross(VV[f[k]]-e,VV[f[k+1]]-e)) for f in FF for k in range(1,len(f)-1)); FF = FF if vol > 0 else [f[::-1] for f in FF]; near = [np.linalg.norm(V-q,axis=1).argmin() for q in VV]; st.add(VV,FF,[(i//4*.03,i%4*.01) for f in FF for i in f],[(.6,.5 if i%4 in (1,2) else 0,1,1) for f in FF for i in f],[False]*len(FF),W[near])
            M = Mesh(9); c, r = skin_at(tt,-62,.0062); m = Matrix(np.stack([ax,np.cross(r,ax),r],1).tolist()); M.rod([tuple(m@Vector(q)) for q in ((-.0085,-.0065,0),(.0085,-.0065,0),(.0085,.0065,0),(-.0085,.0065,0))],.0015,6,loop=True,smooth=False,tint=.7); M.rod([tuple(m@Vector(q)) for q in ((0,-.0065,.0004),(0,.0075,.0012))],.0011,5,smooth=False); M.move(0,c); solid(bk,M,V,W)
        PC += [sp,st,bk]
        # sleeve: rolled up over the elbow, with folds
        ang = np.arctan2((V-a)@side,(V-a)@back); al_ = (V-a)@(e-a)/np.linalg.norm(e-a); folds = lambda al_, ang: .0015*np.sin(al_*80+1.6*np.sin(ang*2)+.8)+.0008*np.sin(al_*140+ang*3)
        V2, T2, W2, (t2, u2) = cut(V,T,W,(t,.10),(ua,.02)); g2 = np.arctan2((V2-a)@side,(V2-a)@back); p = Piece(f"Jon_Sleeve_{L}","Sleeve"); shell(p,V2,T2,W2,within(T2,t2,hi=.10)&within(T2,u2,lo=.02),.0115,.0026,.5,.5,rnd,wave=folds((V2-a)@(e-a)/np.linalg.norm(e-a),g2),even=5); PC.append(p)
        for k, (lo, hi, lift) in enumerate(((-.02,.072,.0152),(.045,.128,.0128))): V2, T2, W2, (t2, _) = cut(V,T,W,(t,lo),(t,hi)); g2 = np.arctan2((V2-e)@side,(V2-e)@back); p = Piece(f"Jon_Cuff_{L}_{k+1}","Sleeve"); x = np.clip((t2-lo)/(hi-lo),0,1); shell(p,V2,T2,W2,within(T2,t2,lo,hi)&(W2[:,ix["Arm"]] < .97)[T2].all(1) if lo > 0 else within(T2,t2,lo,hi),lift+.0045*np.sin(x*np.pi),.0040,.66+.1*k,.6,rnd,wave=.0010*np.sin(g2*5+k),even=3); PC.append(p)
    # ---------------------------------------------------------------- Blender: rig, parts, files
    names = [b[0] for b in bones]; ad = bpy.data.armatures.new("SK_Jon_Arms_Rig"); rig = bpy.data.objects.new("SK_Jon_Arms_Rig",ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    for n, par, a, b in bones:
        q = ad.edit_bones.new(n); q.head, q.tail = a, b
        if par: q.parent = ad.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT"); obs = []; store = {}; parts = []; half = len(PC)//2
    for i, p in enumerate(PC):
        S = "Right" if i < half else "Left"; nn = sides[S][3]; me = bpy.data.meshes.new("SM_"+p.name); me.from_pydata(p.V,[],p.F); u = me.uv_layers.new(name="UV0"); u.data.foreach_set("uv",np.array(p.U,np.float32).ravel()); c = me.color_attributes.new("Col","BYTE_COLOR","CORNER"); c.data.foreach_set("color_srgb",np.array(p.C,np.float32).ravel()); me.polygons.foreach_set("use_smooth",p.S); me.update()
        if any(p.S): me.set_sharp_from_angle(angle=math.radians(50))
        o = K.obj("SM_"+p.name,me,p.mat,tex); o.parent = rig; md = o.modifiers.new("Armature","ARMATURE"); md.object = rig; W = np.array(p.W); op = K.closed(me); print(f"{p.name:18} {len(me.polygons):5} faces, open edges {op}"); obs.append(o)
        for j, n in enumerate(nn):
            r = np.flatnonzero(W[:,j] > .004)
            if len(r):
                vg = o.vertex_groups.new(name=n)
                for k in r: vg.add([int(k)],float(W[k,j]),"REPLACE")
        full = np.zeros((len(W),len(names)),np.float32); full[:,[names.index(n) for n in nn]] = W; store[f"{i}_v"] = np.array(p.V); store[f"{i}_w"] = full; parts.append([p.name,p.mat])
    store["meta"] = np.frombuffer(json.dumps(dict(bones=bones,parts=parts)).encode(),np.uint8); np.savez_compressed(os.path.join(out,"Jon_Arms.npz"),**store); json.dump(dict(parts={"SM_"+a:b for a, b in parts},slots=[o["material"] for o in obs]),open(os.path.join(out,"Jon_Arms.json"),"w"),indent=1)
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs+[rig]]; bpy.context.view_layer.objects.active = rig; os.makedirs(os.path.join(out,"fbx"),exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out,"fbx","SK_Jon_Arms.fbx"),use_selection=True,object_types={"ARMATURE","MESH"},add_leaf_bones=False,bake_anim=False,mesh_smooth_type="OFF",colors_type="SRGB",use_tspace=False,primary_bone_axis="Y",secondary_bone_axis="X",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE"); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"Jon_Arms.blend"),check_existing=False)
    if "shots" in sys.argv:
        cam = K.stage(sc,32,(900,900)); m = (h["RightForeArm"]+h["RightHand"])/2; [setattr(o,"location",Vector(o.location)+Vector(m)) for o in sc.objects if o.type == "LIGHT"]; w = h["RightHand"]
        K.shot(sc,cam,m+np.array([-.50,.25,.15]),m,os.path.join(out,"arm_a.png"),50); K.shot(sc,cam,m+np.array([.30,-.45,.1]),m,os.path.join(out,"arm_b.png"),50); K.shot(sc,cam,w+np.array([-.30,.10,.05]),w+np.array([-.03,0,-.03]),os.path.join(out,"arm_c.png"),50)
if __name__ == "__main__": main()
