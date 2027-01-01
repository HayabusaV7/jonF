"""Jon's sword "Moonfall": a hand and a half sword in separate, closed, labeled parts.  python sword.py <out folder> <folder with the world textures> [shots]
The blade runs along +Z, its edges along X, and the right hand closes at the origin. Meters. Names: SM_Moonfall_<part>."""
import bpy, bmesh, sys, os, math, json, random
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import look as K; from look import Mesh, R
out, TEX = [os.path.abspath(a) for a in sys.argv[1:3]]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rnd = random.Random(3); PARTS = []
Z0, Z1, TIP = .068, .80, .915                                  # where the blade starts, where the point starts, the tip
def part(name, M, mat, soft=38.):
    me = M.build("SM_Moonfall_"+name,soft); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); n = K.closed(me); print(f"{name:12} {len(me.polygons):5} faces  open edges {n}"); assert n == 0, name; o = K.obj("SM_Moonfall_"+name,me,mat,TEX); PARTS.append(o); return o
# ---------------------------------------------------------------- blade: waisted, with a wide fuller, a beveled edge and a few honest nicks
def width(z):
    t = (z-Z0)/(Z1-Z0); w = .0268-.0040*t+.0030*math.exp(-((t-.80)/.16)**2)-.0030*math.exp(-((t-.22)/.20)**2)
    if z > Z1: u = (z-Z1)/(TIP-Z1); w = width(Z1)*max(0.,1-u**1.55)
    return w
def thick(z): t = min(1,(z-Z0)/(TIP-Z0)); return .0052*(1-.42*t)
full = lambda z: max(0.,min(1.,(z-.085)/.03))*max(0.,min(1.,(.640-z)/.06))
zs = sorted({round(Z0+(Z1-Z0)*i/26,4) for i in range(27)}|{round(Z1+(TIP-Z1)*u,4) for u in (.14,.28,.42,.56,.70,.82,.92)}); nick = {(6,1):.0030,(12,-1):.0022,(18,1):.0036,(19,-1):.0020,(24,-1):.0028}
def ring(i, z):
    w, t, f = width(z), thick(z), full(z); b = max(w*.30,.0048) if z < Z1 else w*.42; o = []; wi = w-b; wf = min(.0082*(1-.25*(z-Z0)/(Z1-Z0)),wi*.8)*max(f,.25); tf = t*(1-.52*f)
    j = lambda s: w-nick.get((i,s),0.)
    R_ = [(j(1),0.),(wi,t*.80),(wf,t),(wf*.72,tf),(-wf*.72,tf),(-wf,t),(-wi,t*.80)]; return R_+[(-j(-1),0.)]+[(x,-y) for x, y in R_[::-1][:6]]
def blade():
    M = Mesh(1); V = []; n = 14
    for i, z in enumerate(zs): V += [(x,y,z) for x, y in ring(i,z)]
    V.append((0,0,TIP)); tip = len(V)-1; F, U, C, S = [], [], [], []
    edge = {0:1.,6:1.,7:1.,13:1.,1:.10,5:.10,8:.10,12:.10,2:.55,4:.55,9:.55,11:.55,3:0.,10:0.}; tone = {0:.9,6:.9,7:.9,13:.9,1:.62,5:.62,8:.62,12:.62,3:.15,10:.15}
    def face(ix, k, z):
        F.append(tuple(ix)); S.append(k in (3,10)); g = edge.get(k,0)*(.75+.25*rnd.random()); c = .72+.28*min(1,max(0,(z-Z0)/.12)) if k in (3,10) else .86+.14*min(1,max(0,(z-Z0)/.10))
        for v in ix: x, y, zz = V[v]; U.append((zz*1.6+.13*(y > 0),x*3+.5*(y > 0))); C.append((tone.get(k,.5),g,c,1.))
    for i in range(len(zs)-1):
        for k in range(n): a, b = i*n+k, i*n+(k+1)%n; face((a,b,b+n,a+n),k,zs[i])
    e = (len(zs)-1)*n
    for k in range(n): face((e+k,e+(k+1)%n,tip),k,TIP)
    F.append(tuple(range(n))[::-1]); S.append(False); U += [(0,0)]*n; C += [(.3,0,.5,1)]*n; M.add(V,F,U,C,S); return M
part("Blade",blade(),"Blade",30)
# ---------------------------------------------------------------- moon ore in the fuller: seven slivers, longest in the middle, a little proud of the floor
def sliver(M, z, l, w, h, y):
    """A cut gem along Z on one side of the blade. y: where the fuller floor is, its sign says which side."""
    s = 1 if y > 0 else -1; y0 = y-s*.0012; y1 = y+s*h; a = [(0,-l/2),(w/2,-l*.28),(w/2,l*.22),(0,l/2),(-w/2,l*.22),(-w/2,-l*.28)]; V = [(x,y0,z+q) for x, q in a]+[(x*.45,y1,z+q*.72) for x, q in a]; F = [tuple(range(6)),tuple(range(11,5,-1))]+[((i+1)%6,i,i+6,(i+1)%6+6) for i in range(6)]
    if s < 0: F = [f[::-1] for f in F]
    F = [f[::-1] for f in F]; n = sum(len(f) for f in F); M.add(V,F,[(.1,.1)]*n,[(.5,0,1,1)]*n,[False]*len(F))
