"""Writes hair_lines.json next to this file: the outline of the whole hair per height, and one line per lock. python trace_hair.py
Every number was measured on references/hair.webp and hair_locks.webp. A lock is the middle line of one color field, from the whorl or from under its neighbor to its tip: x to her left, y up, z to the front, in head units.
back(px, py), left(...), right(...), front(...) turn a pixel of the 2560 wide sheet into such a point. What one view cannot show (the depth) comes from the outline of the hair, or from a second view."""
import json, math, numpy as np; from pathlib import Path
HERE = Path(__file__).resolve().parent; S = .00059; TOPH = 1.8455          # head units per pixel, and the height of the highest hair
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
#      height, half width, back, front. The top is taken a little lower, because the crown locks lie on this shape
ROW = [(1.8455,.006,-.040,-.008),(1.8400,.036,-.074,.010),(1.8300,.0560,-.0985,.0290),(1.8150,.0745,-.1190,.0470),(1.8000,.0880,-.1335,.0600),(1.7850,.0960,-.1440,.0710),(1.7700,.1045,-.1520,.0800),(1.7550,.1105,-.1585,.0870),(1.7400,.1160,-.1630,.0920),(1.7200,.1200,-.1670,.0950),(1.7000,.1215,-.1690,.0950),(1.6800,.1215,-.1695,.0930),(1.6600,.1210,-.1680,.0880),(1.6400,.1190,-.1660,.0800),(1.6200,.1150,-.1630,.0700),(1.6000,.1085,-.1580,.0590),(1.5800,.1000,-.1500,.0480),(1.5600,.0880,-.1400,.0370),(1.5400,.0760,-.1290,.0260),(1.5200,.0640,-.1040,.0150),(1.5000,.0520,-.0940,.0050)]
P = np.array(sorted((h-.0110*ss(1.70,1.80,h),w,b,f) for h, w, b, f in ROW)); EF, EG, EB, WL = 2.60, 3.10, 1.85, .92          # how square the outline is in front (her left, her right) and behind, 2 is an oval. WL: her left side is a little narrower near the top
def dims(h, right): return np.interp(h,P[:,0],P[:,1])*np.where(right,1.,1-(1-WL)*ss(1.70,1.76,h)), -np.interp(h,P[:,0],P[:,2])-.024, np.interp(h,P[:,0],P[:,3])+.024
H = lambda py, top: TOPH-(py-top)*S
def z_at(x, h): w, b, _ = dims(h,x < 0); return -.024-b*(1-min(abs(x)/w,.999)**EB)**(1/EB)          # depth on the back of the outline
def x_at(z, h, s): w, b, f = dims(h,s < 0); r = f if z > -.024 else b; e = (EG if s < 0 else EF) if z > -.024 else EB; return s*w*(1-min(abs(z+.024)/r,.999)**e)**(1/e)          # and on her left (1) or right (-1)
def back(px, py): x, h = -(px-357)*S, H(py,730); return [x,h,z_at(x,h)]
def left(px, py, x=None): z, h = .0967-(px-1365)*S, H(py,20); return [x_at(z,h,1) if x is None else x,h,z]
def right(px, py, x=None): z, h = .0967-(1805-px)*S, H(py,726); return [x_at(z,h,-1) if x is None else x,h,z]
def front(px, py, z): return [(px-370.5)*S,H(py,25),z]
OUT = []
def lock(name, color, pts, hw, up, tex="Hair", **k): OUT.append(dict(name=name,color=color,tex=tex,pts=[[round(float(c),5) for c in p] for p in pts],hw=hw,up=up,**k))
def low(name, color, az, h0, end, hw, up, tex="HairTip", bow=0., curl=0., sag=.0085, **k):
    """A lock that starts under its neighbors, at (degrees around her head, height), and runs down along the outline to a tip that was solved from two views. bow: a sideways belly in degrees. curl: how far the last third swings back the other way, which makes the S of a flame. sag: how far it hangs before the tip flicks out."""
    a1 = math.degrees(math.atan2(end[0],end[2]+.024)); d = (a1-az+180)%360-180; p = []
    for f in (0.,.22,.45,.68): a = math.radians(az+d*f**.9+bow*math.sin(math.pi*f)); h = h0+(end[1]-h0)*f; w, b, fr = dims(h,math.sin(a) < 0); e = (EG if math.sin(a) < 0 else EF) if math.cos(a) > 0 else EB; r = ((abs(math.sin(a))/w)**e+(abs(math.cos(a))/(fr if math.cos(a) > 0 else b))**e)**(-1/e); p.append([math.sin(a)*r,h,-.024+math.cos(a)*r])
    a, b = np.array(p[-1]), np.array(end,float); q = np.array([b[0],0,b[2]+.024]); q /= np.linalg.norm(q); m = a+(b-a)*.58+[0,-sag,0]-q*.0045+np.array([q[2],0,-q[0]])*curl; lock(name,color,p+[list(m),list(end)],hw,up,tex,**k)          # it hangs a little before it flicks out, which gives the tip its curve
