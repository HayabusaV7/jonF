"""The sword attacks, as paths of the blade seen from the eyes, and what the head does with them.  python moves.py <folder with Jon_Arms.npz> [sheet <clip> ...]
Writes Moonfall_Moves.txt for the game. Places in cm: forward, right, up from the eyes. Turns: the edge that cuts first, and the blade.
Every cut is made for one direction (angle: 0 left to right, 90 up, 180 right to left, -90 down) and the game turns the whole path to the direction it needs."""
import sys, os, json, math, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from grip import unit
FPS = 60; S_, C_ = lambda a: math.sin(math.radians(a)), lambda a: math.cos(math.radians(a))
def raw(p, b, e, l=0., left=None, cam=(0,0,0,0)): b = unit(b); e = unit(np.array(e,float)-b*(np.array(e,float)@b)); return dict(p=np.array(p,float),b=b,e=e,l=l,left=left,cam=np.array(cam,float))
def flat(p, a, lift, way, **k):
    """In a level sweep. a: where the blade points, 0 forward, 90 right. way: 1 to the right, -1 to the left."""
    return raw(p,(C_(a)*C_(lift),S_(a)*C_(lift),S_(lift)),(-way*S_(a),way*C_(a),0),**k)
def down(p, a, yaw=0., **k):
    """In a chop. a: 90 is straight up, 0 forward, above 90 behind him."""
    return raw(p,(C_(a)*C_(yaw),C_(a)*S_(yaw)+.0,S_(a)),(S_(a),0,-C_(a)),**k)
