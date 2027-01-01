"""Sword and fabric sounds, made from noise and ringing tones, so they are ours and free to sell.  python forge.py <out folder>
Writes S_Sword_*.wav and S_Cloth_*.wav, 44.1 kHz, one channel."""
import sys, os, wave, numpy as np
SR = 44100; out = sys.argv[1]; os.makedirs(out,exist_ok=True); rng = np.random.default_rng(11); T = lambda s: np.arange(int(s*SR))/SR
def band(x, lo, hi):
    """Keeps what lies between two pitches. lo, hi may change over time: one number per sample."""
    n, h = 2048, 512; w = np.hanning(n); x = np.pad(x,(n,n)); o = np.zeros_like(x); nn = np.zeros_like(x); f = np.fft.rfftfreq(n,1/SR); L = lambda a, i: a if np.isscalar(a) else a[min(max(i-n//2,0),len(a)-1)]
    for i in range(0,len(x)-n,h): a, b = max(L(lo,i),20), L(hi,i); g = 1/(1+(a/np.maximum(f,1))**6)/(1+(f/b)**6); o[i:i+n] += np.fft.irfft(np.fft.rfft(x[i:i+n]*w)*np.sqrt(g))*w; nn[i:i+n] += w*w
    return (o/np.maximum(nn,1e-3))[n:-n]
noise = lambda s: rng.standard_normal(int(s*SR))
def hump(t, peak, rise, fall): return np.where(t < peak,np.exp(-((t-peak)/rise)**2),np.exp(-((t-peak)/fall)**2))
def ring(t, f0, parts, dec, seed=0):
    """Struck steel: many tones that do not fit together, high ones die first."""
    r = np.random.default_rng(seed); o = np.zeros_like(t)
    for k, (m, a) in enumerate(parts): d = dec/(1+.35*k); o += a*np.sin(2*np.pi*f0*m*t*(1+.0006*np.sin(2*np.pi*(4+k)*t))+r.uniform(0,6))*np.exp(-t/d)
    return o
STEEL = [(1,.5),(2.76,.9),(5.40,.8),(8.93,.55),(13.34,.35),(18.6,.22),(4.1,.3),(7.2,.25)]
def put(a, b, at): i = int(at*SR); n = min(len(b),len(a)-i); a[i:i+n] += b[:n]; return a
def save(name, x, peak=.8):
    x = np.tanh(x/max(np.abs(x).max(),1e-9)*1.15); x = x/np.abs(x).max()*peak; k = int(.004*SR); x[:k] *= np.linspace(0,1,k); k = int(.02*SR); x[-k:] *= np.linspace(1,0,k)
    with wave.open(os.path.join(out,name+".wav"),"wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x*32767).astype(np.int16).tobytes())
def swish(length, peak, lo, hi, width, hum=0.):
    """Air around a blade: the pitch climbs until it is fastest and falls off behind."""
    t = T(length); e = hump(t,peak,width*.8,width*1.5); c = lo+(hi-lo)*hump(t,peak,width*1.2,width*1.6); return band(noise(length),c*.55,c*1.9)*e+.35*band(noise(length),c*2.2,c*4.5)*e**2+hum*np.sin(2*np.pi*np.cumsum(95+90*e)/SR)*e*.2+ring(t,1450,STEEL[:4],.10,3)*e*.05
def grain(length, n, lo, hi, d=.004, shape=lambda u: 1.):
    """Threads that snap one after the other."""
    o = np.zeros(int(length*SR))
    for at in np.sort(rng.uniform(0,length*.9,n)): q = T(d*rng.uniform(.6,2.2)); put(o,rng.standard_normal(len(q))*np.exp(-q/(d*.35))*rng.uniform(.25,1)*shape(at/length),at)
    return band(o,lo,hi)
save("S_Sword_Light",swish(.34,.155,420,1500,.045),.62); save("S_Sword_Stab",swish(.34,.20,650,2300,.040),.55); save("S_Sword_Heavy",swish(.52,.185,230,980,.068,1.)+.5*put(np.zeros(int(.52*SR)),swish(.4,.15,500,1700,.05),.03),.85)
def thud(length, f, d): t = T(length); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t/.018)))/SR)*np.exp(-t/d)
def flesh(length, wet, low): t = T(length); return thud(length,low,.060)*1.1+band(noise(length),180,1500)*np.exp(-t/.030)*1.3+wet*band(noise(length),500,2600)*hump(t,.05,.02,.07)*(.6+.4*np.sin(2*np.pi*31*t))*.8+ring(t,980,STEEL[:5],.05,5)*.10
save("S_Sword_Hit_Light",flesh(.34,.35,120)+put(np.zeros(int(.34*SR)),grain(.16,40,1200,7000),.0)*.5,.75); save("S_Sword_Hit_Heavy",flesh(.55,.8,68)*1.2+put(np.zeros(int(.55*SR)),thud(.3,48,.09),.02),.92); save("S_Sword_Hit_Stab",flesh(.42,.75,92)+put(np.zeros(int(.42*SR)),grain(.06,16,1500,8000),.0)*.4,.8)
t = T(.36); save("S_Sword_Out",band(noise(.36),350,2400)*hump(t,.10,.05,.10)*(.7+.3*np.sin(2*np.pi*24*t))+ring(t,1700,STEEL[:4],.16,6)*hump(t,.16,.08,.2)*.16,.5)
t = T(1.1); save("S_Sword_Clang",ring(t,620,STEEL,.34,1)*(1-np.exp(-t/.0008))+band(noise(1.1),1800,11000)*np.exp(-t/.010)*1.5+put(np.zeros(len(t)),ring(T(.7),655,STEEL,.16,2),.035)*.35+thud(1.1,150,.03)*.6,.8)
def slide(length, a, b): t = T(length); u = t/length; c = a+(b-a)*u; return (band(noise(length),c*.7,c*1.8)*(.55+.45*band(noise(length),20,90)/.1).clip(0,2))*np.sin(np.pi*np.clip(u*1.05,0,1))**.7
t = T(.85); save("S_Sword_Draw",put(np.zeros(len(t)),slide(.34,1500,5200),.0)*.8+put(np.zeros(len(t)),ring(T(.55),1180,STEEL,.30,7)*(1-np.exp(-T(.55)/.004)),.28)*.45,.6)
t = T(.5); save("S_Sword_Away",put(np.zeros(len(t)),slide(.30,4600,1500),.0)*.8+put(np.zeros(len(t)),thud(.12,210,.018)+band(noise(.12),700,3500)*np.exp(-T(.12)/.010),.30)*.9,.5)
def rip(length, n, lo, hi, rise): u = T(length)/length; e = np.clip(u/.06,0,1)*(1-u)**rise; return grain(length,n,lo,hi,.0035,lambda u: .5+.5*(1-u))*1.2+band(noise(length),lo*.8,hi*.8)*e*(.45+.55*np.abs(band(noise(length),25,120))*6).clip(0,1.6)*.5
save("S_Cloth_Grab",band(noise(.16),300,2800)*hump(T(.16),.04,.02,.04),.4); save("S_Cloth_Rip_1",rip(.26,90,900,7500,1.1),.6); save("S_Cloth_Rip_2",rip(.20,64,1100,9000,1.3),.58); save("S_Cloth_Rip_Off",rip(.62,300,700,8500,.8)+put(np.zeros(int(.62*SR)),band(noise(.18),200,1800)*hump(T(.18),.05,.02,.06),.40)*.9,.85); save("S_Cloth_Cut",rip(.15,80,1400,10000,.9)+put(np.zeros(int(.15*SR)),swish(.15,.05,900,3000,.03),0)*.6,.6)
print(len([f for f in os.listdir(out) if f.startswith(("S_Sword","S_Cloth"))]),"sounds")
