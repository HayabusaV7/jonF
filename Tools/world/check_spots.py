"""Can people get to the places in tavern_spots.json, and do they fit there? Same rules as JfMind.cpp: a 17 cm wide walker, and points in the open to go around furniture.
python check_spots.py <Tavern.blend> [map.png]       needs bpy, numpy, Pillow"""
import bpy, sys, os, json, math, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","unreal","tavern_spots.json"))); S = .02; X0, Y0 = -5.5, -4.5; N = (int(9/S),int(11/S)); G = np.zeros(N,bool); dg = bpy.context.evaluated_depsgraph_get(); rng = np.random.default_rng(0)
for o in bpy.context.scene.objects:
    if o.type != "MESH" or any(k in o.name for k in ("Floor","Rug","Flame","SK_","Sky","Ground","Fx","FX_")): continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles()
    if not m.loop_triangles: continue
    v = np.array([o.matrix_world@q.co for q in m.vertices]); t = np.array([q.vertices[:] for q in m.loop_triangles]); a, b, c = v[t[:,0]], v[t[:,1]], v[t[:,2]]; n = np.maximum(2,np.ceil(np.linalg.norm(np.cross(b-a,c-a),axis=1)/2/(S*S)*3).astype(int)); k = np.repeat(np.arange(len(t)),np.minimum(n,40000)); r = rng.random((len(k),2)); f = r.sum(1) > 1; r[f] = 1-r[f]; p = a[k]+(b-a)[k]*r[:,:1]+(c-a)[k]*r[:,1:]; p = p[(p[:,2] > .17)&(p[:,2] < 1.75)]
    i = ((p[:,1]-Y0)/S).astype(int); j = ((p[:,0]-X0)/S).astype(int); ok = (i >= 0)&(i < N[0])&(j >= 0)&(j < N[1]); G[i[ok],j[ok]] = True
yy, xx = np.nonzero(G); from scipy.ndimage import distance_transform_edt as edt; D = edt(~G)*S; far = lambda x, y: D[min(max(int((y-Y0)/S),0),N[0]-1),min(max(int((x-X0)/S),0),N[1]-1)]
clear = lambda a, b, r: all(far(*(np.array(a)+(np.array(b)-a)*u)) > r for u in np.linspace(0,1,max(2,int(math.dist(a,b)/.03))))
START = [(2.15,.35),(.98,2.45),(1.02,-2.72),(-1.20,.72),(-2.00,-3.10)]; pts = []; r = np.random.default_rng(7); known = np.array([(s[0],s[1]) for s in J["spots"]]+START); lo, hi = known.min(0)-.6, known.max(0)+.6
for _ in range(400):
    p = lo+(hi-lo)*r.random(2)
    if len(pts) < 40 and far(*p) > .30 and all(math.dist(p,q) > .7 for q in pts): pts.append(tuple(p))
seen = {i for i, p in enumerate(pts) if any(math.dist(p,s) < 4.2 and clear(s,p,.17) for s in START[:1])}; todo = list(seen)
while todo:
    i = todo.pop()
    for k, q in enumerate(pts):
        if k not in seen and math.dist(pts[i],q) < 4.2 and clear(pts[i],q,.20): seen.add(k); todo.append(k)
print(len(pts),"open points,",len(seen),"reached from the Brawler"); bad = 0; out = []
for n, (x, y, yaw, do) in enumerate(J["spots"]):
    seat = .37*1.0 if "SitStool" in do else 0; a = math.radians(yaw); p = (x+seat*math.cos(a),y+seat*math.sin(a)); big = (x+seat*1.163*math.cos(a),y+seat*1.163*math.sin(a)); f = min(far(*p),far(*big)) if seat else far(*p); way = any(math.dist(p,pts[i]) < 4.2 and clear(pts[i],p,.17) for i in seen); need = .80 if any(k in do for k in ("SitCross","SitKnee","Kneel")) else 1.1 if "CheckFloor" in do else .17; ok = f > .17 and way; bad += not ok; out.append((p,yaw,ok)); print(n+1,do.split(",")[0],"free %.2f m" % f,"reached" if way else "NOT REACHED","" if f > need else "(tight for the floor: needs %.2f)" % need)
print("start places free:",[round(float(far(*s)),2) for s in START]); print(bad,"bad")
if len(sys.argv) > 2:
    from PIL import Image, ImageDraw
    I = Image.fromarray(np.where(G,60,np.where(D > .17,235,180)).astype(np.uint8)[::-1]).convert("RGB"); d = ImageDraw.Draw(I); q = lambda p: ((p[0]-X0)/S,N[0]-(p[1]-Y0)/S)
    for i, p in enumerate(pts): u = q(p); d.ellipse((u[0]-3,u[1]-3,u[0]+3,u[1]+3),fill=(90,140,220) if i in seen else (200,90,200))
    for i, (p, yaw, ok) in enumerate(out): u = q(p); a = math.radians(yaw); d.line((*u,u[0]+22*math.cos(a),u[1]-22*math.sin(a)),fill=(20,20,20),width=2); d.ellipse((u[0]-8,u[1]-8,u[0]+8,u[1]+8),outline=(20,160,60) if ok else (220,40,40),width=3); d.text((u[0]+9,u[1]-12),str(i+1),fill=(0,0,0))
    for p in START: u = q(p); d.rectangle((u[0]-5,u[1]-5,u[0]+5,u[1]+5),fill=(240,140,40))
    I.save(sys.argv[2])
