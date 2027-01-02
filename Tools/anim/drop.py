"""Turns animations from other programs into clips that fit our characters. Reads Animations/Drop, writes Animations/Ready. How to use it: Animations/README.md
blender --background --python Tools/anim/drop.py             or, where the bpy module is installed: python Tools/anim/drop.py
  -- [name] [who=smith,scout] [again]       name: only files with this in their name.  again: also files that were done before
How it works: for every bone it takes how far it has turned since the rest pose of that file, in the room, and turns ours by the same. A file in a T-pose and our hanging arms are first brought together limb by limb.
So it does not matter how long the bones are, which way their axes point, or whether a file has more or fewer of them. To teach it other bone names, add them to NAMES."""
import os, sys, re, json, math, time, hashlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE,os.path.join(HERE,"..","unreal"),os.path.join(HERE,"..","mouse")]
import bpy, rig, acts, export_clips as EX
from rig import Actor, unit, arc, R, Z
ROOT = os.environ.get("JONF_ANIM") or os.path.join(HERE,"..","..","Animations"); DROP, READY = os.path.join(ROOT,"Drop"), os.path.join(ROOT,"Ready"); NPCS = ("brawler","smith","scout","singer","seer"); KINDS = (".fbx",".bvh",".glb",".gltf")
PLAYER = "brawler"                                        # Jon F has no body of his own yet, so the player's clips are made on this skeleton. Change it once he has one, then run with "again"
# ------------------------------------------------------------------ whose bone is this
NAMES = {  # our bone: other names for it, without left and right, in small letters, no signs
 "Hips":"hips hip pelvis cog root.hips","Spine":"spine spine0 spine01 spine1a abdomen lowerback waist spinelower","Spine1":"spine1 spine02 chest midspine spinemiddle","Spine2":"spine2 spine03 upperchest chestupper spineupper torso","Neck":"neck neck01 neck1 necklower","Head":"head",
 "Shoulder":"shoulder clavicle collar collarbone","Arm":"arm upperarm uparm shoulderjoint shldr","ForeArm":"forearm lowerarm elbow lowarm","Hand":"hand wrist",
 "UpLeg":"upleg thigh upperleg legupper","Leg":"leg calf shin lowerleg knee lowleg","Foot":"foot ankle","ToeBase":"toebase toe toes ball"}
LOOK = {n:k for k, v in NAMES.items() for n in v.split()}; FINGER = {"thumb":"Thumb","index":"Index","middle":"Middle","mid":"Middle","ring":"Ring","pinky":"Pinky","little":"Pinky"}
def whose(name):
    """"mixamorig:LeftForeArm", "lowerarm_l", "J_Bip_L_LowerArm", "DEF-forearm.L", "Bip01 L Forearm" -> LeftForeArm. None if it is not one of ours."""
    n = re.split(r"[:|]",name)[-1]; n = re.sub(r"^(mixamorig\d*|DEF-|ORG-|J_Bip_|J_Sec_|CC_Base_|Bip0*\d*|ValveBiped_|Character\d*_|b_|bn_|jnt_)[ _.-]?","",n,flags=re.I); n = re.sub(r"^(Bip\d+|C)[ _.]","",n); side = ""
    for pat, s in ((r"left","Left"),(r"right","Right")):
        if re.search(pat,n,re.I): side = s; n = re.sub(pat,"",n,flags=re.I)
    if not side:
        m = re.search(r"(^|[ _.-])([lLrR])($|[ _.-])",n) or re.match(r"()([lr])(?=[A-Z])()",n)
        if m: side = "Left" if m.group(2) in "lL" else "Right"; n = n[:m.start(2)]+" "+n[m.end(2):]
    k = re.sub(r"[^a-z0-9]","",n.lower())
    if re.search(r"twist|roll|ik|pole|ctrl|end$|nub|metacarpal|corrective|weapon|attach",k): return None
    for f, o in FINGER.items():
        if f in k and side and "toe" not in k: d = re.search(r"(\d+)",k); j = int(d.group(1)) if d else {"proximal":1,"intermediate":2,"distal":3}.get(next((q for q in ("proximal","intermediate","distal") if q in k),""),0); return f"{side}Hand{o}{j}" if 1 <= j <= 3 else None
    o = LOOK.get(k) or LOOK.get(re.sub(r"0*(\d)$",r"\1",k)) or LOOK.get(re.sub(r"\d+$","",k) if side else k)
    return None if not o else (side+o if o in ("Shoulder","Arm","ForeArm","Hand","UpLeg","Leg","Foot","ToeBase") and side else None if o in ("Shoulder","Arm","ForeArm","Hand","UpLeg","Leg","Foot","ToeBase") else o)
