from body import *
PARTS = []
TRIS = {}                                                  # a character's own triangle budget: part name -> triangles. Body, Hands and Eyelids are keys too. Empty: the usual counts
BRA_SIDE = .62                                             # how steeply the top edge of the underwear falls toward the arm. Higher keeps it further out of the armpit
def add(name, v, t, uvl, W, tex, ol=.0030, smooth=True, n=None):
    v = np.asarray(v, np.float32); t = np.asarray(t, np.int64)
    if len(uvl) == len(v) and len(uvl) != 3*len(t): uvl = uvl[t.reshape(-1)]
    PARTS.append(dict(name=name, v=v, t=t, uv=np.asarray(uvl, np.float32), W=np.asarray(W, np.float32), tex=tex, ol=ol, smooth=smooth, n=n))
fuv = lambda v: np.stack([v[:,0],v[:,1]],1)
def head_uv(v):
    u = fuv(v); w = v[:,2] < hp((0,0,.004))[2]; u[w,0] = np.sign(v[w,0]+1e-6)*.092*HS; u[w,1] = hp((0,1.600,0))[1]; return u
import os, sys, pathlib
ONLY = tuple(q for q in os.environ.get("JONF_ONLY","").split(",") if q); STORE = pathlib.Path(__file__).resolve().parent.parent.parent/".cache"/pathlib.Path(sys.argv[0]).stem
def kept(name, make):
    """Edits do not start from scratch. JONF_ONLY=Hand_,Glove_ builds only parts whose names start like that and takes every other sculpted part from the last build. Without it everything is made and stored. Shared surfaces are called Body, Hands and so on."""
    f = STORE/(name+".npz")
    if ONLY and not name.startswith(ONLY) and f.exists(): d = np.load(f); return [d[k] for k in d.files]
    out = [np.asarray(q) for q in make()]; STORE.mkdir(parents=True,exist_ok=True); np.savez(f,*out); return out
def sm_part(name, fn, lo, hi, res, tris, tex, W=None, sided=False, ol=.0030, smooth=True, uv=None, nfix=None):
    lo, hi = fit(lo,hi) if lo[1] < 1.44 else (lo,hi)              # clothes follow whatever body is loaded
    def make(): v, t = surface(fn, lo, hi, res, TRIS.get(name,tris), sided); n = grad(fn, v, sided); return v, orient(v, t, n), (uv or fuv)(v), skin(v) if W is None else W(v), nfix(v, n) if nfix else np.zeros(0)
    v, t, u, w, n = kept(name,make); add(name, v, t, u, w, tex, ol, smooth, n if len(n) else None)
absx = lambda P: np.abs(P[...,0])
BAND = lambda P: 0.                                       # how much higher the lower edge of the upper underwear is than usual, in meters
HEAD_BOX = (.12,1.75,.12)                                  # how far the sampling of the head reaches. A bigger head needs more room for its nose
STRAP = lambda P: .066                                     # where the straps of the underwear run, in meters from the middle. A character whose top has slanted straps sets her own
X_, Y_, Z_ = (lambda P: P[...,0]), (lambda P: P[...,1]), (lambda P: P[...,2])
Rg = lambda f: (lambda P: f(absx(P), Y_(P), Z_(P)))
def shell(base, out, inn, region): return lambda P: np.maximum(np.maximum(base(P)-out, -(base(P)+inn)), region(P))
def sided_f(fn, s): return lambda P: np.maximum(fn(np.concatenate([absx(P)[...,None],P[...,1:]],-1)), .004-s*P[...,0])
def one(name, fn, s, lo, hi, *a, **k): sm_part(name, sided_f(fn, s), (lo[0] if s > 0 else -hi[0],lo[1],lo[2]), (hi[0] if s > 0 else -lo[0],hi[1],hi[2]), *a, sided=True, **k)
def cr(pts, n):
    P = np.array([pts[0]]+list(pts)+[pts[-1]], float); m = len(pts)-1; o = []
    for i in range(n+1): t = i/n*m; k = min(int(t),m-1); f = t-k; a,b,c,d = P[k:k+4]; o.append(.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3))
    return np.array(o)
def tube(pts, segs, rings=None, side=(1,0,0), twist=0.0, uw=.02):
    P = cr(pts, rings) if rings else np.array(pts, float); P[:,3:] = np.maximum(P[:,3:],.0006); side = np.array(side, float); rows = []
    for i, p in enumerate(P):
        t = P[min(i+1,len(P)-1),:3]-P[max(i-1,0),:3]; t /= np.linalg.norm(t); s = side-t*side.dot(t); s /= np.linalg.norm(s); f = np.cross(t, s); a = twist+2*np.pi*np.arange(segs)/segs
        rows.append(p[:3]+np.outer(np.cos(a)*p[3],s)+np.outer(np.sin(a)*p[4],f))
    v = np.concatenate(rows); T = []; uv = []; L = np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))])
    for i in range(len(P)-1):
        for k in range(segs):
            a,b,c,d = i*segs+k, i*segs+(k+1)%segs, (i+1)*segs+(k+1)%segs, (i+1)*segs+k; T += [(a,b,c),(a,c,d)]; u0,u1 = k*uw,(k+1)*uw; uv += [(u0,L[i]),(u1,L[i]),(u1,L[i+1]),(u0,L[i]),(u1,L[i+1]),(u0,L[i+1])]
    for e, base in ((0,0),(1,(len(P)-1)*segs)):
        for k in range(1,segs-1): T.append((base,base+k+1,base+k) if e == 0 else (base,base+k,base+k+1)); uv += [(0,L[-1]*e),(.01,L[-1]*e),(.02,L[-1]*e)]
    uv = np.array(uv); uv[:,1] = np.minimum(uv[:,1],.630); return v, np.array(T), uv
