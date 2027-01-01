"""Painted textures for the world, drawn from noise so they repeat without a seam. Gray ones hold the tone of the paint in red and the roughness in green, the material adds the colors.
python textures.py <folder>"""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out,exist_ok=True); rng = np.random.default_rng(7)
def blur(a, sx, sy):
    h, w = a.shape; fy, fx = np.fft.fftfreq(h)[:,None], np.fft.rfftfreq(w)[None]; return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2)),s=a.shape)
def noise(n, sx, sy): a = blur(rng.standard_normal((n,n)),sx,sy); return (a-a.mean())/a.std()
def norm(a, lo=1, hi=99): p, q = np.percentile(a,(lo,hi)); return np.clip((a-p)/(q-p),0,1)
def bands(a, n, soft=.35):
    """Paint comes in steps, not in a smooth run."""
    x = a*n; f = np.floor(x); t = x-f; t = np.clip((t-.5)/soft+.5,0,1); return (f+t)/n
def warp(a, dx, dy): n = len(a); y, x = np.mgrid[:n,:n]; return a[(y+dy).astype(int)%n,(x+dx).astype(int)%n]
def save(name, tone, rough, height, depth):
    n = len(tone); Image.fromarray((np.stack([tone,rough,np.zeros_like(tone)],2)*255).clip(0,255).astype(np.uint8)).save(f"{out}/T_World_{name}.png")
    gx = (np.roll(height,-1,1)-np.roll(height,1,1))*depth*n/1024; gy = (np.roll(height,-1,0)-np.roll(height,1,0))*depth*n/1024; N = np.stack([-gx,-gy,np.ones_like(gx)],2); N /= np.linalg.norm(N,axis=2,keepdims=True); Image.fromarray(((N*.5+.5)*255).astype(np.uint8)).save(f"{out}/T_World_{name}_N.png")
n = 1024
# wood: long strokes, a few darker veins and knots
g = noise(n,190,5)*.9+noise(n,90,2.2)*.55+noise(n,30,1.1)*.22; dy = np.zeros((n,n)); y, x = np.mgrid[:n,:n]; knot = np.zeros((n,n))
for _ in range(5):
    cx, cy, r = rng.uniform(0,n), rng.uniform(0,n), rng.uniform(13,24); ax, ay = (x-cx+n/2)%n-n/2, (y-cy+n/2)%n-n/2; q = np.sqrt((ax/3.2)**2+ay**2); dy += np.sign(ay)*np.exp(-(q/(r*1.8))**2)*r*1.1; knot = np.maximum(knot,np.exp(-(q/(r*.55))**2)); 
