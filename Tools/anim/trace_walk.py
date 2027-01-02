"""Reads a walk out of reference videos: where every joint is in each picture, folded into one step cycle and written as a few waves per joint.
  python trace_walk.py <side.mp4> <front.mp4> <name> <pose_landmark_heavy.tflite>      adds <name> to gaits.json
The side view walks to the right, the front view comes toward the camera. The model is in the npm package @mediapipe/pose. Needs ai-edge-litert and ffmpeg."""
import sys, os, json, subprocess, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); N = 4          # waves per joint
def pictures(p):
    w, h = map(int,subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",p],capture_output=True,text=True).stdout.split()[0].strip(",").split(",")[:2]); r = subprocess.run(["ffmpeg","-v","error","-i",p,"-map","0:v:0","-vf","fps=24","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout; return np.frombuffer(r,np.uint8).reshape(-1,h,w,3)
def landmarks(V, model):
    """x, y in pixels for 33 points per picture, and the same in meters around the hips. The square around her follows her from picture to picture."""
    from ai_edge_litert.interpreter import Interpreter
    I = Interpreter(model_path=model,num_threads=4); I.allocate_tensors(); i = I.get_input_details()[0]["index"]; O = I.get_output_details(); L = next(o["index"] for o in O if list(o["shape"]) == [1,195]); W = next(o["index"] for o in O if list(o["shape"]) == [1,117]); h, w = V.shape[1:3]; c, s = np.array([w/2,h/2]), h*1.12; A, B = [], []
    for f, im in enumerate(V):
        for _ in range(4 if f == 0 else 1):
            x0, y0 = c-s/2; q = Image.fromarray(im).transform((256,256),Image.Transform.AFFINE,(s/256,0,x0,0,s/256,y0),Image.Resampling.BILINEAR,fillcolor=tuple(int(v) for v in im[2,2])); I.set_tensor(i,(np.asarray(q,np.float32)/255)[None]); I.invoke(); p = I.get_tensor(L).reshape(39,5); xy = p[:,:2]/256*s+[x0,y0]; hip, top = xy[33], xy[34]; r = np.linalg.norm(top-hip); c, s = c*.5+hip*.5, s*.5+2.5*r*.5
        A.append(xy[:33]); B.append(I.get_tensor(W).reshape(39,3)[:33])
    return np.array(A), np.array(B)
def smooth(x, k=3): g = np.exp(-.5*(np.arange(-6,7)/(k/2))**2); g /= g.sum(); p = np.pad(x,((6,6),)+((0,0),)*(x.ndim-1),"edge"); return np.apply_along_axis(lambda v: np.convolve(v,g,"valid"),0,p)
def period(s, lo=16, hi=44):
    """Pictures per cycle, from how well the signal fits onto itself."""
    s = s-s.mean(); best = (-9,0)
    for T in np.arange(lo,min(hi,len(s)*.72),.1): t = np.arange(len(s)); M = np.stack([f(2*np.pi*k*t/T) for k in (1,2,3) for f in (np.cos,np.sin)]+[np.ones(len(s)),t/len(s)],1); q = np.linalg.lstsq(M,s,rcond=None)[0]; best = max(best,(-((s-M@q)**2).sum()-1e-9*T,T))
    return best[1]
def waves(x, ph, n=N): M = np.stack([np.ones(len(ph))]+[f(2*np.pi*k*ph) for k in range(1,n+1) for f in (np.cos,np.sin)],1); return np.linalg.lstsq(M,x,rcond=None)[0]
ang = lambda v: np.degrees(np.arctan2(v[:,0],v[:,1]))          # from straight down, positive to the front
def main(side, front, name, model):
    G = {}; P, _ = landmarks(pictures(side),model); P = smooth(P,2.2); H = np.median(np.abs(P[:,27:29,1].max(1)-P[:,0,1]))*1.09; hip = (P[:,23]+P[:,24])/2; an = lambda i: (P[:,i]-hip)/H                # her height in pixels is the measure
    s = (P[:,28,0]-P[:,27,0])/H; T = period(s); t = np.arange(len(s)); f = waves(s,t/T,1); ph0 = np.arctan2(f[2],f[1])/(2*np.pi); ph = (t/T-ph0)%1                # phase 0: her right foot is furthest in front
    G["seconds"] = round(T/24,3); G["step"] = round(float((s.max()-s.min())/2),4)
    for k, (sh, el, wr, hi_, kn, a, he, to) in {"r":(12,14,16,24,26,28,30,32),"l":(11,13,15,23,25,27,29,31)}.items():
        u = (ph if k == "r" else (ph+.5)%1); th, shn = ang(P[:,kn]-P[:,hi_]), ang(P[:,a]-P[:,kn]); up, fo = ang(P[:,el]-P[:,sh]), ang(P[:,wr]-P[:,el]); ft = np.degrees(np.arctan2(P[:,to,1]-P[:,he,1],P[:,to,0]-P[:,he,0]))
        for n, x in (("thigh",th),("knee",th-shn),("arm",up),("elbow",fo-up),("foot",ft),("lift",(P[:,27:29,1].max(1)-P[:,a,1])/H)): G.setdefault(n,[]).append(waves(x,u))
    sh = (P[:,11]+P[:,12])/2; G["lean"] = [waves(ang((sh-hip)*[1,-1]),ph)]; G["bob"] = [waves(-(hip[:,1]-np.polyval(np.polyfit(t,hip[:,1],1),t))/H,ph)]; G["nod"] = [waves(np.degrees(np.arctan2(P[:,0,1]-(P[:,7,1]+P[:,8,1])/2,P[:,0,0]-(P[:,7,0]+P[:,8,0])/2)),ph)]
    P, W = landmarks(pictures(front),model); P, W = smooth(P,2.2), smooth(W,2.5); H = np.median(np.abs(P[:,27:29,1].max(1)-P[:,0,1]))*1.09; d = (P[:,28,1]-P[:,27,1])/H; T2 = period(d); t = np.arange(len(d)); f = waves(d,t/T2,1); ph = (t/T2-np.arctan2(f[2],f[1])/(2*np.pi))%1; hip = (P[:,23]+P[:,24])/2; G["seconds_front"] = round(T2/24,3)   # in the front view the front foot is lower in the picture
    tilt = lambda a, b: np.degrees(np.arctan2(P[:,a,1]-P[:,b,1],np.abs(P[:,a,0]-P[:,b,0]))); base = np.polyval(np.polyfit(t,hip[:,0],1),t); mid = (P[:,11,0]+P[:,12,0])/2
    G["roll"] = [waves(tilt(23,24),ph)]; G["shoulders"] = [waves(tilt(11,12),ph)]; G["sway"] = [waves((hip[:,0]-base)/H,ph)]; G["chest"] = [waves((mid-base)/H,ph)]; yaw = lambda a, b: np.degrees(np.arctan2(W[:,a,2]-W[:,b,2],np.abs(W[:,a,0]-W[:,b,0]))); G["hips_yaw"] = [waves(yaw(23,24),ph)]; G["chest_yaw"] = [waves(yaw(11,12),ph)]
    G["line"] = [round(float(np.median(((P[:,i,0]-base)*g/H)[P[:,i,1] > P[:,55-i,1]])),4) for i, g in ((27,1),(28,-1))]; G["hands"] = [round(float(np.median((P[:,i,0]-base)*g/H)),4) for i, g in ((15,1),(16,-1))]; G["hip_width"] = round(float(np.median((P[:,23,0]-P[:,24,0])/H)),4)
    for k, v in G.items():
        if isinstance(v,list) and isinstance(v[0],np.ndarray): G[k] = [round(float(x),4) for x in np.mean(v,0)]
    p = os.path.join(HERE,"gaits.json"); J = json.load(open(p)) if os.path.exists(p) else {}; J[name] = G; json.dump(J,open(p,"w"),indent=1); print(name); [print(" ",k,v) for k, v in G.items()]
if __name__ == "__main__": main(*sys.argv[1:5])
