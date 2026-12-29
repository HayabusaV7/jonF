"""Jelly layer: skin that dents, bulges and wobbles when something touches it. Plain numpy, so the same steps can be ported to the game.
Every skin point is a small weight on a spring, tied to its neighbors, so a push travels outward as a ripple. It is exaggerated on purpose.
Runs on top of the skeleton: give it where the skeleton puts the skin each frame, and it adds the wobble.
  j = Jelly(points, triangles, softness);  j.press_ball(center, radius);  j.step(points_this_frame, 1/30);  j.points()"""
import math, numpy as np
TUNE = dict(slow=2.7,       # wobbles per second of the softest skin. Lower is more like jello
            fast=9.0,       # and of the firmest
            damp=.060,      # how quickly it settles. 0 never stops, .3 is realistic
            spread=9.0,     # how strongly neighbors pull each other along, so ripples travel
            inertia=.80,    # how much moving the body shakes it
            bulge=5.0,      # how much skin swells up around a dent
            limit=.150)     # furthest the softest skin may move, in meters
def weld(v, t): _, f, i = np.unique(np.round(np.asarray(v)/1e-5).astype(np.int64),axis=0,return_index=True,return_inverse=True); i = i.reshape(-1); return f, i, i[t]
def softness(v, W, names, height):
    """0 is bone, 1 is softest. v: rest points, Z up, facing -Y. W: weights per bone."""
    n = {k:i for i, k in enumerate(names)}; g = lambda *k: sum((W[:,n[a]] for a in k if a in n),np.zeros(len(v))); x, y, z = np.abs(v[:,0])/height, v[:,1]/height, v[:,2]/height; b = lambda c, s, q: np.exp(-((q-c)/s)**2)
    s = np.full(len(v),.05); up = lambda a: np.maximum(s,a)
    s = up(np.clip(g("Jiggle_Bust_L","Jiggle_Bust_R")*1.05,0,1)); s = up(np.clip(g("Jiggle_Glute_L","Jiggle_Glute_R")*1.35,0,.90))
    core = np.clip(g("Hips","Spine","Spine1","Spine2","LeftUpLeg","RightUpLeg"),0,1); s = up(.85*b(.590,.055,z)*core*(.60+.40*(y < 0))); s = up(.60*b(.655,.045,z)*core); s = up(.42*b(.75,.05,z)*core)
    leg = g("LeftUpLeg","RightUpLeg"); s = up(.78*leg*b(.42,.090,z)); s = up(.50*g("LeftLeg","RightLeg")*b(.215,.05,z)); arm = g("LeftArm","RightArm"); s = up(.62*np.clip(arm*1.2-.2,0,1)); s = up(.28*g("LeftForeArm","RightForeArm"))
    return np.clip(s*(1-g("Head","Neck")*.9),.02,1)
