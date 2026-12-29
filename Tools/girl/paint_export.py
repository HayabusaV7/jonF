from build import *
rgb = lambda h: np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
def noise(x, y, s=0): return np.modf(np.abs(np.sin(np.floor(x)*127.1+np.floor(y)*311.7+s*17.3)*43758.5453))[0]
def mixc(c, col, m): return c*(1-m[...,None]) + col*m[...,None]
g2 = lambda dx, dy, a, b: np.exp(-(dx/a)**2-(dy/b)**2)
SK, SH, BL, LI = rgb("f7cdae"), rgb("e29a80"), rgb("f0957f"), rgb("a8553f")
def skin_c(X, Y):
    c = np.ones(X.shape+(3,))*SK; A = np.abs(X)
    for m, s in ((g2(A-.071,Y-1.222,.060,.0065),.8),(g2(X,Y-1.325,.0045,.050),.8),(g2(X,Y-1.135,.0035,.055),.55),(g2(A-.052,Y-1.105,.006,.055),.40),(g2(A-(.10-(1.05-Y)*.62),Y-.995,.006,.045),.45),(g2(A-.075,Y-(1.424+.10*np.maximum(A-.06,0)),.060,.0032),.65)): c = mixc(c, SH, (m > .45)*s)
    c = mixc(c, rgb("ffe6d2"), (g2(A-.075,Y-1.436,.050,.0030) > .5)*.8); c = mixc(c, rgb("ffe6d2"), (g2(A-.088,Y-1.330,.014,.012) > .5)*.75); c = mixc(c, rgb("ffe6d2"), (g2(A-.108,Y-.800,.010,.060) > .5)*.6)
    c = mixc(c, LI, (g2(X,Y-1.066,.0042,.0085) > .4)*.9); c = mixc(c, BL, g2(A-.114,Y-.535,.030,.022)*.55); c = mixc(c, BL, g2(A-.170,Y-1.42,.022,.022)*.4); c = mixc(c, BL, (g2(A-.50,Y-.95,.06,.05))*.30)
    c[(Y > 1.540+.30*A) & (A < .038)] = rgb("e6a288")                                  # chin shadow on the neck
    return c
w_, up_, lo_ = .0300, .0172, .0152
def lids(X, Y):
    """Eye-space coordinates (outward, up) and the two lid curves. Peak sits slightly inward, outer corner lifts."""
    ex = np.abs(X)-EX; ey = Y-EY-.19*ex; u = np.clip(ex/w_, -1, 1)
    top = up_*np.clip(1-np.abs((u+.10)/1.10)**2.5, 0, 1)**.80; bot = -lo_*np.clip(1-np.abs((u-.06)/1.06)**2.3, 0, 1)**.80
    return ex, ey, top, bot
MY, NY, CY = (float(hp((0,q,0))[1]) for q in (1.6090, 1.6325, 1.5810))
def face_c(X, Y):
    c = np.ones(X.shape+(3,))*SK; A = np.abs(X); sh = rgb("eeb196")
    fr = EY+.0430+.0055*np.abs(((X/.021) % 2)-1)*2-.10*A                      # shadow the bangs throw on the forehead
    c[(Y > fr)] = sh; c[(A > .078-.10*np.maximum(EY-Y, 0)) & (Y > MY)] = sh
    c = mixc(c, BL, g2(A-.0560,Y-(EY-.0290),.0150,.0050)*.38)
    c[(np.abs(X-.0010-(Y-NY)*.25) < .0011) & (np.abs(Y-NY) < .0026)] = rgb("cf7d66")                             # nose: one small stroke
    ex, ey, t, b = lids(X, Y); ins = (np.abs(ex) < w_) & (ey < t) & (ey > b); c[ins] = rgb("fdfaf8"); c[ins & (ey > t-.0060)] = rgb("c6bfdd")
    mx = X-.0008; ml = Y-MY-np.where(mx > 0, 20*mx**2, 3*mx**2); hw = .0155; q = np.clip(1-(mx/hw)**2, 0, 1)            # lips with a one-sided smirk
    c[(np.abs(mx) < hw*.80) & (ml > 0) & (ml < .0040*q**.8-.0012*np.exp(-(mx/.003)**2))] = rgb("d0564e"); c[(np.abs(mx) < hw*.74) & (ml < 0) & (ml > -.0056*q**.7)] = rgb("e27466")
    c[(np.abs(mx) < .0040) & (np.abs(ml+.0034) < .0009)] = rgb("f6b0a0"); c[(np.abs(mx) < hw) & (np.abs(ml) < .0010)] = rgb("6e2226")
    c[np.hypot(X+.0230, Y-(MY+.0065)) < .0014] = rgb("6b352c")                                                  # beauty mark
    return c
