"""Body types and the randomizer for Jon F women. Every dial at its default gives the approved base body exactly.

Pick a body with the JONF_BODY environment variable, or in code with use():
  JONF_BODY=curvy        a body type as designed
  JONF_BODY=curvy:12     body type 'curvy', seed 12. The same seed always gives the same woman
  JONF_BODY=any:12       the seed also picks the body type
  JONF_BODY=her.json     dials saved in a file, such as {"type":"tall","seed":3,"bust":1.05}
  JONF_SUPPORT=none      the same woman without a bra: see UNSUPPORTED
Run this file to print a body's dials:  python body_shape.py curvy:12"""
import json, os, random, sys
#            default  min   max   random spread   what it does. 1.0 means "same as the base" unless a unit is given
DIALS = {
 "height":   (1.57, 1.5, 1.95, 0.04, "finished height in meters"),
 "heads":    (6.5, 6.0, 8.0, 0.16, "how many heads tall. Lower is more stylized"),
 "legs":     (1.0, 0.95, 1.1, 0.018, "leg length"),
 "shoulders":(1.0, 0.92, 1.3, 0.034, "shoulder width"),
 "ribs":     (1.0, 0.92, 1.26, 0.03, "rib cage width and depth"),
 "waist":    (1.0, 0.92, 1.42, 0.042, "waist width and depth"),
 "hips":     (1.0, 0.92, 1.26, 0.036, "hip width"),
 "glutes":   (1.0, 0.66, 1.45, 0.065, "backside size. 0.7 small, 0.85 medium, 1.0 full, 1.2 large, 1.4 extra large"),
 "bust":     (1.0, 0.62, 1.40, 0.08, "bust size. 0.65 small, 0.8 medium, 1.0 full, 1.2 large, 1.4 extra large"),
 "bust_drop":(.35, 0.0, 1.0, .10, "0 sits high and round, 1 hangs low"),
 "bust_spread":(.35,0.0, 1.0, .12, "0 close together, 1 set wide"),
 "bust_top": (.40, 0.0, 1.0, .12, "fullness above the middle: 0 sloped, 1 round"),
 "bust_out": (1.0, 0.85, 1.18, .035, "how far it stands forward"),
 "thighs":   (1.0, 0.85, 1.36, 0.045, "thigh thickness"),
 "calves":   (1.0, 0.88, 1.3, 0.035, "calf thickness"),
 "arms":     (1.0, 0.86, 1.65, 0.05, "arm thickness"),
 "belly":    (0.0, 0.0, 1.0, 0.1, "softness at the front of the stomach"),
 "muscle":   (0.0, 0.0, 1.0, 0.1, "how clearly muscles show"),
 "point":    (1.0,  1.0,  1.15, .030, "chin sharpness, inside the approved range"),
 "full":     (1.0,  .97,  1.04, .012, "cheek fullness, inside the approved range"),
 "glute_drop":(.35,0.0, 1.0, .10, "0 sits high, 1 sits low"),
 "glute_width":(.40,0.0,1.0, .12, "0 narrow, 1 wraps wide around the hip"),
 "glute_out":(1.0, 0.82, 1.22, .040, "how far it stands back"),
 "glute_top":(.40, 0.0, 1.0, .12, "fullness above the middle: 0 sloped, 1 a round shelf"),
}                                                        # add new dials at the end, so saved seeds keep the rest of their body
#   Body types only list what differs from the base. Add a type by adding a line.
TYPES = {
 "petite":   {},
 "athletic": dict(height=1.70,heads=7.0,legs=1.04,shoulders=1.10,ribs=1.04,waist=1.09,hips=.95,glutes=1.02,glute_drop=0.1,glute_width=0.35,glute_out=1.08,glute_top=0.8,bust=.76,bust_drop=.15,bust_top=.5,thighs=1.05,calves=1.09,arms=1.20,muscle=.70),
 "curvy":    dict(height=1.64,heads=6.6,shoulders=1.01,ribs=1.05,waist=1.08,hips=1.17,glutes=1.24,glute_drop=0.4,glute_width=0.65,glute_out=1.02,glute_top=0.6,bust=1.24,bust_top=.6,thighs=1.19,calves=1.08,arms=1.10,belly=.30,full=1.02),
 "tall":     dict(height=1.85,heads=7.7,legs=1.09,shoulders=1.01,waist=.97,hips=.94,glutes=0.8,glute_drop=0.4,glute_width=0.25,glute_out=0.92,glute_top=0.25,bust=.70,bust_drop=.25,thighs=.88,calves=.92,arms=.90,point=1.08),
 "strong":   dict(height=1.86,heads=7.4,legs=1.03,shoulders=1.25,ribs=1.20,waist=1.28,hips=1.08,glutes=1.15,glute_drop=0.2,glute_width=0.6,glute_out=1.04,glute_top=0.85,bust=1.02,bust_drop=.25,bust_spread=.6,thighs=1.27,calves=1.23,arms=1.52,muscle=1.0),
 "soft":     dict(height=1.62,heads=6.4,shoulders=1.09,ribs=1.20,waist=1.34,hips=1.22,glutes=1.26,glute_drop=0.95,glute_width=0.8,glute_out=0.9,glute_top=0.35,bust=1.28,bust_drop=.75,bust_spread=.5,thighs=1.30,calves=1.22,arms=1.42,belly=1.0,full=1.04),
 "slim":     dict(height=1.68,heads=7.2,legs=1.04,shoulders=.94,ribs=.93,waist=.92,hips=.96,glutes=0.72,glute_drop=0.3,glute_width=0.25,glute_out=0.95,glute_top=0.35,bust=.78,bust_drop=.30,thighs=.86,calves=.89,arms=.87,point=1.05),
 "leggy":    dict(height=1.78,heads=7.6,legs=1.10,shoulders=.97,ribs=.94,waist=.92,hips=1.05,glutes=1.06,glute_drop=0.05,glute_width=0.35,glute_out=1.12,glute_top=0.6,bust=1.16,bust_drop=.40,bust_top=.55,thighs=1.0,calves=.95,arms=.90,point=1.05),
 "hourglass":dict(height=1.68,heads=6.8,legs=1.02,shoulders=1.03,ribs=.98,waist=.94,hips=1.17,glutes=1.4,glute_drop=0.45,glute_width=0.6,glute_out=1.06,glute_top=0.7,bust=1.38,bust_drop=.70,bust_spread=.50,bust_top=.6,bust_out=1.06,thighs=1.28,calves=1.08,arms=1.0),
 "pear":     dict(height=1.65,heads=6.9,shoulders=.94,ribs=.95,waist=1.02,hips=1.21,glutes=1.32,glute_drop=0.8,glute_width=1,glute_out=0.94,glute_top=0.2,bust=.72,bust_drop=.30,thighs=1.36,calves=1.20,arms=.98),
 "lean":     dict(height=1.74,heads=7.3,legs=1.06,shoulders=1.09,ribs=.99,waist=.98,hips=.93,glutes=0.84,glute_drop=0.05,glute_width=0.2,glute_out=1.06,glute_top=0.7,bust=.68,bust_drop=.15,bust_top=.5,thighs=.95,calves=1.02,arms=1.05,muscle=.60,point=1.03),
}
#   Dials that grow and shrink together, so a random woman looks like one person and not like mixed parts.
BUILD = dict(ribs=.5,waist=1.0,hips=.8,glutes=.9,bust=.6,thighs=1.0,calves=.7,arms=.9)
#   "fit" in a body file: small corrections along her height, for a woman who is matched to her own approved drawing. Off unless the file has it, see Tools/scout/scout.json. Every number is a factor, 1 changes nothing.
#     trunk [[height, half width, front, back], ...] from the hips to under the bust, leg [[height, center, half width, middle front to back, half depth], ...]: fractions of the modeling height, like TORSO_W and LEG in female_base.py.
#       One smooth bend runs through them, so use few points. arm [[place, thickness in meters], ...]: 0 shoulder, 1 elbow, 2 wrist
#     hand, chest (width above the bust), neck, neck_wide, neck_deep, shoulder_round, groove (middle line of the stomach), ankle, knee (the muscles that end above it): factors, 1 changes nothing   calf_blend, fold, hand_soft: how softly calf, seat and fingers join
#     slope, arm_down, head_forward: how much lower the neck end of the shoulder line and the shoulder joint sit, how far forward the head and the seat, in meters
#     bust_up: how much higher the bust sits, in meters. crotch_up: how much higher the legs begin, as a share of the height
#     head: a name from OUTLINES in anime_head.py   face: eye [across, up], nose [bridge up, bridge out, tip up, tip out], ear (moved in), in head units
#   Extra layers on top of the skin. Each one is its own mesh, so it can be hidden, swapped, lit or sliced alone.
#   A layer is: function(b, P) -> negative inside the painted region. b is the female_base module, P the points.
def _arm_marks(b, P):                                    # three glowing rings around each forearm, for spells and enchantments
    q = P-b.J["ForeArm"]; t = q@b.d2; r = b.np.sqrt(b.np.maximum((q**2).sum(-1)-t**2,0))        # r keeps the rings on the arm, away from the hips
    return b.np.maximum(b.np.minimum.reduce([abs(t-c)-w for c, w in ((.060,.0085),(.092,.0050),(.116,.0050))]),r-.070)
