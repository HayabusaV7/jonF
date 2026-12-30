"""Soft layer: skin that dents, ripples and wobbles when something touches it. Plain numpy, so the same steps can be ported to the game.
Every skin point is a small weight on a spring, tied to its neighbors, so a push travels outward as a ripple.
Runs on top of the skeleton: give it where the skeleton puts the skin each frame, and it adds the wobble.
Two presets. HUMAN is for people: only the chest and backside are soft, the rest is firm. SLIME is a full jello body, kept for slime enemies.
  j = Jelly(points, triangles, softness, **HUMAN);  j.press_ball(center, radius);  j.step(points_this_frame, 1/30);  j.points()
  softness comes from human_softness() for people and softness() for slimes.
Extras for people, all off until called. None of them change anything when unused:
  j.lobe(w, root, out, aside); j.gravity([R, ...])   soft skin hangs the right way when the torso leans, lies down or twists. R: how far its bone has turned from standing
  j.keep_volume([side, side])           flesh pushed in at one place comes out at another
  j.middle(point, normal, left, right)  the two sides press into one line and never pass through each other
  j.press_limb(a, b, ra, rb, who)       her own arm resting on or pushing into soft skin.   j.press_wall(point, normal, who)  a flat wall or floor
Only for people, switched on by HUMAN and LOOSE. The ideas come from OpenOPPAI by NyxYujin (MIT, see Docs/CREDITS.md), the code is our own:
  size    bigger parts wobble slower and longer. Pass size=body_size(...), 1 is a medium one
  calm    skin that something presses on follows without wobbling. It only rings after the touch ends
  rim     flesh pressed in comes up as a low rim close around the touch. Several touches add up in one field with a smooth limit
  kick    many knocks in a row never add up to more than this"""
import math, numpy as np
SLIME = dict(slow=2.7,      # wobbles per second of the softest skin. Lower is more like jello
            fast=9.0,       # and of the firmest
            damp=.060,      # how quickly it settles. 0 never stops, .3 is realistic
            spread=9.0,     # how strongly neighbors pull each other along, so ripples travel
            inertia=.80,    # how much moving the body shakes it
            bulge=5.0,      # how much skin swells up around a dent
            limit=.150,     # furthest the softest skin may move, in meters
            firm=None)      # firm skin: (damping, furthest move in meters). It never shakes from moving, only from touch. None: everything is jello
HUMAN = dict(slow=4.2,fast=8.5,damp=.15,spread=20.0,inertia=.40,bulge=2.5,limit=.050,firm=(.38,.045),
            size=1.0,       # 1 is a medium chest or backside. A number, or one per skin point from body_size()
            calm=1.0,       # 1 stops all wobble under a touch, 0 keeps it
            rim=.90,        # how much of the pressed-in volume comes up right around the touch
            kick=2.0)       # fastest a knock may move the skin, as a multiple of the speed that just reaches the limit
LOOSE = dict(HUMAN,slow=3.6,damp=.17,limit=.100,firm=(.38,.010))        # people with no bra: hangs and squashes further. For gravity, arms and walls
HANG = dict(stretch=.34,flat=.22,mound=1.10,slide=.14,aside=.22)      # for gravity from a new direction by 1 g. Hanging away from the body: longer, as a share of depth. Resting on it: flatter, and how far it melts into a low mound. Then how far it slides, and falls to the side
TUNE = SLIME
def weld(v, t): _, f, i = np.unique(np.round(np.asarray(v)/1e-5).astype(np.int64),axis=0,return_index=True,return_inverse=True); i = i.reshape(-1); return f, i, i[t]
def softness(v, W, names, height):
    """0 is bone, 1 is softest. v: rest points, Z up, facing -Y. W: weights per bone."""
    n = {k:i for i, k in enumerate(names)}; g = lambda *k: sum((W[:,n[a]] for a in k if a in n),np.zeros(len(v))); x, y, z = np.abs(v[:,0])/height, v[:,1]/height, v[:,2]/height; b = lambda c, s, q: np.exp(-((q-c)/s)**2)
    s = np.full(len(v),.05); up = lambda a: np.maximum(s,a)
    s = up(np.clip(g("Jiggle_Bust_L","Jiggle_Bust_R")*1.05,0,1)); s = up(np.clip(g("Jiggle_Glute_L","Jiggle_Glute_R")*1.35,0,.90))
    core = np.clip(g("Hips","Spine","Spine1","Spine2","LeftUpLeg","RightUpLeg"),0,1); s = up(.85*b(.590,.055,z)*core*(.60+.40*(y < 0))); s = up(.60*b(.655,.045,z)*core); s = up(.42*b(.75,.05,z)*core)
    leg = g("LeftUpLeg","RightUpLeg"); s = up(.78*leg*b(.42,.090,z)); s = up(.50*g("LeftLeg","RightLeg")*b(.215,.05,z)); arm = g("LeftArm","RightArm"); s = up(.62*np.clip(arm*1.2-.2,0,1)); s = up(.28*g("LeftForeArm","RightForeArm"))
    return np.clip(s*(1-g("Head","Neck")*.9),.02,1)
