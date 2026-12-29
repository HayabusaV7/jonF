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
MARKS = {"mouth":.176,"nose_tip":.262,"eyes":.448}          # where the sheet puts them; big-eyed characters may lower the eyes to about .37
ang = lambda u: np.arccos(1-2*np.clip(u,1e-6,1-1e-6))       # spreads both ends out so the chin and crown stay round
class Head:
    """chin_y: chin tip. H: head height. z0: front of the forehead. point: 1 = the sheet, above 1 = sharper chin. full: cheek fullness, 1 = the sheet."""
    def __init__(s, chin_y, H, z0, point=1.0, full=1.0):
        s.y0, s.H, s.z0 = chin_y, H, z0; T = lambda t: (ang(np.array([a for a,_ in t],float)), np.array([b for _,b in t],float)); q, w = T(FRONT); u = (1-np.cos(q))/2
        w = w*np.where(u < .10,1-(point-1)*(1-u/.10),1)*np.where((u > .05)&(u < .45),full,1); s.w, s.f, s.c, s.b = Pc(q,w), Pc(*T(FACE)), Pc(*T(CHEEK)), Pc(*T(BACK))
    def raw(s, x, y, z):
        u = (y-s.y0)/s.H; q = ang(u); w = np.maximum(s.w(q)*s.H,.0010); k = np.exp(-(x/(.115*s.H))**2); zf = s.z0-(s.f(q)*k+s.c(q)*(1-k))*s.H; zb = s.z0-s.b(q)*s.H; m = np.clip((u-.10)/.40,0,1); zc = zb+(.36+.12*m)*(zf-zb); rz = np.maximum(np.where(z > zc,zf-zc,zc-zb),.0010); e = 2.0+.25*m
        return ((np.abs(x)/w)**e+(np.abs(z-zc)/rz)**e)**(1/e)-1
    def __call__(s, P, h=.0010):
        x, y, z = (P[...,i].astype(np.float64) for i in range(3)); g = s.raw(x,y,z); G = 0
        for a, b, c in ((h,0,0),(0,h,0),(0,0,h)): G = G+((s.raw(x+a,y+b,z+c)-s.raw(x-a,y-b,z-c))/(2*h))**2
        d = g/np.maximum(np.sqrt(G),4.0); return np.maximum(np.maximum(d,s.y0-y),y-s.y0-s.H).astype(np.float32)
