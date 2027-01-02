"""Writes hair_lines.json next to this file: the outline of the whole hair per height, and one line per lock. python trace_hair.py
Measured on references/hair.webp, hair_locks.webp and reference.webp. The crown, the bangs and the order of the layers come from the hair sheet and its lock map. Below the chin her hair is longer on the design sheet, and the design sheet wins: everything lower than 1.58 is stretched by LONG.
back(px, py) and front(px, py) turn a pixel of the 2560 wide hair sheet into (degrees, height)."""
import json, numpy as np; from pathlib import Path
HERE = Path(__file__).resolve().parent; S = .235/285; TOPH = 1.847; LONG = 1.43
#      height, half width, back, front, place of the widest line. Mean of the hair sheet and the design sheet, which differ by about 1 cm beside her head
ROW = [(1.8470,0.0040,-0.0460,-0.0380,-0.0420),(1.8440,0.0260,-0.0640,-0.0160,-0.0400),(1.8300,0.0540,-0.0960,0.0380,-0.0320),(1.8150,0.0707,-0.1150,0.0665,-0.0280),(1.8000,0.0815,-0.1270,0.0840,-0.0260),(1.7850,0.0895,-0.1367,0.0950,-0.0250),(1.7700,0.0965,-0.1445,0.1020,-0.0240),(1.7550,0.1025,-0.1503,0.1070,-0.0240),(1.7400,0.1090,-0.1548,0.1090,-0.0240),(1.7250,0.1147,-0.1573,0.1085,-0.0240),(1.7100,0.1183,-0.1588,0.1050,-0.0240),(1.6950,0.1203,-0.1610,0.0986,-0.0250),(1.6800,0.1202,-0.1630,0.0915,-0.0270),(1.6650,0.1201,-0.1660,0.0844,-0.0300),(1.6500,0.1220,-0.1700,0.0790,-0.0340),(1.6350,0.1275,-0.1740,0.0740,-0.0390),(1.6200,0.1350,-0.1790,0.0700,-0.0440),(1.6000,0.1460,-0.1880,0.0620,-0.0540),(1.5800,0.1580,-0.1990,0.0500,-0.0660),(1.5600,0.1620,-0.2110,0.0350,-0.0780),(1.5400,0.1690,-0.2220,0.0150,-0.0880),(1.5200,0.1750,-0.2310,-0.0100,-0.0960),(1.5000,0.1810,-0.2390,-0.0300,-0.1020),(1.4700,0.1890,-0.2480,-0.0450,-0.1080),(1.4400,0.1950,-0.2550,-0.0550,-0.1120),(1.4000,0.2000,-0.2600,-0.0600,-0.1150),(1.3500,0.2020,-0.2620,-0.0650,-0.1160),(1.3000,0.2020,-0.2620,-0.0650,-0.1160),(1.1500,0.2020,-0.2620,-0.0650,-0.1160)]
P = np.array(sorted(ROW)); ROUND = (2.35,2.05)
dims = lambda h: [np.interp(h,P[:,0],P[:,i]) for i in range(1,5)]
low = lambda h: h if h > 1.58 else 1.58-(1.58-h)*LONG
H = lambda py, top: low(TOPH-(py-top)*S)
def az(x, h, back=True): w, b, f, c = dims(h); e = ROUND[1] if back else ROUND[0]; a = np.degrees(np.arcsin(min(abs(x)/w,1.)**(e/2))); return float(np.sign(x or 1)*(180-a if back else a))
def back(px, py, out=0.): h = H(py,711); a = az((365-px)*S,h); return [a if a > 0 else a+360,h,out]
def front(px, py, out=0.): h = H(py,28); return [az((px-377)*S,h,False),h,out]
OUT = []
def lock(name, color, at, hw, tex="Hair", **k): OUT.append(dict(name=name,color=color,tex=tex,at=[[round(float(c),4) for c in p] for p in at],hw=hw,**k))
def free(name, color, xyz, hw, tex="Hair", **k): OUT.append(dict(name=name,color=color,tex=tex,xyz=[[round(float(c),4) for c in p] for p in xyz],hw=hw,**k))
def both(name, color, at, *a, **k):                         # her left one, and its mirror with small changes, so the two sides are not copies
    lock(name.replace("?","L"),color,at,*a,**k); d = (1.5,-.006,0) if len(OUT)%2 else (-2.,.007,0); lock(name.replace("?","R"),color,[[360-q[0]+d[0] if q[0] > 20 else -q[0],q[1]+(d[1] if i == len(at)-1 else 0),q[2]] for i, q in enumerate(at)],*a,**k)