def human_softness(W, names):
    """1 in the chest and backside, 0 everywhere else, with a soft edge. Uses the weights of the Jiggle bones."""
    n = {k:i for i, k in enumerate(names)}; g = lambda *k: sum((W[:,n[a]] for a in k if a in n),np.zeros(len(W))); f = lambda q: np.clip(q,0,1)**1.3
    return np.maximum(f(g("Jiggle_Bust_L","Jiggle_Bust_R")/.80),.80*f(g("Jiggle_Glute_L","Jiggle_Glute_R")/.55))
def body_size(W, names, shape):
    """How big the soft parts are, per skin point. 1 is medium. shape: her dials from body_shape.py, as saved in the .npz. No dials means the approved base, which is full, 1.0."""
    n = {k:i for i, k in enumerate(names)}; shape = shape or {}; g = lambda *k: np.clip(sum((W[:,n[a]] for a in k if a in n),np.zeros(len(W)))/.5,0,1); tall = shape.get("height",1.57)/1.57
    return 1+g("Jiggle_Bust_L","Jiggle_Bust_R")*(shape.get("bust",1.)/MEDIUM["bust"]*tall-1)+g("Jiggle_Glute_L","Jiggle_Glute_R")*(shape.get("glutes",1.)/MEDIUM["glutes"]*tall-1)
MEDIUM = dict(bust=.80,glutes=.85)
def patch(q):
    """Shape of a press: 1 in the middle, 0 at q 1.85, then a low rim that is highest at q 3.7. q is the distance squared. The hollow and the rim hold exactly the same volume."""
    g = np.exp(-.25*q); return (4*g**4-g)/3
def soft_limit(v, most):
    """Shortens vectors smoothly, so they come close to a limit and never pass it."""
    l = np.linalg.norm(v,axis=1,keepdims=True); return v*(most*np.tanh(l/most)/np.maximum(l,1e-12))