M = Mesh(2)
for s in (1,-1):
    z = .128
    for i, l in enumerate((.030,.046,.062,.078,.066,.050,.034)): zz = z+l/2; sliver(M,zz,l,.0068,.0011,s*thick(zz)*(1-.52*full(zz))); z += l+.014
part("Ore",M,"@Crystal")
# ---------------------------------------------------------------- guard: a big moon lying on its back with the blade rising from it, a small moon on each face
def moon(r, bite, off, n=22):
    """Outline of a crescent that opens upward: (x, z) around its own middle."""
    a0 = math.asin(min(1,(r*r-bite*bite+off*off)/(2*off*r))); o = [(r*math.cos(a),r*math.sin(a)) for a in [a0-(math.pi+2*a0)*i/n for i in range(n+1)]]; b0 = math.atan2(o[-1][1]-off,o[-1][0]); b1 = math.atan2(o[0][1]-off,o[0][0]); b0 = b0+2*math.pi if b0 < 0 else b0; b1 = b1+2*math.pi if b1 < 0 else b1
    if b1 < b0: b1 += 2*math.pi
    return o+[(bite*math.cos(b),off+bite*math.sin(b)) for b in [b0+(b1-b0)*i/n for i in range(1,n)]]
def horns():
    """The guard from tip to tip: an arc that grows toward the middle, eight sided, with hooked ends."""
    M = Mesh(4); N, n = 20, 8; V, F, U, C, S = [], [], [], [], []
    for i in range(N+1):
        t = -1+2*i/N; x = .112*t*(1-.10*t*t); z = .030+.036*abs(t)**2.3; dz = .083*abs(t)**1.3*(1 if t > 0 else -1); d = Vector((.112*(1-.3*t*t),0,dz)).normalized(); up = Vector((-d.z,0,d.x)); q = (1-abs(t)**2.6); h, w = .0038+.0105*q, .0034+.0098*q
        for k in range(n): a = 2*math.pi*(k+.5)/n; V.append(tuple(Vector((x,0,z))+up*(h*math.sin(a))+Vector((0,w*math.cos(a),0))))
    for i in range(N):
        for k in range(n):
            a, b = i*n+k, i*n+(k+1)%n; F.append((a,a+n,b+n,b)); S.append(False); g = .75 if k in (1,2) else .30 if k in (0,3,7) else .05
            for v in F[-1]: U.append((V[v][0]*4,k/8*.5)); C.append((.55+.25*rnd.random(),g,.9,1))
    for f in (tuple(range(n)),tuple(range(N*n,N*n+n))[::-1]): F.append(f); S.append(False); U += [(0,0)]*n; C += [(.6,.9,1,1)]*n
    M.add(V,F,U,C,S); return M
part("Guard",horns(),"Dark_Steel",30)
M = Mesh(5)
for z, h, w, d in ((.0235,.011,.040,.030),(.0575,.022,.060,.0215)): M.board((w,d,h),(0,0,z+(0 if z < .03 else .0)),bev=.0035,wob=0,cuts=0,tint=.6)
M.plate([(-.030,.066),(-.020,.092),(0,.118),(.020,.092),(.030,.066)],.0150,bev=.0022,tint=.7); part("Collar",M,"Brass",35)     # clasps the blade, points up over the fuller
M = Mesh(13)                                                  # a dark panel set into each side of the collar, and the phases of the moon on it
for s in (1,-1): M.plate([(-.0205,.0705),(-.0145,.0890),(0,.1085),(.0145,.0890),(.0205,.0705)],.0030,(0,s*.0070,0),bev=.0006,tint=.3); M.board((.050,.0030,.0120),(0,s*.0102,.0575),bev=.0006,wob=0,cuts=0,tint=.3)
part("Panels",M,"Dark_Steel",35); M = Mesh(14)
for s in (1,-1):
    M.lathe([(0,-.0012),(.0046,-.0012),(.0050,.0004),(.0040,.0014),(0,.0014)],12,(0,s*.0090,.0800),R("X",-90*s),smooth=False,tint=.9)
    for q in (1,-1): M.plate(moon(.0040,.0034,.0018,10),.0026,(q*.0112,s*.0088,.0768),R("Y",q*90),bev=.0003,tint=.9); M.lathe([(0,-.001),(.0016,-.001),(.0016,.001),(0,.001)],8,(q*.0175,s*.0120,.0575),R("X",-90*s),smooth=False,tint=.9)
    for x in (-.0108,-.0054,0,.0054,.0108): M.board((.0030,.0024,.0066),(x,s*.0120,.0575),R("Y",20),bev=.0005,wob=0,cuts=0,tint=.9)