TOP = 1.8462                                               # the whorl
# ---------------------------------------------------------------- low layer: long, curved like flames, orange tips
LOW = dict(tex="HairLow",peak=.56,start=.60,taper=1.45,t=.0125,deep=.010)
F = lambda a=0.: [1.500+a,1.425+a,1.335+a]
def flame(c, h0, h1, h2, ht, o, lift, sway):
    """A long lock with an S in it: out a little, back toward the middle, then the tip swings outward again."""
    g = np.clip((180-c)/25,-1,1); g = g if abs(g) > .3 else .6*(1 if int(c)%2 else -1); q = sway*g; e = lambda a, h: min(max(a,118),242) if h > 1.615 else a; return [[e(c,h0),h0,o-.006],[e(c-.2*q,(h0+h1)/2),(h0+h1)/2,o-.003],[c-.55*q,h1,o+.001],[c+.35*q,h2,o+.003],[c+.45*q,h2*.45+ht*.55-.006,o+.005],[c-1.1*q,ht,o+lift]]
for i, (c, h2, ht, hw) in enumerate(((103,1.430,1.312,.0270),(118,1.390,1.258,.0310),(134,1.365,1.228,.0320),(149,1.345,1.198,.0330),(164,1.335,1.176,.0340),(178,1.330,1.188,.0340),(194,1.338,1.180,.0340),(209,1.350,1.212,.0330),(224,1.370,1.244,.0320),(240,1.395,1.276,.0300),(256,1.430,1.320,.0265))):
    o = -.030 if i%2 else -.021; lock("Back_Low",("ff9a10","2f7bff","ff2a2a","e020c0","ff8a10","6a50ff","b8e010","ff2050","20c0a0","ffb020","ff60a0")[i],flame(c,1.690,1.505,h2,ht,o,.032,10+3*(i%3)),hw,fire=F(.014*((i*7)%5-2)/2),tilt=.004*(1 if i%2 else -1),**LOW)
# ---------------------------------------------------------------- middle layer: eight broad locks with magenta ends
MID = dict(tex="HairFire",peak=.48,start=.50,taper=1.40,t=.0115,deep=.009)
for i, (c, h2, ht, hw, o) in enumerate(((100,1.505,1.366,.0280,-.012),(114,1.495,1.386,.0335,-.007),(133,1.480,1.338,.0355,-.014),(152,1.480,1.362,.0355,-.007),(171,1.470,1.322,.0360,-.014),(189,1.475,1.350,.0360,-.007),(208,1.480,1.330,.0355,-.014),(227,1.485,1.376,.0350,-.007),(246,1.495,1.346,.0330,-.014),(260,1.505,1.372,.0270,-.008))):
    k = flame(c,1.760,1.585,h2,ht,o,.028,9+3*(i%3)); k.insert(1,[min(max(c,118),242),1.680,o-.004]); k.pop(2); lock("Back_Mid",("ff60c0","30c8e8","ff9a80","ffe020","ff10a0","7040e0","ffe060","60b8ff","ff9060","40d0a0")[i],k,hw,fire=F(.020+.016*((i*5)%4-1.5)/1.5),tilt=.004*(1 if i%2 else -1),**MID)
