"""The nine mouths a character speaks with, drawn in the colors of her own face. Every painter can use them: brawler/paint.py, fine_face.py and drawn_face.py.
A character gets them with speech=True in her LOOK. expressions.py then adds nine cells to her faces sheet, and Unreal swaps only the lower half of the face, so they work with every pair of eyes.
    Rest  M, B, P, lips closed      A  as in father     E  as in bed      I  I and S, teeth together     O  as in go
    U     U and W, lips pushed out  F  F and V, teeth on the lower lip    L  L, T, D, N and TH, tongue up  Open  a shout
All sizes in head units (chin 1.580, head .235 high) from the middle of the closed lips."""
import numpy as np
NAMES = ("Rest","A","E","I","O","U","F","L","Open")
#   w: half width, t, b: upper and lower edge, c: height of the corners, p, q: how round the upper and the lower edge are, 2 is an oval. up, low: thickness of the lips. teeth: how far the upper teeth come down, 0 to 1. tongue: how far the tongue comes up, 0 to 1
SHAPES = {
 "Rest":dict(w=.0205,line=True,c=-.0002,up=.0026,low=.0052),
 "A":dict(w=.0170,t=.0078,b=-.0118,c=.0010,p=2.3,q=2.3,up=.0024,low=.0040,teeth=.20,tongue=.40),
 "E":dict(w=.0212,t=.0050,b=-.0066,c=.0014,p=2.6,q=2.2,up=.0025,low=.0042,teeth=.34,tongue=.42),
 "I":dict(w=.0228,t=.0042,b=-.0046,c=.0012,p=2.8,q=2.6,up=.0024,low=.0040,teeth=1.,gap=.46,tongue=0),
 "O":dict(w=.0112,t=.0072,b=-.0096,c=-.0010,p=2.,q=2.,up=.0034,low=.0046,teeth=0,tongue=.26),
 "U":dict(w=.0062,t=.0036,b=-.0050,c=-.0006,p=2.,q=2.,up=.0046,low=.0052,teeth=0,tongue=0),
 "F":dict(w=.0178,t=.0044,b=-.0016,c=.0006,p=2.4,q=3.,up=.0022,low=.0060,teeth=.82,tongue=0),
 "L":dict(w=.0186,t=.0058,b=-.0074,c=.0010,p=2.4,q=2.3,up=.0024,low=.0040,teeth=.24,tongue=.80,tip=True),
 "Open":dict(w=.0200,t=.0104,b=-.0160,c=.0016,p=2.3,q=2.4,up=.0024,low=.0040,teeth=.20,tongue=.42)}
def is_speech(kind): return str(kind).startswith("say_")
def paint(c, x, y, kind, my, col, line=.00062):
    """c: the picture so far. x, y: head units. my: height of the closed lips. col: ink, lip, lip2, deep, tongue, teeth, shade. line: half the thickness of the ink line."""
    M = SHAPES[kind[4:]]; w = M["w"]; dy = y-my; a = np.abs(x); u = np.clip(a/w,0,1); put = lambda c, k, m: np.where(m[...,None],col[k],c); cy = M["c"]
    lip_ = lambda W, h, e: h*np.clip(1-(a/W)**2,0,1)**e
    if M.get("line"):
        ln = cy+.9*x*x; c = put(c,"lip",(dy > ln)&(dy < ln+lip_(w*.72,M["up"],.8)-.0008*np.exp(-(x/.0030)**2))); c = put(c,"lip2",(dy < ln)&(dy > ln-lip_(w*.70,M["low"],.6))); c = put(c,"ink",(a < w)&(np.abs(dy-ln) < line*(1.05-.35*u))); low = cy-M["low"]
        return put(c,"shade",(np.hypot(x/.0060,(dy-low+.0038)/.0015) < 1))
    top = cy+(M["t"]-cy)*(1-u**M["p"])**(1/M["p"]); bot = cy+(M["b"]-cy)*(1-u**M["q"])**(1/M["q"]); inn = (a < w)&(dy < top)&(dy > bot); H = M["t"]-M["b"]
    c = put(c,"lip",(dy > cy-.001)&(dy < cy+(M["t"]+M["up"]-cy)*(1-np.clip(a/(w*1.06),0,1)**M["p"])**(1/M["p"])-.0009*np.exp(-(x/.0032)**2))&(a < w*1.06)); c = put(c,"lip2",(dy < cy)&(dy > cy+(M["b"]-M["low"]-cy)*(1-np.clip(a/(w*.94),0,1)**M["q"])**(1/M["q"]))&(a < w*.94))
    c = put(c,"deep",inn)
    if M["tongue"]:
        k = M["b"]+H*M["tongue"]; tw = w*(.52 if M.get("tip") else .74); tg = k-(k-M["b"])*np.clip(a/tw,0,1)**2.4*.9; c = put(c,"tongue",inn&(dy < tg)&(a < tw))
        if M.get("tip"): c = put(c,"deep",inn&(np.abs(x) < line*.5)&(dy < k-.0016)&(dy > M["b"]+.0016))
    if M["teeth"]:
        te = M["t"]-H*M["teeth"]; m = inn&(dy > te-.0006*u); c = put(c,"teeth",m); e_ = np.array(col["teeth"])*.86
        if M.get("gap"): g = M["t"]-H*M["gap"]-.0012*(u**2); m2 = m&(np.abs(dy-g) < line*.42); c = np.where(m2[...,None],np.array(col["teeth"])*.62,c); c = np.where((m&(u > .84))[...,None],e_,c)
        else: c = np.where((m&(dy < te+.0010))[...,None],e_,c)
    dx = np.maximum(np.abs(np.gradient(x,axis=1)),1e-9); far = lambda q: np.abs(dy-q)/np.hypot(np.gradient(q,axis=1)/dx,1); e = np.where(a < w,np.minimum(far(top),far(bot)),9.)          # distance to the edge, so the line is equally thick at the corners
    c = put(c,"ink",(e < line)|(np.hypot(a-w,dy-cy) < line*1.15))
    return put(c,"shade",np.hypot(x/.0060,(dy-(M["b"]-M["low"])+.0030)/.0013) < 1)