def _collar_mark(b, P): return b.np.maximum(abs(P[...,1]-b.y(.835))-.0060,P[...,0]-.045)
LAYERS = {"Enchant_Arms":(_arm_marks,"Glow"),"Enchant_Collar":(_collar_mark,"Glow")}
def clean(d):
    """Keep every dial inside its safe range, then keep the figure clearly adult (SAFE-1): waist narrower than hips and ribs."""
    o = {k: float(min(max(d.get(k,v[0]),v[1]),v[2])) for k, v in DIALS.items()}
    o["waist"] = min(o["waist"],o["hips"]*1.20,(o["ribs"]+o["shoulders"])/2*1.09); o["hips"] = max(o["hips"],o["shoulders"]*.86)
    if o["bust"] < .78 and (o["height"] < 1.62 or o["heads"] < 6.8): o["bust"] = .78                                     # a small bust only on a clearly grown, taller figure
    if o["bust"] > 1.2: o["bust_spread"] = max(o["bust_spread"],.35)                                                    # large sizes need room in the middle
    if o["glutes"] > 1.15: o["thighs"] = max(o["thighs"],.90+(o["glutes"]-1.15)*.4)                                      # a big backside needs a thigh that can carry it
    return {k: round(v,4) for k, v in o.items()}
def shape(kind="petite", seed=None, spread=1.0, **own):
    """kind: a body type or 'any'. seed: None for the type as designed. spread: 0 = no randomness, 1 = normal, 2 = wild. own: dials you set by hand, which always win."""
    r = random.Random(f"jonf-body-{kind}-{seed}"); fit = own.pop("fit",None)
    if kind == "any": kind = r.choice(sorted(TYPES)) if seed is not None else "petite"
    if kind not in TYPES: raise SystemExit(f"Unknown body type '{kind}'. Use one of: {', '.join(TYPES)}")
    bad = set(own)-set(DIALS)
    if bad: raise SystemExit(f"Unknown dials: {', '.join(sorted(bad))}")
    d = {k: TYPES[kind].get(k,v[0]) for k, v in DIALS.items()}
    if seed is not None:
        build = max(-2,min(2,r.gauss(0,1)))                     # slim to full, shared by the whole body
        for k, v in DIALS.items(): d[k] += spread*v[3]*(BUILD.get(k,0)*build+max(-2,min(2,r.gauss(0,1)))*(.75 if k in BUILD else 1))
    for k, a in own.items():
        if not DIALS[k][1] <= a <= DIALS[k][2]: raise SystemExit(f"{k}={a} is outside {DIALS[k][1]} to {DIALS[k][2]}")
        d[k] = a
    o = clean(d); return dict(dict(type=kind,seed=seed,**o),**({"fit":fit} if fit else {}))
