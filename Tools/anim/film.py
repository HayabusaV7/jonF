"""The preview film of the walks and habits. python film.py <out folder> [part/parts]  then ffmpeg puts the pictures together. Draws without Unreal, see preview.py."""
import os, sys, math, numpy as np, rig, preview as pv, expressions as E
from life import Life
from PIL import Image, ImageDraw, ImageFont
W, H = 1280, 720; font = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",n); WHO = ("brawler","smith","scout"); sm = lambda t: (lambda u: u*u*(3-2*u))(min(max(t,0.),1.))
def stool(st, at, h=.448, r=.18):
    a = np.arange(20)*2*math.pi/20; ring = lambda R, z: np.stack([at[0]+R*np.cos(a),at[1]+R*np.sin(a),np.full(20,z)],1); tx = np.zeros((2,2,3),np.uint8); tx[:] = (134,88,58)
    for lo, hi, R in [(h-.045,h,r)]: v = np.concatenate([ring(R,lo),ring(R,hi),[[*at,lo],[*at,hi]]]); i = np.arange(20); j = (i+1)%20; t = np.concatenate([np.stack([i,j,j+20],1),np.stack([i,j+20,i+20],1),np.stack([i+20,j+20,np.full(20,41)],1),np.stack([j,i,np.full(20,40)],1)]); st.add(v,t,np.zeros((len(t),3,2)),tx,False); st.ground(v)
    for q in (.78,2.36,3.93,5.5):
        c = np.array([at[0]+.11*math.cos(q),at[1]+.11*math.sin(q)]); e = np.array([at[0]+.17*math.cos(q),at[1]+.17*math.sin(q)]); b = np.array([[1,1],[-1,1],[-1,-1],[1,-1]])*.018; v = np.concatenate([np.c_[e+b,np.zeros(4)],np.c_[c+b,np.full(4,h-.03)]]); t = np.array([(i,(i+1)%4,4+(i+1)%4) for i in range(4)]+[(i,4+(i+1)%4,4+i) for i in range(4)]); st.add(v,t,np.zeros((8,3,2)),tx,False); st.ground(v)
class Scene:
    def __init__(s): s.L = {}
    def look(s, L): return s.L.setdefault(L.A.name,None) or s.L.__setitem__(L.A.name,pv.Look(L.A)) or s.L[L.A.name]
    def draw(s, st, L, f): D, P, pos, yaw, mood, lid = L.frame(f); m = E.MOODS[mood]; s.look(L).draw(st,D,P,(pos[0],pos[1],0),yaw,(*m,lid))
def label(I, xy, text, n=20, fill=(255,255,255)): d = ImageDraw.Draw(I); d.text(xy,text,font=font(n),fill=fill,stroke_width=3,stroke_fill=(30,24,30),anchor="mm")
def walks():
    Ls = [Life(w,(x,0),0,i) for i, (w, x) in enumerate(zip(WHO,(-1.05,0,1.05)))]; [L.go((L.pos[0],-9)) for L in Ls]; n = 165
    def at(f, S):
        y = -1.10*f/30; az = -38+46*sm(f/n); st = pv.Stage(pv.Cam((0,y,.86),az,2.15,(W,H),5,2,6.2)); [S.draw(st,L,f) for L in Ls]; I = st.done(); label(I,(W/2,H-34),"Three walks: Brawler struts, Smith is heavy and steady, Scout is light and quick",20); return I
    return n,at
def alone():
    B = Life("brawler",(-3.2,.9),60,1).go((-1.35,-.25),8).wait(.2).play("ShadowBox").go((-1.75,.55),12).play("SitKnee",1.5).wait(.2).play("Laugh").wait(4)
    S = Life("smith",(-1.15,1.5),40,2); k = S.A.K; seat = (.35,.95); S.go((seat[0],seat[1]-.37*k),0).play("WipeBrow").play("SitStool",1.).wait(.3).play("CrossArms").wait(4)
    T = Life("scout",(3.3,-.1),-90,3).go((1.75,-.45),-14).play("ShadeEyes").go((1.85,.35),-6).play("Kneel").wait(.2).play("Wave").wait(4); n = 30*25
    def at(f, Sc):
        t = f/n; st = pv.Stage(pv.Cam((.20,.1,.80),-7+14*sm(t),2.62-.15*sm(t),(W,H),7,2,7.)); stool(st,seat); [Sc.draw(st,L,f) for L in (B,S,T)]; I = st.done(); label(I,(W/2,H-34),"Left alone, each one finds her own things to do",20); return I
    return n,at
def faces():
    R = [(("brawler","ScratchHead"),("smith","Yawn"),("scout","Chat")),(("brawler","Yawn"),("smith","Laugh"),("scout","LookAround"))]; Ls = [[Life(w,(0,0),0,7+i).play(c).wait(3) for i, (w, c) in enumerate(r)] for r in R]; n1 = 145; n = n1*2
    def at(f, S):
        r = f//n1; I = Image.new("RGB",(W,H)); w = W//3
        for i, L in enumerate(Ls[r]): K = L.A.K; st = pv.Stage(pv.Cam((0,0,1.24*K),(-24,-16,20)[i],1.02*K,(w,H),3,2,3.6)); S.draw(st,L,f%n1); I.paste(st.done(),(i*(w+1),0)); label(I,(i*(w+1)+w//2,H-34),R[r][i][1].replace("ScratchHead","Scratches her head").replace("LookAround","Looks around").replace("Yawn","Yawns").replace("Laugh","Laughs").replace("Chat","Talks"),20)
        return I
    return n,at
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out,exist_ok=True); i, m = (int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "0/1").split("/")); S = Scene(); base = 0; step = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for scene in (walks,alone,faces):
        n, at = scene()
        for f in range(n):
            g = base+f
            if g%step or (g//step)%m != i or os.path.exists(os.path.join(out,f"f_{g:05d}.jpg")): continue
            at(f,S).save(os.path.join(out,f"f_{g:05d}.jpg"),quality=93)
        base += n
    print("done",base)