def hard(name, v, t, uv, W, tex, ol=.0030):
    v = np.asarray(v, float); c = v-v.mean(0)
    if np.einsum('ij,ij->i',c[t[:,0]],np.cross(c[t[:,1]],c[t[:,2]])).sum() < 0: t = t[:,::-1]; uv = uv.reshape(-1,3,2)[:,::-1].reshape(-1,2)
    add(name, v, t, uv, W(v) if callable(W) else W, tex, ol, False)
def boxm(c, s, ax=np.eye(3), taper=1.0):
    v = np.array([np.array(c)+ax@np.array([a*s[0]/2*(taper if b<0 else 1),b*s[1]/2,d*s[2]/2*(taper if b<0 else 1)]) for a in (-1,1) for b in (-1,1) for d in (-1,1)])
    T = []; uv = []
    for a,b,c_,d in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)): T += [(a,b,c_),(a,c_,d)]; uv += [(0,0),(.03,0),(.03,.03),(0,0),(.03,.03),(0,.03)]
    return v, np.array(T), np.array(uv)
def on(P0, off=0.0, base=None):
    base = base or (lambda q: d_body(np.concatenate([np.abs(q[...,:1]),q[...,1:]],-1))); p = np.array([P0],np.float32)
    for _ in range(40): g = np.stack([base(p+o)-base(p-o) for o in np.eye(3,dtype=np.float32)*.002],-1); g /= np.linalg.norm(g); p = p-g*base(p)[...,None]*.9
    n = g[0].astype(float); up = np.array([0,1,0.])-n*n[1]; up /= np.linalg.norm(up); return p[0]+n*off, np.stack([np.cross(up,n),up,n],1)
at = lambda c: (lambda v: np.repeat(skin(np.array([c],np.float32),noarm=True),len(v),0))
# ---------------------------------------------------------------- trousers
def seam_y(drop=.036):
    """Height where two trouser legs join: a little below the lowest point underwear can reach on this body."""
    h = np.arange(y(.43),y(.52),.001); P = np.stack(np.meshgrid([0.],h,np.arange(-.14,.12,.004),indexing="ij"),-1)[0].astype(np.float32); return float(h[(d_under(P) < .0034).any(1)][0])-drop
def trousers(us, off, top, hem, out=0.0, gap=.0035, drop=.036, snug=False, bridge=.110):
    """Shared cut for every pair of trousers. us: (height, looseness) down the leg. off: how far the cloth stands off hips, seat and thighs. top, hem: waist and ankle, as height fractions. drop: how far below the underwear the legs join. snug: follows the skin down to the ankle. bridge: how far below the seam the cloth still spans the gap between the legs.
    Returns the whole garment and the same shape without waist, hem and leg gap, for things that sit on the cloth."""
    lc = lambda u: V(float((LO(u)+LI(u))/2*T),y(u),float((LF(u)+LB(u))/2*T)); lr = lambda u: float((LO(u)-LI(u))/2*T); SY = seam_y(drop); wide = .55*float(GC[0])
    lg = lambda P: path(P,[(lc(u)+V(out,0,0),lr(u)+b) for u, b in us],.05)
    def pb(P):                                                  # skin plus cloth, joined with a loose leg that takes over above the knee
        Y = Y_(P); c = wide*ss(SY-bridge,SY+.010,Y)*ss(y(.552),y(.522),Y); q = np.concatenate([np.sqrt(P[...,:1]**2+c[...,None]**2),P[...,1:]],-1).astype(np.float32)          # in the middle it takes the shape a little further out, so seat and thighs are bridged like cloth does, easing out below the seam
        k = .026+.044*np.exp(-((Y-FOLD_Y+.015)/.045)**2)*ss(.005,-.045,Z_(P))*ss(GC[0]+.065,GC[0]+.015,absx(P))                                                                  # cloth hangs from the seat to the thigh, so the fold below it turns into a soft slope
        return sm(np.minimum(d_under(P),d_under(q))-off+(0 if snug else .060)*ss(y(.375),y(.330),Y),np.minimum(lg(P),lg(q)),k)
    slit = lambda P: np.hypot(X_(P),np.maximum(Y_(P)-(SY-gap),0))-gap                                                    # a round-topped gap, so the seam is an arch and not a step
    return (lambda P: np.maximum(smx(pb(P),-slit(P),.010),np.maximum(Y_(P)-y(top),y(hem)-Y_(P)))), pb