def parse(s):
    if not s: return shape()
    if s.endswith(".json"): d = json.load(open(s)); return shape(d.pop("type","petite"),d.pop("seed",None),d.pop("spread",1.0),**d)
    k, _, n = s.partition(":"); return shape(k,int(n) if n else None)
def use(s): os.environ["JONF_BODY"] = s                         # call before importing female_base
#   No bra or built-in support: hangs lower and is flatter on top, more so on bigger sizes. Set JONF_SUPPORT=none to use it. Always worn with an opaque suit or top.
UNSUPPORTED = dict(bust_drop=.45,bust_top=-.30)
def unsupported(d): k = min(max(d["bust"],.6),1.3); return dict(d,**{n:round(min(max(d[n]+a*k,DIALS[n][1]),DIALS[n][2]),4) for n, a in UNSUPPORTED.items()})
def current(): d = parse(os.environ.get("JONF_BODY","")); return unsupported(d) if os.environ.get("JONF_SUPPORT") == "none" else d
def layers(): return [n for n in os.environ.get("JONF_LAYERS","").split(",") if n]    # JONF_LAYERS=Enchant_Arms,Enchant_Collar
def label(d): return "Female_Base" if d["type"] == "petite" and d["seed"] is None else "Female_"+d["type"].capitalize()+(f"_{d['seed']}" if d["seed"] is not None else "")
if __name__ == "__main__": print(json.dumps(parse(sys.argv[1] if len(sys.argv) > 1 else ""),indent=1))
