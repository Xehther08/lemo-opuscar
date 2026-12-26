"""Sound effects. generate(): ElevenLabs text-to-sound, cached on disk so a sound is paid for once.
The synth functions below are the offline fallback and the small detail sounds."""
import hashlib, json, os, subprocess, urllib.error, urllib.request
from pathlib import Path
import numpy as np
from scipy import signal
SR = 48000

def load(p):
    r = subprocess.run(["ffmpeg","-v","error","-i",str(p),"-f","f32le","-ac","2","-ar",str(SR),"pipe:1"], stdout=subprocess.PIPE, check=True); return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()

def generate(name, prompt, seconds, cache: Path, influence=.45, loop=False):
    cache.mkdir(parents=True, exist_ok=True); h = hashlib.sha1(json.dumps([prompt, seconds, influence, loop]).encode()).hexdigest()[:8]; p = cache/f"{name}_{h}.mp3"
    if not p.exists():
        rq = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128", json.dumps({"text": prompt, "duration_seconds": seconds, "prompt_influence": influence, **({"loop": True} if loop else {})}).encode(), {"content-type": "application/json", "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "injected-by-proxy")})
        try: p.write_bytes(urllib.request.urlopen(rq, timeout=120).read())
        except urllib.error.HTTPError as e: print(f"[sfx] {name}: {e.code} {e.read()[:200]!r}"); return None
        except OSError as e: print(f"[sfx] {name}: {e}"); return None
    return load(p)

_r = np.random.default_rng(1)
def noise(n, lo, hi, seed=None):
    r = np.random.default_rng(seed) if seed is not None else _r; s = signal.butter(2, [lo, hi], "bandpass", fs=SR, output="sos"); return signal.sosfilt(s, r.normal(size=(n, 2)), axis=0)
def env(n, a, d): t = np.arange(n)/SR; return (np.minimum(1, t/a)*np.exp(-np.maximum(0, t-a)/d))[:, None]
def clank(f=900, d=.5, seed=0):
    """one steel tube hitting another"""
    r = np.random.default_rng(seed); n = int(d*3*SR); t = np.arange(n)/SR; x = sum(r.uniform(.3,1)*np.sin(2*np.pi*f*k*t+r.uniform(0,6))*np.exp(-t/(d/(1+.35*i))) for i, k in enumerate((1, 2.76, 5.40, 8.93, 13.3)))[:, None]; return x*.2+noise(n, 1500, 9000, seed)*env(n, .0005, .012)*.4
def thud(f=70, d=.25): n = int(d*5*SR); t = np.arange(n)/SR; x = np.sin(2*np.pi*(f*t+f*.35*d*(1-np.exp(-t/(d*.4)))))[:, None]*env(n, .002, d); return x*.8+noise(n, 60, 900, 5)*env(n, .001, d*.35)*.5
def tick(f=1900): n = int(.09*SR); t = np.arange(n)/SR; return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.01*t))[:, None]*env(n, .0006, .012)*np.ones((1, 2))
def riser(d): n = int(d*SR); t = np.linspace(0, 1, n)[:, None]; return noise(n, 300, 5000, 8)*t**3*.5
def sub_drop(d=1.8): n = int(d*SR); t = np.arange(n)/SR; f = 34+62*np.exp(-t/.28); return (np.sin(2*np.pi*np.cumsum(f)/SR))[:, None]*env(n, .004, .55)*np.ones((1, 2))
def slow(x, k):
    """slow motion: stretch and pitch down together, like overcranked film"""
    n = int(len(x)*k); i = np.arange(n)/k; return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)

class Bus:
    def __init__(s, dur): s.x = np.zeros((int(dur*SR)+SR, 2), np.float64)
    def add(s, a, t, gain=1.0, pan=0.0, fade=0.0):
        if a is None: return
        a = np.asarray(a, np.float64)*gain*np.array([1-max(0, pan)*.8, 1+min(0, pan)*.8]); f = int(fade*SR)
        if f and len(a) > 2*f: a = a.copy(); a[:f] *= np.linspace(0, 1, f)[:, None]; a[-f:] *= np.linspace(1, 0, f)[:, None]
        i = int(t*SR); 
        if i < 0: a, i = a[-i:], 0
        n = min(len(a), len(s.x)-i)
        if n > 0: s.x[i:i+n] += a[:n]
