"""Puts the voices under a film. Films run without sound, but the game writes down who says what, when, and how far from the camera.
  python mix.py <play.txt> <film without sound> <folder with the cut lines> <out.mp4> [words]
With "words" the sentences also stand in the picture. Other sounds, from the log lines "JonF sound", are looked up in the same folder and in sounds= if it is given. Needs ffmpeg and numpy."""
import sys, os, re, json, wave, subprocess, tempfile, numpy as np
SR = 44100
def read(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
def dull(x, hz):
    a = 1-np.exp(-2*np.pi*hz/SR); o = np.empty_like(x); v = 0.
    for i, q in enumerate(x): v += a*(q-v); o[i] = v
    return o
def main(log, film, folder, out, words=False):
    with open(log,errors="ignore") as f: T = f.read()
    zero = float(re.search(r"JonF film starts ([\d.]+)",T)[1]); S = [(float(t)-zero,w,i,float(d)) for t,w,i,d in re.findall(r"JonF says ([\d.]+) (\S+) (\S+) ([\d.]+)",T)]
    L = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",film],capture_output=True,text=True,check=True).stdout); mix = np.zeros(int(L*SR)+SR,np.float32); text = {}; rows = []
    for w in {s[1] for s in S}:
        with open(os.path.join(folder,w+"_Voice.json"),encoding="utf-8") as f: text[w] = {l["id"]:l for l in json.load(f)["lines"]}
    last = {}
    for n,(t,w,i,d) in enumerate(S):
        if t < 0 or t > L: continue
        x = read(os.path.join(folder,text[w][i]["sound"]+".wav")); cut = next((u for u,v,_,_ in S[n+1:] if v == w),1e9)-t                # the same person starting again breaks off the line before
        x = x[:int(max(0,cut)*SR)] if cut*SR < len(x) else x; db = -42*min(1,max(0,d-140)/1900)**.8; x = x*10**(db/20)
        if d > 700: x = dull(x,max(2400,16000*(1-(d-350)/1550)))
        k = int(t*SR); x = x[:len(mix)-k]; mix[k:k+len(x)] += x; rows.append((t,min(t+len(x)/SR+.5,L),f"{w}: {text[w][i]['text']}")); print(f"{t:6.2f} {w:8} {i:16} {d:5.0f} cm")
    more = next((a[7:] for a in sys.argv if a.startswith("sounds=")),folder); rnd = np.random.default_rng(1)
    for t,n,v in re.findall(r"JonF sound ([\d.]+) (\S+) ([\d.]+)",T):
        t = float(t)-zero; p = os.path.join(more,n+".wav")
        if 0 <= t < L and os.path.exists(p): x = read(p)*float(v)*.55; r = rnd.uniform(.95,1.05); x = np.interp(np.arange(int(len(x)/r))*r,np.arange(len(x)),x).astype(np.float32); k = int(t*SR); x = x[:len(mix)-k]; mix[k:k+len(x)] += x
    mix = np.tanh(mix*1.1)*.95
    with tempfile.TemporaryDirectory() as D:
        with wave.open(D+"/a.wav","wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix*32767).astype(np.int16).tobytes())
        c = lambda t: f"{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}"
        for k in range(len(rows)-1): rows[k] = (rows[k][0],min(rows[k][1],rows[k+1][0]),rows[k][2])
        with open(D+"/s.ass","w") as f: f.write("[Script Info]\nPlayResX: 1280\nPlayResY: 720\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\nStyle: S,DejaVu Sans,30,&H00FFFFFF,&H00201018,-1,1,3,0,2,60,60,38\n[Events]\nFormat: Start, End, Style, Text\n"+"".join(f"Dialogue: {c(a)},{c(b)},S,{t}\n" for a,b,t in rows))
        v = ["-vf",f"ass={D}/s.ass","-c:v","libx264","-crf","21","-preset","medium","-pix_fmt","yuv420p"] if words else ["-c:v","copy"]
        subprocess.run(["ffmpeg","-y","-v","error","-i",film,"-i",D+"/a.wav",*v,"-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",out],check=True)
if __name__ == "__main__": main(*sys.argv[1:5],words="words" in sys.argv[5:])
