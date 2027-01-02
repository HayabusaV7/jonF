"""Cuts recorded takes into single voice lines and works out the mouth for every moment, from the word times that ElevenLabs sends along.
  python voices.py <folder with takes> <out folder>
A take is <anything>.json, the answer of creative_get_flow_run_status, and the sound next to it as <generation_id>.mp3. The lines and voices are in Tools/<who>/voice.json. In a take the lines stand in that order, with [long pause] between them.
Writes S_<Who>_VO_<Id>.wav and <Who>_Voice.json. Lines without a recording are left out, so the game never waits for one. Needs numpy, and ffmpeg outside of Blender."""
import os, sys, re, json, glob, subprocess, wave, numpy as np
T = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); WHO = ("brawler","smith","scout","singer","seer"); SR = 44100
PAIRS = {"th":("L",1),"ng":("L",1),"ll":("L",1),"tt":("L",1),"oo":("U",1.4),"ou":("U",1.4),"ow":("O",1.4),"wh":("U",1),"ee":("E",1.4),"ea":("E",1.4),"sh":("U",1),"ch":("U",1),"igh":("A",1.6),"ck":(None,.4),"gh":(None,.3)}
ONE = {"a":("A",1.3),"e":("E",1.),"i":("I",1.1),"y":("I",1.),"o":("O",1.3),"u":("U",1.),"w":("U",1.),"q":("U",1.),"m":("Rest",1.),"b":("Rest",1.),"p":("Rest",1.),"f":("F",1.),"v":("F",1.),"l":("L",.7),"t":("L",.7),"d":("L",.7),"n":("L",.7),"s":("I",.8),"z":("I",.8),"c":("I",.5),"x":("I",.8),"j":("I",.8)}
def mouths(word):
    """Mouths of one word with their share of its time."""
    w = re.sub(r"[^a-z]","",word.lower()); o = []; i = 0
    if len(w) > 2 and w.endswith("e") and w[-2] not in "aeiou": w = w[:-1]                                # the silent e of "smile"
    while i < len(w):
        m, n = next(((PAIRS[w[i:i+k]],k) for k in (3,2) if w[i:i+k] in PAIRS),None) or (ONE.get(w[i],(None,.4)),1); i += n
        if m[0] is None:
            if o: o[-1][1] += m[1]
        elif o and o[-1][0] == m[0]: o[-1][1] += m[1]*.6
        else: o.append([m[0],m[1]])
    return o or [["E",1.]]
LOUD = {"laugh":"Open","yawn":"Open","gasp":"O","sigh":"O","giggle":"E","chuckle":"E","groan":"O","exhale":"U","grunt":"A","scream":"Open","cries out":"Open","cry of":"Open"}
def track(words, t0, end):
    """[second from the start of the line, mouth]"""
    o = []; put = lambda t, m: o.append([round(max(t,0),3),m]) if not o or o[-1][1] != m else None; last = 0.
    for w in words:
        a, b = w["start"]-t0, w["end"]-t0
        if w["text"].startswith("[") or w["text"].endswith("]"): continue
        if a-last > .07: put(last,"Rest")
        q = mouths(w["text"]); s = sum(x[1] for x in q); t = a; d = min(b-a,.13*len(q)+.16)               # a drawn out word holds its end, not every letter
        for m, k in q: put(t,m); t += d*k/s
        last = b
    put(last,"Rest"); return o
def sound(path):
    """One channel at 44100 a second. With Blender's own decoder where there is one, otherwise with ffmpeg."""
    try: import aud
    except ImportError: r = subprocess.run(["ffmpeg","-v","error","-i",path,"-f","s16le","-ac","1","-ar",str(SR),"-"],capture_output=True,check=True).stdout; return np.frombuffer(r,np.int16).astype(np.float32)/32768
    q = aud.Sound(path); rate = q.specs[0]; d = np.array(q.data(),np.float32); d = d.mean(1) if d.ndim > 1 else d; n = int(len(d)*SR/rate); return d if rate == SR else np.interp(np.arange(n)*rate/SR,np.arange(len(d)),d).astype(np.float32)