def lid_rgba(X, Y):
    c = face_c(X, Y); ex, ey, t, b = lids(X, Y); a = np.zeros(X.shape); ink = rgb("2a1018"); u = ex/w_
    a[(np.abs(ex) < w_+.004) & (((ey >= t) & (ey < t+.018)) | ((ey <= b) & (ey > b-.016)))] = 1
    th = .0042+.0044*np.clip((u+1)/2, 0, 1)**1.4                                                                 # lash line thickens outward
    lash = (u > -1.02) & (u < 1.02) & (ey >= t-.0016) & (ey < t+th)
    wing = (ex > w_*.74) & (ex < w_*1.48) & (ey > -.0005+.52*(ex-w_*.74)) & (ey < .0100+.24*(ex-w_*.74)-.22*np.maximum(ex-w_*1.02, 0))
    m = lash | wing; c[m] = ink; a[m] = 1
    m = (u > .30) & (u < .98) & (np.abs(ey-b) < .0012); c[m] = rgb("7a3a3a"); a[m] = 1                            # lower line, outer part only
    m = (u > -.55) & (u < .90) & (np.abs(ey-(t+.0116)) < .0009); c[m] = rgb("c4745f"); a[m] = 1                    # crease
    bx = (ex+.024)/.052; by = Y-EY-.0330-np.where(X > 0, .0055, 0)-.0150*np.clip(bx, 0, .72)+.0140*np.clip(bx-.72, 0, 1); m = (bx > 0) & (bx < 1) & (np.abs(by) < .0029*(1.20-bx*.85)); c[m] = rgb("a43c1c"); a[m] = 1
    return np.dstack([c, a])
def iris_rgba(X, Y):
    x, y = np.abs(X)-EX+.0008, Y-EY-.0008; rx_, ry_ = .0150, .0188; r = np.hypot(x/rx_, y/ry_); c = np.ones(X.shape+(3,))*rgb("0c3a30"); g = np.clip((y+ry_)/(2*ry_), 0, 1)
    m = r < .87; lo, md, hi = rgb("c6ff7a"), rgb("3fcf6e"), rgb("0e6b50"); col = np.where(g[...,None] < .5, lo*(1-2*g[...,None])+md*2*g[...,None], md*(2-2*g[...,None])+hi*(2*g[...,None]-1)); c = np.where(m[...,None], col, c)
    c[(np.hypot(x/.0066, (y-.0010)/.0092) < 1)] = rgb("07211c"); c[m & (np.hypot(x/.0105, (y+.0112)/.0038) < 1)] = rgb("e9ffb4")
    sx = X-np.sign(X)*EX; c[np.hypot((sx+.0062)/.0052, (y-.0072)/.0050) < 1] = 1; c[np.hypot((sx-.0068)/.0026, (y+.0076)/.0028) < 1] = rgb("f4ffe6")
    return np.dstack([c, (r < 1).astype(float)])
def top_c(X, Y):
    c = np.ones(X.shape+(3,))*rgb("2b2836"); A = np.abs(X); c = mixc(c, rgb("17151f"), (g2(A-.066,Y-1.226,.060,.010) > .4)*1.); c = mixc(c, rgb("4b4763"), (g2(A-.085,Y-1.318,.020,.014) > .5)*.9)
    x, y = X, Y-1.283; r, a = np.hypot(x, y), np.arctan2(y, x); st = r < .015+.020*np.abs(np.cos(2*a))**5+.009*np.abs(np.sin(2*a))**7; c[st] = rgb("f3e9d2"); c[st & (r < .0075)] = rgb("e2462f"); c[np.abs(Y-1.2045) < .0045] = rgb("e2662f"); return c
def cloth(b, l, d, seam=None, s=1):
    b, l, d = rgb(b), rgb(l), rgb(d)
    def f(X, Y):
        c = np.ones(X.shape+(3,))*b; m = .5+.5*np.sin(X*46+1.8*np.sin(Y*38+s)); c = mixc(c, l, (m > .80)*.55); c = mixc(c, d, (m < .16)*.55)
        if seam: c[(np.abs((Y % .064)-.032) < .0022) & (np.floor(X/.004) % 3 > 0)] = rgb(seam)
        return c
    return f
