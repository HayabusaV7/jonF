"""Writes hair_lines.json: the outline of the hair per height, two edges for every lock from root to tip, and the bundle of the ponytail.
python trace_hair.py      Every number is a pixel read from her hair sheet and lock map (references/hair.webp, hair_locks.webp), front view and side views. Change a lock here, never in the mesh.
A lock of the front of the hair is a list of (Y, X in the front view, X in the side view). The two drawings can not both be right, so mix says how far it follows the side view."""
import json, numpy as np; from pathlib import Path; from scipy.interpolate import PchipInterpolator as Pc
S = .235/339; CX, LX, RX = 337., 1476.7, 1670.3           # head units per pixel, and the pixel where x or z is 0 in the front, left and right view
H = lambda Y: 1.580+(447.-Y)*S; FX = lambda X: (X-CX)*S; LZ = lambda X: (LX-X)*S; RZ = lambda X: (X-RX)*S
#        Y    half width, front, back, in pixels
P = [(74.5,1,-36,-38),(76.5,20,-8,-66),(80,38,14,-88),(88,56,50,-112),(95,70,69,-128),(108,98,93,-152),(122,118,114,-164),(150,139,136,-178),(180,153,151,-190),(215,164,158,-198),(240,170,160,-203),(265,172,157,-204),(290,173,146,-201),(330,166,122,-185),(360,152,106,-168),(385,141,90,-148),(405,132,78,-130),(425,124,66,-114),(470,108,45,-95),(530,80,20,-80)]
PROFILE = sorted([H(y),w*S,b*S,f*S] for y, w, f, b in P)
import sys; sys.path[:0] = [str(Path(__file__).resolve().parent.parent/d) for d in ("shared",)]
Pp = np.array(PROFILE)
FULL = 2.7                                                # how square the front of the hair is seen from above, 2 is an oval. From the 45 degree view
def out_(az, h): a = np.radians(az); w, b, f = (np.interp(h,Pp[:,0],Pp[:,i]) for i in (1,2,3)); c, q = np.cos(a), np.sin(a); e = np.where(c > 0,2/FULL,1.); return np.stack([np.sign(q)*np.abs(q)**e*w,0*a+h,-.024+np.sign(c)*np.abs(c)**e*np.where(c > 0,f+.024,-b-.024)],-1)
AZ = np.linspace(0,360,1441)
def pick(which, u, h, side):                               # the point of the outline that a view shows at this place
    K = out_(AZ,h); ok = K[:,2] >= -.024 if which == "front" else K[:,0]*side >= 0; c = K[:,0] if which == "front" else K[:,2]; i = np.where(ok)[0][np.argmin(np.abs(c[ok]-u))]; return K[i]
free = lambda q: [999]+[round(float(k),5) for k in q]
def edge(L, side, mix):
    o = []; m = np.broadcast_to(mix,len(L)) if np.ndim(mix) == 0 else np.interp(np.linspace(0,1,len(L)),np.linspace(0,1,len(mix)),mix)
    for (Y, Xf, Xs), k in zip(L,m): h = H(Y); a = pick("front",FX(Xf),h,side); b = pick("side",LZ(Xs) if side > 0 else RZ(Xs),h,side); o.append(free(a*(1-k)+b*k))
    return o
LOCKS = []
DEEP = .0085                                              # the outline is the outer skin of the hair, so every lock starts below it
def wide(A, B, k):                                         # a little wider than drawn, so neighbors overlap and no gap opens
    A, B = np.array(A)[:,1:], np.array(B)[:,1:]; M = (A+B)/2; f = np.r_[1,np.full(len(A)-3,1+k),1,1][:,None]; return [free(q) for q in M+(A-M)*f], [free(q) for q in M+(B-M)*f]
def crown(h):                                              # half width of the outline and its front and back at a height
    return [np.interp(h,Pp[:,0],Pp[:,i]) for i in (1,2,3)]
def top_at(x, z):                                          # the height of the outline over a spot on the head
    for h in np.linspace(Pp[-1,0],1.70,900):
        w, b, f = crown(h); e = FULL if z > -.024 else 2.; r = f+.024 if z > -.024 else -b-.024
        if (abs(x)/max(w,1e-4))**e+(abs(z+.024)/max(r,1e-4))**e <= 1: return h
def tuck(P, s):                                            # every lock of the front starts further back, under the pulled back hair, and comes over the parting in one arc
    x, z = P[0][1], P[0][3]; o = []
    for q, w in ((-.020,.0045),(.004,.0050),(.028,.0055)): u = x*(q+.020)/(z+.020)*.9-.004+s*w; o.append(free((u,top_at(u,q),q)))
    return o+P[1:]
