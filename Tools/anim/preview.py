"""Draws clips without Blender or Unreal, with real textures and faces. For drafts: the game looks better. Needs numba and Pillow."""
import os, sys, math, json, numpy as np
import rig; from rig import Actor, unit
from numba import njit
from PIL import Image, ImageFilter
@njit(cache=True,fastmath=True)
def ras(S, T, UV, N, tx, flat, w, h, zb, im, idb, nb, key):
    th, tw, ch = tx.shape
    for q in range(len(T)):
        a, b, c = S[T[q,0]], S[T[q,1]], S[T[q,2]]; d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-12: continue
        x0 = max(int(math.ceil(min(a[0],b[0],c[0]))),0); x1 = min(int(max(a[0],b[0],c[0])),w-1); y0 = max(int(math.ceil(min(a[1],b[1],c[1]))),0); y1 = min(int(max(a[1],b[1],c[1])),h-1)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/d; v = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/d
                if u < -1e-6 or v < -1e-6 or u+v > 1.000001: continue
                z = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                if z >= zb[y,x]: continue
                t = 1-u-v; uu = UV[q,0,0]*t+UV[q,1,0]*u+UV[q,2,0]*v; vv = UV[q,0,1]*t+UV[q,1,1]*u+UV[q,2,1]*v; uu -= math.floor(uu); vv -= math.floor(vv); i = min(int((1-vv)*th),th-1); j = min(int(uu*tw),tw-1)
                if ch == 4 and tx[i,j,3] < 128: continue
                zb[y,x] = z; idb[y,x] = key
                for k in range(3): im[y,x,k] = tx[i,j,k]; nb[y,x,k] = N[q,0,k]*t+N[q,1,k]*u+N[q,2,k]*v
@njit(cache=True,fastmath=True)
def ground(im, fz, on, R, eye, k, floor, sky):
    h, w = fz.shape
    for y in range(h):
        for x in range(w):
            a, b = (x-w/2)/k, (y-h/2)/k; dx, dy, dz = (a*R[0,0]+b*R[1,0]+R[2,0],a*R[0,1]+b*R[1,1]+R[2,1],a*R[0,2]+b*R[1,2]+R[2,2]); t = -eye[2]/dz if dz < -1e-4 else 1e9
            if t < 30:
                gx, gy = eye[0]+dx*t, eye[1]+dy*t; gx = abs((gx+.5)%1-.5); gy = abs((gy+.5)%1-.5); q = .82 if gx < .006 or gy < .006 else 1.; fz[y,x] = t; on[y,x] = True
                for i in range(3): im[y,x,i] = floor[i]*q
            else:
                fz[y,x] = 1e9
                for i in range(3): im[y,x,i] = sky[i]
@njit(cache=True,fastmath=True)
def inked(im, z, fz, floor, shadow, idb, n, L, k):
    """Light in two steps, the shadow on the floor, and ink lines where depth or direction jumps."""
    h, w = z.shape; o = np.empty((h,w,3),np.uint8); d = np.empty((h,w)); ink = np.array((40.,28.,34.)); dark = np.array((1.,.93,1.04))
    for y in range(h):
        for x in range(w):
            if idb[y,x] >= 0:
                l = math.sqrt(n[y,x,0]**2+n[y,x,1]**2+n[y,x,2]**2)+1e-12
                for i in range(3): n[y,x,i] /= l
                d[y,x] = z[y,x]
            else: d[y,x] = fz[y,x] if floor[y,x] else 50.
    for y in range(h):
        for x in range(w):
            e = False
            for a in range(2):
                y2, x2 = (y-k,x) if a == 0 else (y,x-k)
                if y2 < 0 or x2 < 0 or idb[y,x] == idb[y2,x2] : continue
                j = abs(d[y,x]-d[y2,x2])
                if j > .0015 and (j > .012 or abs(n[y,x,0]*n[y2,x2,0]+n[y,x,1]*n[y2,x2,1]+n[y,x,2]*n[y2,x2,2]) < .75): e = True
            her = idb[y,x] >= 0; l = n[y,x,0]*L[0]+n[y,x,1]*L[1]+n[y,x,2]*L[2] if her else 0.; s_ = (1. if l > .1 else .68)*(.93+.07*max(l,0.)) if her else (.66 if shadow[y,x] and floor[y,x] else 1.)
            for i in range(3): v = ink[i] if e else im[y,x,i]*s_*(dark[i] if her and l <= .1 else 1.); o[y,x,i] = int(min(max(v,0.),255.))
    return o
