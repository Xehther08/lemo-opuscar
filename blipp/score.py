"""A cue-aligned underscore, composed from the episode's beats: works offline and always hits the picture.
bed(sections, total): sections = [(start, mood)], mood in curious | tense | hush | build | impact | wonder | end."""
import numpy as np
from scipy import signal
from .sfx import SR, noise, env, Bus
hz = lambda m: 440*2**((m-69)/12)

def piano(m, d=2.6, v=1.0):
    n = int(d*SR); t = np.arange(n)/SR; f = hz(m); x = sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t)*np.exp(-t*(1.1+.55*k)*(f/260)**.35) for k, a in ((1,1),(2,.42),(3,.2),(4,.11),(5,.06),(6,.03)))
    return (x*np.minimum(1, t/.004)*np.minimum(1, (d-t)/.08)*v*.22)[:, None]*np.ones((1, 2))
def pluck(m, v=1.0): n = int(.5*SR); t = np.arange(n)/SR; f = hz(m); return ((np.sin(2*np.pi*f*t)+.35*signal.sawtooth(2*np.pi*f*t, .5)*np.exp(-t/.05))*np.exp(-t/.11)*np.minimum(1, t/.002)*v*.16)[:, None]*np.ones((1, 2))
def strings(notes, d, lo=300, hi=1100, v=1.0, trem=0.0):
    n = int(d*SR); t = np.arange(n)/SR; r = np.random.default_rng(int(sum(notes))); L, R = np.zeros(n), np.zeros(n)
    for m in notes:
        for k in range(5): f = hz(m)*2**(r.normal(0, 5)/1200); s = signal.sawtooth(2*np.pi*(f*t+.0016*f/6*np.sin(2*np.pi*r.uniform(4.5,5.6)*t+k))+r.uniform(0,6)); p = r.uniform(.2,.8); L += s*p; R += s*(1-p)
    x = np.stack([L, R], 1)/(len(notes)*4); a = signal.sosfilt(signal.butter(2, lo, fs=SR, output="sos"), x, axis=0); b = signal.sosfilt(signal.butter(2, hi, fs=SR, output="sos"), x, axis=0); u = np.linspace(0, 1, n)[:, None]; x = a*(1-u)+b*u
    if trem: x *= (1-.55*(.5+.5*signal.sawtooth(2*np.pi*trem*t, 0)))[:, None]
    f = np.minimum(1, t/min(.6, d*.3))*np.minimum(1, (d-t)/min(.5, d*.25)); return x*f[:, None]*v*.34
def drum(f=62, v=1.0): n = int(.9*SR); t = np.arange(n)/SR; return ((np.sin(2*np.pi*(f*t+26*.05*(1-np.exp(-t/.05))))*np.exp(-t/.22))[:, None]+noise(n, 80, 700, 3)*env(n, .001, .05)*.35)*v*.55*np.ones((1, 2))
def hall(x, d=2.4, wet=.28): n = int(d*SR); r = np.random.default_rng(9); ir = r.normal(size=(n, 2))*np.exp(-np.arange(n)/SR*6.9/d)[:, None]; ir = signal.sosfilt(signal.butter(1, [180, 4200], "bandpass", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir**2).sum(0)); return x+wet*np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)

CH = [(38,50,57,62,65), (34,46,53,58,65), (43,50,55,58,62), (45,52,57,61,64)]            # Dm  Bb  Gm  A
def bed(sections, total, bpm=100):
    B = Bus(total+3); q = 60/bpm; ends = [s[0] for s in sections[1:]]+[total]
    for (t0, mood), t1 in zip(sections, ends):
        n = max(1, int(round((t1-t0)/q))); st = (t1-t0)/n; bar = 0; k = 0
        while k < n:
            c = CH[bar % 4]; m = min(4, n-k); t = t0+k*st; d = m*st; g = k/n
            if mood == "curious":
                B.add(strings(c[1:4], d+.4, 260, 420, .42), t); B.add(piano(c[4]+12, 3, .75), t)
                for i in range(2*m): B.add(pluck(c[1+(i*2) % 4]+12, .6 if i % 2 else .85), t+i*st/2, 1, .4*(-1)**i)
            elif mood == "tense":
                B.add(strings((38,45,50), d+.3, 240, 520+500*g, .75), t); [B.add(pluck(62 if i % 2 else 50, .7), t+i*st/2) for i in range(2*m)]; B.add(drum(48, .55), t)
            elif mood == "hush": B.add(strings((62,69,76), d+.5, 500, 700, .22), t); B.add(piano(86, 3, .35), t)
            elif mood == "build":
                B.add(strings((c[0],c[1],c[2]), d+.15, 280+420*g, 420+1000*g, .75+.35*g, 2/st), t); B.add(strings((c[3]+12,c[4]+12), d+.2, 300+600*g, 500+900*g, .2+.4*g), t)
                for i in range(2*m): B.add(pluck((50,57,62,65)[i % 4], .8), t+i*st/2, .8, .3*(-1)**i)
                for i in range(m): B.add(drum(58, .5+.5*g if i % 2 == 0 else .3+.4*g), t+i*st); g > .5 and B.add(drum(82, .4*g), t+(i+.5)*st); g > .75 and B.add(drum(95, .35*g), t+(i+.75)*st)
            elif mood == "impact":
                B.add(strings((c[0],c[1],c[1]+7), d+.2, 700, 500, .95, 2/st), t); [B.add(drum(52, 1 if i in (0,3) else .55), t+i*st) for i in range(m)]; [B.add(pluck((50,53,57,62)[i % 4], .8), t+i*st/2, .8) for i in range(2*m)]
            elif mood == "wonder":
                B.add(strings((c[1]+12,c[2]+12,c[4]+12), d+1.2, 420, 560, .40), t); B.add(piano(c[4]+12, 4, .85), t); m > 2 and B.add(piano(c[3]+19 if bar % 2 else c[2]+24, 3.5, .6), t+2.5*st, 1, .3)
            elif mood == "end": bar == 0 and (B.add(piano(50, 5, .9), t), B.add(piano(62, 5, .7), t), B.add(piano(69, 5, .55), t+.02), B.add(strings((50,57), total-t0+1.5, 260, 300, .28), t))
            k += m; bar += 1
    x = hall(B.x); return x/np.abs(x).max()*.8