def pants_w(v):
    """Bone weights for trousers: the same as the skin, except over the middle of the seat, which the cloth spans. There it takes the weights from a little further out and passes slowly from left to right. A quick change there crumples the cloth in a hop."""
    v = np.asarray(v,float); w = skin(v,noarm=True); q = v.copy(); q[:,0] = np.sqrt(v[:,0]**2+(.55*GC[0])**2); u = skin(q,noarm=True); l = ss(-.80*GC[0],.80*GC[0],v[:,0]); SY = seam_y()
    for n, i in BI.items():
        if not n.startswith("Left") and not n.endswith("_L"): continue
        j = BI["Right"+n[4:] if n[:4] == "Left" else n[:-1]+"R"]; t = u[:,i]+u[:,j]; u[:,i], u[:,j] = t*l, t*(1-l)
    m = (ss(.005,-.045,v[:,2])*ss(SY+.010,SY+.060,v[:,1]))[:,None]; return w*(1-m)+u*m
def pants_part(name, fn, lo, hi, tris, tex="Pants"): sm_part(name,fn,lo,hi,.0050,tris,tex,W=pants_w,nfix=lambda v, n: n)                 # normals come from the shape itself, not from the triangles, so the toon shadow has a clean edge
# ---------------------------------------------------------------- body pieces
def body_parts(fine=False):
    """fine: hands and underwear with three times the triangles and softer edges, for a character who is judged up close. Her head gets twice the triangles."""
    whole = lambda fn, w, *a: (lambda v, t: (lambda n: (v,orient(v,t,n),n,w(v)))(grad(fn,v)))(*solid(fn,*a)); v, t, n, W_ = kept("Body",lambda: whole(d_body,skin,(0,0,-.20),(.46,1.50,.22),.0050,TRIS.get("Body",46000))); c = v[t].mean(1); ax, ay = np.abs(c[:,0]), c[:,1]; q = np.stack([ax,ay,c[:,2]],1); L = c[:,0] >= 0
    arm = arm_mask(q) > .5; fore = arm&((q-J["ForeArm"])@d2 > 0); leg = (ay < y(.468))&~arm; shin = ay < J["Leg"][1]; neck = (ay > y(.826))&(ax < .07); reg = {"Torso":~arm&~leg&~neck,"Neck":neck}
    for s, m in (("L",L),("R",~L)): reg.update({"Arm_Upper_"+s:arm&~fore&m,"Arm_Fore_"+s:fore&m,"Leg_Thigh_"+s:leg&~shin&m,"Leg_Shin_"+s:leg&shin&m})
    for k, m in reg.items(): u, i = np.unique(t[m],return_inverse=True); tt = i.reshape(-1,3); vv = v[u]; fz = np.cross(vv[tt[:,1]]-vv[tt[:,0]],vv[tt[:,2]]-vv[tt[:,0]])[:,2]; uvl = fuv(vv)[tt.reshape(-1)]; uvl[np.repeat(fz < 0,3),0] += 1.24; add(k+"_Flesh",vv,tt,uvl,W_[u],"Skin",.0024,n=n[u])
    v, t, n, w = kept("Hand_",lambda: whole(d_hand,skin_hand,(.18,.70,-.10),(.60,1.02,.12),*((.0021,TRIS.get("Hands",8000)) if fine else (.0030,2400))))
    for s, m in (("L",1),("R",-1)): tt = t[v[t].mean(1)[:,0]*m > 0]; u, i = np.unique(tt,return_inverse=True); add(f"Hand_{s}_Flesh",v[u],i.reshape(-1,3),fuv(v[u]),w[u],"Skin",.0018,n=n[u])
    sm_part("Head_Flesh",d_head,(0,1.38,-.17*max(1,SH["ribs"]*1.08)),HEAD_BOX,*((.0024,16000) if fine else (.0028,11000)),"Face",W=lambda v: only("Head",v),nfix=face_n,uv=head_uv,ol=.0024)
    patch("Eyelids",0,EY+.010*KS,.236*KS,.150*KS,.0014,"Lids",*TRIS.get("Eyelids",(44,28)))
    for s, m in (("L",1),("R",-1)): patch(f"Eye_{s}_Iris",EX*m,EY,.074*KS,.080*KS,.0007,"Iris")
    def bra(P):                                                 # the straps are narrow and thin, so the straps of a top always hide them, also when she bends
        up = np.where(P[...,2] > .012,y(.7255)+.60*np.minimum(absx(P),.064)-BRA_SIDE*np.maximum(absx(P)-.070,0),y(.716)); d = d_trunk(P); up = up if not fine else (lambda k: (y(.7255)+.60*np.minimum(absx(P),.064)-BRA_SIDE*np.maximum(absx(P)-.070,0))*k+y(.716)*(1-k))(ss(-.030,.034,P[...,2])); cut = np.minimum(np.maximum(P[...,1]-up,absx(P)-.17*max(1,SH["ribs"]*1.08)),np.maximum(np.maximum(P[...,1]-y(.850),y(.71)-P[...,1]),np.abs(absx(P)-STRAP(P))-.0050))
        return np.maximum(np.maximum(d-.0034+.0014*ss(0,.012,P[...,1]-up),-(d+.005)),np.maximum(min(y(.6750),BUST_LOW+.002)+BAND(P)-P[...,1],cut))
    brief = lambda P: np.maximum(np.maximum(d_under(P)-.0034,-(d_under(P)+.005)),np.maximum(P[...,1]-y(.548),brief_low(P)-P[...,1]))
    na = lambda v: skin(v,noarm=True); sm_part("Underwear_Top",bra,(0,BUST_LOW-.03,-.14),(.24,1.47,.24),*((.0025,15000) if fine else (.0036,8000)),"Under",W=na,ol=.0012); sm_part("Underwear_Bottom",brief,(0,.74,-.19),(.20,.97,.12),*((.0027,10000) if fine else (.0036,6000)),"Under",W=na,ol=.0012)