def match(arm):
    """Our bone -> theirs. Spines are shared out by order, because every program has another number of them."""
    B = arm.data.bones; M = {}
    for b in B:
        o = whose(b.name)
        if o and o not in M: M[o] = b.name
    if "Hips" not in M and "LeftUpLeg" in M: M["Hips"] = B[M["LeftUpLeg"]].parent.name
    top = B[M["Neck"]] if "Neck" in M else B[M["Head"]] if "Head" in M else None; ch = []
    while top and top.parent and top.parent.name != M.get("Hips"): top = top.parent; ch.append(top.name)
    if ch:
        ch = ch[::-1]; ch = [c for c in ch if c not in (M.get("Neck"),)]
        for k, u in (("Spine",0.),("Spine1",.5),("Spine2",1.)): M[k] = ch[int(round(u*(len(ch)-1)))]
    return M
# ------------------------------------------------------------------ reading a file
def load(path):
    """All skeletons in a file with their movements: [(armature, action or None)]."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; e = os.path.splitext(path)[1].lower()
    if e == ".fbx": bpy.ops.import_scene.fbx(filepath=path,automatic_bone_orientation=False,ignore_leaf_bones=True)
    elif e == ".bvh": bpy.ops.import_anim.bvh(filepath=path,update_scene_fps=True,update_scene_duration=True)
    else: bpy.ops.import_scene.gltf(filepath=path)
    return sc, [o for o in sorted(sc.objects,key=lambda o: o.name) if o.type == "ARMATURE"]
def moves(arm):
    """The movements in a file. Most have one. A .glb can hold many."""
    a = arm.animation_data; t = [q.strips[0].action for q in a.nla_tracks if q.strips and q.strips[0].action] if a else []
    for q in (a.nla_tracks if a else []): q.mute = True
    return t if len(t) > 1 else [a.action if a and a.action else t[0] if t else None]
class Source:
    """One skeleton of a file, seen with our axes: left is +X, front is -Y, up is +Z."""
    def __init__(s, sc, arm, action=None):
        if action: arm.animation_data.action = action; arm.animation_data.action_slot = (list(arm.animation_data.action_suitable_slots) or [None])[0] if hasattr(arm.animation_data,"action_suitable_slots") else None
        s.sc, s.arm = sc, arm; s.M = match(arm); need = [k for k in ("Hips","LeftUpLeg","RightUpLeg","LeftLeg","RightLeg","LeftArm","RightArm","LeftForeArm","RightForeArm") if k not in s.M]
        if need: raise ValueError("these bones were not found: "+", ".join(need)+". Its bones are called: "+", ".join(b.name for b in arm.data.bones)[:600])
        act = arm.animation_data and arm.animation_data.action
        if not act: raise ValueError("there is a skeleton but no movement in it")
        s.f0, s.f1 = (float(x) for x in act.frame_range); s.fps = sc.render.fps/sc.render.fps_base; s.n = max(1,round((s.f1-s.f0)/s.fps*30)); W = np.array(arm.matrix_world); s.size = np.linalg.norm(W[:3,:3],axis=0).mean()
        rest = {k:(W@np.array(arm.data.bones[b].matrix_local)) for k, b in s.M.items()}; s.head = {k:m[:3,3] for k, m in rest.items()}; s.rot0 = {k:s.pure(m) for k, m in rest.items()}; s.tail = {k:(W@np.array([*arm.data.bones[b].tail_local,1]))[:3] for k, b in s.M.items()}
        up = unit(s.head.get("Head",s.head.get("Neck",s.head["Spine2"]))-(s.head["LeftUpLeg"]+s.head["RightUpLeg"])/2); ax = np.eye(3)[np.abs(up).argmax()]; up = ax*np.sign(up@ax) if abs(up@ax) > .9 else up; left = s.head["LeftUpLeg"]-s.head["RightUpLeg"]; left = unit(left-up*(left@up)); s.A = np.stack([left,np.cross(up,left),up])      # room of the file -> ours
        s.P0 = {k:s.A@v for k, v in s.head.items()}; s.T0 = {k:s.A@v for k, v in s.tail.items()}; foot = [s.P0[k][2] for k in ("LeftFoot","RightFoot","LeftToeBase","RightToeBase") if k in s.P0] or [s.P0["LeftLeg"][2]]; s.hip = s.P0["LeftUpLeg"][2]-min(foot)
    @staticmethod
    def pure(m): u, _, v = np.linalg.svd(np.asarray(m)[:3,:3]); return u@v
    def dir0(s, k):
        """Which way a limb points at rest: to the next joint if there is one."""
        S = k[:4] if k.startswith("Left") else k[:5] if k.startswith("Right") else ""; o = k[len(S):]; nx = {"Shoulder":"Arm","Arm":"ForeArm","ForeArm":"Hand","Hand":"HandMiddle1","UpLeg":"Leg","Leg":"Foot","Foot":"ToeBase"}.get(o) or (o[:-1]+str(int(o[-1])+1) if o[-1] in "12" else ""); return unit((s.P0[S+nx] if S+nx in s.P0 else s.T0[k])-s.P0[k])
    def at(s, i):
        """Picture i at 30 per second: turn of every bone since rest, and the place of the hips, both in our axes."""
        f = s.f0+min(i*s.fps/30,s.f1-s.f0); s.sc.frame_set(int(f),subframe=f-int(f)); W = np.array(s.arm.matrix_world); o = {}
        for k, b in s.M.items(): m = W@np.array(s.arm.pose.bones[b].matrix); o[k] = s.A@s.pure(m)@s.rot0[k].T@s.A.T; h = m[:3,3] if k == "Hips" else None; s.h = s.A@h if h is not None else s.h
        return o,s.h
# ------------------------------------------------------------------ onto our skeleton
def fit(A, S):
    """Turns [pictures] of every bone of A, places of the hips in meters, both still where the file had them in the room."""
    ix, H, T = A.ix, A.H, A.T; Q = {}; k_ = (H[ix["LeftUpLeg"]][2]-.02*A.K)/max(S.hip,1e-6)
    for i, n in enumerate(A.names):                         # Q: brings our rest pose to the rest pose of the file, limb by limb
        q = Q.get(A.par[i],np.eye(3)); d = None
        if n in S.M and n[:4] in ("Left","Righ"):
            c = [j for j in range(A.n) if A.par[j] == i and not A.names[j].startswith("Jiggle") and "Twist" not in A.names[j]]; t = next((H[j] for j in c if n.endswith("Hand") and "Middle1" in A.names[j]),H[c[0]] if c and not n.endswith("Hand") else T[i]); d = unit(t-H[i])
            if n.endswith(("Foot","ToeBase","Shoulder")): q = np.eye(3) if not n.endswith("Shoulder") else q; d = None
            elif n.endswith("Hand") and all(n+f in S.P0 for f in ("Index1","Pinky1")):                # the palm as well, where the file has fingers
                sg = 1 if n[0] == "L" else -1; pl = lambda P, h: np.cross(unit(P(n+"Middle1")-h) if n+"Middle1" in S.P0 else unit(P(n+"Index1")-h),P(n+"Pinky1")-P(n+"Index1"))*sg; a, b = pl(lambda k: H[ix[k]],H[i]), pl(lambda k: S.P0[k],S.P0[n]); q = rig.fr(S.dir0(n),b)@rig.fr(d,a).T; d = None
        Q[i] = q if d is None else arc(q@d,S.dir0(n))@q
    DD, hh = [], []
    for f in range(S.n+1):
        W, h = S.at(f); D = np.zeros((A.n,3,3))
        for i, n in enumerate(A.names):
            p = A.par[i]
            if n in W: D[i] = W[n]@Q[i]
            else: D[i] = D[p] if p >= 0 else np.eye(3)
        DD.append(D); hh.append((h-np.array([0,0,S.P0["LeftUpLeg"][2]-S.hip]))*k_)
    return np.array(DD),np.array(hh),k_
def yaw_of(D): v = D[0]@np.array([0,-1.,0]); return math.atan2(v[0],-v[1])
def finish(A, S, D, h, loop, inplace):
    """Puts the clip on the spot with her feet on the floor, adds helper bones, hair, ears and tail. Returns turns in the parents, hips, speed and start."""
    n = len(D); st = h[0].copy(); y0 = yaw_of(D[0]); B = R(Z,-y0); D = np.einsum("ij,nbjk->nbik",B,D); z0 = A.H[0][2]; h = (h-[st[0],st[1],0])@B.T; go = h[-1]-h[0]; sec = (n-1)/30; speed = 0.
    if inplace: u = np.arange(n)[:,None]/(n-1); speed = float(np.hypot(*go[:2])/sec); h = h-u*np.array([go[0],go[1],0])
    h = h+[0,0,0.]; A.spr = {}; p = acts.make(); low = []; F = []
    for f in range(-20,n):
        k = max(f,0); d = D[k].copy(); P = np.zeros((A.n,3))
        for i, q in enumerate(A.par): P[i] = h[k] if q < 0 else P[q]+d[q]@(A.H[i]-A.H[q])
        for c in ("Left","Right"):
            fa, w = A.ix[c+"ForeArm"], A.ix[c+"Hand"]; tw = A.hand[c].read(d[fa],d[w])[1]
            for j in (1,2): d[A.ix[f"{c}ForeArmTwist{j}"]] = A.hand[c].twist(d[fa],tw,j)
        A.D, A.P, A.time = d, P, k/30; A.springs(p,1/30)
        if f >= 0: F.append((A.D.copy(),A.P.copy())); low.append(min(A.low("Boot_L"),A.low("Boot_R")) if f%2 == 0 else 9)
    if inplace and speed < .1:                             # made to walk on the spot already: how fast she should go is how fast the foot on the floor slides back
        v = []
        for (_, a), (_, b) in zip(F,F[1:]):
            k = min((A.ix[c+"ToeBase"] for c in ("Left","Right")),key=lambda k: a[k][2]+b[k][2]); v.append((b[k][1]-a[k][1])*30)
        speed = max(float(np.median(v)),0.)
    spread(A,F); dz = -min(low); Q, L = zip(*(A.local(d,P+[0,0,dz]) for d, P in F)); Q, L = np.array(Q), np.array(L)
    if loop:                                               # the last pictures melt into the first, so it goes round without a jump
        m = min(8,n//4); from_ = [rig.SH.quats(q) for q in Q[-m:]]; a0 = rig.SH.quats(Q[0]); import life
        for j in range(m): u = (j+1)/m; u = u*u*(3-2*u); Q[n-m+j] = life.mats(life.slerp(from_[j],a0,u)); L[n-m+j] = L[n-m+j]*(1-u)+L[0]*u
    room = S.A.T; v = room@np.array([0,-1.,0]); at = room@np.array([st[0],st[1],0]); return Q,L,speed,[at[0],at[1],math.degrees(y0+math.atan2(v[0],-v[1]))]          # the start is told in the room of the file, so two people from one scene still stand right
def spread(A, F):
    """Our clothes are wider than most people in animation files. Where a hand would be inside her, that arm opens a little from the shoulder."""
    n = len(F)
    for S in ("Left","Right"):
        arm = [i for i, q in enumerate(A.names) if q.startswith(S) and ("Arm" in q or "Hand" in q)]; a = A.ix[S+"Arm"]; sg = 1 if S == "Left" else -1; parts = [i for i, q in enumerate(A.parts) if q.startswith((f"Hand_{S[0]}",f"Glove_{S[0]}_D0"))]; W = np.zeros(n); k = list(range(0,n,4)); rows = []
        for f in k:
            A.D, A.P = F[f][0].copy(),F[f][1].copy(); X, N, _ = A.shell(False); X, N = X[::2].astype(np.float32), N[::2]; ang = 0.
            for _ in range(5):
                V = np.concatenate([A.points(i)[::8] for i in parts]).astype(np.float32); d = ((V[:,None]-X[None])**2).sum(2); i = d.argmin(1); d = np.sqrt(d[np.arange(len(V)),i]); h = -((V-X[i])*N[i]).sum(1); h = np.where((d < .09)&(h > d*.6),h,0).max()
                if h < .003: break
                st = min(h/.5,.25); ang += st; q = R(A.D[A.ix["Spine2"]]@np.array([0,-1.,0]),sg*st); p0 = A.P[a].copy()
                for j in arm: A.D[j] = q@A.D[j]; A.P[j] = p0+q@(A.P[j]-p0)
            rows.append(min(ang,.9))
        W = np.interp(np.arange(n),k,rows)
        if W.max() < .01: continue
        W = np.array([W[max(0,f-3):f+4].max() for f in range(n)]); g = np.exp(-.5*(np.arange(-8,9)/3.5)**2); W = np.convolve(np.pad(W,8,"edge"),g/g.sum(),"valid")
        for f, (D, P) in enumerate(F):
            if W[f] > .002:
                q = R(D[A.ix["Spine2"]]@np.array([0,-1.,0]),sg*W[f]); p0 = P[a].copy()
                for j in arm: D[j] = q@D[j]; P[j] = p0+q@(P[j]-p0)
def pretty(f):
    """ "Kick High@loop.fbx" -> Kick_High and {loop}."""
    b = os.path.splitext(os.path.basename(f))[0]; b, *o = b.split("@"); b = "_".join(w[0].upper()+w[1:] for w in re.sub(r"[^A-Za-z0-9]+"," ",b).split()) or "Clip"; return b,{x.strip().lower() for x in o}
def picture(A, Q, L, out):
    """A strip of eight pictures to check the clip with the eye. Skipped where numba or Pillow are missing, as in Blender itself."""
    try: import preview as pv; from PIL import Image
    except Exception: return False
    I = Image.new("RGB",(8*210,300)); K = pv.Look(A); reach = max(1.9*A.K,np.abs(L[:,:2]).max()*1.6+1.2)
    for i in range(8): f = round(i*(len(Q)-1)/7); D, P = A.world(Q[f],L[f]); st = pv.Stage(pv.Cam((0,0,.85*A.K),-35,reach,(210,300))); K.draw(st,D,P); I.paste(st.done(),(i*210,0))
    I.save(out); return True
# ------------------------------------------------------------------ the folders
def main(argv):
    opt = dict(a.split("=",1) for a in argv if "=" in a); again = "again" in argv; only = [a for a in argv if "=" not in a and a != "again"]; who_ = opt.get("who"); who_ = who_.split(",") if who_ else NPCS; jobs = []; log = []; say = lambda *a: (log.append(" ".join(str(x) for x in a)),print("JonF",*a,flush=True))
    for d, actor in (("Actor1_NPC",1),("Actor2_Player",2)):
        os.makedirs(os.path.join(DROP,d),exist_ok=True); jobs += [(os.path.join(DROP,d,f),actor) for f in sorted(os.listdir(os.path.join(DROP,d))) if f.lower().endswith(KINDS)]
    jobs += [(os.path.join(DROP,f),0) for f in sorted(os.listdir(DROP)) if f.lower().endswith(KINDS)]                   # right in Drop: one file with both actors in it
    lst = os.path.join(READY,"Ready.json"); os.makedirs(READY,exist_ok=True); R_ = json.load(open(lst,encoding="utf-8")) if os.path.exists(lst) else {}; ok = bad = 0
    for path, actor in jobs:
        if only and not any(o.lower() in os.path.basename(path).lower() for o in only): continue
        name, tags = pretty(path); mark = hashlib.md5(open(path,"rb").read()).hexdigest(); auto = re.search(r"walk|run|jog|sprint|strafe",name,re.I) is not None; loop = "loop" in tags or (auto and "once" not in tags) or "idle" in name.lower(); inplace = ("inplace" in tags or auto) and "travel" not in tags
        for a in ((1,2) if actor == 0 else (actor,)):
            only1 = next((w for w in NPCS if name.lower().startswith(w+"_")),None) if a == 1 else None; cl = name[len(only1)+1:] if only1 else name
            for w in ([only1] if only1 else who_) if a == 1 else [PLAYER]:
                key = f"{'Player' if a == 2 else w.capitalize()}/{cl}"; old = [v for k, v in R_.items() if k == key or (k.startswith(key+"_") and v["source"] == os.path.basename(path))]
                if old and not again and all(v["mark"] == mark and v["tags"] == sorted(tags) and os.path.exists(os.path.join(READY,v["file"])) for v in old): continue
                try:
                    t0 = time.time(); n = 1; i = 0
                    while i < n:                           # one clip for every movement in the file
                        sc, arms = load(path); arms = [o for o in arms if "Hips" in match(o)] or arms
                        if not arms: raise ValueError("there is no skeleton in this file")
                        if actor == 0 and len(arms) < 2: raise ValueError("files right in Drop must hold both actors. Put this one into Actor1_NPC or Actor2_Player")
                        arm = arms[a-1] if actor == 0 else arms[0]; mv = moves(arm); n = len(mv); S = Source(sc,arm,mv[i]); part = pretty(mv[i].name.split("|")[-1])[0]; nm = cl if n == 1 else cl+"_"+part; i += 1; A = Actor(w); lo, ip = (loop,inplace) if n == 1 else (bool(re.search(r"walk|run|jog|idle|loop",part,re.I)),bool(re.search(r"walk|run|jog",part,re.I)))
                        D, h, _ = fit(A,S); Q, L, speed, start = finish(A,S,D,h,lo,ip); sub = "Actor1_NPC" if a == 1 else "Actor2_Player"; W = "Player" if a == 2 else A.name; clip = f"AN_{W}_{nm}"; sc2, r = EX.rig_of(A.path); EX.write(sc2,r,A.names,clip,Q,L,os.path.join(READY,sub)); sec = round((len(Q)-1)/30,3)
                        pic = os.path.join(READY,"Check",clip+".png"); os.makedirs(os.path.dirname(pic),exist_ok=True); seen = picture(A,Q,L,pic); tag = sorted(tags)
                        R_[key if n == 1 else f"{key}_{nm[len(cl)+1:]}"] = dict(file=f"{sub}/{clip}.fbx",source=os.path.basename(path),mark=mark,tags=tag,actor=a,who=W,name=nm,seconds=sec,loop=[0,sec] if lo else None,speed=round(speed*100,1),start=[round(x,4) for x in start],missing=[x for x in A.names if x not in S.M and not x.startswith("Jiggle") and "Twist" not in x]); ok += 1; say("done",clip,f"{sec:.1f} s,",len(S.M),"bones matched",f"{time.time()-t0:.0f} s,",("goes round" if lo else "once"),(f"walks {speed:.2f} m/s" if speed > .05 else ""),"" if seen else "(no picture: numba is not installed)")
                except Exception as e: bad += 1; say("FAILED",os.path.basename(path),"for",w,":",e)
    pairs = {}                                             # the same clip name in both folders: two people in one scene
    for v in R_.values(): v.pop("pair",None); pairs.setdefault(v["name"],{})[v["who"]] = v
    for n, g in pairs.items():
        if "Player" not in g: continue
        b = g["Player"]
        for w, a in g.items():
            if w == "Player": continue
            x, y, r = a["start"]; c, s_ = math.cos(-math.radians(r)), math.sin(-math.radians(r)); dx, dy = b["start"][0]-x, b["start"][1]-y; a["pair"] = dict(clip=f"AN_Player_{n}",player=[round((c*dx-s_*dy)*100,1),round((s_*dx+c*dy)*100,1),round((b["start"][2]-r+180)%360-180,1)]); say("pair",n,w,"and the player")
    json.dump(R_,open(lst,"w",encoding="utf-8"),indent=1); open(os.path.join(READY,"Report.txt"),"w",encoding="utf-8").write("\n".join([time.strftime("%Y-%m-%d %H:%M")]+log+[f"{ok} made, {bad} failed, {len(R_)} ready"])+"\n"); say(ok,"made,",bad,"failed,",len(R_),"ready"); return bad
if __name__ == "__main__": main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
