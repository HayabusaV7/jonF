"""Loads a character .npz and poses it from a Blender rig, for the slicer."""
import numpy as np, json
RADIUS = (("Arm",.0105),("ForeArm",.0085),("UpLeg",.0150),("Leg",.0125),("Hips",.021),("Spine",.0175),("Spine1",.0170),("Spine2",.0170),("Neck",.0135),("Shoulder",.0070),("Foot",.0110))
def load(path): D = np.load(path); return D, json.loads(bytes(D["meta"]).decode())
def posed(D, M, rig):
    """Every part in world space, in the rig's current pose, plus the bone segments."""
    names = [b[0] for b in M["bones"]]; W = rig.matrix_world; mats = np.stack([np.array(W@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()) for n in names]); out = []
    for i, p in enumerate(M["parts"]):
        v, wi, ww = D[f"{i}_v"].astype(float), D[f"{i}_wi"], D[f"{i}_ww"].astype(float); ww = ww/ww.sum(1,keepdims=True); w = np.zeros((len(v),len(names))); np.add.at(w,(np.arange(len(v))[:,None],wi),ww); A = np.einsum("nb,bij->nij",w,mats); V = np.einsum("nij,nj->ni",A[:,:3,:3],v)+A[:,:3,3]
        n = None
        if f"{i}_n" in D: n = np.einsum("nij,nj->ni",A[:,:3,:3],D[f"{i}_n"].astype(float)); n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
        out.append(dict(p,v=V,t=D[f"{i}_t"].astype(int),uv=D[f"{i}_uv"].reshape(-1,3,2).astype(float),w=w,n=n))
    skel = []
    for n in names:
        k = n.replace("Left","").replace("Right",""); r = dict(RADIUS).get(k)
        if r: pb = rig.pose.bones[n]; skel.append((np.array(W@pb.head),np.array(W@pb.tail),r))
    return out, skel, names