# ---------------------------------------------------------------- crown: from the whorl over the head, each tip at its own height
K = dict(peak=.46,start=.46,t=.0095,deep=.010,taper=1.35)
lock("Back_Top","b090ff",[[180,TOP,-.011],[181,1.805,.000],[184,1.735,.001],[182,1.665,.002],[177,1.600,.003],[183,1.525,.014]],.0440,**K)
both("Back_Top","90e020",[[150,TOP,-.012],[151,1.805,-.004],[150,1.735,-.003],[146,1.665,-.002],[154,1.590,.001],[146,1.500,.016]],.0420,fire=F(.02),**dict(K,tex="HairFire"))
both("Back_Top","e080f0",[[112,TOP,-.012],[122,1.805,-.002],[128,1.735,.000],[130,1.665,.001],[136,1.590,.003],[126,1.480,.022]],.0385,fire=F(.02),**dict(K,tex="HairFire"))
both("Crown","ff7060",[[80,TOP,-.012],[96,1.805,-.003],[106,1.740,-.002],[117,1.675,.000],[113,1.600,.003],[104,1.505,.020]],.0340,fire=F(.02),**dict(K,tex="HairFire"))
both("Crown","8a60e0",[[66,TOP,-.014],[82,1.805,-.010],[86,1.750,-.016],[83,1.695,-.020],[80,1.645,-.020],[87,1.588,-.012]],.0270,**dict(K,start=.40))
both("Crown","50b8ff",[[50,TOP,-.012],[63,1.808,.002],[72,1.788,.004],[85,1.774,.005],[101,1.766,.005],[119,1.748,.012]],.0235,**dict(K,peak=.45))
# ---------------------------------------------------------------- thin strands that swing out at both sides
both("Loose_?","50d050",[[120,1.700,-.006],[112,1.630,.000],[97,1.560,.012],[98,1.490,.028],[106,1.430,.026],[117,1.390,.016]],.0085,tex="HairFire",fire=F(.055),peak=.5,start=.5,taper=1.3,t=.0060,deep=.002)
# ---------------------------------------------------------------- bangs: a middle one with two points, two beside it, and a long sweep on both sides that frames her face
B = dict(peak=.44,start=.30,t=.0075,deep=.004,taper=1.55)
lock("Bang","ff1a2a",[[2,TOP,-.012],front(374,75,.001),front(367,125,.002),front(372,180,.002),front(389,233,-.002)],.0330,shape=[[0,.28],[.18,.66],[.36,.97],[.50,1.],[.64,.76],[.80,.42],[.92,.18],[1,0]],**B)
lock("Bang","ff1a2a",[[-20,TOP,-.014],front(348,85,-.004),front(336,130,-.003),front(337,172,-.003),front(352,212,-.005)],.0250,**B)
lock("Bang","4030ff",[[25,TOP,-.014],front(400,84,-.004),front(416,128,-.003),front(424,168,-.003),front(416,208,-.005)],.0260,**B)
lock("Bang","ffe020",[[-45,TOP,-.013],front(322,80,-.002),front(296,125,-.001),front(286,172,-.001),front(298,214,-.004)],.0300,**B)
lock("Bang","3050ff",[[45,TOP,-.013],front(430,80,-.002),front(456,125,-.001),front(467,172,-.001),front(454,213,-.004)],.0300,**B)
lock("Bang","ff9a10",[[-60,TOP,-.012],front(302,78,.003),front(272,128,.005),front(264,185,.005),front(272,240,.002),front(309,292,-.004)],.0300,**dict(B,taper=1.35,peak=.48))
lock("Bang","2080ff",[[60,TOP,-.012],front(452,78,.003),front(482,128,.005),front(490,185,.005),front(483,240,.002),front(445,293,-.004)],.0300,**dict(B,taper=1.35,peak=.48))
# ---------------------------------------------------------------- beside her face, in front of her ears, down to the collarbone, with magenta and purple ends
SI = dict(tex="HairSide",peak=.45,start=.45,taper=1.35,t=.0100,deep=.008,axis=-.045)
for s, n, d in ((1,"L",0.),(-1,"R",.007)):
    free("Side_"+n,"c0a0ff",[[s*.0660,1.776,.0600],[s*.0745,1.705,.0590],[s*.0760,1.635,.0610],[s*.0740,1.570,.0690],[s*.0730,1.515,.0790],[s*.0540,1.450+d,.0910]],.0205,fire=[1.580,1.540,1.430],**SI)
    free("Side_"+n,"ffa080",[[s*.0780,1.768,.0240],[s*.0870,1.700,.0220],[s*.0880,1.625,.0290],[s*.0880,1.560,.0430],[s*.0910,1.510,.0580],[s*.0770,1.460-d,.0740]],.0225,fire=[1.570,1.530,1.430],**dict(SI,t=.0090))
json.dump(dict(round=list(ROUND),profile=[[round(float(k),5) for k in p] for p in P],locks=OUT),open(HERE/"hair_lines.json","w"),separators=(",",":")); print(len(OUT),"locks")