def lock(name, color, A, B, side=1, ma=0., mb=0., bone="", grow=.10, root=True, **k): k["up"] = round(k["up"]-DEEP,5); k.setdefault("slim",.45 if root else .22); k.setdefault("sink",.0110 if root else .0045); a, b = wide(edge(A,side,ma),edge(B,side,mb),grow); m_ = np.sign(A[1][1]-B[1][1]) or 1; a, b = (tuck(a,m_),tuck(b,-m_)) if root else (a,b); LOCKS.append(dict(name=name,color=color,A=a,B=b,bone=bone,**k))
def space(name, color, A, B, bone="", **k): LOCKS.append(dict(name=name,color=color,A=[free(q) for q in A],B=[free(q) for q in B],bone=bone,**k))
Q = lambda L, side: [(FX(xf),H(y),LZ(xs) if side > 0 else RZ(xs)+.012) for y, xf, xs in L]          # her right one stands a little further forward, as the 45 degree view has it
# ---------------------------------------------------------------- bangs, from the parting. The side view is only used where a lock turns the corner to the temple
lock("Bang","ffff00",[(102,297,1398),(115,283,1366),(140,275,1343),(170,273,1330),(205,279,1328),(240,293,1329),(268,315,1338),(292,340,1352),(312,362,1371)],[(102,303,1398),(125,307,1366),(155,321,1343),(185,341,1330),(205,354,1328),(225,360,1328),(255,361,1332),(285,361,1345),(312,362,1371)],up=.0035,t=.011,end=(.0173,1.6735,.0885),bend=.62,face=True)
lock("Bang","e8e000",[(102,295,1396),(114,280,1362),(140,271,1337),(170,269,1322),(200,273,1314),(230,283,1311),(258,301,1316),(286,329,1333)],[(102,299,1398),(115,287,1366),(140,284,1340),(170,285,1326),(200,291,1318),(230,300,1316),(258,312,1320),(286,329,1333)],up=.0010,t=.008,end=(-.0060,1.6915,.0985),bend=.66)
lock("Bang","b050ff",[(103,300,1398),(125,307,1388),(160,323,1387),(188,345,1391),(214,363,1402),(240,386,1420),(262,408,1438),(281,429,1457)],[(102,304,1402),(110,335,1415),(132,362,1430),(165,381,1441),(200,398,1449),(235,413,1454),(258,423,1456),(281,429,1457)],mb=(0,.20,.42,.48),up=.0015,t=.010,end=(.0665,1.7030,.0500),bend=.60,face=True)
lock("Bang","a040f0",[(103,297,1733),(115,283,1745),(140,275,1752),(170,274,1753),(190,275,1751),(220,263,1742),(245,249,1730),(280,232,1706)],[(104,292,1730),(118,270,1722),(145,250,1717),(175,238,1712),(210,232,1709),(245,230,1707),(265,231,1706),(280,232,1706)],side=-1,mb=(0,.20,.42,.48),up=.0010,t=.010,end=(-.0665,1.7030,.0500),bend=.60,face=True)
# --- the big sweep over her left temple: a front lock, a longer one behind it and a flick
lock("Side_L","80ff20",[(104,296,1402),(110,337,1416),(132,364,1431),(165,383,1442),(200,400,1450),(240,418,1456),(285,432,1458),(325,432,1454),(370,415,1430)],[(103,298,1402),(101,345,1432),(118,385,1455),(150,415,1470),(185,440,1482),(225,458,1492),(275,470,1503),(330,450,1473),(370,415,1430)],ma=(0,.20,.42,.48),mb=(0,.32,.62,.70),up=.0065,t=.012,end=(.0610,1.6300,.0460),bend=.60,face=True,deep=.004)
lock("Side_L","70e818",[(105,290,1402),(102,346,1436),(118,390,1462),(150,420,1476),(185,445,1488),(225,463,1499),(275,475,1512),(330,482,1534),(395,478,1531)],[(104,292,1404),(97,372,1474),(112,425,1507),(150,445,1521),(185,460,1522),(225,478,1540),(275,492,1553),(330,495,1555),(395,478,1531)],ma=(0,.32,.62,.70),mb=(.1,.6,.95,1.),grow=.22,up=.0045,t=.011,end=(.0985,1.6090,-.0400),bend=.66,deep=.004)
lock("Side_L","60d010",[(112,360,1462),(140,410,1490),(180,450,1512),(215,470,1532),(248,483,1549),(292,490,1582)],[(110,370,1474),(138,425,1506),(178,462,1530),(212,482,1546),(242,492,1558),(292,490,1582)],ma=(.5,.9,1.),mb=(.5,.9,1.),up=.0010,t=.009,end=(.1200,1.6860,-.0740),bend=.62,fat=.18,root=False)
# --- the same over her right temple
lock("Side_R","ff9000",[(105,300,1728),(118,268,1720),(145,248,1714),(175,236,1710),(210,230,1707),(250,228,1705),(290,231,1705),(325,238,1709),(364,256,1722)],[(104,298,1722),(118,252,1700),(145,225,1683),(175,206,1670),(210,196,1658),(240,192,1648),(275,200,1634),(325,222,1660),(364,256,1722)],side=-1,ma=(0,.20,.42,.48),mb=(0,.32,.62,.70),up=.0060,t=.012,end=(-.0600,1.6350,.0450),bend=.60,face=True,deep=.004)
lock("Side_R","f0a000",[(106,302,1718),(118,248,1690),(145,220,1672),(175,200,1655),(210,190,1640),(245,185,1628),(285,185,1617),(330,184,1614),(400,185,1624)],[(105,300,1712),(114,222,1648),(145,200,1632),(175,186,1621),(210,178,1612),(245,173,1602),(290,172,1596),(335,176,1598),(400,185,1624)],side=-1,ma=(0,.32,.62,.70),mb=(.1,.6,.95,1.),grow=.26,up=.0045,t=.011,end=(-.1010,1.6070,-.0330),bend=.66,deep=.004)
lock("Side_R","d8e800",[(102,284,1712),(118,245,1675),(145,212,1650),(180,192,1630),(215,180,1613),(250,173,1603),(290,168,1592),(342,161,1584)],[(100,280,1708),(112,235,1668),(140,200,1640),(175,180,1617),(215,165,1597),(260,155,1580),(300,158,1572),(342,161,1584)],side=-1,ma=(0,.4,.6,.6),mb=(0,.4,.6,.6),up=.0005,t=.010,end=(-.1225,1.6560,-.0600),bend=.58,fat=.15)
# --- two long locks beside her face: across from the front view, depth from the side view, kept off the skin
def long_(side, color, A, B, end, name): space(name,color,Q(A,side),Q(B,side),bone="side",up=.0035,t=.011,m=6,end=end,bend=.72,face=True,fat=.10)
long_(1,"ff70b0",[(215,452,1500),(250,456,1498),(290,455,1487),(330,444,1474),(360,437,1464),(395,433,1462),(430,427,1459),(465,420,1452),(520,405,1429)],[(215,470,1520),(250,476,1523),(290,480,1527),(330,482,1532),(360,481,1533),(395,474,1526),(430,456,1507),(465,440,1484),(520,405,1429)],(.0480,1.5300,.0360),"Side_L")
long_(-1,"ff8060",[(215,222,1645),(250,220,1650),(290,221,1660),(330,230,1673),(360,234,1686),(395,235,1688),(430,237,1691),(470,244,1698),(526,262,1719)],[(215,205,1625),(250,198,1622),(290,193,1619),(330,188,1616),(360,187,1617),(395,192,1624),(430,202,1640),(470,224,1668),(526,262,1719)],(-.0500,1.5260,.0440),"Side_R")
# ---------------------------------------------------------------- the pulled back hair: bands from the hairline, up to the tie. Left view, mirrored for her right
BAND = [("00b8c0",[(94,1436),(83,1476),(76.5,1520),(80,1562),(93,1604),(104,1624)],[(110,1440),(103,1480),(98,1520),(98,1562),(102,1600),(106,1626)]),("ff20e0",[(108,1452),(103,1478),(98,1520),(97,1560),(102,1602),(108,1626)],[(152,1470),(156,1500),(159,1532),(154,1570),(136,1604),(110,1627)]),
 ("0030ff",[(148,1460),(154,1500),(158,1536),(153,1574),(134,1607),(112,1628)],[(222,1490),(232,1535),(229,1575),(210,1612),(172,1637),(116,1632)]),("a0ff20",[(220,1490),(231,1538),(228,1578),(208,1615),(170,1639),(118,1633)],[(275,1500),(285,1548),(284,1588),(265,1630),(222,1658),(122,1637)]),
 ("ff8c00",[(273,1505),(284,1552),(283,1592),(262,1633),(220,1660),(124,1638)],[(345,1520),(361,1562),(354,1605),(328,1644),(270,1676),(128,1642)]),("00f0ff",[(343,1530),(360,1566),(353,1608),(326,1647),(268,1678),(130,1643)],[(385,1560),(404,1588),(394,1620),(362,1655),(300,1682),(134,1645)])]
