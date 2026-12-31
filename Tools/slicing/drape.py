"""Soft cloth for clothes that were cut (CHR-10). The game does the same sums in Unreal/Source/JonF/JfDrape.cpp. Change both or neither.
Centimeters and seconds, Z up. Position based: every step the points fall, then the links between them, the pins, her skin and the floor push them back into place.
  D = Drape(island, colliders, floor)      D.frame(dt, home, frames)      D.points() gives every weld of the garment"""
import math, numpy as np
from numba import njit
from scipy.spatial import cKDTree
STEP, ROUNDS, GRAVITY = 1/120, 6, -981.
CARRY = .75                                                    # how much of her own movement loose cloth takes along at once. The rest makes it swing
GAP = .9                                                 # how far a cloth point stays off the skin
STUFF = {"cloth":dict(bend=.05,squash=.35,peel=1.6,drag=1.1),"leather":dict(bend=.22,squash=.7,peel=1.0,drag=.5),"plate":dict(bend=1.,squash=1.,peel=0.,drag=.25)}
CALM, CALM_FOR, LONGEST = 3.0, .45, 7.0                  # asleep once nothing moves faster than this for that long, and at the latest after this many seconds
@njit(cache=True,fastmath=True)
def solve(x, v, fix0, fix1, a, e, L, b, M, bend, squash, drag, plane, away, need, floor, steps, dt, rounds, hard, h0):
    """fix0, fix1: where the pins are at the start and end of the frame. a: how alive a point is, 0 fixed, 1 free. plane, away, need: the nearest skin, which way is out, and how far off to stay (need < 0: no skin near)."""
    n = len(x); w = (a > .02)*1.; hold = .25*(1-a)**4; p = x.copy(); fric = np.zeros(n)
    for s in range(steps):
        f = (s+1)/steps; keep = 1-drag*dt
        for i in range(n):
            if w[i] > 0:
                v[i,2] += GRAVITY*dt
                for c in range(3): v[i,c] *= keep; p[i,c] = x[i,c]+v[i,c]*dt
            else:
                for c in range(3): p[i,c] = fix0[i,c]+(fix1[i,c]-fix0[i,c])*f
            fric[i] = 0
        for r in range(rounds):
            if hard: match(p,h0,w,a)
            else:
                for k in range(len(e)):
                    i, j = e[k,0], e[k,1]; ws = w[i]+w[j]
                    if ws == 0: continue
                    dx = p[j,0]-p[i,0]; dy = p[j,1]-p[i,1]; dz = p[j,2]-p[i,2]; l = math.sqrt(dx*dx+dy*dy+dz*dz)+1e-9; q = (l-L[k])/l/ws
                    if l < L[k]: q *= squash
                    p[i,0] += w[i]*q*dx; p[i,1] += w[i]*q*dy; p[i,2] += w[i]*q*dz; p[j,0] -= w[j]*q*dx; p[j,1] -= w[j]*q*dy; p[j,2] -= w[j]*q*dz
                for k in range(len(b)):
                    i, j = b[k,0], b[k,1]; ws = w[i]+w[j]
                    if ws == 0: continue
                    dx = p[j,0]-p[i,0]; dy = p[j,1]-p[i,1]; dz = p[j,2]-p[i,2]; l = math.sqrt(dx*dx+dy*dy+dz*dz)+1e-9; q = bend*(l-M[k])/l/ws
                    p[i,0] += w[i]*q*dx; p[i,1] += w[i]*q*dy; p[i,2] += w[i]*q*dz; p[j,0] -= w[j]*q*dx; p[j,1] -= w[j]*q*dy; p[j,2] -= w[j]*q*dz
            for i in range(n):
                if w[i] == 0: continue
                if hold[i] > 0:
                    for c in range(3): p[i,c] += (fix0[i,c]+(fix1[i,c]-fix0[i,c])*f-p[i,c])*hold[i]
                if need[i] >= 0:
                    d = need[i]-((p[i,0]-plane[i,0])*away[i,0]+(p[i,1]-plane[i,1])*away[i,1]+(p[i,2]-plane[i,2])*away[i,2])
                    if d > 0:
                        fric[i] = max(fric[i],.25)
                        for c in range(3): p[i,c] += away[i,c]*d
                if p[i,2] < floor: p[i,2] = floor; fric[i] = .6
        for i in range(n):
            sp = 0.
            for c in range(3): v[i,c] = (p[i,c]-x[i,c])/dt*(1-fric[i]); sp += v[i,c]**2
            if sp > 640000: q = 800/math.sqrt(sp); v[i,0] *= q; v[i,1] *= q; v[i,2] *= q
            if fric[i] > 0 and w[i] > 0:                 # rubbing slows it sideways, but never lifts or lowers it
                for c in range(3): x[i,c] += (p[i,c]-x[i,c])*(1-fric[i]*.6 if c < 2 else 1.)
            else:
                for c in range(3): x[i,c] = p[i,c]