class Jelly:
    def __init__(s, X, T, soft, **tune):
        s.k = dict(TUNE,**tune); s.X = np.array(X,float); s.T = T; s.n = len(s.X); s.soft = np.asarray(soft,float); s.u = np.zeros((s.n,3)); s.v = np.zeros((s.n,3)); s.Vx = None; s.last = s.X.copy()
        e = np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); s.a, s.b = np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]]; s.deg = np.maximum(np.bincount(s.a,minlength=s.n),1)
        for _ in range(3): s.soft = .5*s.soft+.5*s.mean(s.soft[:,None])[:,0]
        s.w2 = (2*math.pi*(s.k["fast"]+(s.k["slow"]-s.k["fast"])*np.clip(s.soft,0,1)**.55))**2; s.f = np.zeros((s.n,3)); s.balls = []; s.pins = []; s.normals()
    def mean(s, q): return np.stack([np.bincount(s.a,q[s.b,i],s.n) for i in range(q.shape[1])],1)/s.deg[:,None]
    def normals(s):
        p = s.X+s.u; a, b, c = (p[s.T[:,i]] for i in range(3)); f = np.cross(b-a,c-a); N = np.zeros((s.n,3))
        for i in range(3):
            for k in range(3): N[:,k] += np.bincount(s.T[:,i],f[:,k],s.n)
        l = np.linalg.norm(N,axis=1,keepdims=True); s.area = l[:,0]/6; s.N = N/np.maximum(l,1e-12)
    def points(s): return s.X+s.u
    def press_ball(s, c, r): s.balls.append((np.asarray(c,float),np.asarray(c,float),float(r)))                 # something round pushing in
    def press_bar(s, a, b, r): s.balls.append((np.asarray(a,float),np.asarray(b,float),float(r)))               # a rounded bar, bag, post or arm
    def reach(s, p, far):
        """Distance from a spot measured along the skin, so a push on the belly never jumps across to an arm hanging beside it."""
        X = s.points(); d = np.full(s.n,9.); d[int(np.linalg.norm(X-p,axis=1).argmin())] = 0; L = np.linalg.norm(X[s.a]-X[s.b],axis=1)
        for _ in range(200):
            live = np.where(d[s.b] < far)[0]; new = d.copy(); np.minimum.at(new,s.a[live],d[s.b[live]]+L[live])
            if np.allclose(new,d): break
            d = new
        return d
    def hit(s, p, push, r):
        """A knock: push is a speed in m/s. The skin around the spot swells the other way, then it ripples outward."""
        d = s.reach(np.asarray(p,float),r*3.6); w = np.exp(-(d/r)**2); g = np.clip(s.soft*1.3+.08,0,1); s.v += np.asarray(push)[None]*(w*g)[:,None]; ring = np.exp(-((d-1.9*r)/(.7*r))**2); s.v += s.N*(np.linalg.norm(push)*.34*ring*g)[:,None]
    def grip(s, p, r, move, hold): s.pins.append((np.asarray(p,float),r,np.asarray(move,float),hold))             # skin dragged along by a blade
    def step(s, X, dt, sub=10):
        """Advance one frame. X: where the skeleton puts the skin now."""
        X = np.asarray(X,float); h = dt/sub; A = (X-s.last)/dt; acc = np.zeros_like(X) if s.Vx is None else (A-s.Vx)/dt; s.Vx = A; s.last = X.copy(); X0 = s.X.copy(); g = np.clip(s.soft*1.45+.06,0,1)[:,None]; lim = s.k["limit"]*np.clip(s.soft,.03,1)[:,None]; C = (2*math.pi*s.k["spread"])**2; acc = np.clip(acc,-60,60)
        for q in range(sub):
            s.X = X0+(X-X0)*(q+1)/sub; f = -s.w2[:,None]*s.u-2*s.k["damp"]*np.sqrt(s.w2)[:,None]*s.v+C*(s.mean(s.u)-s.u)-acc*s.k["inertia"]*g; s.v += .0*s.v+f*h; s.v += (s.mean(s.v)-s.v)*.045; s.u += s.v*h; s.u += (s.mean(s.u)-s.u)*.020                  # rounds off sharp creases
            for a, b, r in s.balls:
                p = s.X+s.u; ab = b-a; t = np.clip((p-a)@ab/max(ab@ab,1e-12),0,1)[:,None]; o = p-a-t*ab; d = np.linalg.norm(o,axis=1); near = np.where(d < r*3.0)[0]
                if len(near) == 0: continue
                facing = (s.N[near]*o[near]).sum(1) < .35*d[near]; near = near[facing]; dn = d[near]; pen = np.maximum(r-dn,0); nrm = o[near]/np.maximum(dn,1e-9)[:,None]; give = np.clip(s.soft[near]*2.6+.25,0,1); s.u[near] += nrm*(pen*give)[:,None]; vn = (s.v[near]*nrm).sum(1); s.v[near] -= nrm*(np.minimum(vn,0)*(pen > 0))[:,None]
                deep = float(pen.max())
                if deep <= 0: continue
                push = -(s.N[near]*(pen*s.area[near])[:,None]).sum(0); push /= max(np.linalg.norm(push),1e-9); sf = s.soft[near]; dip = np.exp(-np.maximum(dn-r,0)/(.55*r))*(pen <= 0)*(s.N[near]@-push > .1); s.v[near] += push*(dip*sf*deep*(2*math.pi*8)**2*h)[:,None]                    # the skin next to it is pulled down too
                vol = float((pen*s.area[near]).sum()); ring = np.exp(-((dn-2.0*r)/(.45*r))**2)*(pen <= 0); room = float((ring*s.area[near]).sum())+1e-6; s.v[near] += s.N[near]*(ring*sf*s.k["bulge"]*vol/room*(2*math.pi*7)**2*h)[:,None]        # and swells further out
            for p0, r, mv, hold in s.pins: w = np.exp(-(np.linalg.norm(s.X-p0,axis=1)/r)**2)[:,None]*hold; s.u += (mv-s.u)*w*.5; s.v *= 1-w*.5
            l = np.linalg.norm(s.u,axis=1,keepdims=True); s.u *= np.where(l > .6*lim,(.6*lim+.4*lim*np.tanh((l-.6*lim)/(.4*lim)))/np.maximum(l,1e-12),1)       # free up to 60% of the limit, then it stiffens
        s.balls, s.pins = [], []; s.normals()
class Follow:
    """Clothes and gear on top of the skin copy the skin's wobble. Hard gear moves in one piece."""
    def __init__(s, skin, v, hard=False, k=5):
        from mathutils.kdtree import KDTree; t = KDTree(len(skin))
        for i, p in enumerate(skin): t.insert(p,i)
        t.balance(); I = np.zeros((len(v),k),int); D = np.zeros((len(v),k))
        for j, p in enumerate(v): q = t.find_n(p,k); I[j] = [a[1] for a in q]; D[j] = [a[2] for a in q]
        s.I = I; w = 1/(D+.004); s.w = w/w.sum(1,keepdims=True)*np.clip(1.15-D.min(1,keepdims=True)/.09,0,1); s.hard = hard
    def __call__(s, u): o = (u[s.I]*s.w[...,None]).sum(1); return np.repeat(o.mean(0)[None],len(o),0) if s.hard else o