IDLE = lambda **k: raw((45,19,-20.5),(.36,-.30,.88),(.62,-.62,-.45),**k)
OFF = (26,-26,-62); GUARD = (38,-25,-33); BACK = (18,-36,-40)                         # places of the empty left hand: out of sight, in front, swung back for balance
# angle, [(seconds, pose)], when the blade bites, and how long a blade stuck in somebody waits there
CLIPS = {
 "Idle":(0,[(0,IDLE()),(.1,IDLE())],0,0),
 "Light_Fore":(180,[(0,IDLE()),(.060,flat((33,31,-16),84,46,-1,cam=(-.4,.8,-.6,0))),(.115,flat((27,36,-13),116,30,-1,cam=(-.8,2.0,-1.4,0))),(.150,flat((36,33,-15),92,17,-1,cam=(-.4,1.6,-1.0,0))),(.185,flat((51,21,-17),46,12,-1,cam=(.2,.2,.3,1))),(.215,flat((58,4,-17),0,11,-1,cam=(.5,-1.2,1.3,2))),(.245,flat((54,-12,-18),-44,7,-1,cam=(.5,-1.9,1.7,2))),(.285,raw((51,-21,-15),(.55,-.83,.05),(-.55,-.15,-.75),cam=(.3,-1.6,1.4,1))),(.345,raw((48,-24,-15),(.42,-.90,.02),(-.10,.05,-.98),cam=(.1,-.9,.8,0))),(.440,raw((47,-6,-25),(.48,-.74,.47),(.55,-.15,-.80))),(.580,IDLE())],.200,0),
 "Light_Back":(0,[(0,IDLE()),(.060,flat((36,-2,-19),-70,48,1,cam=(-.3,-.8,.6,0))),(.115,flat((31,-20,-15),-112,28,1,cam=(-.6,-2.0,1.4,0))),(.150,flat((39,-18,-16),-90,16,1,cam=(-.3,-1.5,1.0,0))),(.185,flat((52,-6,-17),-44,12,1,cam=(.2,-.2,-.3,1))),(.215,flat((58,9,-17),0,11,1,cam=(.5,1.2,-1.3,2))),(.245,flat((54,28,-18),44,8,1,cam=(.5,1.9,-1.7,2))),(.285,raw((53,38,-14),(.58,.81,.08),(-.45,.10,-.88),cam=(.3,1.5,-1.3,1))),(.345,raw((49,41,-15),(.44,.89,.08),(.15,-.05,-.98),cam=(.1,.8,-.7,0))),(.450,raw((45,31,-20),(.36,.38,.84),(.75,-.35,-.50))),(.580,IDLE())],.200,0),
 "Light_Down":(-90,[(0,IDLE()),(.070,down((36,20,-12),98,-4,cam=(1.2,0,.3,0))),(.130,down((28,17,-2),126,0,cam=(2.4,0,.6,0))),(.165,down((38,14,0),100,0,cam=(1.6,0,.4,0))),(.200,down((52,8,-4),58,-2,cam=(-.4,0,0,1))),(.230,down((59,4,-13),14,-3,cam=(-2.4,0,-.5,2))),(.262,down((57,3,-22),-10,-3,cam=(-3.2,0,-.8,2))),(.310,down((51,3,-29),-20,-4,cam=(-2.4,0,-.6,1))),(.390,down((47,6,-31),-20,-6,cam=(-1.2,0,-.3,0))),(.620,IDLE())],.215,0),
 "Charge":(-90,[(0,IDLE(left=GUARD)),(.120,down((38,19,-13),92,4,l=.4,left=GUARD)),(.240,down((31,15,-3),118,7,l=1,left=GUARD,cam=(.9,0,.5,-1))),(.350,down((28,14,0),128,9,l=1,left=GUARD,cam=(1.5,.3,.8,-2)))],0,0),
 "Heavy":(-90,[(0,down((28,14,0),128,9,l=1,cam=(1.5,.3,.8,-2))),(.070,down((23,14,5),142,9,l=1,cam=(3.2,.4,1.2,-3))),(.125,down((31,12,7),114,6,l=1,cam=(2.6,.3,.8,-1))),(.160,down((45,8,3),76,2,l=1,cam=(.6,0,.2,2))),(.190,down((57,4,-7),34,-1,l=1,cam=(-2.8,-.2,-.7,5))),(.215,down((61,1,-18),0,-3,l=1,cam=(-5.2,-.4,-1.6,7))),(.245,down((58,-1,-25),-13,-5,l=1,cam=(-6.0,-.6,-2.0,7))),(.300,down((52,-3,-31),-24,-6,l=1,cam=(-4.6,-.5,-1.6,5))),(.430,down((48,-1,-33),-26,-6,l=1,cam=(-2.6,-.3,-.9,2))),(.620,raw((45,10,-31),(.80,-.12,.25),(.25,.05,-.9),l=.4,left=GUARD,cam=(-.8,0,-.2,0))),(.860,IDLE())],.205,0),
 "Stab":(0,[(0,IDLE(left=OFF)),(.080,raw((34,25,-23),(.86,-.20,.42),(.42,0,-.86),left=GUARD,cam=(.2,1.0,-.5,0))),(.160,raw((21,27,-19),(.985,-.15,.10),(.10,0,-.985),left=GUARD,cam=(.5,2.0,-1.2,-3))),(.205,raw((34,22,-17),(.99,-.11,.10),(.10,0,-.99),left=GUARD,cam=(.2,1.0,-.5,0))),(.245,raw((68,11,-14),(.992,-.055,.10),(.10,0,-.99),left=BACK,cam=(-.5,-1.2,.9,6))),(.275,raw((76,7,-13.5),(.994,-.035,.10),(.10,0,-.99),left=BACK,cam=(-.8,-1.8,1.3,9))),(.345,raw((77,7,-13.5),(.994,-.035,.10),(.10,0,-.99),left=BACK,cam=(-.7,-1.5,1.1,8))),(.430,raw((60,13,-17),(.99,-.07,.11),(.11,0,-.99),left=GUARD,cam=(-.2,-.5,.4,3))),(.520,raw((42,18,-22),(.90,-.14,.40),(.40,0,-.90),left=GUARD)),(.700,IDLE(left=OFF))],.255,.10),
 "Draw":(0,[(0,raw((14,-6,-58),(-.35,-.30,-.88),(.90,-.10,-.30))),(.110,raw((26,2,-46),(-.10,-.62,-.72),(.95,-.20,0))),(.210,raw((44,14,-26),(.42,-.88,.10),(.85,.42,.2),cam=(.3,.6,.5,0))),(.310,raw((48,23,-20),(.55,.10,.84),(.83,.05,-.55),cam=(.5,.9,.3,0))),(.500,IDLE())],0,0),
 "Away":(0,[(0,IDLE()),(.110,raw((42,10,-28),(.30,-.90,.25),(.90,.35,0))),(.230,raw((24,-2,-46),(-.15,-.55,-.78),(.95,-.15,0))),(.330,raw((12,-8,-62),(-.35,-.25,-.90),(.90,-.10,-.30)))],0,0),
 "Bounce":(0,[(0,IDLE()),(.050,raw((38,26,-20),(.05,.45,.89),(.95,.0,-.05),cam=(1.0,.8,-1.2,-2))),(.140,raw((36,28,-22),(-.05,.52,.85),(.98,.0,.05),cam=(.5,.4,-.6,-1))),(.400,IDLE())],0,0)}