def face_n(v, n):
    b = v-hp((0,1.690,-.03)); b[:,1] *= .55; b /= np.linalg.norm(b,axis=1,keepdims=True); w = (ss(-.02,.05,v[:,2])*.95)[:,None]; m = n*(1-w)+b*w; return m/np.linalg.norm(m,axis=1,keepdims=True)
EX, EY = .0385*HS, float(hp((0,1.6680,0))[1])
def patch(name, cx, cy, w, h, lift, tex, nx=14, ny=12):
    gx, gy = np.meshgrid(np.linspace(cx-w/2,cx+w/2,nx+1),np.linspace(cy-h/2,cy+h/2,ny+1)); p = np.stack([np.abs(gx.ravel()),gy.ravel(),np.full(gx.size,.13)],-1).astype(np.float32)
    for _ in range(70): p[:,2] -= np.clip(d_head(p),-.004,.01)*.8
    p[:,0] = gx.ravel(); n = grad(d_head,p); v = p+n*lift; i = np.arange((nx+1)*(ny+1)).reshape(ny+1,nx+1); a,b,c,d = i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,1:].ravel(),i[1:,:-1].ravel()
    add(name,v,np.concatenate([np.stack([a,b,c],1),np.stack([a,c,d],1)]),fuv(v),only("Head",v),tex,0,True,face_n(v,n))
# ---------------------------------------------------------------- ears and tail
def ears(notch=True, rings_=2):
    for s, n in ((1,"L"),(-1,"R")):
        c = hp((s*.106,1.846,-.018)).astype(float); up = np.array([s*.66,.75,-.02]); up /= np.linalg.norm(up); f = np.array([s*.12,.10,1.]); f = f-up*f.dot(up); f /= np.linalg.norm(f); r = np.cross(up,f); R = .118; m = 11; Z = lambda v: c+(np.asarray(v)-c)*KS
        an = np.arange(m)/m*2*np.pi+np.pi/2; k = np.ones(m)
        if notch and s < 0: k[[8]] = .72
        ring = lambda rad, dep, kk=k: np.stack([c+(r*math.cos(a)*rad*q*.98+up*math.sin(a)*rad*q*1.02)+f*dep for a, q in zip(an,kk)])
        def disc(rows, tip0, tip1):
            v = np.concatenate([[tip0],*rows,[tip1]]); T = []; N = len(rows)
            for i in range(m): T.append((0,1+i,1+(i+1)%m)); T.append((1+N*m,1+(N-1)*m+(i+1)%m,1+(N-1)*m+i))
            for j in range(N-1):
                for i in range(m): a,b,c_,d = 1+j*m+i,1+j*m+(i+1)%m,1+(j+1)*m+(i+1)%m,1+(j+1)*m+i; T += [(a,d,c_),(a,c_,b)]
            return v, np.array(T)
        W = lambda v: only(f"Jiggle_Ear_{n}",v)
        v, T = disc([ring(R*.62,-.030),ring(R,-.006),ring(R*1.0,.010),ring(R*.80,.012),ring(R*.72,-.004)],c-f*.036,c-f*.012); q = (v-c); hard(f"Ear_{n}",Z(v),T,np.stack([q@r,q@up],1)[T.reshape(-1)],W,"Fur")
        v, T = disc([ring(R*.79,.0130),ring(R*.5,.0000)][::-1],c-f*.0055,c+f*.000); v, T = np.concatenate([[c-f*.004],ring(R*.45,.001),ring(R*.80,.0135)]), np.array([(0,1+i,1+(i+1)%m) for i in range(m)]+[x for i in range(m) for x in ((1+i,1+m+i,1+m+(i+1)%m),(1+i,1+m+(i+1)%m,1+(i+1)%m))]); q = v-c; add(f"Ear_{n}_Inner",Z(v),T,np.stack([q@r*s,q@up],1)[T.reshape(-1)],W(v),"EarIn",0,False)
        for j in range(rings_ if s > 0 else 1):
            a = an[(1 if s > 0 else 9)] + j*.42*(-1 if s > 0 else 1) - (2.2 if s > 0 else -2.3); p = c+r*math.cos(a)*R*.95+up*math.sin(a)*R*.95; e = (p-c)/np.linalg.norm(p-c); ringpts = [(*(p+e*.012+(e*math.cos(b)+f*math.sin(b))*.017),.0048,.0048) for b in np.linspace(0,2*np.pi,9)]
            tv, tt, tu = tube(ringpts,4,side=r); hard(f"Ear_{n}_Ring_{j+1:02d}",Z(tv),tt,tu,W,"Brass",.0014)