def guess(x, say):
    """Word times for a take that came without them: the long pauses are the longest quiet parts that also leave every line about as long as its text, and inside a line each word gets time by its letters."""
    h = int(.02*SR); e = np.sqrt((x[:len(x)//h*h].reshape(-1,h)**2).mean(1)); on = np.convolve(e > max(.008,np.percentile(e,95)*.06),np.ones(3),"same") > 1; t = h/SR
    k = np.flatnonzero(np.diff(np.r_[0,on.astype(int),0])); run = [[a*t,b*t] for a, b in zip(k[::2],k[1::2]) if b-a > 2]; gap = [(run[i][1],run[i+1][0]) for i in range(len(run)-1) if run[i+1][0]-run[i][1] > .3]
    L = [l.split() for l in re.split(r"\s*\[long pause\]\s*",say.strip())]; L = [re.findall(r"\[[^\]]*\]|[^\s\[]+"," ".join(l)) for l in L]; n = len(L)
    big = lambda w: (sum(c.isalpha() for c in w)+1.5+(4 if w[-1] in ".!?," else 0)) if w[0] != "[" else 12 if any(q in w for q in LOUD) else 8 if w == "[pause]" else 0
    size = [sum(map(big,l)) for l in L]; per = (sum(b-a for a, b in run))/sum(size); best = {(0,-1):(0.,None)}                                       # (lines done, last gap used)
    G = gap+[(run[-1][1],run[-1][1])]
    for i in range(n):
        for g in range(len(G)):
            if (i == n-1) != (g == len(G)-1): continue
            o = [(c+abs(G[g][0]-(G[p][1] if p >= 0 else run[0][0])-size[i]*per)*.35-(min(1.6,G[g][1]-G[g][0]) if i < n-1 else 0),p) for (j,p),(c,_) in best.items() if j == i and p < g]
            if o: best[(i+1,g)] = min(o)
    k = len(G)-1; ends = []
    for i in range(n,0,-1): ends.append(k); k = best[(i,k)][1]
    ends = ends[::-1]; W = []
    for i, l in enumerate(L):
        a = G[ends[i-1]][1] if i else run[0][0]; b = G[ends[i]][0]; R = [(max(p,a),min(q,b)) for p, q in run if q > a and p < b]; R = R or [(a,b)]; total = sum(q-p for p, q in R); s = sum(map(big,l)); u = 0.
        def at(v):                                                                                     # v seconds of sound into the line
            for p, q in R:
                if v <= q-p+1e-6: return p+v
                v -= q-p
            return R[-1][1]
        if i: W += [dict(text="[long"),dict(text="pause]")]
        for w in l: d = big(w)*total/s; W += [dict(text=w,start=at(u+.001),end=at(u+d))]; u += d
    return W
def main(src, out):
    os.makedirs(out,exist_ok=True); V = {w:json.load(open(os.path.join(T,w,"voice.json"),encoding="utf-8")) for w in WHO}; by = {v["voice_id"]:w for w, v in V.items()}; done = {w:{} for w in WHO}; plain = lambda s: re.sub(r"\s+"," ",re.sub(r"\[[^\]]*\]","",s)).strip()
    key = lambda s: re.sub(r"[^a-z]","",plain(s).lower())
    for f in sorted(glob.glob(os.path.join(src,"*.json"))):
        for m in json.load(open(f,encoding="utf-8")).get("media",[]):
            p = os.path.join(src,m["generation_id"]+".mp3"); who = by.get((m.get("voice") or {}).get("voice_id"))
            if not who or not os.path.exists(p) or not (m.get("words") or "[long pause]" in m.get("prompt","")): continue
            x = sound(p); W = m.get("words") or guess(x,m["prompt"]); lines = {key(l["say"]):l for l in V[who]["lines"]}; cut = [[]]; i = 0
            while i < len(W):
                if W[i]["text"] == "[long": cut.append([]); i += 2; continue
                cut[-1].append(W[i]); i += 1
            for n, c in enumerate(cut):
                l = lines.get(key(" ".join(w["text"] for w in c)))
                if not l: print("unknown line",who,plain(" ".join(w["text"] for w in c))); continue
                lo = cut[n-1][-1]["end"]+.03 if n else 0.; hi = cut[n+1][0]["start"]-.02 if n+1 < len(cut) else len(x)/SR; a, b = int(lo*SR), int(hi*SR); y = x[a:b]; h = int(.01*SR); e = np.sqrt(np.convolve(y*y,np.ones(h)/h,"same")); on = np.flatnonzero(e > max(.012,e.max()*.035))
                w0 = int((next(w["start"] for w in c if not w["text"].startswith("["))-lo)*SR); w1 = int((c[-1]["end"]-lo)*SR); s0 = max(0,min(on[0] if len(on) else w0,w0)-int(.03*SR)); s1 = min(len(y),max(on[-1] if len(on) else w1,w1-int(.15*SR))+int(.09*SR)); z = y[s0:s1].copy()
                r = np.sqrt((z*z)[np.abs(z) > .01].mean()); z *= min(.11/r,.97/np.abs(z).max()); k = int(.012*SR); z[:k] *= np.linspace(0,1,k); k = int(.05*SR); z[-k:] *= np.linspace(1,0,k); t0 = lo+s0/SR; name = f"S_{V[who]['lines'] and who.capitalize()}_VO_{l['id']}"
                with wave.open(os.path.join(out,name+".wav"),"wb") as q: q.setnchannels(1); q.setsampwidth(2); q.setframerate(SR); q.writeframes((z.clip(-1,1)*32767).astype(np.int16).tobytes())
                M = track(c,t0,len(z)/SR); tag = re.match(r"\[([^\]]*)\]",l["say"]); big = next((v for k_, v in LOUD.items() if tag and k_ in tag.group(1)),None); first = next(w["start"] for w in c if not w["text"].startswith("["))-t0
                if big and first > .25: M = [[.03,big]]+[q for q in M if q[0] >= first-.01 or q[1] != "Rest"]
                done[who][l["id"]] = dict(id=l["id"],text=plain(l["say"]),sound=name,seconds=round(len(z)/SR,3),mouths=M)
    for w in WHO:
        L = [done[w][l["id"]] for l in V[w]["lines"] if l["id"] in done[w]]; json.dump(dict(name=w.capitalize(),lines=L),open(os.path.join(out,w.capitalize()+"_Voice.json"),"w",encoding="utf-8"),indent=1,ensure_ascii=False); miss = [l["id"] for l in V[w]["lines"] if l["id"] not in done[w]]; print(w,len(L),"lines,",round(sum(l["seconds"] for l in L)),"s","missing: "+", ".join(miss) if miss else "")
if __name__ == "__main__": main(*sys.argv[1:3])