@njit(cache=True,fastmath=True)
def match(p, h, w, a):
    """Moves a stiff plate as one piece: the best fitting turn and place of its rest shape. Pinned points count far more."""
    n = len(p); m = np.where(w > 0,1.,60.); s = m.sum(); cp = np.zeros(3); ch = np.zeros(3)
    for i in range(n):
        for c in range(3): cp[c] += p[i,c]*m[i]/s; ch[c] += h[i,c]*m[i]/s
    A = np.zeros((3,3))
    for i in range(n):
        for r in range(3):
            for c in range(3): A[r,c] += m[i]*(p[i,r]-cp[r])*(h[i,c]-ch[c])
    U, _, V = np.linalg.svd(A); R = U@V
    if np.linalg.det(R) < 0: U[:,2] *= -1; R = U@V
    for i in range(n):
        if w[i] > 0:
            for r in range(3): p[i,r] = cp[r]+R[r,0]*(h[i,0]-ch[0])+R[r,1]*(h[i,1]-ch[1])+R[r,2]*(h[i,2]-ch[2])
@njit(cache=True,fastmath=True)
def turns(x, h, at, to, R, rounds):
    """How each point has turned against its neighbors, starting from its last turn (Mueller 2016)."""
    for i in range(len(x)):
        A = np.zeros((3,3))
        for k in range(at[i],at[i+1]):
            j = to[k]
            for r in range(3):
                for c in range(3): A[r,c] += (x[j,r]-x[i,r])*(h[j,c]-h[i,c])
        Q = R[i]
        for _ in range(rounds):
            o0 = o1 = o2 = d = 0.
            for c in range(3):
                o0 += Q[1,c]*A[2,c]-Q[2,c]*A[1,c]; o1 += Q[2,c]*A[0,c]-Q[0,c]*A[2,c]; o2 += Q[0,c]*A[1,c]-Q[1,c]*A[0,c]; d += Q[0,c]*A[0,c]+Q[1,c]*A[1,c]+Q[2,c]*A[2,c]
            q = 1/(abs(d)+1e-9); o0 *= q; o1 *= q; o2 *= q; an = math.sqrt(o0*o0+o1*o1+o2*o2)
            if an < 1e-5: break
            s, co = math.sin(an), math.cos(an); u0, u1, u2 = o0/an, o1/an, o2/an
            for c in range(3):
                a0, a1, a2 = Q[0,c], Q[1,c], Q[2,c]; dt = (u0*a0+u1*a1+u2*a2)*(1-co); Q[0,c] = a0*co+(u1*a2-u2*a1)*s+u0*dt; Q[1,c] = a1*co+(u2*a0-u0*a2)*s+u1*dt; Q[2,c] = a2*co+(u0*a1-u1*a0)*s+u2*dt
class Skin:
    """What cloth can lie on: points spread over a body piece, with the way out. It moves with its piece."""
    def __init__(s, x, n, gap=1.1):
        g = np.unique(np.round(x/gap).astype(int),axis=0,return_inverse=True)[1].reshape(-1); c = np.bincount(g)[:,None]; av = lambda a: np.stack([np.bincount(g,a[:,k]) for k in range(3)],1)/c; s.x = av(x); m = av(n); l = np.linalg.norm(m,axis=1); ok = l > .5; s.x, s.n = s.x[ok], m[ok]/l[ok][:,None]; s.R, s.t = np.eye(3), np.zeros(3); s.tree = cKDTree(s.x)
    def place(s, R, t): s.R, s.t = R, t
    def near(s, p): q = (p-s.t)@s.R; d, j = s.tree.query(q); return d, s.x[j]@s.R.T+s.t, s.n[j]@s.R.T