def hair_c(X, Y):
    c = np.ones(X.shape+(3,))*rgb("f0672a"); c = mixc(c, rgb("a83316"), np.clip(1-Y/.045,0,1)); z = .088+.012*np.abs(((X/.020) % 2)-1); c = mixc(c, rgb("ffc266"), (np.abs(Y-z) < .0095)*.95); c = mixc(c, rgb("ffd98f"), (np.abs(Y-z-.0165) < .0032)*.8)
    c = mixc(c, rgb("c9461d"), (noise(X/.0045, 0*Y, 3) > .74)*.8); c = mixc(c, rgb("5a1a2a"), np.clip((Y-.215)/.05,0,1)*.92); return c
flatc = lambda b, l: (lambda X, Y: np.where((noise(X/.004, Y/.004, 7) > .93)[...,None], rgb(l), rgb(b)))
BIG, TILE = (1.36, 1.92, -.68, -.02), (.128, .128, 0, 0)
fr = (float(-.115), float(EY-.150)); SPEC = {  # paint, area (w, h, x0, y0), pixel size in meters, wrap
 "Skin": (skin_c, BIG, .0040, 0), "Top": (top_c, (.48,.36,-.24,1.16), .0040, 0), "Face": (face_c, (.230,.300,*fr), .0018, 0), "Lids": (lid_rgba, (.230,.300,*fr), .0018, 0), "Iris": (iris_rgba, (.230,.300,*fr), .0018, 0),
 "Under": (cloth("e9e2ee","ffffff","c9bcd6"), TILE, .004, 1), "Shorts": (cloth("454a66","454a66","3b3f59","9aa0c0",2), TILE, .004, 1), "Vest": (cloth("6b7340","6b7340","59602f","3f4524",3), TILE, .004, 1), "Trim": (cloth("e0742c","e0742c","c96222",None,4), TILE, .004, 1),
 "Leather": (cloth("5d3a2a","5d3a2a","4e2f22",None,5), TILE, .004, 1), "Strap": (cloth("2c2733","443d50","1c1822",None,6), TILE, .004, 1), "Brass": (flatc("d9a441","ffe08a"), TILE, .004, 1), "Steel": (flatc("9fb0c4","e9f3ff"), TILE, .004, 1), "Gem": (flatc("27c9b5","c8fff4"), TILE, .004, 1), "Hair": (hair_c, (.128,.420,0,0), .0040, 1)}