for side in (1,-1):
    for i, (c, A, B) in enumerate(BAND):
        f = lambda L: [free(pick("side",LZ(x),H(y),side)) for y, x in L]; LOCKS.append(dict(name="Back_Top" if i < 3 else "Back_Low",color=c,A=f(A),B=f(B),bone="",up=-.0016-.0006*i,t=.0075,m=5,dip=.0045,under=True))
LOCKS.append(dict(name="Back_Top",color="ff8800",A=[free((-.012,H(86),.018)),free((-.014,H(78),-.020)),free((-.014,H(76),-.050)),free((-.010,H(84),-.078)),free((-.003,H(102),-.099))],B=[free((.012,H(86),.018)),free((.014,H(78),-.020)),free((.014,H(76),-.050)),free((.010,H(84),-.078)),free((.003,H(102),-.099))],bone="",up=-.0012,t=.0080,m=5,under=True))
K_ = [(.034,106,1618),(.040,146,1650),(.030,200,1678),(.014,250,1686),(0,295,1684)]; space("Back_Low","30ffa0",[(-x,H(y),LZ(X)) for x, y, X in K_],[(x,H(y),LZ(X)) for x, y, X in K_],up=.0020,t=.017,m=6,under=True)          # behind the tie, where the ponytail lifts off, so no light shows through
for side in (1,-1): f = lambda L: [free(pick("side",LZ(x),H(y),side)) for y, x in L]; LOCKS.append(dict(name="Nape",color="ffb020",A=f([(384,1560),(402,1590),(392,1624),(360,1657),(300,1683)]),B=f([(412,1574),(424,1590),(410,1612),(372,1650),(300,1683)]),bone="",up=-.0078,t=.0070,m=5,under=True))
# ---------------------------------------------------------------- the ponytail as one bundle: middle line from the side view, half width from the back view. Its length is the one of the design sheet, down to the belt
#     x     Y     X in the left view, half width px, half depth px
B_ = [(0,122,1604,30,28),(0,98,1622,50,42),(0,86,1644,64,56),(.001,87,1674,86,72),(.003,128,1707,103,84),(.007,190,1733,111,88),(.012,262,1750,111,89),(.017,336,1753,104,88),(.022,412,1752,96,84),(.026,490,1746,90,80),(.028,575,1738,81,71),(.030,665,1728,70,61),(.030,755,1718,60,52),(.028,840,1707,50,44),(.026,905,1697,38,33),(.024,965,1686,22,19)]
PONY = [(x,H(y),LZ(X),max(w-9,1)*S,max(d-9,1)*S) for x, y, X, w, d in B_]
#   edges at the tie, edges near the end (degrees round the bundle: 0 outside, 90 her left), where the tip is, layer, thickness, how far inside
STRANDS = [("Pony","00b8c0",-38,18,-30,14,.66,.0040,.013,1.),("Pony","ff20e0",12,62,8,54,.80,.0020,.013,1.),("Pony","9040ff",-84,-32,-70,-24,.76,.0020,.013,1.),("Pony","0030ff",56,106,50,100,.70,.0030,.013,1.),("Pony","c060ff",-128,-78,-120,-66,.86,.0030,.013,1.),
 ("Pony","a0ff20",100,150,96,152,.88,.0010,.013,1.),("Pony","ffe000",-172,-122,-172,-114,.72,.0010,.013,1.),("Pony","ff8c00",146,192,146,194,.64,.0020,.013,1.),
 ("Pony","ff2020",-70,60,-75,62,1.,-.0060,.018,.92),("Pony","e01818",55,170,58,172,.95,-.0075,.018,.92),("Pony","ff4030",-185,-65,-188,-70,.91,-.0085,.018,.92)]
json.dump(dict(full=FULL,profile=[[round(float(k),5) for k in p] for p in PROFILE],locks=LOCKS,pony=[[round(float(k),5) for k in p] for p in PONY],strands=STRANDS),open(Path(__file__).resolve().parent/"hair_lines.json","w"),separators=(",",":")); print(len(LOCKS),"locks and",len(STRANDS),"in the ponytail")