class Drape:
    def __init__(s, I, skins, floor=0., push=None):
        """I: an island from layers.py. skins: what it may touch, the first one is the piece it hangs on. push: starting speed for a loose garment."""
        net = s.net = I.net; s.I = I; s.k = STUFF[I.stuff]; s.hard = I.stuff == "plate"; s.x0 = net.x.copy(); s.h0 = net.h.copy(); s.skins = skins; s.floor = floor; s.a = I.alive.copy(); s.e = net.e.astype(np.int64); s.b = net.b.astype(np.int64); s.L = np.linalg.norm(s.h0[s.e[:,0]]-s.h0[s.e[:,1]],axis=1); s.M = np.linalg.norm(s.h0[s.b[:,0]]-s.h0[s.b[:,1]],axis=1); s.x = s.h0.copy(); s.v = np.zeros_like(s.x); s.R = np.tile(np.eye(3),(net.n,1,1)); s.at = net.at; s.I4, s.W4 = net.bind(); s.time = s.calm = 0.; s.asleep = False
        d, p, o = skins[0].near(s.h0) if skins else (np.zeros(0),0,0); s.out = o; s.clear = ((s.h0-p)*o).sum(1); s.home = s.goal(s.h0,np.eye(3)); s.held = I.held
        if push is not None: s.v += push
        if not I.held: s.v += s.out*18
    def goal(s, h, R): return h+(s.out@R.T)*(s.k["peel"]*s.a)[:,None]
    def frame(s, dt, R=np.eye(3), t=np.zeros(3), rest=None):
        """Moves on by dt. R, t: where the piece it hangs on is now. rest: where the points of the net would be on a moving body, if it bends."""
        if s.asleep: return s
        now = s.goal(s.h0@R.T+t if rest is None else rest,R); s.x[s.a > .02] += CARRY*(now-s.home)[s.a > .02]; s.time += dt; best = np.full(s.net.n,1e9); pl = np.zeros_like(s.x); aw = np.zeros_like(s.x); need = np.full(s.net.n,-1.)
        for q, k in enumerate(s.skins):
            d, p, o = k.near(s.x); h = ((s.x-p)*o).sum(1); m = (d < best)&(h > -6)&(d < 9); best[m] = d[m]; pl[m] = p[m]; aw[m] = o[m]; need[m] = np.minimum(GAP,np.maximum(s.clear,.15))[m] if q == 0 and s.time < .1 else GAP
        k = s.k; steps = max(1,round(dt/STEP)); solve(s.x,s.v,s.home,now,s.a,s.e,s.L,s.b,s.M,k["bend"],k["squash"],k["drag"]+max(0,s.time-LONGEST+2)*6,pl,aw,need,s.floor+.45,steps,dt/steps,ROUNDS if not s.hard else 3,s.hard,s.h0); s.home = now; sp = np.linalg.norm(s.v,axis=1).max(); s.calm = s.calm+dt if sp < CALM else 0; s.asleep = s.calm > CALM_FOR or s.time > LONGEST; return s
    def points(s, base=None):
        """Every weld of the garment. base: its place on a moving body, if it bends."""
        turns(s.x,s.h0,s.at[0],s.at[1],s.R,8); o = np.zeros_like(s.x0); r = s.x0[:,None]-s.h0[s.I4]
        return (s.W4[...,None]*(s.x[s.I4]+np.einsum("nkij,nkj->nki",s.R[s.I4],r))).sum(1)
    def frame_of(s, nodes):
        """Turn and shift for a small hard part that rides on these points."""
        R = s.R[nodes].sum(0); U, _, V = np.linalg.svd(R); R = U@np.diag([1,1,np.linalg.det(U@V)])@V; return R, s.x[nodes].mean(0)-R@s.h0[nodes].mean(0)
