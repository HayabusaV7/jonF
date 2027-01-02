"""Works out every clip of a character once and keeps it in .cache, so the preview, the film and the Unreal export all use the very same motion.
python bake.py brawler [Yawn,Wave]      another script: load("brawler") -> {name: dict(q=turns of every bone in its parent [frames,bones,3,3], h=shift of the hips [frames,3], ...)}"""
import os, sys, json, numpy as np, rig, acts
CACHE = os.path.join(rig.TOOLS,"..",".cache","clips")
def bake(who, only=None):
    A = rig.Actor(who); os.makedirs(CACHE,exist_ok=True); p = os.path.join(CACHE,who+".npz"); old = dict(np.load(p,allow_pickle=False)) if only and os.path.exists(p) else {}; M = json.loads(str(old["moves"])) if old else {}
    for n, c in acts.clips(A).items():
        if only and n not in only: continue
        F = [A.local(*f) for f in c.frames()]; old[n+"_q"] = np.array([f[0] for f in F],np.float32); old[n+"_h"] = np.array([f[1] for f in F],np.float32)
        M[n] = dict(seconds=round(c.sec,3),loop=[round(x,3) for x in c.loop] if c.loop else None,speed=round(c.speed*100,2),faces=c.faces,near=c.near,seat=[round(x*100,1) for x in c.seat] if c.seat else None,likes=0. if c.cat in ("death","hurt") else acts.LIKES.get(A.name,{}).get(n,1.),cat=c.cat,tip=c.tip); print(who,n,len(F),flush=True)
    old["moves"] = np.array(json.dumps(M)); np.savez(p,**old); return M
def load(who): D = np.load(os.path.join(CACHE,who+".npz")); M = json.loads(str(D["moves"])); return {n:dict(m,q=D[n+"_q"].astype(float),h=D[n+"_h"].astype(float)) for n, m in M.items()}
if __name__ == "__main__": bake(sys.argv[1],sys.argv[2].split(",") if len(sys.argv) > 2 else None)