def tail(tex="Fur", wrap=True):
    P = [(*p,r,r) for p, r in zip(TAIL,(.024,.021,.019,.0165,.014,.0105,.003))]; W = chain_w([f"Jiggle_Tail_{i+1}" for i in range(6)],TAIL,.5)
    W0 = W
    def W(v):                                                   # the buried root follows the hips, so it never swings out of her back
        w = W0(v); v = np.asarray(v,float); f = ss(-.165,-.118,v[:,2])[:,None]*(np.abs(v[:,0]) < .05)[:,None]*(v[:,1] > y(.47))[:,None]; h = np.zeros_like(w); h[:,BI["Hips"]] = 1; return w*(1-f)+h*f
    P[0] = (0,y(.556),-.045,.025,.025); hard("Tail",*tube(P,6,13,side=(1,0,0)),W,tex); C = cr([np.array(p) for p in P],60)
    for i, (a, b, g, tx) in enumerate(((31,33,.0065,"Brass"),(35,36,.0060,"Brass"),(44,50,.0040,"Wrap"))): hard(f"Tail_Band_{i+1:02d}",*tube([(*C[k][:3],C[k][3]+g,C[k][4]+g) for k in ((a,b) if b-a < 4 else (a,a+2,a+4,b))],6,side=(1,0,0)),W,tx,.0020)
# ---------------------------------------------------------------- hair
hq = lambda p: (*hp(p[:3]),p[3]*HS,p[4]*HS); HW = lambda v: only("Head",v)
def lock(name, pts, W=HW, rings=6, side=(1,0,0), segs=4, tex="Hair"): hard("Hair_"+name,*tube([hq(p) for p in pts],segs,rings,side,0.0,.024),W,tex)
def crown():
    for i, (x, dx, up, z) in enumerate(((-.030,-.052,1.868,-.070),(.012,.030,1.884,-.060),(.040,.075,1.858,-.074),(-.004,-.020,1.850,-.110))): lock(f"Crown_{i+1:02d}",[(x*.5,1.822,.000,.020,.010),(x,1.846,z*.45,.026,.014),((x+dx)/2,(1.846+up)/2+.006,z*.85,.018,.011),(dx,up,z*1.35,.001,.001)],HW,5,(1,0,0))
def side_w(s):
    n = "L" if s > 0 else "R"; f = chain_w([f"Jiggle_Side_{n}",f"Jiggle_Side_{n}_2"],[hp((s*.088,1.690,.040)),hp((s*.086,1.590,.050)),hp((s*.080,1.470,.060))],.7)
    def g(v): w = ss(hp((0,1.715,0))[1],hp((0,1.640,0))[1],np.asarray(v)[:,1])[:,None]; return only("Head",v)*(1-w)+f(v)*w
    return g
def back_w(v): f = chain_w(["Jiggle_Back_1","Jiggle_Back_2"],[hp((0,1.690,-.100)),hp((0,1.590,-.110)),hp((0,1.480,-.110))],.7)(v); w = ss(hp((0,1.715,0))[1],hp((0,1.630,0))[1],np.asarray(v)[:,1])[:,None]; return only("Head",v)*(1-w)+f*w
def cap(front=1.728):
    def hl(P): q = (P-HC)/HS+HC0; x,y,z = np.abs(q[...,0]),q[...,1],q[...,2]; return np.where(z > 0,front+.050*ss(0,.06,z)-.050*ss(.045,.080,x),front-.115*ss(0,-.06,z))-y
    fn = lambda P: np.maximum(np.maximum(d_scalp(P)-.0190,-(d_scalp(P)+.010)),hl(P)); v, t = surface(fn,(0,1.40,-.18),(.14,1.78,.15),.0050,420); n = grad(d_scalp,v); t = orient(v,t,n)
    uv = np.stack([np.arctan2(v[:,0],v[:,2]+.02)*.12,hp((0,1.83,0))[1]-v[:,1]],1); add("Hair_Cap",v,t,uv,HW(v),"Hair",.0030,False)
def bangs(kind):
    B_ = {"part": [(-.079,1.625,.042,.021),(-.052,1.674,.088,.029),(-.016,1.702,.106,.021),(.022,1.654,.111,.031),(.067,1.640,.074,.027)],
          "sweep":[(-.079,1.645,.042,.021),(-.054,1.706,.086,.025),(-.022,1.692,.106,.022),(.022,1.660,.113,.037),(.069,1.602,.072,.030)],
          "blunt":[(-.079,1.640,.044,.023),(-.047,1.688,.092,.028),(-.002,1.680,.111,.030),(.043,1.690,.094,.026),(.079,1.640,.044,.023)]}[kind]
    px = {"part":.018,"sweep":-.030,"blunt":0}[kind]
    for i, (x, y, z, w) in enumerate(B_):
        y = y+.010
        x1 = px+(x-px)*.30; lock(f"Bang_{i+1:02d}",[(x1,1.832,.018,w*.75,.012),(px+(x-px)*.76,1.823,z*.62,w*1.10,.015),(px+(x-px)*1.02,1.782,z*.88,w*1.22,.015),(x*1.05,(y+1.778)/2,z*.96,w*1.0,.012),(x*.98+(.006 if x > px else -.006),y,z*.985,.001,.001)],rings=6)