def quat(M):
    K = np.array([[M[0,0]-M[1,1]-M[2,2],0,0,0],[M[0,1]+M[1,0],M[1,1]-M[0,0]-M[2,2],0,0],[M[0,2]+M[2,0],M[1,2]+M[2,1],M[2,2]-M[0,0]-M[1,1],0],[M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1],M[0,0]+M[1,1]+M[2,2]]])/3; return np.linalg.eigh(K)[1][:,3]          # x y z w
def turn(q): x, y, z, w = q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def spline(t, T, Y):
    """Runs through every key without a stop and without swinging past it."""
    T, Y = np.array(T,float), np.array(Y,float); h = np.diff(T)[:,None]; d = np.diff(Y,axis=0)/h; m = np.zeros_like(Y)
    for i in range(1,len(T)-1): a, b = d[i-1], d[i]; w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; ok = a*b > 0; m[i] = np.where(ok,(w1+w2)/(w1/np.where(ok,a,1)+w2/np.where(ok,b,1)),0)
    i = np.clip(np.searchsorted(T,t,side="right")-1,0,len(T)-2); s = ((t-T[i])/(T[i+1]-T[i]))[:,None]; H = (T[i+1]-T[i])[:,None]; return (2*s**3-3*s**2+1)*Y[i]+(s**3-2*s**2+s)*H*m[i]+(-2*s**3+3*s**2)*Y[i+1]+(s**3-s**2)*H*m[i+1]
def bake(name):
    angle, K, hit, stick = CLIPS[name]; T = [k for k, _ in K]; Q = []
    for _, k in K: q = quat(np.stack([k["e"],np.cross(k["b"],k["e"]),k["b"]],1)); Q.append(-q if Q and q@Q[-1] < 0 else q)
    t = np.arange(round(T[-1]*FPS*2)+1)/(FPS*2); t = np.minimum(t,T[-1]); q = spline(t,T,Q); q /= np.linalg.norm(q,axis=1,keepdims=True); left = [k["left"] if k["left"] is not None else OFF for _, k in K]
    return dict(angle=angle,hit=hit,stick=stick,fps=FPS*2,p=spline(t,T,[k["p"] for _, k in K]),q=q,two=spline(t,T,[[k["l"]] for _, k in K])[:,0],left=spline(t,T,left),cam=spline(t,T,[k["cam"] for _, k in K]))
if __name__ == "__main__":
    out = sys.argv[1]; B = {n:bake(n) for n in CLIPS}; r = lambda a, n: np.round(a,n).tolist()
    json.dump(dict(weapon="Moonfall",clips={n:dict(angle=b["angle"],hit=b["hit"],stick=b["stick"],fps=b["fps"],p=r(b["p"],2),q=r(b["q"],5),two=r(b["two"],3),left=r(b["left"],2),cam=r(b["cam"],2)) for n, b in B.items()}),open(os.path.join(out,"Moonfall_Moves.txt"),"w"),separators=(",",":"))
    from grip import Arms, eye; A = Arms(os.path.join(out,"Jon_Arms.npz"))
    for n, b in B.items():
        w = []
        for p, q in zip(b["p"],b["q"]): M = turn(q); w.append(A.solve(dict(Right=A.holding("Right",eye(p/100),eye(M[:,2]),eye(M[:,0]))))[2]["Right"])
        w = np.array(w); print(f"{n:11} {len(w)/b['fps']:.2f} s  forearm {w[:,0].min():5.0f} to {w[:,0].max():4.0f}  bend {w[:,1].min():4.0f} to {w[:,1].max():3.0f}  side {w[:,2].min():4.0f} to {w[:,2].max():3.0f}  tip {np.linalg.norm(np.diff(b['p']+91*np.array([turn(q)[:,2] for q in b['q']]),axis=0),axis=1).max()*b['fps']/100:4.1f} m/s")