class Jelly:
    def __init__(s, X, T, soft, **tune):
        s.k = dict(TUNE,**tune); s.X = np.array(X,float); s.T = T; s.n = len(s.X); s.soft = np.asarray(soft,float); s.u = np.zeros((s.n,3)); s.v = np.zeros((s.n,3)); s.Vx = None; s.last = s.X.copy()
        e = np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); s.a, s.b = np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]]; s.deg = np.maximum(np.bincount(s.a,minlength=s.n),1)
        for _ in range(3): s.soft = .5*s.soft+.5*s.mean(s.soft[:,None])[:,0]
        s.w2 = (2*math.pi*(s.k["fast"]+(s.k["slow"]-s.k["fast"])*np.clip(s.soft,0,1)**.55))**2; s.balls = []; s.pins = []; s.dents = []; s.pull = None; s.vol = None; s.mid = None; s.limbs = []; s.walls = []; s.old = {}; q = np.clip(s.soft,0,1); firm = s.k["firm"]
        s.damp = np.full(s.n,s.k["damp"]) if firm is None else firm[0]+(s.k["damp"]-firm[0])*q**.6; s.lim = (s.k["limit"]*np.clip(s.soft,.03,1) if firm is None else firm[1]+(s.k["limit"]-firm[1])*q)[:,None]; s.shake = (np.clip(s.soft*1.45+.06,0,1) if firm is None else q)[:,None]*s.k["inertia"]; s.lobes = []; s.normals(); s.calm = s.k.get("calm",0); s.touch = np.zeros(s.n)
        if "size" in s.k: big = 1+(np.broadcast_to(np.asarray(s.k["size"],float),(s.n,))-1)*q**.5; s.w2 = s.w2/big**2; s.lim = s.lim*np.clip(big,.6,1.2)[:,None]             # the same as a spring divided by size squared and a damper divided by size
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
        if "kick" in s.k: s.v = soft_limit(s.v,s.k["kick"]*s.lim*np.sqrt(s.w2)[:,None])
    def grip(s, p, r, move, hold): s.pins.append((np.asarray(p,float),r,np.asarray(move,float),hold))             # skin dragged along by a blade
    def dent(s, p, push, r):
        """A point held against the skin, such as a knife tip that has not cut yet. push: how far and which way, in meters. The dip gets shallower outward."""
        d = s.reach(np.asarray(p,float),r*7); w = np.where(d < r*7,(1+(d/r)**2)**-.9,0); w = np.maximum(w-.030,0)/.970; s.dents.append((w,np.asarray(push,float)))
    def lobe(s, w, root, out, aside):
        """Tells gravity where a hanging part is attached. w: 0-1 per skin point. root: middle of its base. out: the way it stands off the body. aside: away from the middle line. All in the standing pose."""
        X = s.X[:]; out, aside = np.asarray(out,float), np.asarray(aside,float); r = X-root; d = np.clip(r@out,0,None); ramp = np.clip(d/.04,0,1)[:,None]; m = X
        for _ in range(140): m = .3*m+.7*s.mean(m)
        s.lobes.append((np.where(w > .01)[0],(np.asarray(w)*s.soft)[w > .01,None],out,aside,d[w > .01,None],((r-np.outer(r@out,out))*ramp)[w > .01],(m-X)[w > .01]))
    def gravity(s, turned, amount=1.0):
        """The body is sculpted standing, so its shape already holds gravity pulling down. Only the change counts: gravity now, minus standing gravity turned along with the bone.
        turned: one 3x3 turn since standing for each lobe. Leaning over makes it longer and slimmer, lying back makes it flat and wide, a tilt makes it slide that way. Standing gives exactly zero. None switches it off."""
        s.pull = None
        if turned is None: return
        s.pull = np.zeros((s.n,3)); s.press = np.zeros(s.n); s.outw = np.zeros((s.n,3)); down = np.array([0,0,-1.])
        for R, (i, w, out, aside, d, t, m) in zip(turned,s.lobes): R = np.asarray(R,float); a = R.T@down-down; f = float(a@out); a = a-f*out; f *= amount; s.press[i] = max(-f,0); s.outw[i] = R@out; k = HANG["stretch" if f > 0 else "flat"]; go = d*f*k*out-t*f*k*.5+d*HANG["slide"]*amount*a+max(-f,0)*(d*HANG["aside"]*aside+m*HANG["mound"]); s.pull[i] += (go*w)@R.T*s.w2[i,None]
    def keep_volume(s, groups, hold=1.0): s.vol = None if not groups else [(np.where(g > .02)[0],np.asarray(g,float)[g > .02],hold) for g in groups]
    def middle(s, p, n, left, right, gap=.004): s.mid = (np.asarray(p,float),np.asarray(n,float),left,right,gap)       # n points to the left side. left, right: indexes of skin points
    def press_limb(s, a, b, ra, rb, who=None): s.limbs.append((np.asarray(a,float),np.asarray(b,float),float(ra),float(rb),who))
    def press_wall(s, p, n, who=None): s.walls.append((np.asarray(p,float),np.asarray(n,float),who))                    # n points away from the wall
    def _out(s, i, nrm, pen):
        """Pushes points i out along nrm by pen. Soft skin gives way fully, firm skin not at all: there it is the pose that must be right."""
        k = np.clip(s.soft[i]*3-.25,0,1)*(pen > 0); s.u[i] += nrm*(pen*k)[:,None]; vn = (s.v[i]*nrm).sum(1); s.v[i] -= nrm*(np.minimum(vn,0)*k)[:,None]; s.v[i] *= (1-.10*k)[:,None]
        if s.calm: s.touch[i] = np.maximum(s.touch[i],k)
    def _squeeze(s, t):
        """Volume, arms, walls and the middle line. t: how far through this frame, so moving arms sweep instead of jumping."""
        def fill():
            for i, w, hold in s.vol or ():
                if s.pull is not None: w = w*(1-.95*np.clip(s.press[i],0,1)*np.clip((s.Nw[i]*s.outw[i]).sum(1)*1.4,0,1))            # lying down, the flesh comes out at the sides and not back up
                Nm = s.N0[i]+s.N[i]; ar = (s.area0[i]+s.area[i])/4; lost = ((s.u[i]*Nm).sum(1)*ar).sum(); k = -hold*lost/max((ar*w*(s.Nw[i]*Nm).sum(1)).sum(),1e-9); s.u[i] += s.Nw[i]*(float(np.clip(k,-.004,.004))*w)[:,None]          # along evened-out directions, so nothing wrinkles
        fill(); fill()
        def was(key, now): o = s.old.get(key); return now if o is None else o+(now-o)*t
        for q, (a, b, ra, rb, who) in enumerate(s.limbs):
            a, b = was(("a",q),a), was(("b",q),b); i = np.arange(s.n) if who is None else who; p = s.X[i]+s.u[i]; ab = b-a; h = np.clip((p-a)@ab/max(ab@ab,1e-12),0,1); o = p-a-h[:,None]*ab; d = np.linalg.norm(o,axis=1); r = ra+(rb-ra)*h; m = np.where(d < r)[0]
            if len(m) == 0: continue
            o, d, r, i = o[m], d[m], r[m], i[m]; nr = o/np.maximum(d,1e-9)[:,None]; pen = r-d; into = -(s.Nw[i] if s.vol else s.N[i]); bad = (nr*into).sum(1) < .15; k = (o*into).sum(1); nr[bad] = into[bad]; pen[bad] = np.minimum(np.sqrt(np.maximum(k*k-d*d+r*r,0))-k,.03)[bad]; s._out(i,nr,pen)            # skin always gives way inward, it never slips round to the far side of the arm
        for q, (p0, n, who) in enumerate(s.walls): p0 = was(("p",q),p0); i = np.arange(s.n) if who is None else who; d = (s.X[i]+s.u[i]-p0)@n; m = d < 0; s._out(i[m],np.repeat(n[None],int(m.sum()),0),-d[m])
        if s.mid:
            p0, n, L, R, gap = s.mid; p0, n = was("mp",p0), was("mn",n)
            for i, sg in ((L,1),(R,-1)): d = ((s.X[i]+s.u[i]-p0)@n)*sg; low = np.minimum(((s.X[i]-p0)@n)*sg,gap); m = d < low; s._out(i[m],np.repeat(n[None]*sg,int(m.sum()),0),(low-d)[m])
    def step(s, X, dt, sub=10):
        """Advance one frame. X: where the skeleton puts the skin now."""
        X = np.asarray(X,float); h = dt/sub; A = (X-s.last)/dt; acc = np.zeros_like(X) if s.Vx is None else (A-s.Vx)/dt; s.Vx = A; s.last = X.copy(); X0 = s.X.copy(); lim = s.lim; round_ = h*300; C = (2*math.pi*s.k["spread"])**2; acc = np.clip(acc,-60,60) if "kick" not in s.k else soft_limit(acc,60.); extra = bool(s.vol or s.mid or s.limbs or s.walls)
        if s.vol:
            u, s.u, xx = s.u, np.zeros_like(s.u), s.X; s.X = X; s.normals(); s.N0, s.area0 = s.N, s.area; Nw = s.N
            for _ in range(6): Nw = s.mean(Nw)
            s.Nw = Nw/np.maximum(np.linalg.norm(Nw,axis=1,keepdims=True),1e-9); s.u = u; s.normals(); s.X = xx       # the skin with and without its dents
        for q in range(sub):
            s.X = X0+(X-X0)*(q+1)/sub; f = -s.w2[:,None]*s.u-2*((s.damp if not s.calm else s.damp+(1-s.damp)*s.calm*s.touch)*np.sqrt(s.w2))[:,None]*s.v+C*(s.mean(s.u)-s.u)-acc*s.shake
            if s.pull is not None: f = f+s.pull
            s.v += f*h; s.v += (s.mean(s.v)-s.v)*.045*round_; s.u += s.v*h; s.u += (s.mean(s.u)-s.u)*.020*round_                  # rounds off sharp creases
            if s.calm and s.touch.any(): s.touch = s.mean(s.touch[:,None])[:,0]*math.exp(-h*40)       # evened out, or neighbors with very different damping start to tremble
            field = None
            for a, b, r in s.balls:
                p = s.X+s.u; ab = b-a; t = np.clip((p-a)@ab/max(ab@ab,1e-12),0,1)[:,None]; o = p-a-t*ab; d = np.linalg.norm(o,axis=1); near = np.where(d < r*3.0)[0]
                if len(near) == 0: continue
                facing = (s.N[near]*o[near]).sum(1) < .35*d[near]; near = near[facing]; dn = d[near]; pen = np.maximum(r-dn,0); nrm = o[near]/np.maximum(dn,1e-9)[:,None]; give = np.clip(s.soft[near]*2.6+.25,0,1); s.u[near] += nrm*(pen*give)[:,None]; vn = (s.v[near]*nrm).sum(1); s.v[near] -= nrm*(np.minimum(vn,0)*(pen > 0))[:,None]
                deep = float(pen.max())
                if deep <= 0: continue
                push = -(s.N[near]*(pen*s.area[near])[:,None]).sum(0); push /= max(np.linalg.norm(push),1e-9); sf = s.soft[near]
                dip = np.exp(-np.maximum(dn-r,0)/(.55*r))*(pen <= 0)*(s.N[near]@-push > .1); s.v[near] += push*(dip*sf*deep*(2*math.pi*8)**2*h)[:,None]                    # the skin next to it is pulled down too
                if "rim" in s.k: field = s._rim(near,o[near],pen,push,deep,r,field); continue
                vol = float((pen*s.area[near]).sum()); ring = np.exp(-((dn-2.0*r)/(.45*r))**2)*(pen <= 0); room = float((ring*s.area[near]).sum())+1e-6; s.v[near] += s.N[near]*(ring*sf*s.k["bulge"]*vol/room*(2*math.pi*7)**2*h)[:,None]        # and swells further out
            if field is not None:                        # all touches together, with one smooth limit
                w, up = field; i = np.where(up > 1e-6)[0]; want = s.lim[i,0]*.6*np.tanh(up[i]/(s.lim[i,0]*.6)); s.v[i] += s.N[i]*((2*math.pi*18)**2*h*w[i]*np.maximum(want-(s.u[i]*s.N[i]).sum(1),0))[:,None]
            for p0, r, mv, hold in s.pins: w = np.exp(-(np.linalg.norm(s.X-p0,axis=1)/r)**2)[:,None]*hold; s.u += (mv-s.u)*w*.5; s.v *= 1-w*.5
            for w, mv in s.dents: k = np.minimum(1,w*4)[:,None]*.6; s.u += (mv*w[:,None]-s.u)*k; s.v *= 1-k
            l = np.linalg.norm(s.u,axis=1,keepdims=True); s.u *= np.where(l > .6*lim,(.6*lim+.4*lim*np.tanh((l-.6*lim)/(.4*lim)))/np.maximum(l,1e-12),1)       # free up to 60% of the limit, then it stiffens
            if extra: s._squeeze((q+1)/sub)
        s.old = {**{("a",q):l[0] for q, l in enumerate(s.limbs)},**{("b",q):l[1] for q, l in enumerate(s.limbs)},**{("p",q):l[0] for q, l in enumerate(s.walls)},**({"mp":s.mid[0],"mn":s.mid[1]} if s.mid else {})}; s.limbs, s.walls = [], []
        s.balls, s.pins, s.dents = [], [], []; s.normals()
    def _rim(s, near, o, pen, push, deep, r, field):
        """Adds one touch to the field: where the skin around it should come up, and how much. The rim holds the volume that was pressed in."""
        w, up = field if field is not None else (np.zeros(s.n),np.zeros(s.n)); side = o-np.outer(o@push,push); wide = math.sqrt(max(2*r*deep-deep*deep,1e-8)); sf = np.clip(s.soft[near]*1.3,0,1); p = np.maximum(-patch((side**2).sum(1)*1.85/(wide*1.05)**2),0)*10*(pen <= 0)*np.clip(s.N[near]@-push*2-.2,0,1)
        ar = s.area[near]; high = min(s.k["rim"]*(pen*ar).sum()/max((p*sf*ar).sum(),1e-9),deep*.25); w[near] = np.maximum(w[near],p); up[near] += p*sf*high; s.touch[near] = np.maximum(s.touch[near],np.where(pen > 0,1,np.maximum(p,np.exp(-np.maximum(np.linalg.norm(o,axis=1)-r,0)/(.55*r))))*np.clip(sf*2,0,1)); return w, up
class Follow:
    """Clothes and gear on top of the skin copy the skin's wobble. Hard gear moves in one piece."""
    def __init__(s, skin, v, hard=False, k=5):
        from mathutils.kdtree import KDTree; t = KDTree(len(skin))
        for i, p in enumerate(skin): t.insert(p,i)
        t.balance(); I = np.zeros((len(v),k),int); D = np.zeros((len(v),k))
        for j, p in enumerate(v): q = t.find_n(p,k); I[j] = [a[1] for a in q]; D[j] = [a[2] for a in q]
        s.I = I; w = 1/(D+.004); s.w = w/w.sum(1,keepdims=True)*np.clip(1.15-D.min(1,keepdims=True)/.09,0,1); s.hard = hard
    def __call__(s, u): o = (u[s.I]*s.w[...,None]).sum(1); return np.repeat(o.mean(0)[None],len(o),0) if s.hard else o
