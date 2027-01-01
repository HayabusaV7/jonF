"""How Jon's arms follow what he holds. Plain numpy. Unreal/Source/JonF/JfArms.cpp does the same sums: change both or neither.
Everything here is in the space of the arms: meters, he looks along -Y, his left is +X, up is +Z, and the eyes are at the origin. The game uses cm, forward, right, up: see eye().
A sword in a fist: the blade leaves on the thumb side, the knuckles point where the edge cuts, and the grip lies a little across the palm."""
import os, sys, json, math, numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","shared")); import hands as HD
unit = lambda v: np.asarray(v,float)/max(np.linalg.norm(v),1e-12)
eye = lambda p: np.array([-p[1],-p[0],p[2]],float)            # forward, right, up to the space of the arms, or a direction. Lengths stay as they are
SHOULDER = dict(Right=(-7,20,-27),Left=(-7,-20,-27))          # cm, from the eyes
WRIST = math.radians(42)
SLANT, REACH = (math.radians(12),math.radians(62)), .985      # how far across the palm a grip may lie, and how straight an arm may get
ELBOW = dict(Right=(8,30,-45),Left=(8,-30,-45))                # about where the elbow is, to judge how the grip should lie
POLE = dict(Right=(-.35,.62,-1.),Left=(-.35,-.62,-1.))        # where elbows point
FIST, HOLD = 1.16, dict(Index=.96,Middle=1.,Ring=1.04,Pinky=1.10,Thumb=1.05)
class Arms:
    def __init__(s, npz):
        D = np.load(npz); M = json.loads(bytes(D["meta"]).decode()); s.names = [b[0] for b in M["bones"]]; s.ix = {n:i for i, n in enumerate(s.names)}; s.par = [s.ix.get(b[1],-1) if b[1] else -1 for b in M["bones"]]; s.H = np.array([b[2] for b in M["bones"]],float); s.T = np.array([b[3] for b in M["bones"]],float)
        s.parts = [(n,m,D[f"{i}_v"],D[f"{i}_w"]) for i, (n, m) in enumerate(M["parts"])]; s.hand = {S:HD.Hand(s.ix,s.H,s.T,S) for S in ("Right","Left")}; s.mid = {S:s.middle(S) for S in s.hand}
    def fingers(s, S, curl):
        """Places and turns of the fingers in the space of a resting hand."""
        D, P = {S+"Hand":np.eye(3)}, {S+"Hand":s.H[s.ix[S+"Hand"]]}
        for n in s.names:
            if n.startswith(S+"Hand") and n != S+"Hand": q = s.names[s.par[s.ix[n]]]; k = curl if isinstance(curl,(int,float)) else curl[n[len(S)+4:-1]]; P[n] = P[q]+D[q]@(s.H[s.ix[n]]-s.H[s.ix[q]]); D[n] = D[q]@s.hand[S].finger(n,k)
        return D, P
    def middle(s, S):
        """Where a grip runs through a closed fist, seen from the wrist: between the second finger bones and the palm."""
        D, P = s.fingers(S,{k:v*FIST for k, v in HOLD.items()}); h = s.hand[S]; w = s.H[s.ix[S+"Hand"]]; a = np.mean([(P[f"{S}Hand{f}2"]+P[f"{S}Hand{f}3"])/2 for f in ("Index","Middle","Ring")],0); b = np.mean([s.H[s.ix[f"{S}Hand{f}1"]] for f in ("Index","Middle","Ring")],0)-h.along*.030; return (a*.50+b*.50)-w
    def around(s, S, blade, edge, grip=None):
        """Turn of a hand that holds a grip. The grip lies more or less across the palm, whatever suits the arm best: square for a raised sword, slanted when the blade goes on where the arm ends."""
        h = s.hand[S]; b, e = unit(blade), unit(edge-unit(blade)*(edge@unit(blade))); a = math.radians(20)
        if grip is not None: f = unit(grip-eye(np.array(ELBOW[S])/100.)); x, y = f@e, f@b; a = min(max(math.atan2(y,max(x,.05)),SLANT[0]),SLANT[1])
        al = e*math.cos(a)+b*math.sin(a); th = b*math.cos(a)-e*math.sin(a); g = np.sign(np.cross(h.along,h.thumb)@h.palm); return np.stack([al,th,np.cross(al,th)*g],1)@np.stack([h.along,h.thumb,np.cross(h.along,h.thumb)*g],1).T
    def solve(s, want):
        """want: per side a dict: w (place of the wrist), D (turn of the hand), curl (one number, or one per finger). Returns turns and places of all bones, and how far each wrist is from a healthy one in degrees."""
        n = len(s.names); D, P = np.stack([np.eye(3)]*n), s.H.copy(); bad = {}
        for S, q in want.items():
            h, i = s.hand[S], lambda k: s.ix[S+k]; A = eye(np.array(SHOULDER[S])/100.); A0, E0, W0 = s.H[i("Arm")], s.H[i("ForeArm")], s.H[i("Hand")]; l1, l2 = np.linalg.norm(E0-A0), np.linalg.norm(W0-E0); W = q["w"]; v = W-A; d = np.linalg.norm(v); most = (l1+l2)*REACH
            A1 = A
            if d > most: A = A+unit(v)*(d-most); v = W-A; d = most
            u = unit(v); pole = eye(np.array(POLE[S])); p = unit(pole-u*(pole@u)); c = np.clip((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1); E = A+u*l1*c+p*l1*math.sqrt(1-c*c)
            al = unit(q["D"]@h.along); f = unit(W-E); g = math.acos(np.clip(f@al,-1,1))                # a wrist never bends further than WRIST: then the elbow moves instead
            if g > WRIST: f = HD.turn(unit(np.cross(al,f)),WRIST)@al; E = W-f*l2
            A = A1; up = unit(E0-A0); fm = lambda a, b: np.stack([unit(a),unit(b-unit(a)*(b@unit(a))),np.cross(unit(a),unit(b-unit(a)*(b@unit(a))))],1)
            bend = lambda a, b: np.cross(a,b); pl0 = bend(E0-A0,np.array([0,-1.,0])); pl = bend(E-A,W-E); pl = pl if np.linalg.norm(pl) > 1e-6 else np.array([1.,0,0]); Da = fm(E-A,pl)@fm(E0-A0,pl0).T; Df = HD.arc(Da@(W0-E0),W-E)@Da; (deg, be, si), tw = h.read(Df,q["D"]); bad[S] = (deg,be,si)
            Da = Da@(np.eye(3)+(np.linalg.norm(E-A)/l1-1)*np.outer(up,up))                       # the shoulder stays where it is, out of sight, and the sleeve is long enough for that
            def put(k, d_, p_): D[i(k)], P[i(k)] = d_, p_
            put("Arm",Da,A); put("ForeArm",Df,E); put("Hand",q["D"],W)
            for k in (1,2): put(f"ForeArmTwist{k}",h.twist(Df,tw,k),E+Df@(s.H[i(f"ForeArmTwist{k}")]-E0))
            cu = q["curl"]; cu = cu if isinstance(cu,dict) else {f:cu for f in HOLD}
            for m in s.names:
                if m.startswith(S+"Hand") and m != S+"Hand": a = s.ix[m]; b = s.par[a]; P[a] = P[b]+D[b]@(s.H[a]-s.H[b]); D[a] = D[b]@h.finger(m,cu[m[len(S)+4:-1]])
        return D, P, bad
    def holding(s, S, grip, blade, edge, along=0.):
        """along: how far down the grip this hand sits, in meters."""
        D = s.around(S,blade,edge,grip); return dict(w=grip+unit(blade)*along-D@s.mid[S],D=D,curl={k:v*FIST for k, v in HOLD.items()})
    def skin(s, D, P):
        M = P-np.einsum("nij,nj->ni",D,s.H); return [(n,m,np.einsum("vb,bij,vj->vi",w,D,v,optimize=True)+w@M) for n, m, v, w in s.parts]
