"""The rest of the Two Moons: a wing behind the fireplace wall with a stair hall, a snug, a kitchen and a bunk room, four bedrooms above, and under everything a wine cellar, a fight pit and a
cave with a hot spring. tavern.py runs this file with its own helpers after the hall is built, so nothing in the hall moves. Meters, Z up. Floors: cellar -3.2, ground 0, upstairs 3.2."""
LOW, UP, rw = -3.2, 3.2, random.Random(21); X0, X1, Y0, Y1 = -5.0, 7.6, 4.3, 10.8; YS = 4.45; TAN = math.tan(math.radians(30)); RZ = lambda y: 5.45+TAN*min(y-YS,Y1-y); YM = (YS+Y1)/2
MATS.update({"Linen":("Cloth","a59a86","e3d8c0","fff6e0",.95,0),"Blue_Cloth":("Cloth","1f3350","3f6690","8fb4d0",.92,0),"Green_Cloth":("Cloth","1c3a30","3c6e54","86b08a",.92,0),"Orange_Cloth":("Cloth","7a3014","c8632a","f0a060",.92,0),"Fur":("Cloth","3a2a22","7a5a42","c8a27a",1.,0),"Rock":("Stone","272c3c","525a72","8d98b0",.85,0),"Sand":("Stone","7a5c40","b58e62","d8b888",.97,0),"Paper":("Plaster","b09a70","e6d6ac","fff2cc",.9,0),"Bone":("Plaster","8a7a60","d8c8a4","fff4d8",.6,0),"Coal":("Stone","100d10","2a2226","4a3a38",.9,0)})
PICTURES.update({"Paintings":.7,"Darts":.9})
# ---------------------------------------------------------------- more building blocks
def sheet(M, P, th, mask=None, wrap=False, smooth=True, tint=.5, flip=False, clean=1.):
    """A closed, thick skin over a grid of points: blankets, curtains, rock. mask: cells to leave out, wrap: the last row joins the first."""
    P = np.asarray(P,float); a, b = P.shape[:2]; du = (np.roll(P,-1,0)-np.roll(P,1,0)) if wrap else np.gradient(P,axis=0); dv = np.gradient(P,axis=1); N = np.cross(du,dv); N /= np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9); N = -N if flip else N; Q = P-N*th; A = a if wrap else a-1; on = lambda i, j: (wrap or 0 <= i < A) and 0 <= j < b-1 and not (mask is not None and mask[i%a][j])
    V = [tuple(p) for p in P.reshape(-1,3)]+[tuple(p) for p in Q.reshape(-1,3)]; I = lambda i, j, k: (i%a)*b+j+k*a*b; su = np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.concatenate([P,P[:1]]) if wrap else P,axis=0),axis=2).mean(1))]); sv = np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=2).mean(0))]); F, U, C, S = [], [], [], []
    def face(v, uv, edge=0.): v = v[::-1] if flip else v; uv = uv[::-1] if flip else uv; F.append(v); U.extend(uv); C.extend([(tint,edge,clean,1.)]*4); S.append(smooth and not edge)
    for i in range(A):
        for j in range(b-1):
            if not on(i,j): continue
            q = [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; uv = [(su[x],sv[y]) for x, y in q]; face(tuple(I(x,y,0) for x, y in q),uv); face(tuple(I(x,y,1) for x, y in q[::-1]),uv[::-1])
            for (e, f), (di, dj) in zip(((q[0],q[1]),(q[1],q[2]),(q[2],q[3]),(q[3],q[0])),((0,-1),(1,0),(0,1),(-1,0))):
                if not on(i+di,j+dj): face((I(*f,0),I(*e,0),I(*e,1),I(*f,1)),[(su[f[0]],sv[f[1]]),(su[e[0]],sv[e[1]]),(su[e[0]]+th,sv[e[1]]+th),(su[f[0]]+th,sv[f[1]]+th)],.35)
    used = sorted({v for f in F for v in f}); re_ = {v:i for i, v in enumerate(used)}; M.add([V[v] for v in used],[tuple(re_[v] for v in f) for f in F],U,C,S); return M
def soft(M, size, at=(0,0,0), rot=None, p=3.5, n=7, lump=.03, tint=.5):
    """A stuffed thing: pillow, mattress, cushion, sack of sand."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm,size=2.); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=n,use_grid_fill=True); f = [M.rnd.uniform(2,4) for _ in range(6)]
    for v in bm.verts: q = v.co; d = (abs(q.x)**p+abs(q.y)**p+abs(q.z)**p)**(1/p); u = q/d; k = 1+lump*(math.sin(u.x*f[0]+f[3])*math.cos(u.y*f[1]+f[4])+.5*math.sin(u.y*f[2]*2+f[5])); v.co = Vector((u.x*size[0]/2*k,u.y*size[1]/2*k,u.z*size[2]/2*k))
    return M.take(bm,at,rot,(),tint,1.,True)
import bmesh
def structure(name, a, b, T, z0, top, holes=(), mat="Plaster", on="floor", folder="Wing/Walls", clean=1.):
    """A wall on the line a to b, T thick. top: height or a function of y. holes: from, to along the wall in meters, then lowest and highest z."""
    L = math.dist(a,b); yaw = math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])); ty = (lambda u: top(a[1]+(b[1]-a[1])*u/L)) if callable(top) else (lambda u: top); cut = sorted({0.,L}|{h[i] for h in holes for i in (0,1)}|({abs(YM-a[1])} if callable(top) and abs(yaw) > 45 else set())); M = Mesh(3)
    for u0, u1 in zip(cut,cut[1:]):
        if u1-u0 < 1e-4: continue
        h = [h for h in holes if h[0] < (u0+u1)/2 < h[1]]; zs = [(z0,None)] if not h else ([(z0,h[0][2])] if h[0][2] > z0+.001 else [])+[(h[0][3],None)]
        for s0, s1 in zs: t0, t1 = (s1,s1) if s1 is not None else (ty(u0),ty(u1)); M.plate([(u0,s0),(u1,s0),(u1,t1),(u0,t0)],T,uv=(0,0,1,1),clean=clean)
    mesh(name,M,mat); return put(name,(a[0],a[1],0),yaw,on,folder)
def planks(name, rects, z, along="x", mat="Floor", thick=.25, folder="Wing/Floors", on="ground"):
    """A floor of boards on a closed slab. rects: x0, x1, y0, y1"""
    M = Mesh(len(name)); ox, oy = rects[0][0], rects[0][2]
    for x0, x1, y0, y1 in rects:
        x0, x1, y0, y1 = x0-ox, x1-ox, y0-oy, y1-oy; M.board((x1-x0,y1-y0,thick-.05),((x0+x1)/2,(y0+y1)/2,-.05-(thick-.05)/2),bev=.0001,wob=0,cuts=0,tint=.05,clean=.45); a0, a1, c0, c1 = (x0,x1,y0,y1) if along == "x" else (y0,y1,x0,x1); n = max(1,round((c1-c0)/.245)); w = (c1-c0)/n
        for i in range(n):
            s = a0; c = c0+w*(i+.5); first = True
            while s < a1-.01:
                l = M.rnd.uniform(.6,1.7) if first else M.rnd.uniform(1.5,2.4); l = a1-s if a1-s-l < .5 else l; first = False; p = (s+l/2,c,-.025) if along == "x" else (c,s+l/2,-.025); M.board((l-.006,w-.010,.05),p,None if along == "x" else Z90,bev=.007,wob=.0012,cuts=0); s += l
    mesh(name,M,mat); return put(name,(ox,oy,z),0,on,folder)
def flags(name, x0, x1, y0, y1, z, mat="Stone"):
    M = Mesh(len(name)+5); M.board((x1-x0,y1-y0,.16),((x1-x0)/2,(y1-y0)/2,-.13),bev=.0001,wob=0,cuts=0,tint=.05,clean=.35); y = 0.; W, D = x1-x0, y1-y0; n = max(1,round(D/.62))
    for r_ in range(n):
        d = D/n; x = 0.
        while x < W-.01: w = M.rnd.uniform(.5,1.0); w = W-x if W-x-w < .4 else w; M.board((w-.016,d-.016,.06),(x+w/2,d*(r_+.5),-.03),bev=.014,wob=.002,cuts=0,clean=M.rnd.uniform(.75,1)); x += w
    mesh(name,M,mat); return put(name,(x0,y0,z),0,"ground","Cellar/Floors")
def stonewall(name, a, b, z0, z1, holes=(), T=.15, mat="Stone"):
    """Rough courses of stone with their face on the line a to b, looking to the left of it. holes as in structure()"""
    L = math.dist(a,b); yaw = math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])); M = Mesh(len(name)*3+int(L*7)); cut = sorted({0.,L}|{h[i] for h in holes for i in (0,1)}); k = math.ceil((z1-z0)/.34); h_ = (z1-z0)/k
    for u0, u1 in zip(cut,cut[1:]):
        h = [h for h in holes if h[0] < (u0+u1)/2 < h[1]]; lo = h[0][3] if h else z0
        e0, e1 = u0-(T if u0 == 0 else 0), u1+(T if u1 == L else 0)          # past the corner, so no light gets through the seam
        M.board((e1-e0,T-.06,z1-lo),((e0+e1)/2,-(T-.06)/2-.05,(lo+z1)/2),bev=.0001,wob=0,cuts=0,tint=.05,clean=.3)
        for r_ in range(k):
            zc = z0+h_*(r_+.5)
            if h and zc+h_/2 < lo+.05: continue
            zb = max(zc-h_/2,lo); hh = zc+h_/2-zb; x = u0; first = True
            while x < u1-.01: w = M.rnd.uniform(.36,.72)*(.5 if first and r_%2 else 1); w = u1-x if u1-x-w < .2 else w; first = False; M.stone((w-.012,.09,hh-.012),(x+w/2,-.035+M.rnd.uniform(-.010,.010),zb+hh/2),clean=M.rnd.uniform(.7,1)); x += w
    mesh(name,M,mat); return put(name,(a[0],a[1],0),yaw,"floor","Cellar/Walls")
def joists(name, xs, y0, y1, ztop, on, w=.14, h=.18): M = Mesh(7); M.board((y1-y0,w,h),(0,0,0),Z90,bev=.014,wob=.005,tint=.4); mesh(name,M,"Beam"); return [put(name,(x,(y0+y1)/2,ztop-h/2),0,on,"Wing/Timber") for x in xs]
# ================================================================ shells of the three floors
STX, STW = -4.425, 1.15; DOWN = 9.7
planks("Wing_Floor_Stair_Hall",[(X0,-1.8,Y0,5.5),(-3.85,-1.8,5.5,DOWN),(X0,-1.8,DOWN,Y1)],0,"y"); FS = planks("Wing_Floor_Snug",[(-1.8,1.675,Y0,Y1)],0,"y"); FK = planks("Wing_Floor_Kitchen",[(1.675,X1,Y0,8.575)],0); planks("Wing_Floor_Bunk_Room",[(1.675,X1,8.575,Y1)],0)
FL = planks("Wing_Floor_Landing",[(X0,X1,Y0,5.5),(-3.85,X1,5.5,5.8)],UP,on="SM_Wing_Wall_Stair_01"); FR = planks("Wing_Floor_Rooms",[(-3.85,X1,5.8,Y1)],UP,"y",on="SM_Wing_Wall_Stair_01")
for s in (-.62,.62): pass
win = lambda u, z=0., w=.45: (u-w,u+w,z+.92,z+1.98)                       # the small window
door = lambda u, z=0., w=.55: (u-w,u+w,z,z+2.14)
structure("Wing_Wall_West",(-5.15,11.1),(-5.15,4.0),.3,-.25,lambda y: RZ(min(max(y,YS),Y1)),on="floor"); structure("Wing_Wall_East",(7.75,4.0),(7.75,11.1),.3,-.25,lambda y: RZ(min(max(y,YS),Y1)),[win(2.4),win(3.5,UP)])
NW = [(-4.425,UP),(-2.35,UP),(.51,UP),(3.37,UP),(6.1,UP),(-.06,0),(2.55,0)]; structure("Wing_Wall_North",(X0,10.95),(X1,10.95),.3,-.25,5.47,[win(x-X0,z) for x, z in NW if z] )
LIB.pop("SM_Wing_Wall_North"); PUT.pop()                                  # two storeys: below and above the upper floor
structure("Wing_Wall_North_Low",(X0,10.95),(X1,10.95),.3,-.25,3.07,[win(x-X0,z) for x, z in NW if not z]); structure("Wing_Wall_North_High",(X0,10.95),(X1,10.95),.3,3.07,5.47,[win(x-X0,z) for x, z in NW if z])
SW = [-1.45,2.95,6.25]; structure("Wing_Wall_South_High",(X0,4.30),(X1,4.30),.3,3.15,5.47,[win(x-X0,UP) for x in SW],on="wall"); structure("Wing_Wall_South_Low",(5.3,4.15),(X1,4.15),.3,-.25,3.16)
structure("Wing_Wall_Stair",(-1.8,Y0),(-1.8,Y1),.15,0,2.95,[door(2.9)]); structure("Wing_Wall_Snug",(1.675,Y0),(1.675,Y1),.15,0,2.95,[door(2.1),door(5.4)]); structure("Wing_Wall_Bunk",(1.75,8.575),(X1,8.575),.15,0,2.95)
PX = [-3.775,-.915,1.945,4.805]; PY = 5.8; ROOM = {"Brawler":(-3.70,-.99),"Smith":(-.84,1.87),"Jon":(2.02,4.73),"Scout":(4.88,7.6)}; DX = {"Brawler":-3.02,"Smith":-.16,"Jon":2.70}
structure("Wing_Wall_Corridor",(-3.70,PY),(4.73,PY),.15,UP,lambda y: RZ(PY),[door(x+3.70,UP,.52) for x in DX.values()]); structure("Wing_Wall_Well",(PX[0],5.5),(PX[0],Y1),.15,UP,RZ)
for i, n_ in enumerate(("Smith","Jon")): structure(f"Wing_Wall_Room_{n_}",(PX[i+1],PY+.075),(PX[i+1],Y1),.15,UP,RZ)
structure("Wing_Wall_Room_Scout",(PX[3],YS),(PX[3],Y1),.15,UP,RZ,[door(.66,UP,.52)])
# roof, ridge, rafters, room beams
SL2 = (Y1-YM+.3)/math.cos(math.radians(30)); M = Mesh(61); M.board((2.21,SL2+.06,.14),(0,SL2/2,.12),bev=.0001,wob=0,cuts=0,tint=.1,clean=.4); k = 9
for i in range(k): d = SL2/k; M.board((2.20,d-.012,.045),(0,d*(i+.5),.028),bev=.010,wob=.003,clean=.75)
mesh("Wing_Roof_Panel",M,"Roof"); M = Mesh(62); M.board((SL2-.05,.13,.15),(0,SL2/2,-.075),Z90,bev=.014,wob=.004,tint=.5); mesh("Wing_Rafter",M,"Beam"); EZ = 5.45-.3*TAN
for i in range(6): x = -5.3+2.2*(i+.5); put("Wing_Roof_Panel",(x,11.1,EZ),180,"wall","Wing/Roof",roll=30); put("Wing_Roof_Panel",(x,4.15,EZ),0,"wall","Wing/Roof",roll=30)
for x in (-4.9,-2.35,.51,3.37,6.24,7.50): [put("Wing_Rafter",(x,y,EZ),a,"wall","Wing/Roof",roll=30) for y, a in ((11.1,180),(4.15,0))]
M = Mesh(63); M.board((X1-X0,.16,.20),(0,0,0),bev=.016,wob=.005,tint=.4); mesh("Wing_Ridge_Beam",M,"Beam"); put("Wing_Ridge_Beam",((X0+X1)/2,YM,RZ(YM)-.13),0,"wall","Wing/Roof")
M = Mesh(64); M.board((2.73,.15,.17),(0,0,0),bev=.016,wob=.004,tint=.5); mesh("Wing_Room_Beam",M,"Beam"); RB = {n_:put("Wing_Room_Beam",((a+b)/2,YM,5.78),0,"wall","Wing/Timber") for n_, (a, b) in ROOM.items()}
J0 = joists("Wing_Joist",(-3.1,-2.4,-.9,0,.9,2.6,3.5,4.4,5.3,6.2,7.1),Y0,Y1,2.95,FR); joists("Cellar_Joist",(-3.2,-2.3,-1.4,-.5,.4),Y0,Y1,-.25,FS); joists("Pit_Joist",[-4.5+1.5*i for i in range(7)],-4,4,-.23,"SM_Tavern_Floor_A_01")
# the hole for the stairs is framed
# ================================================================ stairs
RISE, RUN, NS = .2, .2625, 16; M = Mesh(66); [M.board((STW-.12,.29,.045),(0,RUN*(i+.5)-.012,RISE*(i+1)-.0225),bev=.008,wob=.001,cuts=0) for i in range(NS)]; [M.board((STW-.12,.02,RISE-.04),(0,RUN*i+.012,RISE*(i+.5)-.02),bev=.003,wob=.001,cuts=0,tint=.25) for i in range(NS)]; mesh("Stair_Steps",M,"Oak")
M = Mesh(67); [M.plate([(-.10,0),(.20,0),(RUN*NS,RISE*NS-.34),(RUN*NS,RISE*NS-.002),(RUN*(NS-.35),RISE*NS-.002),(-.10,.17)],.06,(x,0,0),Z90,bev=.010,tint=.35) for x in (-STW/2+.03,STW/2-.03)]; mesh("Stair_Stringers",M,"Beam")
M = Mesh(68); q = .95; M.rod([(-.545,-.02,RISE+q-.03),(-.545,RUN*NS-.30,RISE*NS+q-.18)],.030,8,.6); [M.rod([(-.545,RUN*(i+.5),RISE*(i+1)-.01),(-.545,RUN*(i+.5),RISE*(i+1)+q-.10)],[.016,.013],6) for i in range(NS-1)]; M.board((1.22,.10,.10),(-.545,-.06,.61),Y90,bev=.012,wob=.002,cuts=0,tint=.4); M.lathe([(.05,0),(.06,.03),(.045,.07),(0,.085)],8,(-.545,-.06,1.21)); mesh("Stair_Rail",M,"Oak")
M = Mesh(69); M.plate([(-RUN-.02,.0),(RUN*(NS-1),RISE*NS+.008),(RUN*NS,RISE*NS+.002),(RUN*NS,RISE*NS-.3),(.1,-.02)],STW-.02,(0,0,0),Z90); mesh("Stair_Ramp",M,"@Ramp")
for z, on in ((0,"SM_Wing_Floor_Landing_01"),(LOW,"SM_Wing_Floor_Stair_Hall_01")): s = put("Stair_Steps",(STX,DOWN,z),180,on,"Wing/Stairs"); t = put("Stair_Stringers",(STX,DOWN,z),180,on,"Wing/Stairs"); put("Stair_Rail",(STX,DOWN,z),180,s,"Wing/Stairs"); put("Stair_Ramp",(STX,DOWN,z),180,s,"Wing/Collision")
M = Mesh(70); L_ = 2.75; M.board((L_,.08,.06),(0,0,.93),bev=.012,wob=.002,tint=.6); M.board((L_,.06,.05),(0,0,.10),bev=.008,wob=.001); [M.rod([(-L_/2+.14+.138*i,0,.11),(-L_/2+.14+.138*i,0,.91)],.014,6) for i in range(19)]; [M.board((1.02,.10,.10),(x,0,.51),Y90,bev=.012,wob=.002,cuts=0,tint=.4) for x in (-L_/2+.05,L_/2-.05)]; mesh("Guard_Rail",M,"Oak"); put("Guard_Rail",(-3.79,6.95,0),90,"floor","Wing/Stairs")
# ================================================================ doors and windows
def frame(name, w, h, T): M = Mesh(71); [M.board((h,T+.06,.08),(x,0,h/2),Y90,bev=.010,wob=.002,cuts=0,tint=.45) for x in (-w+.04,w-.04)]; M.board((2*w+.16,T+.09,.12),(0,0,h+.02),bev=.014,wob=.003,cuts=1,tint=.5); mesh(name,M,"Beam")
frame("Wing_Door_Frame",.55,2.14,.15); frame("Wing_Door_Frame_Small",.52,2.14,.15); frame("Hall_Door_Frame",.62,2.35,.30)
def leaf(name, w, h): M = Mesh(72); n = 5; [M.board((h,w/n-.004,.045),(w/n*(i+.5),0,h/2+.01),Y90@R("X",90),bev=.007,wob=.001,cuts=0) for i in range(n)]; [M.board((w-.10,.03,.13),(w/2,y,z),bev=.008,wob=.001,cuts=0,tint=.35) for z in (.35,h-.35) for y in (.036,)]; mesh(name,M,"Oak"); M = Mesh(73); [M.board((w*.7,.012,.045),(w*.35,-.028,z),bev=.004,wob=0,cuts=0) for z in (.35,h-.35)]; [M.lathe([(.032,0),(.030,.010),(.014,.014),(.014,.035),(.030,.045),(.026,.065),(0,.07)],10,(w-.09,s*.022,1.02),R("X",-90*s)) for s in (1,-1)]; mesh(name+"_Iron",M,"Iron")
leaf("Wing_Door_Leaf",.92,2.06); leaf("Wing_Door_Leaf_Small",.86,2.06)
def doorway(at, yaw, hinge, swing, small=False, on="wall", out=0.):
    """A frame in a wall, and a door standing open. hinge -1 or 1: which side, swing: degrees, out: how far the hinge sits in front of the middle of the wall"""
    s = "_Small" if small else ""; w = (.52 if small else .55)-.085; f = put("Wing_Door_Frame"+s,at,yaw,on,"Wing/Doors"); a = math.radians(yaw); at = (at[0]+out*math.sin(a),at[1]-out*math.cos(a),at[2]); g = put("Wing_Door_Leaf"+s,(at[0]-w*math.cos(a)+.0,at[1]-w*math.sin(a),at[2]+.006),yaw+swing,f,"Wing/Doors") if hinge < 0 else put("Wing_Door_Leaf"+s,(at[0]+w*math.cos(a),at[1]+w*math.sin(a),at[2]+.006),yaw+180+swing,f,"Wing/Doors"); p = PUT[-1]; put(f"Wing_Door_Leaf{s}_Iron",p["at"],p["yaw"],g,"Wing/Doors")
for x in (-4,4): put("Hall_Door_Frame",(x,4.15,0),0,"wall","Wing/Doors")
doorway((-1.8,7.2,0),90,1,173,out=.11); doorway((1.675,6.4,0),90,1,173,out=.11); doorway((1.675,9.7,0),90,1,-100,out=-.06); [doorway((DX[n_],PY,UP),0,1,-173,True,out=-.11) for n_ in DX]; doorway((PX[3],YS+.66,UP),90,1,173,True,out=.11)
a, b, z0, z1 = -.45, .45, .92, 1.98; M = Mesh(74); [M.board((z1-z0+.08,.34,.08),(x,0,(z0+z1)/2),Y90,bev=.010,wob=.002,cuts=0,tint=.5) for x in (a+.03,b-.03)]; M.board((1.08,.36,.10),(0,0,z1+.01),bev=.012,wob=.003,tint=.45); M.board((1.14,.46,.07),(0,-.06,z0-.005),bev=.012,wob=.003,tint=.6); mesh("Small_Window_Frame",M,"Oak")
M = Mesh(75); M.board((z1-z0,.04,.04),(0,0,(z0+z1)/2),Y90,bev=.005,wob=.001,cuts=0); M.board((.9,.04,.04),(0,0,(z0+z1)/2+.05),bev=.005,wob=.001,cuts=0); mesh("Small_Window_Bars",M,"Oak"); M = Mesh(76); M.board((.90,.012,z1-z0),(0,0,(z0+z1)/2),bev=.0001,wob=0,cuts=0); mesh("Small_Window_Glass",M,"@Window")
def drape(name, w, h, n=5, mat="Red_Cloth"): M = Mesh(77); u = np.linspace(0,1,n*8+1); v = np.linspace(0,1,7); sheet(M,[[(w*(s-.5),-.035*math.sin(s*n*2*math.pi)*(.6+.5*t),-h*t) for t in v] for s in u],.008); mesh(name,M,mat)
for c in ("Red","Green","Blue","Orange"): drape(f"Curtain_{c}",.26,1.30,4,c+"_Cloth")
M = Mesh(78); M.rod([(-.74,0,0),(.74,0,0)],.013,8); [M.lathe([(.0,-.02),(.024,-.01),(.024,.012),(0,.026)],8,(x,0,0),R("Y",90*s)) for x, s in ((-.74,-1),(.74,1))]; [M.rod([(x,.10,0),(x,0,0)],.008,6) for x in (-.66,.66)]; mesh("Curtain_Rod",M,"Brass")
def window(x, y, z, yaw, curtain=None):
    f = put("Small_Window_Frame",(x,y,z),yaw,"wall","Wing/Windows"); put("Small_Window_Bars",(x,y,z),yaw,f,"Wing/Windows"); a = math.radians(yaw); n_ = (-math.sin(a)*-1,-math.cos(a)); n_ = (math.sin(a),-math.cos(a)); put("Small_Window_Glass",(x-.05*n_[0],y-.05*n_[1],z),yaw,f,"Wing/Windows")
    if curtain: r_ = put("Curtain_Rod",(x+.24*n_[0],y+.24*n_[1],z+2.10),yaw,"wall","Wing/Windows"); [put(f"Curtain_{curtain}",(x+.24*n_[0]+s*.56*math.cos(a),y+.24*n_[1]+s*.56*math.sin(a),z+2.095),yaw,r_,"Wing/Windows") for s in (-1,1)]
CUR = {-2.35:"Orange",.51:"Blue",3.37:"Red",6.1:"Green",-.06:"Red",2.55:"Blue"}
for x, z in NW: window(x,10.95,z,0,CUR.get(x))
for x in SW: window(x,4.30,UP,180,"Green" if x > 5 else None)
window(7.75,6.4,0,-90); window(7.75,7.5,UP,-90,"Green")
def beam2(name, x0, x1, z0, z1, L, dx=.30, dz=-.625):
    me = bpy.data.meshes.new("SM_"+name); V, F, U = [], [], []; LL = z1/.625; ends = lambda z: min(L,(z-.01)/-dz)
    for i in range(6): x = x0+(x1-x0)*(i+.5)/6; b = len(V); l0, l1 = ends(z0), ends(z1); V += [(x,.20,z0),(x+dx*l0,.20+l0,z0+dz*l0),(x+dx*l1,.20+l1,z1+dz*l1),(x,.20,z1)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(l0/LL,0),(l1/LL,1),(0,1)]
    for z in np.linspace(z0+.1,z1-.1,4): b = len(V); l = ends(z); V += [(x0,.20,z),(x1,.20,z),(x1+dx*l,.20+l,z+dz*l),(x0+dx*l,.20+l,z+dz*l)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(0,1),(l/LL,1),(l/LL,0)]
    me.from_pydata(V,[],F); me.uv_layers.new(name="UV0").data.foreach_set("uv",np.array(U,np.float32).ravel()); LIB["SM_"+name] = (me,"@Beam")
beam2("Moonbeam_Short",-.40,.40,.97,1.93,1.15); beam2("Moonbeam_Small",-.40,.40,.97,1.93,2.9)
for i, x in enumerate(SW): put("Moonbeam_Small" if x > 5 else "Moonbeam_Short",(x,4.30,UP),0,"wall","Lights/Moonbeams",label=f"FX_Moonbeam_{i+3:02d}")
# ================================================================ lamps for the new rooms
M = Mesh(80); chain(M,(0,0,0),(0,0,-.55),.020,.0045); mesh("Hang_Chain",M,"Iron")
def hang(x, y, ztop, on, drop=.55, zone=None):
    """A big lantern on a chain. Its light throws shadows, so it stays in its own room."""
    c = put("Hang_Chain",(x,y,ztop),0,on,"Lights/Hanging",scale=(1,1,drop/.55)); z = ztop-drop-.55; f = put("Lantern_Frame",(x,y,z),rw.uniform(0,60),c,"Lights/Hanging",scale=1.5); put("Lantern_Glass",(x,y,z),PUT[-1]["yaw"],f,"Lights/Hanging",scale=1.5); LAMPS.append(dict(kind="hang",at=[x,y,z+.20]))
def sconce(x, y, z, yaw, on="wall"): lantern((x,y,z),yaw,on); LAMPS[-1]["kind"] = "sconce"
# ================================================================ furniture
M = Mesh(82); W, L_ = 1.16, 2.06
def bed(name, W, hb=1.02, post=.09):
    M = Mesh(82+int(W*10)); [M.board((h,post,post),(sx*(W/2-post/2),y,h/2),Y90,bev=.014,wob=.002,cuts=0,tint=.35) for sx in (-1,1) for y, h in ((1.0,hb),(-1.0,.62))]; n = 4; [M.board((W-2*post+.02,.04,.155),(0,1.0,hb-.12-.16*i),bev=.010,wob=.002,cuts=1) for i in range(n)]; M.board((W+.06,.10,.07),(0,1.0,hb+.02),bev=.016,wob=.003,cuts=1,tint=.65); [M.board((W-2*post+.02,.04,.13),(0,-1.0,.50-.14*i),bev=.010,wob=.002,cuts=1) for i in range(2)]; [M.board((1.94,.045,.17),(sx*(W/2-post/2),0,.30),Z90,bev=.010,wob=.002,cuts=1,tint=.5) for sx in (-1,1)]; M.board((W-.10,1.94,.03),(0,0,.27),bev=.004,wob=0,cuts=0,tint=.2,clean=.5); mesh(f"{name}_Frame",M,"Oak")
    M = Mesh(83); soft(M,(W-.13,1.90,.24),(0,0,.395),p=9,n=9,lump=.008,tint=.6); mesh(f"{name}_Mattress",M,"Linen",70)
def blanket(name, W, mat, seed):
    """Lies over the mattress and hangs down on both sides, with soft folds."""
    M = Mesh(seed); q = random.Random(seed); ph = [q.uniform(0,6.28) for _ in range(4)]; w = W/2-.045; top, dr = .525, .24; s = np.linspace(-(w+dr),w+dr,27); v = np.linspace(-.93,.50,18); P = []
    for a_ in s:
        row = []
        for y in v:
            e = max(0.,abs(a_)-w); x = math.copysign(min(abs(a_),w),a_); f = .018*math.sin(y*11+ph[0])*min(1,e/.1)+.010*math.sin(y*23+ph[1])*min(1,e/.1); wr = .011*math.sin(x*5+y*7+ph[2])+.008*math.sin(x*13-y*4+ph[3]); row.append((x+math.copysign(.012+f+.014*min(1,e/.05),a_)*(e > 0),y+.01*math.sin(a_*9),top+wr*(1-min(1,e/.06))+.012-max(0,e-.015)-(.010 if e else 0)))
        P.append(row)
    sheet(M,P,.022); v0 = len(M.V); u = np.linspace(-(w-.02),w-.02,15); th = np.linspace(-.4,math.pi+.4,9); sheet(M,[[(x,.50+.075*math.cos(t),top+.030+.034*math.sin(t)+.004*math.sin(x*9)) for t in th] for x in u],.02,tint=.85); mesh(name,M,mat,70)
M = Mesh(85); soft(M,(.62,.40,.17),p=2.6,n=8,lump=.05,tint=.7); mesh("Pillow",M,"Linen",70)
bed("Bed",1.16); bed("Bed_Wide",1.52,1.16,.10)
for c, m_ in (("Orange","Orange_Cloth"),("Green","Green_Cloth"),("Blue","Blue_Cloth")): blanket(f"Blanket_{c}",1.16,m_,len(c)+3)
blanket("Blanket_Wide_Red",1.52,"Red_Cloth",9); blanket("Blanket_Wide_Fur",1.52,"Fur",12)
def sleep(at, yaw, cover, wide=False, folder="Upstairs"):
    """at: the middle of the bed on the floor. The head points to +y at yaw 0."""
    n_ = "Bed_Wide" if wide else "Bed"; f = put(n_+"_Frame",at,yaw,"floor",folder); m_ = put(n_+"_Mattress",at,yaw,f,folder); put(cover,at,yaw,m_,folder); a = math.radians(yaw); [put("Pillow",(at[0]+u*math.cos(a)-.73*math.sin(a),at[1]+u*math.sin(a)+.73*math.cos(a),at[2]+.585),yaw+rw.uniform(-6,6),m_,folder,pitch=0,roll=8) for u in ((-.34,.34) if wide else (0,))]
def bunk():
    M = Mesh(88); W, H = 1.0, 1.98; [M.board((H,.09,.09),(sx*(W/2-.045),y,H/2),Y90,bev=.014,wob=.002,cuts=1,tint=.35) for sx in (-1,1) for y in (-1.0,1.0)]; [M.board((1.94,.045,.16),(sx*(W/2-.045),0,z),Z90,bev=.010,wob=.002,cuts=1) for sx in (-1,1) for z in (.30,1.36)]; [M.board((W-.12,.04,.14),(0,y,z),bev=.010,wob=.002,cuts=1) for y in (-1,1) for z in (.30,.62,1.36,1.62,1.86)]; [M.board((W-.10,1.94,.03),(0,0,z),bev=.004,wob=0,cuts=0,tint=.2,clean=.5) for z in (.27,1.33)]; M.board((1.0,.04,.10),(-(W/2-.045),.40,1.64),Z90,bev=.010,wob=.002); mesh("Bunk_Frame",M,"Oak")
    M = Mesh(89); [M.board((1.66,.05,.06),(x,0,.83),Y90,bev=.008,wob=.001,cuts=0,tint=.6) for x in (-.18,.18)]; [M.board((.34,.045,.05),(0,0,.28+.30*i),bev=.008,wob=.001,cuts=0) for i in range(5)]; mesh("Bunk_Ladder",M,"Pale")
    M = Mesh(90); soft(M,(.84,1.88,.20),(0,0,.375),p=9,n=9,lump=.01,tint=.6); mesh("Bunk_Mattress",M,"Linen",70)
bunk(); [blanket(f"Bunk_Blanket_{c}",.93,c+"_Cloth",20+i) for i, c in enumerate(("Blue","Red","Green"))]
M = Mesh(91); M.board((.46,.40,.04),(0,0,.54),bev=.010,wob=.002,cuts=0,tint=.7); M.board((.40,.34,.20),(0,0,.42),bev=.008,wob=.001,cuts=0); M.board((.34,.02,.14),(0,-.175,.42),bev=.008,wob=.001,cuts=0,tint=.65); [M.board((.34,.045,.045),(x,y,.17),Y90,bev=.008,wob=.001,cuts=0,tint=.4) for x in (-.17,.17) for y in (-.14,.14)]; M.lathe([(.012,0),(.012,.012),(.020,.022),(0,.03)],8,(0,-.185,.42),X90); mesh("Nightstand",M,"Oak")
M = Mesh(92); M.board((.86,.46,.36),(0,0,.21),bev=.012,wob=.002,cuts=0,tint=.25); [M.board((.88,.025,.16),(0,-.235,.11+.17*i),bev=.008,wob=.002,cuts=1) for i in range(2)]; [M.board((.90,.50,.03),(0,0,.015),bev=.008,wob=.001,cuts=0,tint=.4) for _ in (0,)]; mesh("Chest_Body",M,"Oak")
M = Mesh(93); q = [(.25*math.cos(t),.17*math.sin(t)) for t in np.linspace(0,math.pi,9)]; M.plate([(x,z) for x, z in q][::-1],.90,(0,0,.392),Z90,bev=.008,tint=.6); mesh("Chest_Lid",M,"Oak"); M = Mesh(94)
for x in (-.33,.33): M.rod([(x,-.256,.03),(x,-.256,.395)]+[(x,-.258*math.cos(t),.395+.178*math.sin(t)) for t in np.linspace(.15,math.pi-.15,8)]+[(x,.258,.395),(x,.240,.03)],.014,6,smooth=False)
M.board((.12,.03,.14),(0,-.262,.38),bev=.006,wob=0,cuts=0); mesh("Chest_Iron",M,"Brass")
def chest(at, yaw, folder, s=1., on="floor"): b = put("Chest_Body",at,yaw,on,folder,scale=s); put("Chest_Lid",at,yaw,b,folder,scale=s); put("Chest_Iron",at,yaw,b,folder,scale=s); return b
M = Mesh(95); M.board((1.04,.54,1.86),(0,0,1.0),bev=.010,wob=0,cuts=0,tint=.25); M.board((1.12,.60,.08),(0,0,1.96),bev=.016,wob=.002,cuts=1,tint=.6); M.board((1.10,.58,.12),(0,0,.06),bev=.014,wob=.002,cuts=1,tint=.4); mesh("Wardrobe_Body",M,"Oak"); M = Mesh(96); [M.board((1.70,.24,.03),(sx*.13,-.285,1.01),Y90@X90 if False else Y90@R("X",90),bev=.007,wob=.001,cuts=0) for sx in (-1,1) for s_ in (0,)]; [M.board((1.70,.24,.03),(sx*.375,-.285,1.01),Y90@R("X",90),bev=.007,wob=.001,cuts=0) for sx in (-1,1)]; mesh("Wardrobe_Doors",M,"Teal_Wood"); M = Mesh(97); [M.lathe([(.012,0),(.012,.012),(.022,.024),(0,.034)],8,(x,-.300,1.0),X90) for x in (-.05,.05)]; mesh("Wardrobe_Knobs",M,"Brass")
def wardrobe(at, yaw, folder): b = put("Wardrobe_Body",at,yaw,"floor",folder); d = put("Wardrobe_Doors",at,yaw,b,folder); put("Wardrobe_Knobs",at,yaw,d,folder)
M = Mesh(98); [M.board((1.30,.20,.045),(0,-.20+.2*i,.755),bev=.009,wob=.002) for i in range(3)]; [M.board((.73,.07,.07),(x,y,.365),Y90,bev=.010,wob=.001,cuts=0,tint=.35) for x in (-.58,.58) for y in (-.23,.23)]; M.board((1.14,.44,.13),(0,0,.665),bev=.008,wob=.001,cuts=0,tint=.45); [M.lathe([(.012,0),(.012,.012),(.02,.022),(0,.03)],8,(x,-.22,.665),X90) for x in (-.28,.28)]; mesh("Desk",M,"Oak"); DT = .7775
M = Mesh(99); [M.board((.44,.14,.035),(0,-.15+.145*i,.45),bev=.008,wob=.001,cuts=0) for i in range(3)]; [M.board((h,.045,.045),(x,y,h/2),Y90,bev=.008,wob=.001,cuts=0,tint=.4) for x in (-.18,.18) for y, h in ((-.17,.44),(.20,.95))]; [M.board((.40,.025,.11),(0,.20,z),bev=.008,wob=.002,cuts=0,tint=.65) for z in (.66,.86)]; [M.board((.34,.03,.03),(x,.015,.18),Z90,bev=.005,wob=0,cuts=0) for x in (-.18,.18)]; mesh("Chair",M,"Oak")
M = Mesh(100); [M.board((.62,.08,.08),(x,-.33,.31),Y90,bev=.014,wob=.001,cuts=0,tint=.4) for x in (-.36,.36)]; [M.board((1.10,.08,.09),(x,.33,.55),Y90,bev=.014,wob=.001,cuts=0,tint=.4) for x in (-.36,.36)]; [M.board((.80,.12,.06),(x,-.02,.64),Z90,bev=.016,wob=.002,cuts=1,tint=.65) for x in (-.36,.36)]; M.board((.70,.64,.10),(0,0,.28),bev=.012,wob=0,cuts=0,tint=.3); M.board((.66,.05,.80),(0,.33,.70),bev=.012,wob=0,cuts=0,tint=.3); M.board((.84,.10,.09),(0,.33,1.12),bev=.018,wob=.002,cuts=1,tint=.6); mesh("Armchair_Frame",M,"Oak")
M = Mesh(101); soft(M,(.64,.66,.18),(0,-.03,.41),p=5,n=7,lump=.02); soft(M,(.62,.17,.62),(0,.235,.78),p=4.5,n=7,lump=.02); mesh("Armchair_Cushion",M,"Leather",70)
def armchair(at, yaw, folder): b = put("Armchair_Frame",at,yaw,"floor",folder); put("Armchair_Cushion",at,yaw,b,folder)
def shelf(name, W, H, D, n): M = Mesh(int(H*9)); [M.board((H,D,.045),(x,0,H/2),Y90,bev=.008,wob=.001,cuts=1,tint=.4) for x in (-W/2+.0225,W/2-.0225)]; M.board((W-.04,.02,H-.06),(0,D/2-.012,H/2),bev=.002,wob=0,cuts=0,tint=.15,clean=.6); [M.board((W-.07,D-.03,.035),(0,-.01,.10+(H-.16)/n*i),bev=.006,wob=.001,cuts=1) for i in range(n)]; M.board((W+.08,D+.06,.06),(0,0,H),bev=.014,wob=.002,cuts=1,tint=.6); mesh(name,M,"Oak"); return [.10+(H-.16)/n*i+.0175 for i in range(n)]
SHZ = shelf("Bookshelf",.96,2.1,.32,5)
def books(name, seed, mat):
    """A row of books. Three rows in three colors make a full shelf."""
    M = Mesh(seed); x = 0.
    while x < .27: w = M.rnd.uniform(.022,.050); h = M.rnd.uniform(.19,.30); d = M.rnd.uniform(.15,.20); M.board((w-.002,d,h),(x+w/2,0,h/2),None if x < .22 else R("Y",M.rnd.uniform(0,0)),bev=.004,wob=0,cuts=0,tint=M.rnd.uniform(.1,.95)); x += w
    mesh(name,M,mat)
BK = []
for i, m_ in enumerate(("Leather","Red_Cloth","Green_Cloth","Blue_Cloth","Orange_Cloth")): books(f"Books_{'ABCDE'[i]}",40+i,m_); BK.append(f"Books_{'ABCDE'[i]}")
M = Mesh(102); M.board((.24,.17,.035),(0,0,.0175),bev=.004,wob=0,cuts=0,tint=.4); mesh("Book",M,"Leather"); M = Mesh(103); [M.board((.15,.20,.016),(s*.076,0,.012),R("Y",-4*s),bev=.003,wob=0,cuts=0,tint=.7) for s in (-1,1)]; mesh("Book_Open",M,"Paper")
def bookshelf(at, yaw, folder, full=1.):
    s = put("Bookshelf",at,yaw,"floor",folder); a = math.radians(yaw)
    for z in SHZ:
        for u in (-.43,-.13,.155):
            if rw.random() < full: put(rw.choice(BK),(at[0]+u*math.cos(a),at[1]+u*math.sin(a),at[2]+z),yaw,s,folder+"/Books",scale=(.93,1,1))
            elif rw.random() < .6: bottle(rw.choice("ABC"),(at[0]+(u+.13)*math.cos(a),at[1]+(u+.13)*math.sin(a),at[2]+z),s,folder+"/Books")
M = Mesh(104); M.board((.80,.62,.03),(0,0,0),bev=.003,wob=0,cuts=0); [M.board((l,.05,.06),p,r_,bev=.010,wob=.001,cuts=0,tint=.7) for l, p, r_ in ((.90,(0,-.02,.34),None),(.90,(0,-.02,-.34),None))]; LIB.pop("x",None)
def painting(i): u, v = i%2, 1-i//2; M = Mesh(105+i); M.plate([(-.36,-.27),(.36,-.27),(.36,.27),(-.36,.27)],.02,uv=(-.36-.72*u,-.27-.54*v,1.44,1.08)); mesh(f"Painting_{'ABCD'[i]}",M,"@Paintings")
[painting(i) for i in range(4)]; M = Mesh(110); [M.board((.84,.05,.06),(0,0,z),bev=.012,wob=.002,cuts=1,tint=.6) for z in (-.30,.30)]; [M.board((.66,.05,.06),(x,0,0),Y90,bev=.012,wob=.002,cuts=0,tint=.6) for x in (-.39,.39)]; mesh("Painting_Frame",M,"Brass")
def picture(k, x, y, z, yaw, folder, s=1.): a = math.radians(yaw); f = put("Painting_Frame",(x+.022*s*math.sin(a),y-.022*s*math.cos(a),z),yaw,"wall",folder,scale=s); put(f"Painting_{k}",(x+.020*s*math.sin(a),y-.020*s*math.cos(a),z),yaw,f,folder,scale=s)
M = Mesh(111); M.board((2.4,.86,.014),(0,0,.007),bev=.003,wob=0,cuts=0,tint=.5); [M.board((2.2,.05,.004),(0,y,.0155),bev=.001,wob=0,cuts=0,tint=.98) for y in (-.33,.33)]; [M.board((.05,.66,.004),(x,0,.0155),bev=.001,wob=0,cuts=0,tint=.98) for x in (-1.08,1.08)]
for c in ("Red","Blue","Green"): LIB.pop("x",None)
def runner(c): M = Mesh(112); M.board((2.4,.86,.014),(0,0,.007),bev=.003,wob=0,cuts=0,tint=.4); [M.board((2.2,.05,.004),(0,y,.0155),bev=.001,wob=0,cuts=0,tint=1.) for y in (-.33,.33)]; [M.board((.05,.60,.004),(x,0,.0155),bev=.001,wob=0,cuts=0,tint=1.) for x in (-1.08,1.08)]; mesh(f"Runner_{c}",M,c+"_Cloth")
[runner(c) for c in ("Red","Blue","Green")]
M = Mesh(113); M.board((.9,.03,.10),(0,-.015,0),bev=.008,wob=.002,cuts=1,tint=.5); [M.rod([(x,-.03,0),(x,-.10,.02),(x,-.115,.05)],[.012,.010,.012],6) for x in (-.34,-.11,.11,.34)]; mesh("Coat_Pegs",M,"Oak"); M = Mesh(114); u = np.linspace(-1,1,13); v = np.linspace(0,1,8); sheet(M,[[(.05*a_*(1+3.2*t)+.012*math.sin(a_*9)*t,-.045-.05*math.cos(a_*1.5)*(.4+t*.6)-.02*math.sin(a_*8)*t,-.75*t) for t in v] for a_ in u],.012); mesh("Cloak",M,"Green_Cloth",70); M = Mesh(115); sheet(M,[[(.045*a_*(1+1.6*t)+.01*math.sin(a_*7)*t,-.045-.03*math.cos(a_*1.5)-.012*math.sin(a_*6)*t,-.5*t) for t in v] for a_ in u],.010); mesh("Towel",M,"Linen",70)
def pegs(x, y, z, yaw, things, folder): p = put("Coat_Pegs",(x,y,z),yaw,"wall",folder); a = math.radians(yaw); [put(t,(x+u*math.cos(a)+.042*math.sin(a),y+u*math.sin(a)-.042*math.cos(a),z+.03),yaw,p,folder) for t, u in things]
# ---------------------------------------------------------------- stair hall: a desk to check in, keys, a tall clock
desk = lambda at, yaw, folder: put("Desk",at,yaw,"floor",folder); SHF = "Stair_Hall"
d = desk((-2.16,5.35,0),-90,SHF); candle((-2.10,4.90,DT),d); put("Book_Open",(-2.22,5.45,DT),-84,d,SHF); put("Scroll",(-2.06,5.78,DT),60,d,SHF); put("Chair",(-2.78,5.35,0),75,"floor",SHF)
M = Mesh(120); M.board((.80,.03,.52),(0,-.015,0),bev=.010,wob=0,cuts=0,tint=.3); [M.board((.84,.06,.05),(0,-.03,z),bev=.010,wob=.001,cuts=1,tint=.6) for z in (-.26,.26)]; mesh("Key_Board",M,"Oak"); M = Mesh(121)
for i in range(8): x, z = -.30+.2*(i%4), .15-.25*(i//4); M.rod([(x,-.03,z),(x,-.055,z),(x,-.06,z+.015)],.004,5); i != 2 and (M.rod([(x+.018*math.cos(t),-.050,z-.018+.018*math.sin(t)) for t in np.arange(8)*2*math.pi/8],.004,5,loop=True),M.rod([(x,-.050,z-.036),(x,-.050,z-.11)],.004,5),M.board((.022,.006,.014),(x+.011,-.050,z-.100),bev=.001,wob=0,cuts=0))
mesh("Keys",M,"Brass"); k = put("Key_Board",(-1.875,5.35,1.62),-90,"wall",SHF); put("Keys",(-1.875,5.35,1.62),-90,k,SHF)
M = Mesh(122); M.board((.46,.28,.30),(0,0,.15),bev=.014,wob=.002,cuts=0,tint=.4); M.board((.36,.22,1.15),(0,0,.86),bev=.010,wob=0,cuts=0,tint=.5); M.board((.48,.30,.46),(0,0,1.66),bev=.014,wob=.002,cuts=0,tint=.45); M.plate([(-.27,0),(.27,0),(.20,.08),(0,.19),(-.20,.08)],.30,(0,0,1.90),bev=.012,tint=.65); M.board((.24,.012,.90),(0,-.108,.88),bev=.004,wob=0,cuts=0,tint=.05,clean=.3); mesh("Tall_Clock",M,"Oak"); M = Mesh(123); M.lathe([(.17,0),(.17,.012),(.155,.016),(0,.016)],20,(0,-.150,1.67),X90); M.rod([(0,-.122,1.25),(0,-.122,.70)],.005,6); M.lathe([(0,-.008),(.07,-.006),(.07,.006),(0,.008)],14,(0,-.122,.66),X90); mesh("Clock_Face",M,"Brass"); M = Mesh(124); [M.board((l,.006,.014),(l/2*math.cos(q_),-.172,1.67+l/2*math.sin(q_)),R("Y",-math.degrees(q_)),bev=.002,wob=0,cuts=0) for l, q_ in ((.12,1.9),(.085,.4))]; [M.board((.022,.006,.008),(.135*math.cos(t),-.169,1.67+.135*math.sin(t)),R("Y",-math.degrees(t)),bev=.001,wob=0,cuts=0) for t in np.arange(12)*math.pi/6]; mesh("Clock_Hands",M,"Iron")
c = put("Tall_Clock",(-2.76,10.64,0),0,"floor",SHF); f = put("Clock_Face",(-2.76,10.64,0),0,c,SHF); put("Clock_Hands",(-2.76,10.64,0),0,f,SHF)
pegs(-1.875,9.0,1.72,-90,(("Cloak",-.34),("Towel",.11)),SHF); put("Bench",(-2.10,9.0,0),90,"floor",SHF); chest((-2.11,10.30,0),-90,SHF); put("Runner_Red",(-2.95,7.6,0),90,"floor",SHF); picture("A",-1.875,6.15,1.70,-90,SHF,.8); hang(-2.85,6.1,2.95,FR,.25); sconce(-1.875,8.15,1.95,-90)
# ---------------------------------------------------------------- snug: a second fire on the same chimney, books, cards
SN = "Snug"; zs = .875
for n_, on in (("Fireplace_Stone","floor"),("Fireplace_Hearth","floor"),("Fireplace_Mantel",None),("Fireplace_Grate","SM_Fireplace_Hearth_02"),("Fireplace_Logs",None)): l = put(n_,(0,Y0,0),180,on or (sf if "Mantel" in n_ else l),SN,scale=(1,1,zs)); sf = l if "Stone" in n_ else sf if n_ != "Fireplace_Stone" else l; mt2 = l if "Mantel" in n_ else (mt2 if "mt2" in globals() else None)
for i, (x, y, r_, s) in enumerate(((0,.38,10,(.56,.38,.56)),(-.17,.42,40,(.30,.24,.36)),(.18,.36,80,(.32,.26,.40)))): put("Flame",(x,Y0+y,.20*zs),r_,l,SN,scale=s,tag="fire",label=f"FX_Fire_{i+4:02d}")
LAMPS.append(dict(kind="hearth",at=[0,Y0+.62,.50])); mz = 1.666*zs; candle((-.8,Y0+.72,mz),mt2); bottle("B",(.55,Y0+.73,mz),mt2,SN); picture("B",0,Y0+.40,2.32,180,SN); put("Book",(.86,Y0+.72,mz),12,mt2,SN)
put("Rug",(-.06,6.15,0),92,"floor",SN,scale=(.95,1,1)); armchair((-.86,5.80,0),155-180+10,SN); armchair((.72,5.74,0),22-10,SN)
PUT[-4]["yaw"] = PUT[-3]["yaw"] = -28; PUT[-2]["yaw"] = PUT[-1]["yaw"] = 28
st = put("Stool",(-.07,6.15,0),10,"floor",SN); mug((-.11,6.12,.448),st); put("Book",(.02,6.23,.448),40,st,SN)
for y in (7.62,8.58): bookshelf((1.43,y,0),-90,SN)
for y in (9.12,10.12): bookshelf((-1.555,y,0),90,SN,.85)
TC = (-.10,9.15); tb2 = put("Round_Table_Base",(*TC,0),30,"floor",SN,scale=(.86,.86,1)); t2 = put("Round_Table_Top",(*TC,0),0,tb2,SN,scale=(.86,.86,1)); [put("Chair",(TC[0]+.80*math.sin(a),TC[1]-.80*math.cos(a),0),math.degrees(a)+180+rw.uniform(-8,8),"floor",SN) for a in (math.radians(20),math.radians(140),math.radians(250))]
M = Mesh(126); [M.board((.062,.090,.002),(x,y,z),R("Z",r_),bev=.0005,wob=0,cuts=0,tint=.9) for x, y, z, r_ in ((0,0,.0015,10),(.05,.01,.004,25),(.09,.04,.0065,42),(-.20,.16,.0015,-60),(-.16,.20,.004,-40),(.22,-.20,.0015,80))]; M.board((.062,.090,.022),(-.05,-.14,.011),R("Z",15),bev=.001,wob=0,cuts=0,tint=.3); mesh("Cards",M,"Paper"); M = Mesh(127); [M.lathe([(.017,0),(.018,.002),(.017,.004),(0,.004)],10,(x,y,.004*i)) for x, y, n_ in ((.16,.10,6),(.20,.05,3),(-.22,-.05,5),(.02,-.26,7)) for i in range(n_)]; mesh("Coins",M,"Brass"); put("Cards",(*TC,TOP),0,t2,SN); put("Coins",(*TC,TOP),0,t2,SN); candle((TC[0]+.04,TC[1]+.20,TOP),t2); mug((TC[0]-.36,TC[1]+.10,TOP),t2); mug((TC[0]+.38,TC[1]-.06,TOP),t2)
hang(TC[0],TC[1],2.95,FR,.25); picture("C",1.60,5.25,1.70,-90,SN,.8)
# ---------------------------------------------------------------- kitchen
KI = "Kitchen"; M = Mesh(130); M.board((1.20,.62,.66),(0,-.36,.48),bev=.016,wob=0,cuts=0,tint=.4); M.board((1.30,.72,.06),(0,-.36,.84),bev=.014,wob=0,cuts=0,tint=.7); [M.lathe([(.13,0),(.14,.006),(.13,.014),(0,.014)],14,(x,-.36,.868)) for x in (-.34,.02,.38)]; [M.rod([(x,y,.0),(x*.96,y,.17)],[.030,.045],8) for x in (-.54,.54) for y in (-.60,-.12)]; [M.board((.44,.03,.30),(x,-.685,.50),bev=.012,wob=0,cuts=0,tint=.6) for x in (-.29,)]; M.board((.40,.03,.22),(.30,-.685,.60),bev=.012,wob=0,cuts=0,tint=.6); M.rod([(.42,-.12,.86),(.42,-.12,2.10),(.42,-.02,2.30),(.42,.12,2.32)],.075,10,.5); [M.lathe([(.078,-.02),(.090,-.015),(.090,.015),(.078,.02)],12,(.42,-.12,z)) for z in (1.0,1.55,2.05)]; mesh("Stove",M,"Iron"); M = Mesh(131); [M.rod([(x-.06,-.705,z),(x-.06,-.735,z),(x+.06,-.735,z),(x+.06,-.705,z)],.008,6) for x, z in ((-.29,.60),(.30,.68))]; M.rod([(-.62,-.74,.80),(.62,-.74,.80)],.011,8); [M.rod([(x,-.74,.80),(x,-.70,.83)],.008,6) for x in (-.55,.55)]; mesh("Stove_Brass",M,"Brass"); M = Mesh(132); [M.board((.30,.012,.028),(.30,-.703,.52+.045*i),bev=.002,wob=0,cuts=0) for i in range(3)]; mesh("Stove_Embers",M,"@Ember")
s = put("Stove",(2.48,Y0,0),180,"floor",KI); put("Stove_Brass",(2.48,Y0,0),180,s,KI); put("Stove_Embers",(2.48,Y0,0),180,s,KI); put("Cauldron",(2.46,Y0+.36,.917),20,s,KI,scale=.8); LAMPS.append(dict(kind="stove",at=[2.18,Y0+.95,.60]))
M = Mesh(133); M.lathe([(.0,0),(.11,.0),(.125,.01),(.13,.05),(.122,.05),(.115,.012),(0,.012)],16,smooth=True); M.board((.24,.028,.010),(.24,0,.045),bev=.003,wob=0,cuts=0); M.rod([(.355+.014*math.cos(t),.0+.014*math.sin(t),.045) for t in np.arange(8)*2*math.pi/8],.004,5,loop=True); mesh("Pan",M,"Copper",50); M = Mesh(134); M.lathe([(.0,0),(.10,0),(.115,.02),(.12,.13),(.128,.135),(.120,.14),(.108,.025),(0,.02)],16); [M.rod([(s_*.118,-.03,.10),(s_*.15,-.03,.105),(s_*.15,.03,.105),(s_*.118,.03,.10)],.006,6) for s_ in (-1,1)]; mesh("Pot_Copper",M,"Copper",50); put("Pot_Copper",(2.12,Y0+.36,.882),30,s,KI)
IS = (4.75,6.55); ib = put("Long_Table_Base",(*IS,-.007),0,"floor",KI,scale=(1.35,1.15,1.1)); it = put("Long_Table_Top",(*IS,0),0,ib,KI,scale=(1.35,1.15,1.1)); ITZ = .7725*1.1+.0006
M = Mesh(135); M.board((.46,.28,.03),(0,0,.015),bev=.008,wob=.001,cuts=0,tint=.6); M.rod([(.23,0,.015),(.29,0,.015)],.016,6); mesh("Cutting_Board",M,"Pale"); M = Mesh(136); [M.lathe([(0,0),(r*.7,.005),(r,r*.75),(r*.75,r*1.5),(0,r*1.65)],9,(x,y,0),R("Y",t)@R("X",t2_),tint=c_) for r, x, y, t, t2_, c_ in ((.035,0,0,0,0,.9),(.032,.07,.03,0,0,.7),(.038,.02,.08,0,0,.5),(.030,.09,-.04,0,0,.8))]; mesh("Roots",M,"Orange_Cloth",60); M = Mesh(137); M.lathe([(.0,0),(.06,0),(.115,.05),(.135,.085),(.127,.085),(.10,.045),(.05,.012),(0,.012)],14); mesh("Bowl",M,"Pale",50)
b = put("Cutting_Board",(IS[0]-.35,IS[1]-.10,ITZ),12,it,KI); put("Cheese",(IS[0]-.44,IS[1]-.12,ITZ+.0305),30,b,KI); put("Roots",(IS[0]+.15,IS[1]-.22,ITZ),0,it,KI); w = put("Bowl",(IS[0]+.42,IS[1]+.16,ITZ),0,it,KI); put("Bread",(IS[0]+.02,IS[1]+.20,ITZ),60,it,KI); candle((IS[0]+.66,IS[1]-.20,ITZ),it); mug((IS[0]-.72,IS[1]+.22,ITZ),it)
M = Mesh(138); M.board((1.7,.05,.05),(0,-.22,0),bev=.008,wob=.002); M.board((1.7,.05,.05),(0,.22,0),bev=.008,wob=.002); [M.board((.50,.05,.05),(x,0,0),Z90,bev=.008,wob=.001,cuts=0) for x in (-.78,0,.78)]; mesh("Pot_Rack",M,"Oak"); M = Mesh(139); [chain(M,(x,y,.02),(x,y,1.0),.018,.0042) for x in (-.78,.78) for y in (-.22,.22)]; [M.rod([(x,y,.02),(x,y,-.06),(x+.012,y,-.075),(x+.024,y,-.06)],.005,5) for x in (-.6,-.3,.3,.6) for y in (-.22,.22)]; mesh("Pot_Rack_Iron",M,"Iron")
zr = 1.95; ri = put("Pot_Rack_Iron",(*IS,zr),0,FR,KI); rr_ = put("Pot_Rack",(*IS,zr),0,ri,KI); [put("Pan",(IS[0]+x+.012+.045*math.cos(a),IS[1]+y+.045*math.sin(a),zr-.422),math.degrees(a),ri,KI,pitch=-90) for x, y, a in ((-.6,-.22,.3),(.3,-.22,-.2),(.6,.22,.1),(-.3,.22,-.35))]
M = Mesh(140); [M.rod([(.0,0,0),(.03*math.cos(a),.03*math.sin(a),-.12),(.055*math.cos(a+.3),.055*math.sin(a+.3),-.30)],[.004,.014,.005],5,tint=M.rnd.uniform(.3,.9)) for a in np.arange(9)*2*math.pi/9]; M.lathe([(.018,-.05),(.020,-.04),(.018,-.03)],8); M.rod([(0,0,-.03),(0,0,.06)],.004,5); mesh("Herbs",M,"Green_Cloth",60); [put("Herbs",(x,y,2.77-.05),rw.uniform(0,90),"SM_Wing_Joist_%02d" % (j+1),KI,scale=1.1) for x, y, j in ((2.6,7.2,5),(2.6,7.6,5),(6.2,5.2,9),(6.2,5.6,9),(7.1,7.4,10),(5.3,8.0,8))]
M = Mesh(141); M.board((1.30,.56,.08),(0,-.30,.50),bev=.014,wob=.001,cuts=0,tint=.3); [M.board((1.30,.08,.30),(0,y,.69),bev=.014,wob=.002,cuts=1) for y in (-.55,-.05)]; [M.board((.08,.50,.30),(x,-.30,.69),bev=.014,wob=.002,cuts=0) for x in (-.61,.61)]; [M.board((.50,.10,.10),(x,y,.25),Y90,bev=.012,wob=.001,cuts=0,tint=.4) for x in (-.56,.56) for y in (-.50,-.10)]; mesh("Sink",M,"Pale"); M = Mesh(142); M.rod([(0,-.03,.60),(0,-.03,1.18)],.045,10); M.rod([(0,-.03,1.10),(0,-.16,1.12),(0,-.26,1.08),(0,-.27,1.0)],[.028,.026,.024,.026],8); M.rod([(0,-.03,1.20),(.06,-.03,1.27),(.30,-.03,1.16)],.012,6); M.lathe([(.05,0),(.055,.02),(.03,.05),(0,.055)],10,(0,-.03,1.17)); mesh("Pump",M,"Iron"); M = Mesh(143); M.board((1.16,.42,.01),(0,-.30,.74),bev=.001,wob=0,cuts=0); mesh("Sink_Water",M,"@Water")
k = put("Sink",(6.15,Y0,0),180,"floor",KI); put("Pump",(6.15,Y0,0),180,k,KI); put("Sink_Water",(6.15,Y0,0),180,k,KI)
bb = put("Back_Bar",(5.55,8.5,0),0,"floor",KI,scale=(1,1,.98)); put("Back_Bar_Knobs",(5.55,8.5,0),0,bb,KI,scale=(1,1,.98))
M = Mesh(144); M.lathe([(.0,0),(.05,0),(.065,.02),(.068,.11),(.045,.145),(.048,.165),(0,.165)],12); mesh("Jar",M,"Clay",50)
for z, L__ in ((.94*.98,("Jar","Jar","Bowl","Jar","Pot_Copper","Jar")),(1.4025*.98,("Plate","Jar","Jar","Plate","Jar","Bowl","Jar")),(1.8625*.98,("Jar","Pot_Copper","Jar","Jar","Jar","Jar"))):
    for i, n_ in enumerate(L__):
        u = -1.28+2.56*(i+.5)/len(L__)
        if abs(u) < .14: u += .2
        put(n_,(5.55+u,8.5-.17,z),rw.uniform(0,90),bb,KI+"/Shelf",scale=.95 if n_ != "Jar" else rw.uniform(.9,1.3))
for x, y in ((2.12,8.18),(7.25,4.68)): b = put("Barrel_Body",(x,y,0),rw.uniform(0,90),"floor",KI); put("Barrel_Hoops",(x,y,0),0,b,KI)
put("Sack",(2.72,8.27,0),30,"floor",KI); put("Sack",(3.16,8.28,0),100,"floor",KI,scale=.9); c = put("Crate",(7.27,8.18,0),3,"floor",KI); put("Firewood",(3.05,Y0+.25,0) if False else (7.25,5.55,0),90,"floor",KI,scale=.9); hang(3.35,6.5,2.95,FR,.20); hang(6.45,6.6,2.95,FR,.20)
# ---------------------------------------------------------------- bunk room
BU = "Bunk_Room"
for i, (x, c1_, c2_) in enumerate(((4.15,"Blue","Red"),(6.50,"Green","Blue"))):
    f = put("Bunk_Frame",(x,10.27,0),90,"floor",BU)
    for z, c_ in ((0,c1_),(1.06,c2_)): m_ = put("Bunk_Mattress",(x,10.27,z),90,f,BU); put(f"Bunk_Blanket_{c_}",(x,10.27,z-.045),90,m_,BU); put("Pillow",(x-.72,10.27,z+.535),90,m_,BU,scale=(.95,.9,.9),roll=8)
    put("Bunk_Ladder",(x+.62,9.70,0),0,"floor",BU)
chest((3.4,8.93,0),180,BU); chest((5.6,8.93,0),180,BU,.95); pegs(4.5,8.65,1.72,180,(("Towel",-.34),("Cloak",.11)),BU); picture("D",6.7,8.65,1.65,180,BU,.85); put("Runner_Blue",(3.6,9.35,0),0,"floor",BU); ns = put("Nightstand",(2.02,10.55,0),0,"floor",BU); candle((2.02,10.53,.5605),ns); hang(5.3,9.20,2.95,FR,.15)
# ================================================================ upstairs corridor
CO = "Corridor"; put("Runner_Red",(-1.0,5.06,UP),0,"floor",CO); put("Runner_Red",(2.6,5.06,UP),0,"floor",CO); sconce(-2.05,5.725,UP+1.95,0); sconce(1.35,5.725,UP+1.95,0); picture("D",.55,5.725,UP+1.60,0,CO,.8); picture("A",3.95,5.725,UP+1.60,0,CO,.8)
def pot(at, s, on, folder="Decor/Plants"): p = put("Pot",at,rw.uniform(0,360),on,folder,scale=s); put("Pot_Soil",at,0,p,folder,scale=s); y = rw.uniform(0,360); q = put("Shroom_Stems",at,y,p,folder,scale=s); put("Shroom_Caps",at,y,q,folder,scale=s); LAMPS.append(dict(kind="shroom",at=[at[0],at[1]-.1,at[2]+.45*s],size=s))
pot((-4.72,4.75,UP),1.0,"floor"); picture("C",X0,5.12,UP+1.62,90,CO,.8); picture("B",STX,Y1,1.72,0,SHF,.9); sconce(X0,8.3,UP+1.45,90)
M = Mesh(150); M.board((.34,.03,.24),(0,-.015,0),bev=.010,wob=.002,cuts=0); mesh("Name_Plate",M,"Oak"); pl = lambda L: [(x*.0092,z*.0092) for x, z in L]
ICON = {"Brawler":[(-1,8),(5,8),(2,2),(6,2),(-3,-9),(-1,-1),(-5,-1)],"Smith":[(-7,8),(7,8),(7,2),(2,2),(2,-9),(-2,-9),(-2,2),(-7,2)],"Jon":[(-8,-6),(8,-6),(9,6),(4,0),(0,8),(-4,0),(-9,6)],"Scout":[(0,9),(2,2),(9,0),(2,-2),(0,-9),(-2,-2),(-9,0),(-2,2)]}
for n_, L__ in ICON.items(): M = Mesh(151); M.plate(pl(L__)[::-1],.012,(0,-.036,0),bev=.002,tint=.7); mesh(f"Name_Plate_{n_}",M,"Brass")
for n_ in DX: p = put("Name_Plate",(DX[n_]+.80,5.725,UP+1.62),0,"wall",CO); put(f"Name_Plate_{n_}",(DX[n_]+.80,5.725,UP+1.62),0,p,CO)
p = put("Name_Plate",(PX[3]-.075,YS+.66,UP+2.38),-90,"wall",CO); put("Name_Plate_Scout",(PX[3]-.075,YS+.66,UP+2.38),-90,p,CO)
# ---------------------------------------------------------------- the Brawler: a bag to hit, weights, posters
RO = "Room_Brawler"; sleep((-1.62,9.72,UP),0,"Blanket_Orange",folder=RO); ns = put("Nightstand",(-2.50,10.52,UP),0,"floor",RO); candle((-2.58,10.50,UP+.5605),ns); mug((-2.38,10.56,UP+.5605),ns); chest((-1.50,8.25,UP),0,RO)
M = Mesh(155); M.lathe([(0,-1.02),(.16,-1.0),(.185,-.93),(.19,-.5),(.185,-.07),(.16,0),(0,.01)],14,smooth=True); [M.lathe([(.187,z-.03),(.196,z-.026),(.196,z+.026),(.187,z+.03)],14,tint=.15) for z in (-.85,-.5,-.15)]; mesh("Punch_Bag",M,"Leather",50); M = Mesh(156); chain(M,(0,0,.14),(0,0,.90),.020,.0045); [M.rod([(.13*math.cos(a),.13*math.sin(a),-.01),(0,0,.15)],.006,5) for a in (.5,2.6,4.7)]; mesh("Punch_Bag_Chain",M,"Iron")
def bag(x, y, ztop, on, folder): c = put("Punch_Bag_Chain",(x,y,ztop-.90),0,on,folder); put("Punch_Bag",(x,y,ztop-.90),0,c,folder)
bag(-3.02,YM,5.70,RB["Brawler"],RO)
M = Mesh(157); M.rod([(-.17,0,.075),(.17,0,.075)],.014,8); [M.lathe([(.05,-.04),(.075,-.03),(.075,.03),(.05,.04),(0,.04)],10,(x,0,.075),Y90,smooth=False) for x in (-.15,.15)]; mesh("Dumbbell",M,"Iron")
for x, y, a in ((-3.42,8.60,80),(-3.38,8.95,95),(-3.1,9.25,20)): put("Dumbbell",(x,y,UP),a,"floor",RO)
def poster(k, x, y, z, yaw, folder, s=2.4, t=0): a = math.radians(yaw); n_ = (math.sin(a),-math.cos(a)); q = put(f"Notice_{k}",(x+.0015*s*n_[0],y+.0015*s*n_[1],z),yaw,"wall",folder,scale=s,pitch=t); put("Pin",(x+.003*s*n_[0],y+.003*s*n_[1],z+.11*s),yaw,q,folder,scale=1.6)
poster("B",-.99,8.35,UP+1.70,-90,RO,2.2,3); poster("A",-.99,7.45,UP+1.72,-90,RO,2.0,-4); r_ = put("Banner_Rod",(-3.70+.068,9.9,UP+2.05),90,"wall",RO,scale=.8); put("Banner",(-3.70+.068,9.9,UP+2.05),90,r_,RO,scale=.8); put("Rug",(-2.15,7.35,UP),90,"floor",RO,scale=(.75,.75,1)); put("Stool",(-1.35,6.45,UP),10,"floor",RO); pegs(-.99,6.45,UP+1.72,-90,(("Towel",-.11),),RO); hang(-1.75,YM,5.70,RB["Brawler"],.06); hang_b = 0
# ---------------------------------------------------------------- the Smith: an anvil, a bench, ingots
RO = "Room_Smith"; sleep((.50,9.72,UP),0,"Blanket_Wide_Fur",True,RO); ns = put("Nightstand",(-.55,10.52,UP),0,"floor",RO); candle((-.55,10.50,UP+.5605),ns); M = Mesh(160); M.lathe([(.0,0),(.21,0),(.20,.04),(.19,.50),(0,.50)],11,smooth=False,tint=.4,grain="z"); mesh("Stump",M,"Beam"); M = Mesh(161); M.board((.30,.20,.05),(0,0,.025),bev=.010,wob=0,cuts=0); M.board((.18,.11,.10),(0,0,.10),bev=.014,wob=0,cuts=0,tint=.4); M.board((.36,.14,.09),(0,0,.19),bev=.010,wob=0,cuts=0,tint=.7); M.lathe([(.060,0),(.045,.10),(.016,.20),(0,.21)],10,(-.17,0,.185),R("Y",-90)); mesh("Anvil",M,"Iron",50); M = Mesh(162); M.rod([(-.02,0,.03),(.26,0,.03)],[.014,.017],8,.7); mesh("Hammer_Handle",M,"Pale"); M = Mesh(163); M.board((.13,.055,.055),(0,0,.0275),Z90,bev=.008,wob=0,cuts=0); mesh("Hammer_Head",M,"Iron")
s = put("Stump",(-.42,8.05,UP),0,"floor",RO); v = put("Anvil",(-.42,8.05,UP+.50),75,s,RO); h = put("Hammer_Head",(-.40,8.05,UP+.735),20,v,RO); put("Hammer_Handle",(-.40,8.05,UP+.735),20,h,RO)
M = Mesh(164); [M.board((1.5,.19,.07),(0,-.19+.19*i,.86),bev=.012,wob=.003) for i in range(3)]; [M.board((.83,.10,.10),(x,y,.415),Y90,bev=.012,wob=.001,cuts=0,tint=.35) for x in (-.66,.66) for y in (-.22,.22)]; M.board((1.34,.46,.04),(0,0,.24),bev=.008,wob=.002,tint=.4); mesh("Workbench",M,"Oak"); M = Mesh(165); [M.plate([(-.035,0),(.035,0),(.025,.035),(-.025,.035)],.15,(x,0,z),Z90,bev=.004,tint=t) for x, z, t in ((0,0,.3),(0,.0,.3),(0,.036,.7))]; LIB.pop("x",None)
M = Mesh(165); [M.plate([(-.035,0),(.035,0),(.025,.035),(-.025,.035)],.15,(0,y,z),None,bev=.004,tint=t) for y, z, t in ((0,0,.5),)]; [M.plate([(-.035,0),(.035,0),(.025,.035),(-.025,.035)],.15,(x,0,z),None,bev=.004,tint=t) for x, z, t in ((-.08,0,.3),(.08,0,.8),(-.04,.0352,.6),(.04,.0352,.4),(0,.0704,.7))]; mesh("Ingots",M,"Copper"); M = Mesh(166); M.board((1.2,.03,.50),(0,-.015,0),bev=.008,wob=0,cuts=0,tint=.25); mesh("Tool_Board",M,"Oak"); M = Mesh(167); [M.rod([(x,-.035,.12),(x+d_,-.035,-.05),(x,-.035,-.20)],.008,6) for x in (-.40,) for d_ in (-.03,.03)]; M.rod([(-.15,-.040,.16),(-.15,-.040,-.14)],.012,6); M.board((.15,.04,.05),(-.15,-.045,.16),bev=.006,wob=0,cuts=0); [M.board((.30,.008,.030),(.10,-.036,.0),Y90,bev=.002,wob=0,cuts=0)]; M.rod([(.36+.09*math.cos(t),-.036,.0+.09*math.sin(t)) for t in np.arange(12)*2*math.pi/12],.009,6,loop=True); [M.lathe([(.008,0),(.008,.03),(.012,.034),(0,.038)],6,(x,-.028,z),X90) for x, z in ((-.40,.14),(-.15,.12),(.10,.145),(.36,.095))]; mesh("Tools",M,"Iron")
wb = put("Workbench",(1.58,7.15,UP),-90,"floor",RO); put("Ingots",(1.55,7.50,UP+.895),30,wb,RO); h = put("Hammer_Head",(1.52,6.95,UP+.895),110,wb,RO); put("Hammer_Handle",(1.52,6.95,UP+.895),110,h,RO); candle((1.66,6.60,UP+.895),wb); tbd = put("Tool_Board",(1.87,7.15,UP+1.50),-90,"wall",RO); put("Tools",(1.87,7.15,UP+1.50),-90,tbd,RO); put("Ingots",(1.60,7.10,UP+.26),90,wb,RO,scale=1.3); chest((-.40,9.0 if False else 7.05,UP),90,RO,.9); put("Runner_Blue",(.55,7.3,UP),90,"floor",RO,scale=(.9,.9,1)); b = put("Barrel_Body",(1.52,6.20,UP),0,"floor",RO,scale=.72); put("Barrel_Hoops",(1.52,6.20,UP),0,b,RO,scale=.72); picture("C",-.84,9.2,UP+1.55,90,RO,.8); hang(.51,YM,5.70,RB["Smith"],.06)
# ---------------------------------------------------------------- Jon F: the best bed in the house, a beast on the wall, darts, a private bar
RO = "Room_Jon"; sleep((3.62,9.25,UP),-90,"Blanket_Wide_Red",True,RO); ns = put("Nightstand",(4.48,10.35,UP),-90,"floor",RO); candle((4.46,10.35,UP+.5605),ns); put("Rug",(3.15,7.35,UP),88,"floor",RO,scale=(.95,.95,1))
M = Mesh(170); soft(M,(.34,.34,.30),(0,-.24,.08),p=2.4,n=5,lump=.03); soft(M,(.22,.34,.17),(0,-.46,-.01),p=2.6,n=5,lump=.03); [M.rod([(s_*.13,-.20,.16),(s_*.30,-.20,.26),(s_*.44,-.28,.42),(s_*.40,-.36,.58)],[.050,.042,.028,.006],8,.7) for s_ in (-1,1)]; [M.lathe([(.016,0),(.012,-.05),(0,-.085)][::-1],6,(s_*.02+s_*.030*i,-.60+.035*i*i*.6,-.070)) for s_ in (-1,1) for i in range(3)]; M.lathe([(.05,0),(.06,.02),(.05,.16),(0,.17)],8,(0,-.02,.05),X90); mesh("Beast_Skull",M,"Bone",50); M = Mesh(171); [M.lathe([(.0,0),(.048,.004),(.040,.02),(0,.022)],10,(s_*.085,-.385,.095),R("Z",s_*22)@X90) for s_ in (-1,1)]; mesh("Beast_Skull_Eyes",M,"Coal",60); M = Mesh(172); M.plate([(-.22,.24),(-.25,.0),(-.13,-.22),(0,-.30),(.13,-.22),(.25,0),(.22,.24),(0,.30)][::-1],.05,(0,-.025,.02),bev=.012); mesh("Trophy_Plaque",M,"Oak")
def trophy(x, y, z, yaw, folder, s=1.): p = put("Trophy_Plaque",(x,y,z),yaw,"wall",folder,scale=s); q = put("Beast_Skull",(x,y,z),yaw,p,folder,scale=s); put("Beast_Skull_Eyes",(x,y,z),yaw,q,folder,scale=s)
trophy(4.73,9.25,UP+1.78,-90,RO,.9); M = Mesh(173); M.plate([(.24*math.cos(t),.24*math.sin(t)) for t in np.arange(28)*2*math.pi/28],.04,(0,-.02,0),uv=(-.24,-.24,.48,.48)); mesh("Dart_Board",M,"@Darts"); M = Mesh(174); [(M.rod([(x,-.04,z),(x*1.0+.01,-.12,z+.006)],.0035,5),M.rod([(x+.01,-.11,z+.006),(x+.012,-.15,z+.009)],[.008,.006],6)) for x, z in ((.03,.02),(-.05,.07),(.11,-.06))]; mesh("Darts",M,"Brass")
d = put("Dart_Board",(2.02,7.55,UP+1.62),90,"wall",RO); put("Darts",(2.02,7.55,UP+1.62),90,d,RO); b = put("Barrel_Body",(4.34,6.28,UP),40,"floor",RO); put("Barrel_Hoops",(4.34,6.28,UP),0,b,RO); [bottle(k_,(4.34+x,6.28+y,UP+.835),b,RO) for k_, x, y in (("C",.10,.12),("A",-.02,.15),("B",.15,0))]; mug((4.24,6.18,UP+.835),b); mug((4.40,6.12,UP+.835),b)
M = Mesh(175); [M.board((l,.06,.07),p,r_,bev=.014,wob=.002,cuts=1,tint=.7) for l, p, r_ in ((.70,(0,-.03,.78),None),(.70,(0,-.03,-.78),None),(1.62,(-.32,-.03,0),Y90),(1.62,(.32,-.03,0),Y90))]; mesh("Mirror_Frame",M,"Brass"); M = Mesh(176); M.board((.60,.02,1.52),(0,-.02,0),bev=.001,wob=0,cuts=0); mesh("Mirror_Glass",M,"@Mirror"); f = put("Mirror_Frame",(4.73,7.35,UP+1.02),-90,"wall",RO); put("Mirror_Glass",(4.73,7.35,UP+1.02),-90,f,RO); armchair((2.50,10.30,UP),-35+80,RO); chest((4.38,8.05 if False else 8.10,UP),-90,RO); hang(3.37,YM,5.70,RB["Jon"],.06); poster("C",2.02,8.55,UP+1.62,90,RO,2.2,3)
# ---------------------------------------------------------------- the Scout: moonlight, maps, a telescope
RO = "Room_Scout"; sleep((6.98,9.72,UP),0,"Blanket_Green",folder=RO); ns = put("Nightstand",(6.12,10.52,UP),0,"floor",RO); pot((6.12,10.52,UP+.5605),.5,ns); d = desk((5.18,8.30,UP),90,RO); put("Chair",(5.72,8.25,UP),-80,"floor",RO); M = Mesh(180); M.board((1.50,.02,1.12),(0,-.012,0),bev=.006,wob=0,cuts=0,tint=.2); mesh("Map_Board",M,"Oak"); mb = put("Map_Board",(4.88,8.30,UP+1.62),90,"wall",RO); put("Map",(4.88+.0225,8.30,UP+1.62),90,mb,RO,scale=(2.7,2.7,1),roll=90)
M = Mesh(181); M.lathe([(0,0),(.10,0),(.11,.015),(.03,.035),(.02,.09),(0,.09)],12); M.rod([(.145*math.cos(t),0,.24+.145*math.sin(t)) for t in np.linspace(-1.9,1.5,12)],.007,6); mesh("Globe_Stand",M,"Brass"); M = Mesh(182); M.lathe([(.138*math.sin(t),-.138*math.cos(t)) for t in np.linspace(0,math.pi,12)],16,(0,0,.24),staves=.35); mesh("Globe",M,"Blue_Cloth",60); g = put("Globe_Stand",(5.16,8.78,UP+DT),40,d,RO); put("Globe",(5.16,8.78,UP+DT),0,g,RO); put("Map",(5.20,8.18,UP+DT),96,d,RO); candle((5.08,7.80,UP+DT),d); put("Scroll",(5.34,8.52,UP+DT),70,d,RO); put("Book_Open",(5.33,7.92,UP+DT),85,d,RO)
M = Mesh(183); [M.rod([(.42*math.cos(a),.42*math.sin(a),0),(.03*math.cos(a),.03*math.sin(a),1.15)],[.018,.022],7,.4) for a in (.5,2.6,4.7)]; M.lathe([(.05,1.12),(.055,1.14),(.05,1.18),(0,1.19)],10); mesh("Telescope_Tripod",M,"Oak"); M = Mesh(184); q = R("X",62); [M.lathe(p,14,(0,0,1.28),q) for p in ([(.040,-.52),(.046,-.51),(.046,-.10),(.050,-.09),(.050,-.06),(0,-.06)],[(.055,-.08),(.058,-.07),(.058,.34),(.066,.35),(.066,.42),(0,.42)])]; M.rod([(0,0,1.17),(0,0,1.25)],.018,8); mesh("Telescope",M,"Brass",50); t = put("Telescope_Tripod",(6.42,5.45,UP),20,"floor",RO); put("Telescope",(6.42,5.45,UP),8,t,RO)
bookshelf((7.42,6.35,UP),-90,RO,.7); put("Runner_Green",(6.25,7.35,UP),90,"floor",RO); wardrobe((5.18,10.20 if False else 9.95,UP),90,RO); chest((7.05,8.25,UP),0,RO); hang(6.24,YM,5.70,RB["Scout"],.06); pegs(4.88,6.75,UP+1.72,90,(("Cloak",.11),),RO)
# ================================================================ cellar shell
flags("Cellar_Floor_Wine",X0,1.05,Y0,Y1,LOW); flags("Cellar_Floor_Pit",X0,5.0,-4.,4.15,LOW); flags("Cellar_Floor_Passage",-3.0,-1.7,4.0,Y0,LOW)
LIB.pop("SM_Cellar_Floor_Passage"); PUT.pop(); ZB, ZT = LOW-.05, -.24
stonewall("Cellar_Wall_Wine_West",(X0,Y1),(X0,Y0),ZB,ZT); stonewall("Cellar_Wall_Wine_North",(1.05,Y1),(X0,Y1),ZB,ZT); stonewall("Cellar_Wall_Wine_East",(1.05,Y0),(1.05,Y1),ZB,ZT,[(2.55,3.95,LOW,LOW+2.12)]); stonewall("Cellar_Wall_Wine_South",(X0,Y0),(1.05,Y0),ZB,ZT,[(2.0,3.3,LOW,LOW+2.16)])
stonewall("Cellar_Wall_Pit_North",(5,4),(X0,4),ZB,-.21,[(6.7,8.0,LOW,LOW+2.16)]); stonewall("Cellar_Wall_Pit_South",(X0,-4),(5,-4),ZB,-.21); stonewall("Cellar_Wall_Pit_East",(5,-4),(5,4),ZB,-.21); stonewall("Cellar_Wall_Pit_West",(X0,4),(X0,-4),ZB,-.21)
M = Mesh(200)
for s_ in (-1,1): [M.stone((.30,.44,.34),(s_*.72,0,LOW+.17+.345*i)) for i in range(6)]
for i in range(7): q = -54+18*i; M.stone((.27,.44,.28),(.78*math.sin(math.radians(q)),0,LOW+1.55+.78*math.cos(math.radians(q))),R("Y",q))
mesh("Cellar_Arch",M,"Stone"); put("Cellar_Arch",(-2.35,4.15,0),0,"floor","Cellar/Walls"); put("Cellar_Arch",(1.13,7.55,0),90,"floor","Cellar/Walls")
# ---------------------------------------------------------------- wine cellar
CE = "Cellar/Wine"; M = Mesh(201); [M.board((1.55,.16,.16),(0,y,.08),bev=.016,wob=.002,tint=.4) for y in (-.38,.38)]; [M.plate([(-.50,.14),(-.34,.14),(-.34,.16),(-.40,.36),(-.50,.36)] if s_ < 0 else [(.34,.14),(.50,.14),(.50,.36),(.40,.36),(.34,.16)],.14,(0,y,0),bev=.010) for s_ in (-1,1) for y in (-.38,.38)]; mesh("Cask_Cradle",M,"Beam")
for i, (x, y) in enumerate(((.33,5.35),(.33,9.55))): c = put("Cask_Cradle",(x,y,LOW),-90,"floor",CE); z = LOW+.14+.274*2.15; k = put("Keg_Body",(x,y,z),-90,c,CE,scale=(2.15,2.0,2.15)); put("Keg_Hoops",(x,y,z),-90,k,CE,scale=(2.15,2.0,2.15)); put("Keg_Tap",(x+.0,y,z),-90,k,CE,scale=(1.6,2.0,2.15))
M = Mesh(202); W, H = 1.5, 1.74; [M.board((H,.36,.05),(x,-.19,H/2),Y90,bev=.010,wob=.001,cuts=1,tint=.4) for x in (-W/2+.025,W/2-.025)]; M.board((W+.08,.42,.06),(0,-.19,H),bev=.014,wob=.002,tint=.6); [M.board((W-.06,.34,.03),(0,-.19,.10+.26*j),bev=.005,wob=.001) for j in range(6)]; [M.board((.24,.32,.022),(-W/2+.235*(i+1)+.045-.045,-.19,.10+.26*j+.13),Y90,bev=.004,wob=0,cuts=0,tint=.6) for i in range(5) for j in range(6)]; mesh("Wine_Rack",M,"Oak")
for x0 in (-2.75,-1.05):
    w_ = put("Wine_Rack",(x0,Y1,LOW),0,"floor",CE)
    for i in range(6):
        for j in range(6):
            if rw.random() < .72: u = -.75+.05+.1175+.232*i; k_ = rw.choice("ACCA"); r1 = {"A":.042,"C":.050}[k_]; b = put(f"Bottle_{k_}",(x0+u,Y1-.145,LOW+.10+.26*j+.015+r1),0,w_,CE+"/Bottles",roll=90); put("Cork",(x0+u,Y1-.145-BOT[k_][-1][1]+.012,LOW+.10+.26*j+.015+r1),0,b,CE+"/Bottles",roll=90)
M = Mesh(203); M.lathe([(.0,0),(.155,0),(.17,.02),(.17,.09),(.155,.11),(0,.11)],18,tint=.6); mesh("Cheese_Wheel",M,"Wax",50); SH2 = shelf("Cellar_Shelf",1.5,1.9,.42,4); cs = put("Cellar_Shelf",(-.70,Y0+.23,LOW),180,"floor",CE)
for j, z in enumerate(SH2):
    for i, u in enumerate((-.50,-.02,.47)): n_ = ("Cheese_Wheel","Jar","Cheese_Wheel","Pot_Copper")[(i+j)%4]; h = put(n_,(-.70+u,Y0+.20,LOW+z),rw.uniform(0,90),cs,CE,scale=1.25 if n_ == "Jar" else 1.); (n_ == "Cheese_Wheel" and rw.random() < .5) and put("Cheese_Wheel",(-.70+u+.01,Y0+.20,LOW+z+.1095),40,h,CE,scale=.94)
b = put("Barrel_Body",(-1.5,7.45,LOW),20,"floor",CE); put("Barrel_Hoops",(-1.5,7.45,LOW),0,b,CE); candle((-1.45,7.50,LOW+.835),b); mug((-1.62,7.36,LOW+.835),b); bottle("C",(-1.38,7.32,LOW+.835),b,CE); [put("Stool",(-1.5+.72*math.cos(a),7.45+.72*math.sin(a),LOW),math.degrees(a),"floor",CE) for a in (.9,3.6)]
for x, y in ((-4.5,5.0),(-3.42,4.72),(-4.55,6.05),(-3.45,10.42) if False else (.62,10.35)): b = put("Barrel_Body",(x,y,LOW),rw.uniform(0,90),"floor",CE); put("Barrel_Hoops",(x,y,LOW),0,b,CE)
c1 = put("Crate",(-3.50,6.1,LOW),6,"floor",CE); put("Crate",(-3.50,6.1,LOW+.545),22,c1,CE,scale=.82); put("Sack",(-3.45,6.72,LOW),60,"floor",CE); hang(-1.5,7.45,-.25,FS,.18); sconce(1.05-.0,8.75,LOW+1.95,-90); sconce(-2.35+1.15,Y0,LOW+1.95,180); sconce(-1.90,Y1,LOW+2.30,0)
# ---------------------------------------------------------------- the pit
PI = "Cellar/Pit"; M = Mesh(210); M.board((10.0,.26,.24),(0,0,0),bev=.020,wob=.006,tint=.4); mesh("Pit_Girder",M,"Beam"); M = Mesh(211); [M.stone((.46+.03*(i%2),.46+.03*((i+1)%2),.345),(0,0,.1725+.347*i)) for i in range(7)]; M.stone((.60,.60,.12),(0,0,2.49)); mesh("Pit_Pillar",M,"Stone")
for y in (-2.75,2.75):
    g = put("Pit_Girder",(0,y,-.53),0,"SM_Pit_Joist_01","Cellar/Timber")
    for x in (-3.0,3.0): p = put("Pit_Pillar",(x,y,LOW),rw.choice((0,180)),"floor","Cellar/Timber"); sconce(x,y+(-.228 if y > 0 else .228),LOW+1.90,0 if y > 0 else 180,p)
M = Mesh(212); RH = 2.05; [M.board((4.24,.212,.06),(0,-2.014+.212*i,.33),bev=.008,wob=.002) for i in range(20)]; M.board((4.10,4.10,.28),(0,0,.16),bev=.001,wob=0,cuts=0,tint=.1,clean=.4); [M.board((4.28,.05,.30),(0,s_*2.12,.155),None,bev=.012,wob=.002,tint=.35) for s_ in (-1,1)]; [M.board((4.28,.05,.30),(s_*2.12,0,.155),Z90,bev=.012,wob=.002,tint=.35) for s_ in (-1,1)]; mesh("Ring_Floor",M,"Pale"); M = Mesh(213); M.board((3.9,3.9,.012),(0,0,.366),bev=.002,wob=0,cuts=0); mesh("Ring_Canvas",M,"Sand")
M = Mesh(214); PO = [(-RH,-RH),(RH,-RH),(RH,RH),(-RH,RH),(-.62,RH),(.62,RH)]; [M.board((1.38,.11,.11),(x,y,.36+.69),Y90,bev=.016,wob=.002,cuts=0,tint=.4) for x, y in PO]; [M.lathe([(.05,0),(.065,.03),(.05,.08),(0,.095)],8,(x,y,1.735)) for x, y in PO]; mesh("Ring_Posts",M,"Oak"); M = Mesh(215)
for z in (.78,1.12,1.46):
    for a, b in ((0,1),(1,2),(2,5),(3,4),(3,0)): p, q = PO[a], PO[b]; M.rod([(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t,z-.05*math.sin(math.pi*t)) for t in np.linspace(0,1,9)],.018,7,.6)
mesh("Ring_Ropes",M,"Linen",60); M = Mesh(216); [soft(M,(.20,.20,.86),(x*.955,y*.955,1.10),R("Z",45),p=5,n=4,lump=.01) for x, y in (PO[0],PO[2])]; mesh("Ring_Pad_Red",M,"Red_Cloth",60); M = Mesh(217); [soft(M,(.20,.20,.86),(x*.955,y*.955,1.10),R("Z",45),p=5,n=4,lump=.01) for x, y in (PO[1],PO[3])]; mesh("Ring_Pad_Blue",M,"Blue_Cloth",60)
r0 = put("Ring_Floor",(0,0,LOW),0,"floor",PI); put("Ring_Canvas",(0,0,LOW),0,r0,PI); p0 = put("Ring_Posts",(0,0,LOW),0,r0,PI); [put(n_,(0,0,LOW),0,p0,PI) for n_ in ("Ring_Ropes","Ring_Pad_Red","Ring_Pad_Blue")]; M = Mesh(218); M.board((1.10,.30,.17),(0,0,.085),bev=.012,wob=.002,cuts=1); mesh("Ring_Step",M,"Oak"); put("Ring_Step",(0,2.32,LOW),0,"floor",PI)
M = Mesh(219); L_ = 3.9; [M.board((L_,.40,.06),(0,y,z),bev=.012,wob=.003) for y, z in ((-.35,.42),(.25,.86))]; [M.board((L_,.30,.05),(0,-.05,.20),bev=.010,wob=.002)]; [M.board((.42,.10,.10),(x,-.35,.213),Y90,bev=.010,wob=.001,cuts=0,tint=.4) for x in (-1.8,0,1.8)]; [M.board((.86,.10,.10),(x,.30,.433),Y90,bev=.010,wob=.001,cuts=0,tint=.4) for x in (-1.8,0,1.8)]; [M.board((.90,.08,.08),(x,0,.30),Z90,bev=.008,wob=.001,cuts=0) for x in (-1.8,0,1.8)]; mesh("Pit_Bleacher",M,"Pale"); [put("Pit_Bleacher",(s_*4.42,0,LOW),-90*s_,"floor",PI) for s_ in (-1,1)]
ch2 = put("Chandelier_Chain",(0,0,-.42-.50),0,"SM_Pit_Joist_04",PI,scale=(1,1,.475)); w2 = put("Chandelier_Wheel",(0,0,-.92),15,ch2,PI); c2 = put("Chandelier_Cups",(0,0,-.92),0,w2,PI); [candle((.80*math.cos(a),.80*math.sin(a),-.92+.058),c2,rw.uniform(.75,1.1),False,"Lights/Chandelier") for a in np.arange(8)*2*math.pi/8+.39]; LAMPS.append(dict(kind="pit",at=[0,0,-.92+.20]))
nb = put("Notice_Board",(1.9,-4,LOW+1.60),180,"wall",PI); [(put(f"Notice_{k_}",(1.9+u,-4+.0345,LOW+1.60+z),180,nb,PI,pitch=t),put("Pin",(1.9+u,-4+.036,LOW+1.60+z+.10),180,PUT[-1]["label"],PI)) for k_, u, z, t in (("B",.36,.08,4),("A",.08,.10,-3),("C",-.20,.06,5),("D",-.42,-.10,-4),("B",.14,-.20,-6))]
for x in (-2.2,2.2) if False else (-3.9,3.9): r_ = put("Banner_Rod",(x,-3.915,-.62),180,"wall",PI); put("Banner",(x,-3.915,-.62),180,r_,PI)
for x in (1.2,3.4): r_ = put("Banner_Rod",(x,3.915,-.62),0,"wall",PI); put("Banner",(x,3.915,-.62),0,r_,PI)
trophy(0,-4,LOW+1.85,180,PI,1.35); bb_ = []; [bb_.append(put("Barrel_Body",(x,-3.45,LOW),rw.uniform(0,90),"floor",PI)) or put("Barrel_Hoops",(x,-3.45,LOW),0,bb_[-1],PI) for x in (-2.55,-1.15)]; M = Mesh(220); [M.board((2.0,.24,.05),(0,-.125+.25*i,.025),bev=.010,wob=.003) for i in range(2)]; mesh("Plank_Bar",M,"Oak"); pb = put("Plank_Bar",(-1.85,-3.45,LOW+.858),0,bb_[0],PI); [mug((-1.85+u,-3.45+v_,LOW+.908),pb) for u, v_ in ((-.7,.05),(-.35,-.06),(.55,.08))]; candle((-1.75,-3.50,LOW+.908),pb); bottle("A",(-1.45,-3.52,LOW+.908),pb,PI)
bag(4.5,3.05,-.41,"SM_Pit_Joist_07",PI); M = Mesh(221); M.board((.70,.70,.07),(0,0,.035),bev=.012,wob=.002,cuts=1,tint=.35); M.board((1.25,.10,.10),(0,0,.65),Y90,bev=.012,wob=.002,cuts=0,tint=.4); M.board((1.05,.09,.09),(0,0,1.22),bev=.012,wob=.002,cuts=1,tint=.5); mesh("Dummy_Post",M,"Oak"); M = Mesh(222); soft(M,(.40,.30,.66),(0,0,1.05),p=2.8,n=6,lump=.04); soft(M,(.24,.24,.28),(0,0,1.56),p=2.4,n=6,lump=.04); mesh("Dummy_Body",M,"Sack",60); p = put("Dummy_Post",(-4.35,3.20,LOW),-40,"floor",PI); put("Dummy_Body",(-4.35,3.20,LOW),-40,p,PI); [put("Dumbbell",(x,y,LOW),a,"floor",PI) for x, y, a in ((3.72,2.45,10),(3.35,3.55,70),(3.75,3.70,100))]
M = Mesh(223); M.lathe([(.11,0),(.105,.02),(.075,.07),(.05,.10),(0,.11)],14); M.rod([(0,0,.10),(0,0,.16)],.008,6); M.lathe([(0,-.03),(.018,-.02),(.016,0),(0,.005)],8); mesh("Ring_Bell",M,"Brass",50); M = Mesh(224); M.rod([(-.055,0,.0),(-.18,0,.02),(-.18,0,-.03)],.010,6); mesh("Ring_Bell_Arm",M,"Iron"); ba = put("Ring_Bell_Arm",(RH,RH,LOW+1.62),180,p0,PI); put("Ring_Bell",(RH+.18,RH,LOW+1.62-.17),0,ba,PI)
# ---------------------------------------------------------------- the cave with the hot spring
CV = "Cellar/Cave"; CX, CY, AX, AY = 4.55, 7.55, 2.92, 3.05; q = random.Random(5); ph = [(q.uniform(0,6.28),q.uniform(.6,1.)) for _ in range(8)]; n, m = 64, 15; P = []; mask = []
ph3 = lambda a, b: sum(w_*math.sin(k*a+p_+b*j) for (p_, w_), k, j in zip(ph,(3,5,7,11,2,9,13,4),(2,5,3,7,4,8,6,9)))/8
for i in range(n):
    a = 2*math.pi*i/n; row = []; mr = []; da = abs((a-math.pi+math.pi)%(2*math.pi)-math.pi); ca, sa = math.cos(a), math.sin(a); sq = (abs(ca)**3+abs(sa)**3)**(-1/3); near = math.exp(-(da/.35)**2)
    for j in range(m):
        t = math.radians(-9+99*j/(m-1)); r_ = max(math.cos(t),0)**.45 if j < m-1 else .02; bump = ph3(a,j*.45)*.34*(1-near)*(r_ > .1)+(q.uniform(-.05,.05) if j < m-1 else 0)*(1-near); row.append((CX+(AX+bump)*sq*ca*r_,CY+(AY+bump)*sq*sa*r_,LOW-.05+2.62*math.copysign(abs(math.sin(t))**.85,t)+ph3(a+2,j)*.10*(j > 2)*(1-near)))
    P.append(row)
mask = [[(abs(P[i][j][1]-CY) < .66 and abs(P[(i+1)%n][j][1]-CY) < .66 and P[i][j][0] < CX and P[i][j+1][2] < LOW+2.02) for j in range(m-1)] for i in range(n)]; M = Mesh(230); sheet(M,P,.42,mask,True,False,.5,True,.9); mesh("Cave_Wall_Rock",M,"Rock",20); put("Cave_Wall_Rock",(0,0,0),0,"ground",CV)
PX_, PY_, RX, RY, DEEP = 5.05, 7.45, 1.65, 1.95, .62; gx, gy = np.linspace(1.05,7.95,42), np.linspace(4.1,11.0,42)
def ground(x, y): d_ = math.hypot((x-PX_)/RX,(y-PY_)/RY); k = min(max((1.12-d_)/.52,0),1); k = k*k*(3-2*k); return LOW-DEEP*k+(.022*math.sin(x*5.1+y*2.3)+.018*math.sin(y*6.7-x*3))*min(1,max(0,x-1.6))
M = Mesh(231); sheet(M,[[(x,y,ground(x,y)) for y in gy] for x in gx],.25,None,False,True,.55,False,.95); mesh("Cave_Floor_Rock",M,"Rock",35); put("Cave_Floor_Rock",(0,0,0),0,"ground",CV)
M = Mesh(232); k = 40; M.plate([(1.78*math.cos(t)*RX/1.65,2.08*math.sin(t)*RY/1.95) for t in np.arange(k)*2*math.pi/k],.012,(0,0,0),R("X",-90)); mesh("Cave_Water",M,"@Water"); put("Cave_Water",(PX_,PY_,LOW-.085),0,"SM_Cave_Floor_Rock_01",CV)
M = Mesh(233); q = random.Random(8)
for i in range(17):
    t = 2*math.pi*i/17+q.uniform(-.1,.1)
    if abs((t-math.pi+math.pi)%(2*math.pi)-math.pi) < .55: continue
    s_ = q.uniform(.24,.44); x, y = PX_+RX*1.06*math.cos(t), PY_+RY*1.05*math.sin(t); M.stone((s_*1.25,s_,s_*.75),(x,y,ground(x,y)+s_*.16),R("Z",q.uniform(0,180))@R("X",q.uniform(-12,12)),bev=.05)
mesh("Cave_Pool_Stones",M,"Rock"); ps = put("Cave_Pool_Stones",(0,0,0),0,"SM_Cave_Floor_Rock_01",CV)
M = Mesh(234)
for _ in range(15): a, r_ = q.uniform(0,6.28), q.uniform(.35,1.9); l = q.uniform(.18,.55); M.lathe([(0,-l),(.035,-l*.6),(.07,-l*.2),(.13,.12),(0,.25)],7,(CX+r_*math.cos(a),CY+r_*math.sin(a),-.80-.10*r_),smooth=False,tint=q.uniform(.3,.8))
mesh("Cave_Stalactites",M,"Rock"); put("Cave_Stalactites",(0,0,0),0,"SM_Cave_Wall_Rock_01",CV)
for x, y, s_, a in ((6.95,9.35,3.0,10),(7.05,5.75,2.5,70),(4.7,10.1,2.6,130),(3.0,5.05,2.1,200),(6.0,5.05,1.5,30)): put("Crystal",(x,y,ground(x,y)-.0),a,"SM_Cave_Floor_Rock_01",CV,scale=s_); LAMPS.append(dict(kind="cave",at=[x+(CX-x)*.16,y+(CY-y)*.16,LOW+.30*s_],size=s_/2.5))
M = Mesh(235); [M.rod([(0,0,-.03),(.01,0,.18),(.0,0,.34)],[.05,.036,.03],8),M.rod([(.17,.08,-.03),(.20,.09,.12),(.21,.09,.20)],[.032,.024,.02],8),M.rod([(-.13,.10,-.03),(-.16,.12,.10),(-.17,.12,.15)],[.028,.02,.018],8)]; mesh("Cave_Shroom_Stems",M,"Stem",70); M = Mesh(236); [M.lathe([(0,-.01),(r*.9,-.02),(r,.008),(r*.84,r*.40),(r*.45,r*.66),(0,r*.72)],14,p_) for r, p_ in ((.22,(0,0,.34)),(.13,(.21,.09,.20)),(.10,(-.17,.12,.15)))]; mesh("Cave_Shroom_Caps",M,"@Shroom",60)
for x, y, s_, a in ((2.55,9.55,1.3,0),(3.35,9.95,.9,60),(2.35,5.75,1.0,140),(6.75,6.75 if False else 9.95 if False else 4.95,1.0,80)): t = put("Cave_Shroom_Stems",(x,y,ground(x,y)),a,"SM_Cave_Floor_Rock_01",CV,scale=s_); put("Cave_Shroom_Caps",(x,y,ground(x,y)),a,t,CV,scale=s_); LAMPS.append(dict(kind="shroom",at=[x,y,LOW+.62*s_],size=1.4*s_))
M = Mesh(237); [M.board((.92,.17,.04),(0,-.70+.20*i,.075),bev=.008,wob=.003,cuts=0) for i in range(8)]; [M.board((1.60,.08,.055),(x,0,.0275),Z90,bev=.008,wob=.001) for x in (-.34,.34)]; mesh("Cave_Deck",M,"Pale"); put("Cave_Deck",(2.52,7.50,LOW+.015),90,"SM_Cave_Floor_Rock_01",CV); be = put("Bench",(2.55,8.72 if False else 8.75,LOW+.012),75,"SM_Cave_Floor_Rock_01",CV,scale=(.8,1,1)); M = Mesh(238); [M.rod([(-.13,0,.045+.088*i),(.13,0,.045+.088*i)],.045,10,t) for i, t in ((0,.5),(1,.9))]; M.rod([(-.13,.095,.045),(.13,.095,.045)],.045,10,.2); mesh("Towel_Rolls",M,"Linen",50); put("Towel_Rolls",(2.60,8.95,LOW+.477),70,be,CV); f = put("Lantern_Frame",(2.47,8.42,LOW+.477),15,be,CV,scale=1.3); put("Lantern_Glass",(2.47,8.42,LOW+.477),15,f,CV,scale=1.3); LAMPS.append(dict(kind="sconce",at=[2.47,8.42,LOW+.66]))
M = Mesh(239); M.lathe([(0,0),(.11,0),(.14,.24),(.128,.24),(.10,.02),(0,.02)],12,smooth=False,staves=.2); mesh("Bucket",M,"Pale"); M = Mesh(240); [M.lathe([(r,z-.01),(r+.006,z-.008),(r+.008,z+.008),(r+.004,z+.01)],12,smooth=False) for r, z in ((.114,.04),(.134,.20))]; M.rod([(.135*math.cos(t),0,.22+.16*math.sin(t)) for t in np.linspace(0,math.pi,9)],.006,6); mesh("Bucket_Iron",M,"Iron"); b = put("Bucket",(2.30,6.60,LOW+.012),0,"SM_Cave_Floor_Rock_01",CV); put("Bucket_Iron",(2.30,6.60,LOW+.012),30,b,CV)
def steam(name):
    me = bpy.data.meshes.new("SM_"+name); V, F, U = [], [], []
    for i in range(7): a = math.pi*i/7; c, s_ = math.cos(a)*1.5, math.sin(a)*1.7; o = ((i-3)*.22*math.sin(a),-(i-3)*.22*math.cos(a)); b = len(V); V += [(-c+o[0],-s_+o[1],0),(c+o[0],s_+o[1],0),(c+o[0],s_+o[1],1.35),(-c+o[0],-s_+o[1],1.35)]; F.append((b,b+1,b+2,b+3)); U += [(0,0),(1,0),(1,1),(0,1)]
    me.from_pydata(V,[],F); me.uv_layers.new(name="UV0").data.foreach_set("uv",np.array(U,np.float32).ravel()); LIB["SM_"+name] = (me,"@Steam")
steam("Cave_Steam"); put("Cave_Steam",(PX_,PY_,LOW-.05),0,"SM_Cave_Water_01",CV,label="FX_Steam_01")