part("Inlay",M,"Brass",35); M = Mesh(15)                      # brass bands and caps on the horns
for q in (1,-1):
    for t, w, k in ((.36,.0042,1.13),(.62,.0036,1.16),(.97,.0060,1.9)): x = .112*t*(1-.10*t*t); z = .030+.036*t**2.3; d = math.degrees(math.atan2(.083*t**1.3,.112*(1-.3*t*t))); e = 1-t**2.6; h, v = (.0038+.0105*e)*k, (.0034+.0098*e)*k; M.lathe([(0,-w),(h*.86,-w),(h,-w*.4),(h,w*.4),(h*.86,w),(0,w)],8,(q*x,0,z),R("Y",q*(90-d)),squash=v/h,tint=.7,smooth=False)
part("Bands",M,"Brass",30)
M = Mesh(6); c = [(x,z+.0) for x, z in moon(.0150,.0125,.0062)]
for s in (1,-1): M.plate(c if s > 0 else c,.0050,(0,s*.0165,.040),R("Y",-28*s),bev=.0009,tint=.8)
part("Moons",M,"Brass",35)
M = Mesh(7)
for s in (1,-1): M.lathe([(0,-.002),(.0056,-.002),(.0062,.0012),(.0038,.0040),(0,.0046)],8,(.0015*s,s*.0172,.0445),R("X",-90*s),smooth=False)
part("Guard_Gem",M,"@Crystal")
# ---------------------------------------------------------------- grip: leather over wood with a waist, a cord wound around it, three rings
G0, G1 = -.190, .020; rg = lambda z: .0158+.0022*math.sin((z-G0)/(G1-G0)*math.pi)-.0016*math.exp(-((z+.088)/.018)**2)
M = Mesh(8); M.lathe([(0,G0)]+[(rg(G0+(G1-G0)*i/14),G0+(G1-G0)*i/14) for i in range(15)]+[(0,G1)],12,squash=.80,tint=.45,staves=.12,clean=.9); part("Grip",M,"Grip",50)
M = Mesh(9); P = []
for i in range(0,161): z = -.172+.078*i/160 if i <= 160 else 0; a = i/160*2*math.pi*9; r = rg(z)+.0010; P.append((r*math.cos(a),r*.80*math.sin(a),z))
M.rod(P,.0021,5,tint=.6); P = []
for i in range(0,121): z = -.070+.062*i/120; a = i/120*2*math.pi*7; r = rg(z)+.0010; P.append((r*math.cos(a),r*.80*math.sin(a),z))
M.rod(P,.0021,5,tint=.6); part("Cord",M,"Cord",60)
M = Mesh(10)
for z, w in ((-.181,.0052),(-.082,.0060),(.0035,.0050)): r = rg(z); M.lathe([(0,z-w),(r+.0012,z-w),(r+.0036,z-w*.35),(r+.0036,z+w*.35),(r+.0012,z+w),(0,z+w)],12,squash=.84,tint=.7,smooth=False)
part("Rings",M,"Brass",30)
# ---------------------------------------------------------------- pommel: claws hold the small moon
M = Mesh(11); M.lathe([(0,-.214),(.0085,-.214),(.0165,-.205),(.0150,-.196),(.0185,-.189),(0,-.189)],8,tint=.5,smooth=False)
for i in range(4): a = math.pi/4+i*math.pi/2; c, s = math.cos(a), math.sin(a); M.rod([(c*.0130,s*.0130,-.203),(c*.0205,s*.0205,-.217),(c*.0195,s*.0195,-.233),(c*.0095,s*.0095,-.246)],[.0042,.0040,.0032,.0014],6,tint=.6,smooth=False)
part("Pommel",M,"Dark_Steel",30)
M = Mesh(12); M.lathe([(0,-.243),(.0085,-.2405),(.0152,-.231),(.0158,-.223),(.0095,-.2125),(0,-.211)],7,smooth=False); part("Pommel_Gem",M,"@Crystal")
json.dump(dict(name="Moonfall",tip=TIP,start=Z0,wide=.0268,hand=0.,second=-.128,parts={o.name:o["material"] for o in PARTS},mats=K.MATS),open(os.path.join(out,"Moonfall.json"),"w"),indent=1)
K.export(PARTS,os.path.join(out,"fbx")); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out,"Moonfall.blend"),check_existing=False)
if "shots" in sys.argv:
    cam = K.stage(sc,40,(1400,520)); K.shot(sc,cam,(0,-1.9,.35),(0,0,.35),os.path.join(out,"side.png"),60,90); sc.render.resolution_x, sc.render.resolution_y = 1000, 900
    K.shot(sc,cam,(.32,-.46,.24),(0,0,-.02),os.path.join(out,"hilt.png"),50); K.shot(sc,cam,(-.10,-.34,.30),(0,0,.12),os.path.join(out,"guard.png"),50)