class Cam:
    """at: what it looks at. az: degrees around her, 0 is in front, 90 from her left. size: height of the picture in meters there. fov 0: no perspective."""
    def __init__(s, at, az, size, wh, el=6., ss=2, back=None):
        s.w, s.h, s.ss = wh[0]*ss, wh[1]*ss, ss; a, e = math.radians(az), math.radians(el); s.f = -np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)]); s.r = np.array([math.cos(a),math.sin(a),0]); s.u = np.cross(s.r,s.f); s.R = np.stack([s.r,-s.u,s.f]); s.dist = back or size*3.2; s.eye = np.asarray(at,float)-s.f*s.dist; s.k = s.h/size*s.dist
    def to(s, v): q = (v-s.eye)@s.R.T; z = np.maximum(q[:,2],.05); return np.stack([q[:,0]/z*s.k+s.w/2,q[:,1]/z*s.k+s.h/2,z],1)
class Stage:
    def __init__(s, cam, floor=(77,115,124), sky=(111,145,152)):
        s.c = cam; w, h = cam.w, cam.h; s.z = np.full((h,w),1e9); s.im = np.empty((h,w,3)); s.id = np.full((h,w),-1); s.n = np.zeros((h,w,3)); s.key = 0; s.dots = np.zeros(((h+1)//2,(w+1)//2),np.uint8); s.L = unit([-.45,-.62,.72]); s.floor = np.zeros((h,w),bool); s.fz = np.empty((h,w)); ground(s.im,s.fz,s.floor,cam.R,cam.eye,cam.k,np.array(floor,float),np.array(sky,float))
    def add(s, v, t, uv, tx, smooth, key=None):
        fn = np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
        if smooth: vn = np.stack([sum(np.bincount(t[:,k],fn[:,a],len(v)) for k in range(3)) for a in range(3)],1); N = vn[t]
        else: N = np.repeat(fn[:,None],3,1)
        N = N/np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-15); s.key += 1; ras(s.c.to(v),t,uv,N,tx,False,s.c.w,s.c.h,s.z,s.im,s.id,s.n,s.key if key is None else key)
    def ground(s, pts):
        """A shadow: her points dropped onto the floor along the light."""
        p = s.c.to(pts-s.L*(pts[:,2]/s.L[2])[:,None]); i = np.round(p[:,:2]/2).astype(int); h, w = s.dots.shape; ok = (i[:,0] >= 0)&(i[:,0] < w)&(i[:,1] >= 0)&(i[:,1] < h); s.dots[i[ok,1],i[ok,0]] = 255
    def done(s):
        k = s.c.ss; m = Image.fromarray(s.dots).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(5)); s.shadow = np.repeat(np.repeat(np.asarray(m) > 0,2,0),2,1)[:s.c.h,:s.c.w]
        return Image.fromarray(inked(s.im,s.z,s.fz,s.floor,s.shadow,s.id,s.n,s.L,k)).resize((s.c.w//k,s.c.h//k),Image.LANCZOS)
class Look:
    """Her parts, ready to be drawn in any pose, with any mood."""
    SKIP = ("Underwear",)
    def __init__(s, A, keys=None):
        s.A, D = A, A.D0; s.P = [(i,p["name"],D[f"{i}_t"].astype(np.int64),D[f"{i}_uv"].reshape(-1,3,2).astype(float),p["tex"],bool(p["smooth"])) for i, p in enumerate(A.M["parts"]) if not p["name"].startswith(s.SKIP)]; s.tex = {k[2:]:v for k, v in D.items() if k.startswith("T_")}; s.face = {}; s.keys = keys; s.pt = None
    def mood(s, eyes="Normal", mouth="Own", lid=0):
        """A pair of eyes, a mouth, and how far the lids are down: 0 open, 1 half, 2 closed. Faces come from faces.py, once per character."""
        k = (eyes,mouth,lid)
        if k not in s.face:
            if s.pt is None:
                import subprocess; who = os.path.basename(s.A.path)[:-4]; f = os.path.join(rig.TOOLS,"..",".cache","faces_"+who+".npz"); os.makedirs(os.path.dirname(f),exist_ok=True)
                if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(s.A.path): subprocess.run([sys.executable,os.path.join(rig.HERE,"faces.py"),who,f],check=True)
                s.pt = dict(np.load(f))
            e = f"{eyes}_{lid}_" if f"{eyes}_{lid}_Face" in s.pt else f"{eyes}_0_"; f = s.pt[e+"Face"].copy(); c = int(float(s.pt["split"])*f.shape[0]); f[c:] = s.pt["M_"+mouth][c:]; s.face[k] = dict(Face=f,Lids=s.pt[e+"Lids"],Iris=s.pt[e+"Iris"])
        return s.face[k]
    def draw(s, st, D, P, at=(0,0,0), yaw=0., mood=("Normal","Own",0), key0=0):
        tx = dict(s.tex,**s.mood(*mood)); Q = rig.R(rig.Z,math.radians(yaw)); mv = s.keys.moves(D,P) if s.keys else None; al = []; at = np.asarray(at,float)
        for i, n, t, uv, k, sm in s.P: v = s.A.points(i,D,P,None if mv is None else mv[s.keys.at(i)])@Q.T+at; st.add(v,t,uv,tx[k],sm); al.append(v)
        al = np.concatenate(al); st.ground(al); return al