W0 = [.0205,1.8240,.0140]                                  # the whorl, where all crown locks start
# ---------------------------------------------------------------- bangs: the middle one ends in three points
F1 = dict(hold=0,tex="HairBang",root=0.,wrap=.30)
lock("Bang","ff1a2a",[[.0190,1.8300,.0260],front(384,88,.0560),front(370,130,.0730),front(368,172,.0840),front(374,214,.0895),front(384,262,.0905),front(395,318,.0870)],.0325,.0040,shape=[[0,.12],[.14,.60],[.30,.97],[.42,1.],[.52,.86],[.60,.60],[.72,.42],[.86,.24],[1,0]],t=.0100,**dict(F1,root=.009))
lock("Bang","ff1a2a",[front(334,120,.0670),front(325,158,.0785),front(326,196,.0865),front(334,238,.0895),front(350,284,.0885)],.0105,.0030,t=.0065,peak=.30,start=.7,**F1)
lock("Bang","ff1a2a",[front(406,120,.0690),front(412,155,.0800),front(410,192,.0875),front(404,232,.0895),front(394,273,.0885)],.0095,.0030,t=.0065,peak=.30,start=.7,**F1)
lock("Bang","20f020",[[.0230,1.8300,.0200],[.0420,1.8080,.0420],[.0660,1.7780,.0540],[.0850,1.7480,.0510],[.0960,1.7200,.0420],[.1080,1.6990,.0330],[.1290,1.6840,.0300]],.0340,.0060,t=.0130,deep=.012,peak=.42,start=.16,taper=1.25,**dict(F1,root=.014))
lock("Bang","1060ff",[[.0150,1.8300,.0220],[-.0180,1.8160,.0420],[-.0490,1.7900,.0580],[-.0780,1.7600,.0640],[-.0950,1.7300,.0550],[-.1100,1.7050,.0440],[-.1330,1.6850,.0380]],.0340,.0060,t=.0130,deep=.012,peak=.42,start=.16,taper=1.25,**dict(F1,root=.014))
# ---------------------------------------------------------------- crown, from the whorl out like roof tiles: each has one sharp tip, all at different heights
K1 = dict(start=.16,root=.002,t=.0080,deep=.010)
lock("Crown","20f020",[W0,[.0560,1.8050,.0060],[.0850,1.7740,-.0040],[.1060,1.7460,-.0260],[.1220,1.7270,-.0600],[.1480,1.7230,-.1040]],.0330,.0062,hold=.45,peak=.42,tilt=.0100,**K1)
lock("Back_Top","20f0ff",[W0,[.0430,1.8080,-.0500],[.0640,1.7740,-.0960],[.0720,1.7330,-.1290],[.0580,1.6930,-.1540],[.0180,1.6540,-.1790]],.0400,-.0090,hold=.84,**K1)
lock("Back_Top","ff1a2a",[W0,back(343,800),back(340,870),back(348,950),back(360,1010),[-.0060,1.6480,-.1860]],.0430,.0025,hold=.74,peak=.36,**dict(K1,root=.010,deep=.030))
lock("Back_Top","1060ff",[W0,back(412,785),back(448,840),back(458,910),back(444,990),[-.0230,1.6430,-.1800]],.0400,-.0070,hold=.84,**K1)
lock("Back_Top","ff30f0",[W0,right(1580,772),right(1515,825),right(1455,890),right(1405,938),[-.0780,1.7060,-.1900]],.0290,.0035,hold=.66,**K1)
lock("Crown","fff020",[W0,right(1612,762),right(1570,802),right(1535,850),right(1508,882,-.122),[-.1520,1.7420,-.1240]],.0280,-.0090,hold=.55,**K1)
lock("Crown","a020ff",[W0,[-.0340,1.8080,.0100],[-.0720,1.7800,.0080],[-.1000,1.7480,-.0130],[-.1220,1.7270,-.0520],[-.1510,1.7215,-.0960]],.0320,.0045,hold=.45,tilt=.0100,**K1)
# ---------------------------------------------------------------- middle layer. The upper ones lie on the lower ones
M = dict(hold=.50,root=.006,t=.0080,taper=1.75,peak=.42,deep=.018)
low("Side_L","1a40d8",106,1.775,(.1560,1.6760,-.0860),.0300,-.0150,tilt=.0060,curl=-.004,**M); low("Side_L","ff9020",62,1.772,(.1330,1.6230,.0060),.0340,-.0080,tilt=.0120,bow=4,curl=.003,**M)
low("Side_L","ffa8d8",84,1.745,(.1540,1.6180,-.0360),.0300,-.0250,tilt=.0050,bow=4,**M); low("Side_L","ffa8d8",120,1.735,(.1360,1.6260,-.1120),.0280,-.0290,tilt=.0050,bow=5,**M)
low("Back_Mid","ff9020",140,1.765,(.0830,1.6300,-.1640),.0310,-.0190,bow=8,curl=.004,**M)
low("Side_R","1a40d8",-106,1.775,(-.1600,1.6740,-.0780),.0320,-.0150,tilt=.0060,curl=.004,**M); low("Side_R","ff9020",-62,1.772,(-.1390,1.6040,.0100),.0350,-.0080,tilt=.0120,bow=-4,curl=-.003,**M)
low("Side_R","ffa8d8",-86,1.745,(-.1560,1.6260,-.0320),.0300,-.0250,tilt=.0050,bow=-4,**M); low("Side_R","ffa8d8",-122,1.735,(-.1330,1.6200,-.1160),.0280,-.0290,tilt=.0050,bow=-5,**M)
low("Back_Mid","30c0a0",-140,1.765,(-.0760,1.6200,-.1720),.0310,-.0225,bow=-8,curl=-.004,**M)
low("Back_Mid","3020a0",176,1.765,(.0060,1.5860,-.1680),.0420,-.0200,bow=7,**dict(M,peak=.50))
# ---------------------------------------------------------------- long lower layer and nape: nine large curved locks
N = dict(hold=.50,root=.002,t=.0080,tex="HairLow",taper=2.1,peak=.46,deep=.014,sag=.0110)
low("Nape","20f0ff",106,1.700,(.1180,1.5580,-.0520),.0340,-.0430,tilt=.0020,bow=9,curl=-.006,**N); low("Nape","20f0ff",-106,1.700,(-.1200,1.5560,-.0460),.0340,-.0430,tilt=.0020,bow=-9,curl=.006,**N)
low("Nape","7010ff",131,1.695,(.0800,1.5470,-.1160),.0360,-.0420,bow=-9,curl=.006,**N); low("Nape","7010ff",-131,1.695,(-.0800,1.5450,-.1160),.0360,-.0420,bow=9,curl=-.006,**N)
low("Nape","fff020",154,1.690,(.0460,1.5340,-.1420),.0350,-.0490,bow=9,curl=-.006,**N); low("Nape","fff020",-152,1.690,(-.0480,1.5320,-.1420),.0350,-.0490,bow=-9,curl=.006,**N)
low("Nape","ff5050",178,1.680,(-.0040,1.5130,-.1360),.0380,-.0380,bow=8,curl=-.005,**N)
# ---------------------------------------------------------------- beside her face and in front of her ears
low("Side_L","c020f0",76,1.720,(.1130,1.5460,.0020),.0360,-.0330,tilt=.0020,bow=6,curl=.004,**N); low("Side_R","c020f0",-76,1.720,(-.1150,1.5430,.0040),.0360,-.0330,tilt=.0020,bow=-6,curl=-.004,**N)
low("Side_L","3020a0",62,1.700,(.0800,1.5400,.0100),.0300,-.0440,tilt=.0020,bow=-3,curl=.004,**N); low("Side_R","3020a0",-62,1.700,(-.0820,1.5370,.0110),.0300,-.0440,tilt=.0020,bow=3,curl=-.004,**N)          # they fill the gap between cheek and neck
E2 = dict(hold=.40,root=.010,t=.0075,taper=1.7); low("Side_L","a8ff20",58,1.735,(.0800,1.6200,.0290),.0230,-.0170,bow=6,sag=.004,**E2); low("Side_R","a8ff20",-58,1.735,(-.0820,1.6180,.0310),.0230,-.0170,bow=-6,sag=.004,**E2)
json.dump(dict(round=[EF,EG,EB,WL],profile=[[round(float(k),5) for k in p] for p in P],locks=OUT),open(HERE/"hair_lines.json","w"),separators=(",",":")); print(len(OUT),"locks")