def sides(kind):
    for s, n in ((1,"L"),(-1,"R")):
        W = side_w(s)
        if kind == "wolf":
            lock(f"Side_{n}_01",[(s*.050,1.826,.020,.020,.014),(s*.092,1.776,.040,.026,.019),(s*.101,1.690,.050,.026,.019),(s*.096,1.610,.058,.022,.016),(s*.082,1.545,.066,.014,.010),(s*.104,1.500,.070,.001,.001)],W,8,(.3,0,1))
            lock(f"Side_{n}_02",[(s*.056,1.828,-.010,.026,.014),(s*.104,1.766,.000,.034,.021),(s*.112,1.670,.000,.034,.021),(s*.112,1.595,-.004,.024,.016),(s*.150,1.545,-.006,.001,.001)],W,7,(0,0,1))
        elif kind == "long":
            lock(f"Side_{n}_01",[(s*.050,1.826,.020,.020,.014),(s*.094,1.776,.036,.027,.019),(s*.103,1.690,.046,.026,.019),(s*.098,1.590,.056,.024,.017),(s*.088,1.490,.076,.020,.013),(s*.080,1.390,.086,.001,.001)],W,9,(.3,0,1))
            lock(f"Side_{n}_02",[(s*.056,1.828,-.010,.026,.014),(s*.102,1.766,.000,.032,.020),(s*.108,1.680,-.004,.030,.018),(s*.104,1.610,-.010,.001,.001)],W,6,(0,0,1))
        else:
            lock(f"Side_{n}_01",[(s*.050,1.826,.020,.020,.014),(s*.092,1.776,.040,.026,.018),(s*.100,1.690,.050,.022,.016),(s*.092,1.620,.060,.013,.010),(s*.084,1.572,.068,.001,.001)],W,7,(.3,0,1))
            lock(f"Side_{n}_02",[(s*.056,1.828,-.006,.026,.012),(s*.098,1.768,.004,.034,.015),(s*.103,1.690,.000,.034,.014),(s*.100,1.640,-.006,.022,.010),(s*.098,1.596,.004,.001,.001)],W,7,(0,0,1))
def back(kind):
    if kind == "wolf":
        for i, (x, y, w, dx) in enumerate(((-.082,1.545,.032,-.040),(-.044,1.490,.036,-.018),(0,1.450,.036,.006),(.044,1.490,.036,.020),(.082,1.545,.032,.042))): z = -.108+.45*abs(x); lock(f"Back_{i+1:02d}",[(x*.5,1.828,-.050,w*.8,.014),(x*1.05,1.770,z*.98,w*1.15,.022),(x*1.15,1.670,z*1.08,w*1.15,.024),(x*1.10,1.580,z*1.02,w*.85,.018),(x+dx,y,z*1.12,.001,.001)],back_w,8,(1,0,x*4))
        for i, (x, y) in enumerate(((-.060,1.640),(.012,1.625),(.066,1.645))): z = -.128+.35*abs(x); lock(f"Back_Top_{i+1:02d}",[(x*.4,1.838,-.030,.022,.014),(x,1.800,z*.85,.034,.018),(x*1.35,1.730,z*1.05,.030,.017),(x*1.9,y,z*1.12,.001,.001)],HW,6,(1,0,x*4))
    else:
        for i, x in enumerate((-.074,-.036,0,.036,.074)): z = -.104+.42*abs(x); lock(f"Back_{i+1:02d}",[(x*.6,1.760,z*1.02,.022,.012),(x*1.08,1.700,z*1.10,.026,.016),(x*1.0,1.640,z*1.02,.020,.013),(x*.9,1.600,z*.92,.001,.001)],HW,5,(1,0,x*4))
def pony():
    W = chain_w([f"Jiggle_Pony_{i+1}" for i in range(5)],PONY,.5); U = [uh(p) for p in PONY]
    for i, (ox, oz, w, lift, tip) in enumerate(((0,0,.048,0,(.01,0,.0)),(-.036,.014,.036,.004,(-.060,.06,.03)),(.042,.010,.036,.006,(.075,.05,.0)),(.004,-.034,.036,.010,(-.01,-.05,-.03)),(-.020,-.014,.030,.020,(-.085,.16,-.01)))):
        g = lambda k, m, a, b: (*(U[k]+np.array([ox*m,lift*m,oz*m])),a,b); lock(f"Pony_{i+1:02d}",[(*U[0],.016,.014),g(1,.8,w*.9,w*.62),g(2,1.05,w*1.2,w*.75),g(3,1.1,w*1.0,w*.62),g(4,.9,w*.66,w*.42),(*(U[5]+np.array(tip)),.001,.001)],W,10,(1,0,.2))
    e = (U[1]-U[0])/np.linalg.norm(U[1]-U[0]); lock("Tie",[(*(U[0]-e*.004),.026,.024),(*(U[0]+e*.024),.026,.024)],HW,1,segs=8,tex="Trim")
