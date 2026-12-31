"""Building blocks for stylized rooms and props: slightly crooked boards, stones, turned wood, rods and flat shapes. Every mesh has one material, box-mapped textures in meters
and vertex colors that the world material reads: red = how light this board is, green = worn edge, blue = clean (1) or grimy (0)."""
import bpy, bmesh, math, json, random, numpy as np
from mathutils import Matrix, Vector
R = lambda ax, deg: Matrix.Rotation(math.radians(deg),3,ax)
class Mesh:
    def __init__(s, seed=1): s.V, s.F, s.U, s.C, s.S = [], [], [], [], []; s.rnd = random.Random(seed)
    def add(s, V, F, U, C, S): b = len(s.V); s.V += V; s.F += [tuple(i+b for i in f) for f in F]; s.U += U; s.C += C; s.S += S
    def take(s, bm, at, rot, edge=(), tint=.5, clean=1., smooth=False, off=None, uvrot=False):
        """Puts a small bmesh into this mesh. Textures run along its own X."""
        bm.normal_update(); bm.verts.index_update(); rot = rot or Matrix.Identity(3); at = Vector(at); o = off or (s.rnd.random()*7,s.rnd.random()*7); F, U, C, S = [], [], [], []; edge = set(edge)
        for f in bm.faces:
            n = f.normal; a = max(range(3),key=lambda i: abs(n[i])); ax = {0:(1,2),1:(0,2),2:(0,1)}[a]; F.append(tuple(v.index for v in f.verts)); S.append(smooth and f not in edge); g = 1. if f in edge else 0.
            for v in f.verts: u = (v.co[ax[0]]+o[0],v.co[ax[1]]+o[1]); U.append(u[::-1] if uvrot else u); C.append((tint,g,clean,1.))
        s.add([tuple(rot@v.co+at) for v in bm.verts],F,U,C,S); bm.free(); return s
    def board(s, size, at=(0,0,0), rot=None, bev=.012, wob=.006, tint=None, taper=0., cuts=None, clean=1., bow=0., uvrot=False):
        """A plank, beam or stone. size: length (grain), width, height, centered. wob: how crooked. bow: how far the middle hangs or lifts."""
        L, W, H = size; bm = bmesh.new(); bmesh.ops.create_cube(bm,size=1.); n = max(0,int(L/.55)) if cuts is None else cuts
        if n: bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if abs(e.verts[0].co.x-e.verts[1].co.x) > .5],cuts=n,use_grid_fill=True)
        bend = {}
        for v in bm.verts:
            k = round(v.co.x,3); b = bend.setdefault(k,(s.rnd.uniform(-1,1)*wob,s.rnd.uniform(-1,1)*wob)); t = 1-taper*(v.co.x+.5); v.co = Vector((v.co.x*L+s.rnd.uniform(-1,1)*wob*(abs(v.co.x) > .49),v.co.y*W*t+b[0]+s.rnd.uniform(-1,1)*wob*.5,v.co.z*H*t+b[1]+s.rnd.uniform(-1,1)*wob*.5+bow*(1-(2*v.co.x)**2)))
        bm.normal_update(); E = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7]; r = bmesh.ops.bevel(bm,geom=E,offset=min(bev,min(size)*.35),segments=1,affect="EDGES",profile=.5,clamp_overlap=True)
        return s.take(bm,at,rot,r["faces"],s.rnd.uniform(.25,.75) if tint is None else tint,clean,uvrot=uvrot)
    def stone(s, size, at=(0,0,0), rot=None, tint=None, clean=1., bev=None): m = min(size); return s.board(size,at,rot,bev or m*.16,m*.055,tint,cuts=0,clean=clean)
    def lathe(s, prof, n=14, at=(0,0,0), rot=None, tint=.5, staves=0., smooth=True, clean=1., grain="z", squash=1.):
        """Turned shapes. prof: (radius, height) from bottom to top, closed at both ends. staves: how much neighbors differ, for barrels."""
        V, F, U, C, S = [], [], [], [], []; rot = rot or Matrix.Identity(3); at = Vector(at); o = (s.rnd.random()*5,s.rnd.random()*5); tn = [min(1,max(0,tint+s.rnd.uniform(-1,1)*staves)) for _ in range(n)]; L = [0.]; P = list(prof)
        if P[-1][0] < 1e-6 and abs(P[-1][1]-P[-2][1]) < 1e-6: P.pop()                  # a flat lid gets straight grain, not a star
        if P[0][0] < 1e-6 and abs(P[0][1]-P[1][1]) < 1e-6: P.pop(0)
        for a, b in zip(P,P[1:]): L.append(L[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
        for r, z in P: V += [tuple(rot@Vector((r*math.cos(2*math.pi*i/n),r*squash*math.sin(2*math.pi*i/n),z))+at) for i in range(n)]
        rm = max(r for r, _ in P)
        for k in range(len(P)-1):
            for i in range(n):
                j = (i+1)%n; F.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i)); S.append(smooth); a0, a1 = 2*math.pi*i/n*rm, 2*math.pi*(i+1)/n*rm
                for a, l in ((a0,L[k]),(a1,L[k]),(a1,L[k+1]),(a0,L[k+1])): U.append((l+o[0],a+o[1]) if grain == "z" else (a+o[0],l+o[1])); C.append((tn[i],0.,clean,1.))
        for k, up in ((0,False),(len(P)-1,True)):
            if P[k][0] < 1e-4: continue
            f = [k*n+i for i in range(n)]; F.append(tuple(f if up else f[::-1])); S.append(False)
            for i in (range(n) if up else range(n)[::-1]): U.append((P[k][0]*math.cos(2*math.pi*i/n)+o[0],P[k][0]*math.sin(2*math.pi*i/n)+o[1])); C.append((tint,0.,clean,1.))
        s.add(V,F,U,C,S); return s
    def rod(s, pts, r, n=8, tint=.5, smooth=True, loop=False):
        """A bar or a wire along points. r: one radius or one per point."""
        P = [Vector(p) for p in pts]; m = len(P); rr = r if isinstance(r,(list,tuple)) else [r]*m; V, F, U, C, S = [], [], [], [], []; up = None; L = 0.
        for k, p in enumerate(P):
            d = ((P[(k+1)%m]-P[k-1]) if loop else (P[min(k+1,m-1)]-P[max(k-1,0)])).normalized(); a = (up if up is not None else Vector((0,0,1)) if abs(d.z) < .9 else Vector((1,0,0))); x = (a-d*a.dot(d)).normalized(); y = d.cross(x); up = x; V += [tuple(p+(x*math.cos(2*math.pi*i/n)+y*math.sin(2*math.pi*i/n))*rr[k]) for i in range(n)]
        for k in range(m if loop else m-1):
            l = (P[(k+1)%m]-P[k]).length
            for i in range(n):
                j = (i+1)%n; q = (k+1)%m; F.append((k*n+i,k*n+j,q*n+j,q*n+i)); S.append(smooth); U += [(L,i/n*.3),(L,(i+1)/n*.3),(L+l,(i+1)/n*.3),(L+l,i/n*.3)]; C += [(tint,0.,1.,1.)]*4
            L += l
        if not loop:
            for k, fl in ((0,True),(m-1,False)): f = [k*n+i for i in range(n)]; F.append(tuple(f[::-1] if fl else f)); S.append(False); U += [(.1*math.cos(i),.1*math.sin(i)) for i in range(n)]; C += [(tint,.4,1.,1.)]*n
        s.add(V,F,U,C,S); return s
    def plate(s, line, depth, at=(0,0,0), rot=None, bev=0., tint=.5, uv=None, clean=1.):
        """A flat outline in X and Z with a thickness along Y, such as a sign or an arch. uv: (x0, z0, width, height) stretches one picture over the front."""
        bm = bmesh.new(); a = [bm.verts.new((x,-depth/2,z)) for x, z in line]; f = bm.faces.new(a); r = bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,verts=[v for v in r["geom"] if isinstance(v,bmesh.types.BMVert)],vec=(0,depth,0)); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); e = ()
        if bev: e = bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0) > .7],offset=bev,segments=1,affect="EDGES",profile=.5,clamp_overlap=True)["faces"]
        k, j = len(s.U), len(s.F); v0 = len(s.V); s.take(bm,(0,0,0),None,e,tint,clean,off=(0,0) if uv else None)
        if uv:
            for f in s.F[j:]:
                for v in f: x, _, z = s.V[v]; s.U[k] = ((x-uv[0])/uv[2],(z-uv[1])/uv[3]); k += 1
        return s.move(v0,at,rot)
    def move(s, first, at=(0,0,0), rot=None):
        """Turns and moves everything that was added since vertex number first."""
        M = rot or Matrix.Identity(3); at = Vector(at)
        for i in range(first,len(s.V)): s.V[i] = tuple(M@Vector(s.V[i])+at)
        return s
    def build(s, name, sharp=42.):
        me = bpy.data.meshes.new(name); me.from_pydata(s.V,[],s.F); me.update(); u = me.uv_layers.new(name="UV0"); u.data.foreach_set("uv",np.array(s.U,np.float32).ravel()); c = me.color_attributes.new("Col","BYTE_COLOR","CORNER"); c.data.foreach_set("color_srgb",np.array(s.C,np.float32).ravel()); me.polygons.foreach_set("use_smooth",s.S); me.update()
        if any(s.S): me.set_sharp_from_angle(angle=math.radians(sharp))
        return me
def closed(me):
    """How many edges are open. 0 means a blade can cut it anywhere."""
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); n = sum(len(e.link_faces) != 2 for e in bm.edges); bm.free(); return n
