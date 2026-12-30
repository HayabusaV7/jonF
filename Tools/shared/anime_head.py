"""Shared head shape for every Jon F character. The outline was measured from the owner's reference sheet (level head, front and side).
Everything is a fraction of head height (chin tip to top of skull), so it fits any character. u = height above the chin tip."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pc
#        u       half-width seen from the front
FRONT = [(0,0),(.018,.0545),(.0545,.130),(.091,.188),(.127,.2345),(.164,.265),(.200,.284),(.236,.299),(.273,.309),(.309,.318),(.345,.324),(.382,.334),(.420,.343),(.455,.352),(.490,.3595),(.564,.3695),(.673,.370),(.745,.358),(.818,.330),(.855,.306),(.891,.277),(.927,.239),(.964,.172),(.985,.111),(1,0)]
#        u       how far the face line sits behind the forehead (side view, nose left out)
FACE  = [(0,.112),(.018,.088),(.0545,.0760),(.091,.0606),(.127,.0394),(.164,.0170),(.200,.0100),(.273,.0220),(.345,.0330),(.382,.0330),(.455,.0180),(.564,0),(.654,.006),(.728,.024),(.765,.042),(.802,.073),(.840,.109),(.877,.145),(.914,.197),(.951,.282),(.985,.344),(1,.420)]
#        the same line without the eye dip and lips, used away from the center so the cheeks stay smooth
CHEEK = [(0,.112),(.018,.088),(.0545,.0730),(.091,.0570),(.127,.0400),(.164,.0280),(.200,.0220),(.273,.0190),(.345,.0150),(.455,.0075),(.564,.0010),(.654,.006),(.728,.024),(.765,.042),(.802,.073),(.840,.109),(.877,.145),(.914,.197),(.951,.282),(.985,.344),(1,.420)]
#        u       how far the back sits behind the forehead: jaw underside first, then the back of the skull
BACK  = [(0,.185),(.012,.270),(.018,.300),(.0545,.373),(.121,.458),(.164,.500),(.236,.590),(.290,.700),(.345,.762),(.420,.803),(.500,.827),(.620,.827),(.728,.803),(.802,.755),(.840,.724),(.877,.690),(.914,.645),(.951,.555),(.985,.503),(1,.440)]
#   Characters with an outline of their own, because the owner asked for it. Same tables, measured from their approved drawing. "name" goes into the "fit" block of their body file (see Docs/HEAD_GUIDE.md).
OUTLINES = {"scout":dict(          # fitted to eight drawn turns of her head. CHEEK: the broad curve of the face. FACE: her exact profile, a ridge on top of it, RIDGE wide. ROUND, ROUND_BACK: how square the front and back are, 2 is an oval. MID: where she is widest
 FRONT=[(0,0),(0.001,0.0115),(0.0025,0.0182),(0.005,0.0257),(0.01,0.0364),(0.02,0.0515),(0.06,0.1213),(0.12,0.1961),(0.18,0.2473),(0.26,0.2798),(0.36,0.3076),(0.425,0.3182),(0.476,0.3264),(0.52,0.3372),(0.555,0.3443),(0.6,0.3568),(0.7,0.3473),(0.8,0.3131),(0.88,0.26),(0.94,0.1916),(0.965,0.1463),(0.98,0.1106),(0.99,0.0782),(0.996,0.0495),(1,0)],
 FACE=[(0,0.116),(0.004,0.0921),(0.01,0.0691),(0.02,0.0534),(0.035,0.0501),(0.05,0.0501),(0.07,0.0481),(0.09,0.0467),(0.105,0.0435),(0.12,0.0363),(0.13,0.0256),(0.14,0.0182),(0.15,0.0161),(0.16,0.0161),(0.17,0.0165),(0.18,0.0078),(0.19,-0.0044),(0.2,-0.0129),(0.21,-0.0138),(0.225,-0.0103),(0.24,-0.01),(0.255,-0.0158),(0.27,-0.0337),(0.285,-0.0494),(0.3,-0.0608),(0.31,-0.0657),(0.32,-0.068),(0.33,-0.0622),(0.345,-0.0425),(0.36,-0.0259),(0.375,-0.0126),(0.39,-0.0012),(0.405,0.0098),(0.42,0.0187),(0.44,0.0276),(0.46,0.028),(0.48,0.0239),(0.5,0.0181),(0.53,0.0081),(0.56,0.0005),(0.6,0.0052),(0.64,0.0136),(0.68,0.0229),(0.72,0.0363),(0.76,0.0541),(0.8,0.0772),(0.84,0.1065),(0.88,0.1437),(0.91,0.1785),(0.935,0.2138),(0.955,0.2483),(0.97,0.2799),(0.982,0.3114),(0.991,0.3424),(0.997,0.3731),(1,0.4124)],
 CHEEK=[(0,0.0553),(0.02,0.0708),(0.06,0.0864),(0.12,0.0915),(0.18,0.0838),(0.26,0.061),(0.36,0.0745),(0.425,0.0924),(0.476,0.0954),(0.52,0.0692),(0.555,0.0297),(0.6,0.0314),(0.7,0.0577),(0.8,0.1075),(0.88,0.1811),(0.94,0.25),(0.98,0.3347),(1,0.3782)],
 BACK=[(0,0.121),(0.006,0.1786),(0.015,0.2152),(0.03,0.2648),(0.05,0.3085),(0.075,0.3485),(0.1,0.3736),(0.13,0.3979),(0.155,0.4226),(0.18,0.471),(0.21,0.5687),(0.245,0.6774),(0.28,0.722),(0.33,0.772),(0.4,0.8192),(0.48,0.8472),(0.56,0.8559),(0.64,0.8496),(0.68,0.842),(0.72,0.83),(0.76,0.8133),(0.8,0.7908),(0.84,0.7615),(0.88,0.7232),(0.91,0.6864),(0.935,0.6482),(0.955,0.6101),(0.97,0.5743),(0.982,0.5378),(0.991,0.5007),(0.997,0.463),(1,0.4124)],
 RIDGE=[(0,0.1408),(0.02,0.0959),(0.06,0.072),(0.12,0.068),(0.18,0.0665),(0.26,0.033),(0.36,0.03),(0.425,0.0503),(0.476,0.0758),(0.52,0.0542),(0.555,0.0713),(0.6,0.1128),(0.7,0.1128),(0.8,0.1482),(0.88,0.1529),(0.94,0.108),(0.98,0.1253),(1,0.1835)],
 ROUND=[(0,4.4986),(0.02,4.665),(0.06,4.8217),(0.12,4.9339),(0.18,4.9802),(0.26,4.9996),(0.36,4.9482),(0.425,4.88),(0.476,4.7209),(0.52,4.5274),(0.555,3.9004),(0.6,3.4058),(0.7,3.2196),(0.8,3.1676),(0.88,3.3459),(0.94,3.6203),(0.98,3.8964),(1,4.1569)],
 ROUND_BACK=[(0,2.6068),(0.02,2.6821),(0.06,2.7511),(0.12,2.7996),(0.18,2.7999),(0.26,2.4868),(0.36,2.3551),(0.425,2.2588),(0.476,2.1504),(0.52,2.1429),(0.555,1.952),(0.6,1.7711),(0.7,1.7662),(0.8,1.7545),(0.88,1.689),(0.94,1.5106),(0.98,1.3097),(1,1.3)],
 MID=[(0,0.6196),(0.02,0.51),(0.06,0.388),(0.12,0.2503),(0.18,0.25),(0.26,0.51),(0.36,0.6163),(0.425,0.6195),(0.476,0.5629),(0.52,0.6185),(0.555,0.5347),(0.6,0.5214),(0.7,0.546),(0.8,0.5681),(0.88,0.5669),(0.94,0.5235),(0.98,0.5011),(1,0.5059)],
 SOCKET=(.276,.478,.058,.066,.026),                 # the outer third of the eye bends back this much more, so she keeps an eye in profile: place across and up, half size, depth
 MARKS={"mouth":.188,"nose_tip":.317,"eyes":.468})}
def tables(outline=None): return dict(dict(FRONT=FRONT,FACE=FACE,CHEEK=CHEEK,BACK=BACK,MARKS=MARKS),**(OUTLINES[outline] if outline else {}))
MARKS = {"mouth":.176,"nose_tip":.262,"eyes":.448}          # where the sheet puts them; big-eyed characters may lower the eyes to about .37
ang = lambda u: np.arccos(1-2*np.clip(u,1e-6,1-1e-6))       # spreads both ends out so the chin and crown stay round
class Head:
    """chin_y: chin tip. H: head height. z0: front of the forehead. point: 1 = the sheet, above 1 = sharper chin. full: cheek fullness, 1 = the sheet. outline: a name from OUTLINES, for a character with her own measured head."""
    def __init__(s, chin_y, H, z0, point=1.0, full=1.0, outline=None):
        s.y0, s.H, s.z0 = chin_y, H, z0; T = lambda t: (ang(np.array([a for a,_ in t],float)), np.array([b for _,b in t],float)); D = tables(outline); q, w = T(D["FRONT"]); u = (1-np.cos(q))/2
        w = w*np.where(u < .10,1-(point-1)*(1-u/.10),1)*np.where((u > .05)&(u < .45),full,1); s.eye = D.get("SOCKET"); s.own = [Pc(*T(D[k])) for k in ("RIDGE","ROUND","ROUND_BACK","MID")] if "RIDGE" in D else None; s.w, s.f, s.c, s.b = Pc(q,w), Pc(*T(D["FACE"])), Pc(*T(D["CHEEK"])), Pc(*T(D["BACK"]))
    def raw(s, x, y, z):
        if s.own:                                          # a head of her own: one rounded cross-section for every height
            u = (y-s.y0)/s.H; q = ang(u); r, ef, eb, mid = (f(q) for f in s.own); w = np.maximum(s.w(q)*s.H,.0010); g, zb = s.c(q), s.z0-s.b(q)*s.H; zg = s.z0-g*s.H; zc = zb+mid*(zg-zb); zf = zg+(g-s.f(q))*s.H*np.exp(-(x/(r*s.H))**2)-(0 if not s.eye else s.eye[4]*s.H*np.exp(-((np.abs(x)/s.H-s.eye[0])/s.eye[2])**4-((u-s.eye[1])/s.eye[3])**4)); front = z > zc
            return ((np.abs(x)/w)**(e := np.where(front,ef,eb))+(np.abs(z-zc)/np.maximum(np.where(front,zf-zc,zc-zb),.0010))**e)**(1/e)-1
        u = (y-s.y0)/s.H; q = ang(u); w = np.maximum(s.w(q)*s.H,.0010); k = np.exp(-(x/(.115*s.H))**2); zf = s.z0-(s.f(q)*k+s.c(q)*(1-k))*s.H; zb = s.z0-s.b(q)*s.H; m = np.clip((u-.10)/.40,0,1); zc = zb+(.36+.12*m)*(zf-zb); rz = np.maximum(np.where(z > zc,zf-zc,zc-zb),.0010); e = 2.0+.25*m
        return ((np.abs(x)/w)**e+(np.abs(z-zc)/rz)**e)**(1/e)-1
    def __call__(s, P, h=.0010):
        x, y, z = (P[...,i].astype(np.float64) for i in range(3)); g = s.raw(x,y,z); G = 0
        for a, b, c in ((h,0,0),(0,h,0),(0,0,h)): G = G+((s.raw(x+a,y+b,z+c)-s.raw(x-a,y-b,z-c))/(2*h))**2
        d = g/np.maximum(np.sqrt(G),4.0); return np.maximum(np.maximum(d,s.y0-y),y-s.y0-s.H).astype(np.float32)