def braid():
    U = [uh(p) for p in (hp((.060,1.655,-.085)),V(.128,1.340,.020),V(.092,1.250,.118),V(.100,1.120,.212),V(.112,.985,.200))]
    P = cr([np.array([*u,0,0]) for u in U],9); W = lambda v: only("Jiggle_Side_L_2",v)*.0+chain_w(["Jiggle_Side_L","Jiggle_Side_L_2"],[hp((.088,1.69,.04)),hp((.086,1.59,.05)),hp((.08,1.47,.06))],.7)(v)
    for i in range(8):
        a, b = P[i][:3], P[i+1][:3]; k = 1-.05*i; o = np.array([.010*(1 if i%2 else -1),0,0]); lock(f"Braid_{i+1:02d}",[(*(a+o),.012*k,.012*k),(*((a+b)/2+o*1.4),.031*k,.028*k),(*(b-o*.4+(b-a)*.25),.010*k,.010*k)],W,3)
    e = P[-1][:3]; lock("Braid_Tie",[(*(e+(0,.004,0)),.019,.018),(*(e-(0,.014,0)),.019,.018)],W,1,segs=7,tex="Trim"); lock("Braid_Tip",[(*(e-(0,.010,0)),.014,.014),(*(e-(0,.045,0)),.026,.022),(*(e-(-.004,.095,0)),.001,.001)],W,4)
# ---------------------------------------------------------------- cloaks, hoods, pouches, buckles and antennae (first used by the Scout)
def loop_mesh(R, ring=False, uv=None, uw=.02):
    """Skin over a row of closed outlines. R: (rows, points, 3). ring: the last row joins the first, as in a hood or a buckle, else both ends get a lid. uv: (rows+1, points+1, 2) or nothing."""
    R = np.asarray(R,float); k, m = R.shape[:2]; T = []; U = []; L = np.r_[0,np.cumsum(np.linalg.norm(np.diff(R.mean(1),axis=0),axis=1))]
    if uv is None: uv = np.stack(np.meshgrid(np.r_[L,L[-1]+.01],np.arange(m+1)*uw,indexing="ij")[::-1],-1)
    for i in range(k if ring else k-1):
        for j in range(m): a, b, c, d = i*m+j, i*m+(j+1)%m, ((i+1)%k)*m+(j+1)%m, ((i+1)%k)*m+j; T += [(a,b,c),(a,c,d)]; q = uv[i,j], uv[i,j+1], uv[i+1,j+1], uv[i+1,j]; U += [q[0],q[1],q[2],q[0],q[2],q[3]]
    if not ring:
        for e, i in ((0,0),(1,k-1)):
            for j in range(1,m-1): b = i*m; T.append((b,b+j+1,b+j) if e == 0 else (b,b+j,b+j+1)); U += [uv[i,0]]*3
    return R.reshape(-1,3), np.array(T), np.array(U)
def pad(c, s, ax=np.eye(3), rows=((-.5,.84),(-.38,1.),(.38,1.),(.5,.84)), m=12, e=4., lean=0.):
    """A block with soft corners: pouches, cases, plates. rows: (height, size) from bottom to top, as shares of s. lean: how far the top tips outward."""
    a = (np.arange(m)+.5)/m*2*np.pi; x = np.sign(np.cos(a))*np.abs(np.cos(a))**(2/e); z = np.sign(np.sin(a))*np.abs(np.sin(a))**(2/e); return loop_mesh([np.asarray(c)+(np.stack([x*s[0]/2*g,0*x+h*s[1],z*s[2]/2*g+lean*h],1))@np.asarray(ax).T for h, g in rows])
def frame_buckle(p, ax, w, h, r=.0042, m=5):
    """A brass frame with round corners and its pin. Returns two meshes."""
    a = (np.arange(12)+.5)/12*2*np.pi; X = np.sign(np.cos(a))*np.abs(np.cos(a))**.42*w/2; Y = np.sign(np.sin(a))*np.abs(np.sin(a))**.42*h/2; o = np.stack([X,Y,0*X],1); q = o/np.linalg.norm(o,axis=1,keepdims=True); b = np.arange(m)/m*2*np.pi
    R = np.stack([o[i]+q[i]*np.cos(b)[:,None]*r+np.array([0,0,1.])*np.sin(b)[:,None]*r*.8 for i in range(12)])@np.asarray(ax).T+p; return loop_mesh(R,True), boxm(np.asarray(p)+ax[:,0]*w*.08+ax[:,2]*r*.7,(w*.86,h*.13,r*1.1),ax)
def sheet(P, thick, keep=None, uv=None, inside=(0,0), rim=(0,0)):
    """A thin closed cloth from a net of points. P: (columns, rows, 3), the outer face. keep: which squares exist (columns-1, rows-1), so a slit stays open. inside: shift of the texture for the lining, rim: texture spot of the edges.
    Returns points, triangles, texture coordinates per corner and normals."""
    P = np.asarray(P,float); m, n = P.shape[:2]; N = np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N /= np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9); keep = np.ones((m-1,n-1),bool) if keep is None else keep
    if (N*(P-P.mean((0,1)))*[1,0,1]).sum() < 0: P, N, keep = P[::-1], N[::-1], keep[::-1]; uv = uv[::-1]; N = np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)); N /= np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
    i, j = np.where(keep); a, b, c, d = i*n+j, (i+1)*n+j, (i+1)*n+j+1, i*n+j+1; O = np.concatenate([np.stack([a,b,c],1),np.stack([a,c,d],1)]); K = m*n; V_ = np.concatenate([P.reshape(-1,3),(P-N*thick).reshape(-1,3)]); q = uv.reshape(-1,2); E = np.concatenate([O[:,[0,1]],O[:,[1,2]],O[:,[2,0]]]); have = set(map(tuple,E)); E = np.array([x for x in E if (x[1],x[0]) not in have])
    T = np.concatenate([O,O[:,::-1]+K,np.stack([E[:,1],E[:,0],E[:,0]+K],1),np.stack([E[:,1],E[:,0]+K,E[:,1]+K],1)]); U = np.concatenate([q[O].reshape(-1,2),q[O[:,::-1]].reshape(-1,2)+inside,np.tile(rim,(len(E)*6,1))]); use, t = np.unique(T,return_inverse=True)
    return V_[use], t.reshape(-1,3), U, np.concatenate([N.reshape(-1,3),-N.reshape(-1,3)])[use]
