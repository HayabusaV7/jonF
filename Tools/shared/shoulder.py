"""Shoulders and armpits that move the way real ones do. Plain numpy, no rig needed, so the same steps can be ported to the game.
Bones: past about 30 degrees of arm raise the shoulder blade and collarbone carry a third of the lift, so the joint goes up and slightly in.   collar(u, side) gives that turn.
Skin: Shoulders(names, heads, tails, skin points, skin weights, triangles) measures her once. pose(turns, heads) once per frame, then skin(points) moves the skin near the shoulder:
  1. skin it again with even, wide weights and a twist that spreads along the upper arm
  2. slide it onto a simple shape of ribs, arm, chest muscle in front, back muscle behind and a hollow between them. Every point keeps the height above that shape that it had at rest, so there is no web and no point
  3. put the fine detail back
Clothes: wear(points) once per part, dress(part, points) per frame. Each point rides on the skin below it, so layers keep their order. stiff=True moves hard gear in one piece.
With the arm hanging (under START degrees) nothing changes at all."""
import math, numpy as np
START, FULL = 36, 72                                       # degrees of raise where the correction fades in and where it is complete. She is sculpted at 33
LIFT = 40                                                  # the most the collarbone can turn, in degrees
TUNE = dict(blend=.038,     # how wide the arm runs into the ribs, meters for a 1.57 m woman
            front=.0180,    # thickness of the chest muscle fold when the arm is up
            back=.0190,     # and of the back muscle fold
            hollow=.0130,   # depth of the hollow between them
            bunch=.0060)    # how much the shoulder muscle thickens on top