def image(key):
    f, (w, h, x0, y0), px, wrap = SPEC[key]; W_, H_ = int(round(w/px)), int(round(h/px)); X, Y = np.meshgrid((np.arange(W_)+.5)/W_*w+x0, (np.arange(H_)+.5)/H_*h+y0); c = f(X, Y); a = c[...,3] if c.shape[2] == 4 else None; c = np.clip(c[...,:3],0,1)
    lum = np.maximum(c@np.array([.3,.59,.11]), .02)[...,None]; bay = np.array([[0,2],[3,1]])/4-.375; d = np.tile(bay,(H_//2+1,W_//2+1))[:H_,:W_,None]; c = np.clip(c*np.round(lum*14+d*(0 if key in ('Skin','Face','Hair') else .3))/14/lum, 0, 1)
    if key in ("Lids","Iris"): c = np.clip(f(X,Y)[...,:3],0,1)
    im = (np.dstack([c, a]) if a is not None else c); return Image.fromarray((im[::-1]*255+.5).astype(np.uint8))
# ================================================================ glb
def export(path):
    bufs = []; views = []; accs = []; off = 0
    def view(b, target=None):
        nonlocal off
        b = b + b"\0"*(-len(b) % 4); views.append({"buffer":0,"byteOffset":off,"byteLength":len(b), **({"target":target} if target else {})}); bufs.append(b); off += len(b); return len(views)-1
    def acc(a, typ, ct, target=None, mm=False):
        d = {"bufferView": view(a.tobytes(), target), "componentType": ct, "count": len(a), "type": typ}
        if mm: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(d); return len(accs)-1
    nodes = [{"name":"SK_Girl","children":[1]}, {"name":"Armature","rotation":[.7071068,0,0,.7071068],"scale":[SC]*3,"children":[2]}]; base = 2; Rarm = m_from_q([.7071068,0,0,.7071068]); ibm = []
    for n, par, pos, R in B:
        if par is None: pR, pP = Rarm, np.zeros(3)
        else: q = B[BI[par]]; pR, pP = q[3], q[2]
        nodes.append({"name": n, "translation": (pR.T@(pos-pP)/SC).tolist(), "rotation": q_from_m(pR.T@R)}); M = np.eye(4); M[:3,:3] = R*SC; M[:3,3] = pos; ibm.append(np.linalg.inv(M).T.astype(np.float32).reshape(-1))
        if par is not None: nodes[base+BI[par]].setdefault("children", []).append(len(nodes)-1)
    keys = list(SPEC); mats = []; texs = []; imgs = []; samp = [{"magFilter":9728,"minFilter":9987,"wrapS":33071,"wrapT":33071},{"magFilter":9728,"minFilter":9987,"wrapS":10497,"wrapT":10497}]
    for k in keys:
        s = io.BytesIO(); image(k).save(s, "PNG"); imgs.append({"name":"T_Girl_"+k,"mimeType":"image/png","bufferView":view(s.getvalue())}); texs.append({"source":len(imgs)-1,"sampler":SPEC[k][3]})
        m = {"name":"M_Girl_"+k,"pbrMetallicRoughness":{"baseColorTexture":{"index":len(texs)-1},"metallicFactor":0,"roughnessFactor":.8}}
        if k in ("Lids","Iris"): m["alphaMode"] = "MASK"; m["alphaCutoff"] = .5
        mats.append(m)
    mats.append({"name":"M_Outline","pbrMetallicRoughness":{"baseColorFactor":[.012,.006,.014,1],"metallicFactor":0,"roughnessFactor":1}}); meshes = []; tot = 0
    for name, v, t, n, uv, W, tex, ol in PARTS:
        _, (w, h, x0, y0), _, _ = SPEC[tex]; uvs = np.stack([(uv[:,0]-x0)/w, 1-(uv[:,1]-y0)/h], 1).astype(np.float32); idx = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, idx, 1); ww /= np.maximum(ww.sum(1, keepdims=True), 1e-9)
        J_ = acc(idx.astype(np.uint16), "VEC4", 5123, 34962); W4 = acc(ww.astype(np.float32), "VEC4", 5126, 34962); it = np.uint32
        def prim(vv, nn, tt, mat): return {"attributes":{"POSITION":acc(vv.astype(np.float32),"VEC3",5126,34962,True),"NORMAL":acc(nn.astype(np.float32),"VEC3",5126,34962),"TEXCOORD_0":uvi,"JOINTS_0":J_,"WEIGHTS_0":W4},"indices":acc(tt.astype(it).reshape(-1),"SCALAR",5125,34963),"material":mat}
        uvi = acc(uvs, "VEC2", 5126, 34962); out = [(name, prim(v, n, t, keys.index(tex)))]; tot += len(t)
        if ol:
            key = np.round(v*20000).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(-1); sn = np.zeros((inv.max()+1, 3)); np.add.at(sn, inv, n); sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-9); out.append((name+"_Outline", prim(v+sn[inv]*ol, n, t[:, ::-1], len(mats)-1)))
        for nm, p in out: meshes.append({"name":nm,"primitives":[p]}); nodes.append({"name":nm,"mesh":len(meshes)-1,"skin":0}); nodes[0]["children"].append(len(nodes)-1)
    ib = acc(np.array(ibm), "MAT4", 5126); accs[ib]["count"] = len(B)
    g = {"asset":{"version":"2.0","generator":"Jon F build_girl"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":nodes,"meshes":meshes,"materials":mats,"textures":texs,"images":imgs,"samplers":samp,"skins":[{"name":"SK_Girl","joints":[base+i for i in range(len(B))],"skeleton":base,"inverseBindMatrices":ib}],"accessors":accs,"bufferViews":views,"buffers":[{"byteLength":off}]}
    js = json.dumps(g, separators=(",",":")).encode(); js += b" "*(-len(js)%4); bb = b"".join(bufs); open(path,"wb").write(struct.pack("<III",0x46546C67,2,12+8+len(js)+8+len(bb))+struct.pack("<II",len(js),0x4E4F534A)+js+struct.pack("<II",len(bb),0x004E4942)+bb); print(path, len(js)+len(bb), "bytes", tot, "tris", len(PARTS), "parts", len(B), "bones")
if __name__ == "__main__":
    export("SK_Girl.glb"); os_ = [image(k).save(f"tex_{k}.png") for k in ("Face","Lids","Iris","Skin")]