def drape(P, keep, body, steps=160, pull=.5, hold=None):
    """Lets a net of cloth settle on her: evens it out and pushes it off the body again. body: distance that must stay above 0. hold: 1 where a point keeps its place, such as the hem."""
    P = np.asarray(P,float).copy(); m, n = P.shape[:2]; on = np.zeros((m,n,4),bool); on[1:,:,0] = on[:-1,:,1] = on[:,1:,2] = on[:,:-1,3] = True
    if keep is not None:                                    # the two sides of a slit do not pull on each other
        k = np.pad(keep,1); on[1:,:,0] &= k[1:-1,:-1]|k[1:-1,1:]; on[:-1,:,1] &= k[1:-1,:-1]|k[1:-1,1:]; on[:,1:,2] &= k[:-1,1:-1]|k[1:,1:-1]; on[:,:-1,3] &= k[:-1,1:-1]|k[1:,1:-1]
    side = on[...,:2].all(2); long_ = on[...,2:].all(2); hold = np.zeros((m,n)) if hold is None else hold
    def out(P):
        q = P.reshape(-1,3).astype(np.float32); d = body(q); i = np.where(d < 0)[0]
        if len(i): g = np.stack([body(q[i]+o)-body(q[i]-o) for o in np.eye(3,dtype=np.float32)*.003],-1); g /= np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); q[i] -= g*d[i,None]
        return q.reshape(m,n,3).astype(float)
    for s in range(steps):
        a = np.zeros_like(P); w = np.zeros((m,n,1)); a[1:-1] += (P[2:]+P[:-2])*side[1:-1,:,None]; w[1:-1] += 2*side[1:-1,:,None]; a[:,1:-1] += (P[:,2:]+P[:,:-2])*long_[:,1:-1,None]; w[:,1:-1] += 2*long_[:,1:-1,None]; ok = w[...,0] > 0; mean = np.where(ok[...,None],a/np.maximum(w,1),P); P = P+(mean-P)*pull*(1-hold)[...,None]; P = out(P)
    return out(out(P))
def feather(pts, n=14, stem=.34, thick=.0036, tooth=1.7, flat=(0,0,1), wide=1.):
    """An antenna: a smooth stem that opens into a flat feather with a few big teeth on both sides. pts: (x, y, z, half width) from root to tip. flat: the way its flat side looks."""
    C = cr(pts,n); W = np.maximum(C[:,3],.0008); C = C[:,:3]; T_ = np.gradient(C,axis=0); T_ /= np.linalg.norm(T_,axis=1,keepdims=True); S_ = np.cross(np.broadcast_to(np.asarray(flat,float),T_.shape),T_); S_ /= np.linalg.norm(S_,axis=1,keepdims=True); Q = np.cross(T_,S_); s = np.linspace(0,1,n+1); V_ = []; F_ = []; U = []; at_ = lambda p, u: (V_.append(p),U.append(u),len(V_)-1)[2]
    th = thick*(1-.55*s); top = [at_(C[k]+Q[k]*th[k],(0,s[k])) for k in range(n)]; low = [at_(C[k]-Q[k]*th[k],(0,s[k])) for k in range(n)]; tip = at_(C[n],(0,1)); E = {}
    for g in (1,-1):
        notch = [at_(C[k]+S_[k]*g*(W[k] if s[k] <= stem else W[k]*.36),(g*.45,s[k])) for k in range(n)]; E[g] = notch
        for k in range(n):
            big = s[k] >= stem-1e-6; e = at_(C[k]*.02+C[k+1]*.98+S_[k]*g*(W[k]*.60+W[min(k+1,n)]*.40)*tooth*.62*wide if big else (C[k]+C[k+1])/2+S_[k]*g*W[k],(g*(.95 if big else .45),s[k]+.6/n)); nx = notch[k+1] if k < n-1 else tip; t1, l1 = (top[k+1],low[k+1]) if k < n-1 else (tip,tip)
            for c0, c1, f in ((top[k],t1,g > 0),(low[k],l1,g < 0)):
                for tr in ((c0,notch[k],e),(c0,e,c1),(e,nx,c1)):
                    if len(set(tr)) == 3: F_.append(tr if f else tr[::-1])
    a, b, c, d = top[0], E[1][0], low[0], E[-1][0]; F_ += [(a,d,b),(c,b,d)]; F_ = np.array(F_); return np.array(V_), F_, np.array(U,float)[F_.reshape(-1)]