def ss(a, b, x): t = np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def turn(ax, a): k = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]],float); return np.eye(3)+math.sin(a)*k+(1-math.cos(a))*k@k
def arc(a, b): a, b = a/np.linalg.norm(a), b/np.linalg.norm(b); c = np.cross(a,b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else turn(c/s,math.atan2(s,a@b))
def raised(u): return math.degrees(math.acos(float(np.clip(-u[2],-1,1))))                                      # 0 hanging, 90 level, 180 straight up. The same for side, front and back
def collar(u, side, reach=False):
    """How far the Shoulder bone turns in the chest's frame. u: direction of the upper arm seen from the chest, x counted outward. side: 1 left, -1 right.
    Reaching forward also slides the shoulder forward. reach=True: from any height. Otherwise only once the arm is raised, so a hanging arm changes nothing."""
    x = max(raised(u)-30,0); x = x*x/(x+14); up = math.radians(LIFT*math.tanh(x/3/LIFT)); return turn(np.array([0,1.,0]),-side*up)@turn(np.array([0,0,1.]),-side*.34*float(np.clip(-u[1],-1,1))*(1 if reach else min(x/45,1)))
def quats(M):
    """Unit quaternions (w, x, y, z) of a stack of turns."""
    M = np.asarray(M,float); K = np.zeros((len(M),4,4)); a = M.transpose(1,2,0); K[:,0,0], K[:,1,1], K[:,2,2], K[:,3,3] = a[0,0]-a[1,1]-a[2,2], a[1,1]-a[0,0]-a[2,2], a[2,2]-a[0,0]-a[1,1], a[0,0]+a[1,1]+a[2,2]
    K[:,1,0], K[:,2,0], K[:,2,1], K[:,3,0], K[:,3,1], K[:,3,2] = a[0,1]+a[1,0], a[0,2]+a[2,0], a[1,2]+a[2,1], a[2,1]-a[1,2], a[0,2]-a[2,0], a[1,0]-a[0,1]; return np.linalg.eigh(K)[1][:,:,-1][:,[3,0,1,2]]
def qmul(a, b): w, x, y, z = np.moveaxis(a,-1,0); W, X, Y, Z = np.moveaxis(b,-1,0); return np.stack([w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W],-1)
def blend(D, t, W, v):
    """Dual quaternion skinning: turns are mixed as turns, so a raised shoulder keeps its thickness."""
    r = quats(D); d = .5*qmul(np.concatenate([np.zeros((len(t),1)),t],1),r); sg = np.where(r[W.argmax(1)]@r.T < 0,-1.,1.); w = W*sg; q, e = w@r, w@d; l = np.linalg.norm(q,axis=1,keepdims=True); q, e = q/l, e/l; a, x = q[:,:1], q[:,1:]
    return v+2*np.cross(x,np.cross(x,v)+a*v)+2*(a*e[:,1:]-e[:,:1]*x+np.cross(x,e[:,1:]))
def cone(p, a, b, ra, rb): ab = b-a; h = np.clip((p-a)@ab/(ab@ab),0,1); return np.linalg.norm(p-a-h[:,None]*ab,axis=1)-(ra+(rb-ra)*h)
def soft(a, b, k): h = np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k*.25
class Shoulders:
    def __init__(s, names, H, T, v, W, tri, **tune):
        """H, T: heads and tails of the bones at rest, Z up, facing -Y. v, W, tri: the whole skin as one joined mesh and its weight per bone."""
        s.ix = {n:i for i, n in enumerate(names)}; s.n = len(names); s.H, s.T = np.asarray(H,float), np.asarray(T,float); s.k = dict(TUNE,**tune); s.K = K = s.H[s.ix["Neck"]][2]/1.2905; s.c = s.ix["Spine2"]
        s.chain = {S:[s.ix[S+"Arm"],s.ix[S+"ForeArm"]]+[i for n, i in s.ix.items() if n.startswith((S+"Hand",S+"ForeArmTwist"))] for S in ("Left","Right")}; s.limb = sorted(sum(s.chain.values(),[])+[s.ix["LeftShoulder"],s.ix["RightShoulder"]]); s.bust = [i for n, i in s.ix.items() if "Bust" in n]
        s.A, s.E, s.C = (s.H[s.ix["Left"+b]] for b in ("Arm","ForeArm","Shoulder")); s.L = np.linalg.norm(s.E-s.A); s.d = (s.E-s.A)/s.L; s.inn = np.array([s.d[2],0,-s.d[0]]); s.inn /= np.linalg.norm(s.inn)         # across the arm, toward the ribs
        # measure: how thick the arm is along its length, and how wide and deep the ribs are at each height
        q = np.abs(v*[1,0,0])+v*[0,1,1]; w = np.asarray(W,float); arm = w[:,s.chain["Left"]+s.chain["Right"]].sum(1); h = (q-s.A)@s.d; r = np.linalg.norm(q-s.A-h[:,None]*s.d,axis=1); on = arm > .97; s.at = np.array([.30,.45,.60,.75,.90])*s.L
        s.r = np.array([np.median(r[on&(np.abs(h-a) < .014*K)]) for a in s.at]); s.at = np.r_[0,s.at]; s.r = np.r_[s.r[0]*1.02,s.r]; az = s.A[2]; s.z = az-np.array([.30,.25,.20,.16,.125,.09])*K; tr = arm < .02; b = w[:,s.bust].sum(1) if s.bust else 0*arm; tab = []
        for z in s.z: m = tr&(np.abs(q[:,2]-z) < .010*K); f = m&(b < .02)&(q[:,1] > -.01*K); tab.append((q[f,0].max(),q[m,1].max(),q[m,1].min()))
        w_, bk, fr = np.array(tab).T; top = np.array([.05,.02,-.01,-.04])*K; s.z = np.r_[s.z,az-top]; s.w = np.r_[w_,w_[-1]*.99,w_[-1]*.96,s.A[0]*.86,s.A[0]*.42]; s.bk = np.r_[bk,bk[-1]*np.array([.98,.90,.78,.60])]
        s.fr = -np.array([.0690,.0660,.0655,.0702,.0710,.0680,.0612,.0502,.0361,.0220])*max(-fr[0]/.0690,.5*K)        # the chest wall under the bust, from the base body, sized by her own upper stomach
        v = np.asarray(v,float); s.pec, s.lat = np.array([.60*s.A[0],-.05*K,az-.085*K]), np.array([.80*s.A[0],.05*K,az-.125*K])
        for p, r in ((s.pec,s.k["front"]*1.15*K),(s.lat,s.k["back"]*1.15*K)):                       # both muscles start under the skin of the ribs, so their lower ends never show
            for _ in range(30): g = np.array([(s.trunk((p+e)[None])-s.trunk((p-e)[None]))[0] for e in np.eye(3)*1e-4])/2e-4; g[2] = 0; p -= g/max(g@g,.2)*(s.trunk(p[None])[0]+r+.004*K)*.7
        s._bind(v,w,np.asarray(tri))
    # ------------------------------------------------------------ the simple shape. Everything in the chest's rest frame, x counted outward
    def trunk(s, p): f = lambda t: np.interp(p[:,2],s.z,t); a, b = f(s.fr), f(s.bk); r = np.stack([f(s.w),(b-a)/2],1); q = np.abs(np.stack([p[:,0],p[:,1]-(a+b)/2],1)); k = np.sqrt((((q+1e-6)/r)**2).sum(1)); g = np.sqrt((((q+1e-6)/r**2)**2).sum(1)); return np.maximum(k*(k-1)/np.maximum(g,1e-6),(p[:,2]-s.z[-1]))
    def arm(s, p, P): q = (p-P["A"])@P["R"]; h = np.clip(q@s.d,0,s.L); return np.linalg.norm(q-h[:,None]*s.d,axis=1)-np.interp(h,s.at,s.r)-P["bunch"]*np.exp(-((h-.10*s.L)/(.16*s.L))**2)
    def field(s, p, P):
        K, k = s.K, s.k; up = P["up"]; a, t = s.arm(p,P), s.trunk(p); A, C = P["A"], s.C; R, Q = P["R"], P["Q"]
        line = cone(p,np.array([.016*K,s.C[1]+.004*K,s.C[2]+.004*K]),A+Q@np.array([-.012,.002,.008])*K,.017*K,.020*K+P["bunch"]*.8); f = soft(t,line,.028*K); f = f if P.get("alone") else soft(f,a,(.022+(k["blend"]-.022)*up)*K)
        on = lambda h, y, i: A+R@(s.d*h*s.L+np.array([0,y,0])*K+s.inn*i*K)
        if up > 0:
            rf, rb = k["front"]*K, k["back"]*K; g = -.012*(1-up)*K                                      # the two folds grow out of the chest and the back as the arm goes up
            f = soft(f,cone(p,s.pec,on(.30,-.014,.010),rf*1.15+g,rf*.60+g),.026*K); f = soft(f,cone(p,s.lat,on(.32,.013,.012),rb*1.15+g,rb*.60+g),.026*K)
            a0, b0 = np.array([.90*s.A[0],0,s.A[2]-.110*K]), on(.26,0,.020); a0[1] = b0[1] = s.A[1]-.002*K; ab = b0-a0; h = np.clip((p-a0)@ab/(ab@ab),0,1); o = p-a0-h[:,None]*ab; f = f+k["hollow"]*K*up*np.exp(-(o*o).sum(1)/(.024*K)**2)*np.sin(math.pi*np.clip(.12+.80*h,0,1))
        return f
    REST = property(lambda s: dict(A=s.A,R=np.eye(3),Q=np.eye(3),up=0.,bunch=0.))
    def share(s, q):
        """How much of a point belongs to the arm: even over the top, and under the arm it eases in from the ribs down the inner arm."""
        K = s.K; h = (q-s.A)@s.d; f = s.trunk(q)-s.arm(q,s.REST); i = (q-s.A)@s.inn; under = ss(-.028*K,.022*K,i); return (ss(-.040*K,.046*K,h)*(1-under)+ss(-.014*K,.036*K,f)*under)*ss(-.040*K,.040*K,h)
    # ------------------------------------------------------------ skin
    def mean(s, b, q): return np.stack([np.bincount(b["ea"],q[b["eb"],k],len(q)) for k in range(q.shape[1])],1)/b["deg"][:,None]
    def frames(s, b, p):
        """A little set of axes on every skin point: along the skin, across it, out of it."""
        f = b["tri"]; N = np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); N = np.stack([sum(np.bincount(f[:,k],N[:,c],len(p)) for k in range(3)) for c in range(3)],1); N /= np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); t = p[b["nb"]]-p[b["nb0"]]; t -= N*(t*N).sum(1,keepdims=True); t /= np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12); return np.stack([t,np.cross(N,t),N],2)
    def _bind(s, v, W, tri):
        K = s.K; s.b = {}; s.v = v
        for S, sg in (("Left",1),("Right",-1)):
            q = v*[sg,1,1]; h = (q-s.A)@s.d; r = np.linalg.norm(q-s.A,axis=1); arm0 = W[:,s.chain[S]].sum(1); near = np.where((q[:,0] > -.01*K)&np.where(arm0 > .97,h < .80*s.L,r < .27*K))[0]; ren = np.full(len(v),-1); ren[near] = np.arange(len(near)); f = ren[tri]; f = f[(f >= 0).all(1)]; q, w, a0, h, r = q[near], W[near], arm0[near], h[near], r[near]; b = dict(i=near,v=v[near],q=q,tri=f)
            e = np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e = np.unique(np.concatenate([e,e[:,::-1]]),axis=0); e = e[e[:,0] != e[:,1]]; b["ea"], b["eb"] = e.T; b["deg"] = np.maximum(np.bincount(e[:,0],minlength=len(q)),1); el = np.median(np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1)); nb = np.arange(len(q)); nb[e[:,0]] = e[:,1]; b["nb0"] = np.arange(len(q)); b["nb"] = nb; b["ring"] = lambda dist, el=el: int(np.clip((dist*K/el)**2*1.6,3,60))
            def smooth(p, n, b=b):
                p = p.reshape(len(p),-1)
                for _ in range(n): p = .35*p+.65*s.mean(b,p)
                return p
            b["smooth"] = smooth; hold = 1-ss(.25,.72,W[near][:,s.bust].sum(1)) if s.bust else np.ones(len(q)); far = np.where(a0 > .97,ss(.70*s.L,.46*s.L,h),ss(.22*K,.13*K,r))*ss(.006*K,.045*K,q[:,0])*hold*(1-ss(.02,.10,w[:,s.ix["Head"]]+.0)); far = smooth(far,b["ring"](.010))[:,0]*ss(0,.06,far); b["far"] = far
            chest = W[near][:,s.bust].sum(1) if s.bust else 0*h; m = np.where((a0 > .97)&(h > .34*s.L),1,s.share(q)*(1-ss(0,.12,chest))); m = smooth(m,b["ring"](.016))[:,0]; m = a0+(m-a0)*np.clip(far*1.5,0,1); low = np.where(q[:,1] > s.A[1],.105,.065)*K; blade = ss(.018*K,.078*K,q[:,0])*ss(s.A[2]-low-.040*K,s.A[2]-low+.040*K,q[:,2])*.88; old = w[:,s.ix[S+"Shoulder"]]/np.maximum(1-a0,1e-6); blade = smooth(blade,b["ring"](.012))[:,0]; blade = old+(blade-old)*np.clip(far*1.5,0,1)
            b["m"] = m; body = w.copy(); body[:,s.limb] = 0; z = body.sum(1,keepdims=True); body = np.where(z > 1e-6,body/np.maximum(z,1e-9),0); body[z[:,0] <= 1e-6,s.c] = 1; ch = np.zeros_like(w); ch[:,s.chain[S]] = w[:,s.chain[S]]; z = ch.sum(1,keepdims=True); ch = np.where(z > 1e-6,ch/np.maximum(z,1e-9),0); ch[z[:,0] <= 1e-6,s.ix[S+"Arm"]] = 1
            N = np.concatenate([body*((1-m)*(1-blade))[:,None]+ch*m[:,None],np.zeros((len(q),1))],1); N[:,s.ix[S+"Shoulder"]] += (1-m)*blade; x = np.clip(h/s.L,0,1); x = 1-x*x*(3-2*x); A = s.ix[S+"Arm"]; N[:,-1] = N[:,A]*x; N[:,A] *= 1-x; use = np.where(N.max(0) > 0)[0]; b["use"], b["W"] = use, N[:,use]                  # the last column turns with the arm but does not twist
            b["n"] = b["ring"](.011); B = smooth(q,b["n"]); pit = s.A+s.inn*.030*K+s.d*.045*K-np.array([0,0,.018])*K; b["pit"] = ss(.150*K,.078*K,np.linalg.norm(B-pit,axis=1)); b["top"] = ss(.100*K,.055*K,np.linalg.norm(B-s.A-np.array([-.015,0,.030])*K,axis=1)); b["rear"] = ss(.115*K,.055*K,np.linalg.norm(B-s.A-np.array([-.005,.040,-.070])*K,axis=1)); b["chest"] = ss(.110*K,.050*K,np.linalg.norm(B-s.A-np.array([-.010,-.050,-.050])*K,axis=1)); b["fine"] = np.einsum("nji,nj->ni",s.frames(b,B),q-B); f0 = s.field(B,s.REST); far_arm = s.field(B,dict(s.REST,alone=True)); f0 = far_arm+(f0-far_arm)*np.maximum(ss(0,.30,m),ss(-.075*K,-.035*K,q[:,2]-s.A[2]));          # skin that belongs to the ribs or the chest is measured without the arm that happens to hang beside it
            b["f0"] = smooth(f0,b["ring"](.017))[:,0]; s.b[S] = b; b["F0"] = s.frames(b,smooth(b["v"],b["n"]))
    def pose(s, D, P):
        """D: how far every bone has turned since rest (3x3 each). P: where every bone's head is now."""
        D, P = np.asarray(D,float), np.asarray(P,float); Rc = D[s.c]; s.Rc, s.Pc = Rc, P[s.c]; s.D, s.P = D[:s.n], P[:s.n]; s.now = {}
        for S, sg in (("Left",1),("Right",-1)):
            M = np.diag([sg,1,1.]); a, e, c = s.ix[S+"Arm"], s.ix[S+"ForeArm"], s.ix[S+"Shoulder"]; u = M@Rc.T@(P[e]-P[a]); u /= np.linalg.norm(u); g = float(ss(START,FULL,raised(u))); up0 = s.H[e]-s.H[a]; swing = arc(D[c]@up0,P[e]-P[a])@D[c]; rel = lambda R: M@Rc.T@R@M
            s.now[S] = dict(g=g,A=M@(Rc.T@(P[a]-P[s.c])+s.H[s.c]),R=rel(swing),Q=rel(D[c]),up=float(ss(START,100,raised(u))),soon=float(ss(START,66,raised(u))),over=float(ss(70,150,raised(u))),bunch=s.k["bunch"]*s.K*float(ss(70,165,raised(u))),swing=swing,M=M,u=u,P=P[a],a=a)
        return s
    def skin(s, p):
        """p: where plain skinning puts every skin point. Returns them with the shoulders put right."""
        p = np.array(p,float)
        for S, b in s.b.items():
            n = s.now[S]; b["out"] = None
            if n["g"] <= 0: continue
            D = np.concatenate([s.D,n["swing"][None]]); t = np.concatenate([s.P-np.einsum("nij,nj->ni",s.D,s.H[:s.n]),(n["P"]-n["swing"]@s.H[n["a"]])[None]]); x = blend(D[b["use"]],t[b["use"]],b["W"],b["v"]); q = ((x-s.Pc)@s.Rc+s.H[s.c])@n["M"]; e = .0015*s.K; q = b["smooth"](q,b["n"]); fa = b["far"][:,None]; fwd = float(np.clip(-n["u"][1],0,1))*n["up"]; pit = np.maximum(b["pit"]*n["soon"],b["top"]*n["over"])[:,None]; back = float(np.clip(n["u"][1]*2.5,0,1))*n["soon"]; tuck = np.maximum(np.maximum(b["chest"]*fwd,b["rear"]*back),.6*b["pit"]*n["soon"]*(1-n["over"]))[:,None]; ease = np.maximum(pit,tuck); f0 = b["f0"]*(1-.6*pit[:,0]); wide = .65*fa*np.sqrt(ease)
            for _ in range(b["ring"](.040)): q = q+(s.mean(b,q)-q)*wide                                   # pull the skin even first, so nothing overlaps
            for _ in range(10):
                f = s.field(q,n); G = np.stack([(s.field(q+d,n)-s.field(q-d,n))/(2*e) for d in np.eye(3)*e],1); l2 = (G*G).sum(1); q = q+G*(np.clip(.85*(f0-f)/np.maximum(l2,.35),-.015*s.K,.015*s.K)*b["far"])[:,None]; go = s.mean(b,q)-q; N = G/np.sqrt(np.maximum(l2,1e-9))[:,None]; q = q+(go-N*(go*N).sum(1,keepdims=True)*.7)*.6*fa*ease
            for _ in range(b["ring"](.016)): q = q+(s.mean(b,q)-q)*.6*fa*tuck                    # reaching forward or back squeezes the skin next to the arm: round it off
            q = q+np.einsum("nij,nj->ni",s.frames(b,q),b["fine"])*(1-.75*ease); y = (q@n["M"]-s.H[s.c])@s.Rc.T+s.Pc; k = fa*n["g"]; p[b["i"]] = p[b["i"]]*(1-k)+y*k; b["out"] = p[b["i"]]
        return p
    # ------------------------------------------------------------ clothes
    def wear(s, v, W, tri=None, stiff=False, k=14):
        """Ties clothes to the skin under them. W: weight per bone, which tells a sleeve (arm) from a vest (ribs), so neither grabs
        the skin of the other. tri: its triangles, to keep hems smooth. Returns what dress() needs, or None when the part is nowhere near a shoulder."""
        v = np.asarray(v,float); o = {}
        for S, b in s.b.items():
            lo, hi = b["v"][b["far"] > .02].min(0)-.05*s.K, b["v"][b["far"] > .02].max(0)+.05*s.K; i = np.where(((v > lo)&(v < hi)).all(1))[0]
            if len(i) == 0: continue
            mine = W[i][:,s.chain[S]].sum(1); I = np.zeros((len(i),k),int); w = np.zeros((len(i),k))
            for c in range(0,len(i),400): d = np.linalg.norm(v[i[c:c+400],None]-b["v"][None],axis=2)+.14*s.K*np.maximum(np.abs(mine[c:c+400,None]-b["m"][None])-.35,0); j = np.argpartition(d,k,1)[:,:k]; I[c:c+400] = j; q = np.take_along_axis(d,j,1); near = q.min(1,keepdims=True); w[c:c+400] = np.exp(-(q-near)/(.20*near+.005*s.K))/(q+.002)
            w /= w.sum(1,keepdims=True); far = (b["far"][I]*w).sum(1)
            h0 = None                                    # the outside layer of a vest or top: 1 there, 0 on its lining
            if mine.max() < .5 and tri is not None and not stiff: f = np.asarray(tri); a = np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); a = np.stack([sum(np.bincount(f[:,q],a[:,c],len(v)) for q in range(3)) for c in range(3)],1)[i]; e = v[i]-s.H[s.c]; h0 = ss(-.1,.4,(a*e*[1,1,0]).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(e[:,:2],axis=1),1e-12))
            if h0 is not None:                           # only where it runs on inside her at rest, with a soft edge
                m = np.zeros(len(v)); m[i] = (s.height(b,b["v"],v[i],far > .1)[0] < .001*s.K)*(far > .1)*(h0 > .5)*((b["pit"][I]*w).sum(1) > .15); f = np.asarray(tri); a, c = np.concatenate([f,f[:,[1,2,0]]]).T[:2]
                for _ in range(3): k_ = m.copy(); np.maximum.at(k_,a,m[c]*.75); np.maximum.at(k_,c,m[a]*.75); m = k_
                h0 = h0*m[i]; h0 = h0 if h0.max() > .3 else None
            if far.max() > .01: o[S] = dict(h0=h0,i=i,I=I,w=w,far=np.full(len(i),far.mean()) if stiff else far,off=np.einsum("nkji,nkj->nki",b["F0"][I],v[i,None]-b["v"][I]),v=v[i])
        if not o: return None
        e = None
        if tri is not None and not stiff: t = np.asarray(tri); e = np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); L = np.median(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)); e = np.unique(np.concatenate([e,e[:,::-1]]),axis=0); e = dict(ea=e[:,0],eb=e[:,1],deg=np.maximum(np.bincount(e[:,0],minlength=len(v)),1),times=int(np.clip((.012*s.K/L)**2*2,3,16)))
        return dict(s=o,stiff=stiff,e=e)
    def dress(s, o, p):
        """p: where plain skinning puts the part. Call after skin()."""
        if o is None: return p
        p = np.array(p,float); p0 = p.copy()
        for S, c in o["s"].items():
            b, n = s.b[S], s.now[S]
            if n["g"] <= 0 or b["out"] is None: continue
            Y = b["out"]; Fm = s.frames(b,b["smooth"](Y,b["n"])); c["N"] = Fm[c["I"]][...,2]; c["high"] = (c["off"][...,2]*c["w"]).sum(1); q = ((Y[c["I"]]+np.einsum("nkij,nkj->nki",Fm[c["I"]],c["off"]))*c["w"][...,None]).sum(1); k = (np.clip(c["far"]*1.3,0,1)*n["g"])[:,None]; q = p[c["i"]]*(1-k)+q*k
            if o["stiff"]: a, z = c["v"]-c["v"].mean(0), q-q.mean(0); U, _, Vt = np.linalg.svd(a.T@z); q = a@(U@np.diag([1,1,np.sign(np.linalg.det(U@Vt))])@Vt)+q.mean(0)
            p[c["i"]] = q
        if o["e"]:
            m = p-p0                                           # how far the cloth was moved, evened out along the cloth
            if np.abs(m).max() > 0:
                for _ in range(o["e"]["times"]): m = .4*m+.6*s.mean(o["e"],m)
                p = p0+m
                for S, c in o["s"].items():                    # and it keeps its height above the skin, so nothing pokes through
                    b, n = s.b[S], s.now[S]
                    if n["g"] <= 0 or b["out"] is None: continue
                    N = c["N"]; high = (((p[c["i"],None]-b["out"][c["I"]])*N).sum(2)*c["w"]).sum(1); d = (N*c["w"][...,None]).sum(1); d /= np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9); p[c["i"]] += d*(np.maximum(c["high"]-high,0)*np.clip(c["far"]*1.3,0,1)*n["g"])[:,None]
            for S, c in o["s"].items():                        # at rest the armhole of a vest runs on inside the closed armpit. When the arm goes up it has to come out, so its real hem shows
                b, n = s.b[S], s.now[S]
                if n["g"] <= 0 or b["out"] is None or c["h0"] is None: continue
                use = (c["far"] > .10)&(c["h0"] > 0); v = c["i"]; p1 = p.copy()
                for r in range(6):
                    h, N = s.height(b,b["out"],p[v],use); m = np.zeros_like(p); m[v] = N*(np.clip(.0065*s.K*c["h0"]-h,0,.012*s.K)*ss(.10,.45,c["far"])*n["g"]*use)[:,None]
                    if r < 4: m = .5*m+.5*s.mean(o["e"],m)
                    p = p+m
                    if r == 4:
                        m = p-p1
                        for _ in range(4): m = .5*m+.5*s.mean(o["e"],m)
                        p = p1+m
        return p
    def height(s, b, skin, pts, use):
        """How far points are above the skin, below 0 inside her, and which way is out."""
        from mathutils.bvhtree import BVHTree; B = BVHTree.FromPolygons(skin.tolist(),b["tri"].tolist()); N = s.frames(b,skin)[:,:,2]; h = np.zeros(len(pts)); o = np.zeros((len(pts),3))
        for i in np.where(use)[0]:
            c, f, k, d = B.find_nearest(pts[i].tolist())
            if c is not None: a = N[b["tri"][k]].mean(0); a = a+np.array(f); a /= max(np.linalg.norm(a),1e-9); q = pts[i]-np.array(c); h[i] = math.copysign(d,q@a); o[i] = q/h[i] if d > .0005 else a
        return h, o
    def under(s, parts, reach=.045):
        """Which skin near a shoulder lies under which clothes at rest. parts: {name: (rest points, triangles)}, clothes and armor that wear() took. Used by tuck()."""
        from mathutils.bvhtree import BVHTree; o = {}
        T = {n:(np.asarray(t),BVHTree.FromPolygons(np.asarray(v,float).tolist(),np.asarray(t).tolist()),np.asarray(v,float)) for n, (v, t) in parts.items()}
        for S, b in s.b.items():
            N = b["F0"][:,:,2]; L = []
            for i in np.where(b["far"] > .02)[0]:
                p = b["v"][i]
                for n, (t, tree, v) in T.items():
                    hit = tree.ray_cast((p-N[i]*.002*s.K).tolist(),N[i].tolist(),reach*s.K)
                    if hit[0] is None: continue
                    a = v[t[hit[2]]]; e, f, h = a[1]-a[0], a[2]-a[0], np.array(hit[0])-a[0]; q = np.linalg.lstsq(np.stack([e,f],1),h,rcond=None)[0]; L.append((i,n,t[hit[2]],(1-q[0]-q[1],q[0],q[1])))
            o[S] = {n:(np.array([l[0] for l in L if l[1] == n]),np.array([l[2] for l in L if l[1] == n]),np.array([l[3] for l in L if l[1] == n])) for n in T if any(l[1] == n for l in L)}
        return o
    def tuck(s, o, p, now, gap=.0016):
        """Last step: skin that belongs under clothes or armor and pokes through is pressed back under them. p: every skin point now. now: {name: points of that part now}. gap: in meters."""
        p = np.array(p,float)
        for S, c in o.items():
            b, n = s.b[S], s.now[S]
            if n["g"] <= 0 or not c: continue
            y = p[b["i"]]; N = s.frames(b,b["smooth"](y,b["n"]))[:,:,2]; push = np.zeros(len(y))
            for name, (i, t, w) in c.items(): d = ((now[name][t]*w[...,None]).sum(1)-y[i])*N[i]; np.maximum.at(push,i,np.clip(gap*s.K-d.sum(1),0,.016*s.K))
            for _ in range(2): push = np.maximum(push,s.mean(b,push[:,None])[:,0]*.9)
            p[b["i"]] = y-N*push[:,None]*n["g"]
        return p