g = warp(g,0,dy); vein = norm(noise(n,150,1.3),0,100); vein = np.clip((vein-.70)/.12,0,1); vein = warp(vein,0,dy); t = bands(norm(g),5,.5); t = np.clip(t*.80+.16-vein*.30-knot*.45,0,1); save("Wood",t,np.clip(.62+.25*(1-t)+noise(n,20,20)*.03,0,1),blur(t,1.2,1.2),2.2)
# stone: broad dabs with chips and pits
g = noise(n,46,46)*.8+noise(n,18,15)*.6+noise(n,6,6)*.28; pit = np.clip((norm(noise(n,4.5,4.5),0,100)-.74)/.08,0,1); t = np.clip(bands(norm(g),5,.45)*.72+.22-pit*.28,0,1); save("Stone",t,np.clip(.80+.12*(1-t),0,1),blur(t,1.6,1.6),3.2)
# plaster: wide trowel strokes
g = noise(n,120,60)*.8+warp(noise(n,60,14),0,noise(n,90,90)*22)*.7+noise(n,9,5)*.18; crack = np.abs(noise(n,40,40)+noise(n,12,12)*.35); crack = np.clip(1-crack/.018,0,1)*np.clip(noise(n,130,130)-.55,0,1)*1.2; t = np.clip(bands(norm(g),6,.6)*.5+.46-np.clip(blur(crack,1,1),0,1)*.45,0,1); save("Plaster",t,np.clip(.86+.08*(1-t),0,1),blur(t,2,2),2.4)
# metal: hammered, with bright scratches
g = noise(n,26,26)*.8+noise(n,10,10)*.4; sc = np.clip((norm(noise(n,60,.8),0,100)-.80)/.06,0,1); t = np.clip(bands(norm(g),4,.5)*.55+.30+sc*.22,0,1); save("Metal",t,np.clip(.34+.30*(1-t),0,1),blur(norm(g),2,2),2.0)
# cloth: a plain weave with folds of paint
wv = (np.sin(x*2*np.pi/8)*np.sin(y*2*np.pi/8)+1)/2; g = noise(n,50,90)*.7+noise(n,20,30)*.4; t = np.clip(bands(norm(g),5,.6)*.55+.34+(wv-.5)*.10,0,1); save("Cloth",t,np.clip(.88+.06*(1-t),0,1),wv*.35+blur(t,1,1)*.5,1.4)
# ---------------------------------------------------------------- pictures with their own colors
H = lambda h: tuple(int(h[i:i+2],16) for i in (0,2,4)); SS = 3
def canvas(w, h, c): return Image.new("RGB",(w*SS,h*SS),H(c))
def grain(im, amt=.10, fabric=True):
    a = np.asarray(im.resize((im.width//SS,im.height//SS),Image.LANCZOS)).astype(float); h, w = a.shape[:2]; m = max(h,w); q = noise(m,14,14)[:h,:w]*.5+noise(m,40,40)[:h,:w]*.7; yy, xx = np.mgrid[:h,:w]; q = np.round(q*3)/3+(((xx+yy)%4 < 2)*.5-.25 if fabric else 0); return Image.fromarray((a*(1+amt*q[...,None])).clip(0,255).astype(np.uint8))
def moons(d, cx, cy, r, big, small, hole):
    """The sign of the house: a big moon with a bite out of it and a small full one."""
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=H(big)); d.ellipse((cx-r*.45,cy-r*1.0,cx+r*1.35,cy+r*.72),fill=H(hole)); q = r*.36; d.ellipse((cx+r*.38-q,cy-r*.28-q,cx+r*.38+q,cy-r*.28+q),fill=H(small))
W, Q = 768*SS, 512*SS; im = canvas(768,512,"7c2f34"); d = ImageDraw.Draw(im); L = lambda i, c, w: d.rectangle((i*SS,i*SS,W-i*SS,Q-i*SS),outline=H(c),width=w*SS); L(14,"e0a24a",10); L(34,"2f4a5c",22); L(66,"e0a24a",5)
for k in range(24): xx = (48+k*30)*SS; [d.polygon([(xx-9*SS,yy),(xx,yy-8*SS),(xx+9*SS,yy),(xx,yy+8*SS)],fill=H("efd9a8")) for yy in (45*SS,Q-45*SS)]
for sx in (0,1):
    for k in range(4): cx = (150 if sx == 0 else 618)*SS; cy = (128+k*85)*SS; d.polygon([(cx,cy-34*SS),(cx+30*SS,cy),(cx,cy+34*SS),(cx-30*SS,cy)],fill=H("c4553d")); d.polygon([(cx,cy-18*SS),(cx+15*SS,cy),(cx,cy+18*SS),(cx-15*SS,cy)],fill=H("efc46a"))
d.ellipse((W/2-128*SS,Q/2-128*SS,W/2+128*SS,Q/2+128*SS),fill=H("2f4a5c"),outline=H("e0a24a"),width=8*SS); moons(d,W/2-14*SS,Q/2,84*SS,"efd9a8","6fc7bd","2f4a5c"); grain(im,.09).save(f"{out}/T_World_Rug.png")
im = canvas(256,512,"27566b"); d = ImageDraw.Draw(im); w, h = im.size; d.rectangle((14*SS,-9,w-14*SS,h+9),outline=H("e0a24a"),width=7*SS); moons(d,w/2-8*SS,h*.36,70*SS,"f2ddb0","f08a4a","27566b"); [d.polygon([(w/2-60*SS,(300+k*44)*SS),(w/2,(330+k*44)*SS),(w/2+60*SS,(300+k*44)*SS),(w/2+60*SS,(314+k*44)*SS),(w/2,(344+k*44)*SS),(w/2-60*SS,(314+k*44)*SS)],fill=H(c)) for k, c in enumerate(("e0a24a","c4553d","e0a24a"))]; grain(im,.09).save(f"{out}/T_World_Banner.png")
im = canvas(768,320,"5b3a2c"); d = ImageDraw.Draw(im); w, h = im.size; [d.line((0,yy*SS,w,yy*SS),fill=H("452a21"),width=4*SS) for yy in (82,160,240)]; d.rounded_rectangle((16*SS,16*SS,w-16*SS,h-16*SS),26*SS,outline=H("e0a24a"),width=9*SS); moons(d,w*.30,h/2,104*SS,"f4deb0","74d4c8","5b3a2c")
mx, my = w*.68, h*.54; u = SS; d.ellipse((mx+52*u,my-56*u,mx+136*u,my+50*u),outline=H("f4deb0"),width=17*u); d.rounded_rectangle((mx-78*u,my-86*u,mx+78*u,my+92*u),14*u,fill=H("d98a3c")); [d.rectangle((mx-78*u,my+b*u,mx+78*u,my+(b+11)*u),fill=H("f4deb0")) for b in (-44,56)]; [d.ellipse((mx+(a-34)*u,my-(118+c)*u,mx+(a+34)*u,my-(56+c)*u),fill=H("fff6de")) for a, c in ((-54,0),(0,12),(54,0))]; grain(im,.07,False).save(f"{out}/T_World_Sign.png")
im = canvas(512,384,"e6cf9e"); d = ImageDraw.Draw(im); w, h = im.size; P = lambda L: [(a*SS,b*SS) for a, b in L]; d.rectangle((10*SS,10*SS,w-10*SS,h-10*SS),outline=H("8a5a3a"),width=5*SS); d.polygon(P([(60,250),(110,150),(210,110),(320,140),(420,100),(460,190),(410,300),(290,320),(180,300)]),fill=H("b9c48c"),outline=H("6b5a3a")); [d.polygon(P([(a-22,b+20),(a,b-22),(a+22,b+20)]),fill=H("9a7a58"),outline=H("5a4030")) for a, b in ((180,190),(215,175),(250,200),(360,180))]; d.line(P([(110,240),(170,250),(230,240),(290,262),(350,240),(400,215)]),fill=H("c4452f"),width=5*SS); d.line(P([(388,203),(412,227)]),fill=H("c4452f"),width=7*SS); d.line(P([(412,203),(388,227)]),fill=H("c4452f"),width=7*SS); d.line(P([(60,60),(60,110)]),fill=H("5a4030"),width=4*SS); d.polygon(P([(50,66),(60,40),(70,66)]),fill=H("c4452f")); d.line(P([(300,150),(280,200),(310,250),(290,318)]),fill=H("5f9aa8"),width=8*SS); grain(im,.06,False).save(f"{out}/T_World_Map.png")
im = canvas(512,512,"e9d8ae"); d = ImageDraw.Draw(im); C = 256*SS
for i in range(4):
    ox, oy = (i%2)*C, (i//2)*C; d.rectangle((ox,oy,ox+C,oy+C),fill=H(("ecdcb4","dcc592","e6d3a6","d9bd88")[i])); d.rectangle((ox+8*SS,oy+8*SS,ox+C-8*SS,oy+C-8*SS),outline=H("a5794c"),width=3*SS)
    if i == 0: d.ellipse((ox+78*SS,oy+40*SS,ox+178*SS,oy+140*SS),fill=H("7fae8a"),outline=H("3a3a34"),width=5*SS); [d.ellipse((ox+a*SS,oy+78*SS,ox+(a+20)*SS,oy+100*SS),fill=H("2a2226")) for a in (100,136)]; d.arc((ox+104*SS,oy+92*SS,ox+152*SS,oy+126*SS),0,180,fill=H("2a2226"),width=5*SS)
    if i == 1: d.polygon([(ox+a*SS,oy+b*SS) for a, b in ((128,36),(196,64),(186,126),(128,160),(70,126),(60,64))],fill=H("b5503a"),outline=H("5a2a22")); d.ellipse((ox+100*SS,oy+66*SS,ox+156*SS,oy+122*SS),fill=H("efd9a8"))
    if i == 2: d.line([(ox+a*SS,oy+b*SS) for a, b in ((60,140),(100,80),(140,116),(196,46))],fill=H("3f6f86"),width=9*SS); d.ellipse((ox+180*SS,oy+30*SS,ox+212*SS,oy+62*SS),fill=H("c4452f"))
    if i == 3: [d.ellipse((ox+(128+44*np.cos(a)-24)*SS,oy+(94+44*np.sin(a)-24)*SS,ox+(128+44*np.cos(a)+24)*SS,oy+(94+44*np.sin(a)+24)*SS),fill=H("8a5aa0")) for a in np.arange(5)*2*np.pi/5]; d.ellipse((ox+104*SS,oy+70*SS,ox+152*SS,oy+118*SS),fill=H("efc46a"))
    for k in range(3 if i else 2): yy = oy+(178+k*20)*SS; d.line((ox+44*SS,yy,ox+(212-k*34)*SS,yy),fill=H("6b4a38"),width=6*SS)
grain(im,.05,False).save(f"{out}/T_World_Notes.png")
# the round window: two moons over hills, in colored glass with dark leading
S_ = 512; im = canvas(S_,S_,"2b4a86"); d = ImageDraw.Draw(im); c = S_*SS/2; [d.pieslice((-c*.2,-c*.2,2.2*c,2.2*c),a,a+30,fill=H(("35599c","2b4a86","3d6bb0")[k%3])) for k, a in enumerate(range(0,360,30))]; d.ellipse((c-150*SS,c-190*SS,c+90*SS,c+50*SS),fill=H("ffe2a0")); d.ellipse((c+58*SS,c-96*SS,c+158*SS,c+4*SS),fill=H("7fe6d6"))
d.polygon([(a*SS,b*SS) for a, b in ((0,380),(110,300),(210,350),(320,290),(430,350),(512,310),(512,512),(0,512))],fill=H("1f7a78")); d.polygon([(a*SS,b*SS) for a, b in ((0,440),(150,390),(290,430),(420,385),(512,420),(512,512),(0,512))],fill=H("c4553d")); lead = lambda q, w=9: d.line([(a*SS,b*SS) for a, b in q],fill=H("0d0a12"),width=w*SS); lead(((0,380),(110,300),(210,350),(320,290),(430,350),(512,310))); lead(((0,440),(150,390),(290,430),(420,385),(512,420))); d.ellipse((c-150*SS,c-190*SS,c+90*SS,c+50*SS),outline=H("0d0a12"),width=9*SS); d.ellipse((c+58*SS,c-96*SS,c+158*SS,c+4*SS),outline=H("0d0a12"),width=9*SS); lead(((0,120),(110,170))); lead(((226,0),(226,64))); lead(((512,90),(400,175))); lead(((110,300),(128,232))); lead(((320,290),(350,264))); lead(((190,430),(180,512))); lead(((360,405),(370,512))); grain(im,.10,False).save(f"{out}/T_World_Moon_Glass.png")
# four paintings on one sheet: the two moons over the bay, a mug with fruit, a mountain road, a proud horned beast. And a dart board
im = canvas(1024,768,"27304a"); d = ImageDraw.Draw(im); CW, CH = 512*SS, 384*SS; O = lambda i: ((i%2)*CW,(i//2)*CH)
def tile(i, bg): x, y = O(i); d.rectangle((x,y,x+CW,y+CH),fill=H(bg)); return (lambda L, c: d.polygon([(x+a*SS,y+b*SS) for a, b in L],fill=H(c))), (lambda a, b, r, c, q=1.: d.ellipse((x+(a-r)*SS,y+(b-r*q)*SS,x+(a+r)*SS,y+(b+r*q)*SS),fill=H(c)))
p_, e_ = tile(0,"2c3f70"); p_([(0,0),(512,0),(512,90),(0,150)],"233058"); e_(340,110,54,"f4deb0"); e_(418,82,18,"7fe0d4"); p_([(0,230),(120,170),(230,225),(360,180),(512,235),(512,384),(0,384)],"35607a"); p_([(0,262),(512,262),(512,384),(0,384)],"2a5068"); [p_([(300+k*6,274+k*20),(384-k*4,274+k*20),(376-k*6,281+k*20),(310+k*8,281+k*20)],"f0d8a0") for k in range(5)]; p_([(0,320),(150,290),(240,384),(0,384)],"1a2a3a")
p_, e_ = tile(1,"5a3a34"); p_([(0,250),(512,230),(512,384),(0,384)],"8a5a3a"); p_([(150,120),(270,120),(262,290),(158,290)],"c98a3a"); p_([(146,150),(274,150),(273,166),(147,166)],"f0d08a"); [e_(a,110,30,"fff2d6") for a in (172,210,248)]; e_(340,262,40,"b5403a"); e_(402,272,32,"d98a3c"); e_(372,290,26,"6f9a4a"); p_([(330,222),(344,200),(352,224)],"4a6a3a")
p_, e_ = tile(2,"d89a5a"); e_(140,110,40,"ffe8b0"); p_([(0,240),(110,110),(190,200),(290,70),(400,210),(512,130),(512,384),(0,384)],"7a5a78"); p_([(290,70),(320,106),(300,120),(280,104),(262,112)],"fff0dc"); p_([(0,300),(180,220),(360,290),(512,240),(512,384),(0,384)],"3f5a58"); p_([(230,384),(262,300),(240,262),(262,262),(300,300),(310,384)],"e6c48a")
p_, e_ = tile(3,"3a5a4a"); e_(256,420,190,"6a3a34"); e_(256,210,84,"a8745a",1.15); p_([(186,160),(120,110),(112,40),(146,96),(214,132)],"e8d8b0"); p_([(326,160),(392,110),(400,40),(366,96),(298,132)],"e8d8b0"); e_(256,262,46,"c89a7a",.8); [e_(a,196,13,"ffd870") for a in (222,290)]; [e_(a,197,6,"1a1214",1.6) for a in (222,290)]; [e_(a,262,7,"5a3028") for a in (240,272)]; p_([(196,330),(316,330),(330,384),(182,384)],"e0a24a")
grain(im,.10).save(f"{out}/T_World_Paintings.png")
im = canvas(512,512,"2a1e1c"); d = ImageDraw.Draw(im); c = 256*SS
for r0, c0, c1 in ((226,"c4452f","2f6f5a"),(210,"f0dcb0","241a1a"),(138,"c4452f","2f6f5a"),(122,"f0dcb0","241a1a")): [d.pieslice((c-r0*SS,c-r0*SS,c+r0*SS,c+r0*SS),k*18-9,k*18+9,fill=H(c0 if k%2 else c1)) for k in range(20)]
d.ellipse((c-26*SS,c-26*SS,c+26*SS,c+26*SS),fill=H("2f6f5a")); d.ellipse((c-12*SS,c-12*SS,c+12*SS,c+12*SS),fill=H("c4452f")); grain(im,.07,False).save(f"{out}/T_World_Darts.png")
print(sorted(os.listdir(out)))
