"""Delivery mix: speech in front, music ducked under it, loudness for phones (-14 LUFS, -1 dBTP)."""
import json, re, subprocess
import numpy as np, soundfile as sf
from scipy import signal
from .sfx import SR, load, Bus

def voice_bus(plan, vo, dur):
    B = Bus(dur)
    for c in plan["cues"]: x = load(vo/f"{c['id']}.final.wav"); B.add(x[int(c["from"]*SR):int(c["to"]*SR)], c["t"], 1, 0, .012)
    x = B.x; return signal.sosfilt(signal.butter(2, 75, "highpass", fs=SR, output="sos"), x, axis=0)
def level(x, hold=.35):
    """0..1 'someone is speaking' envelope, looking a little ahead"""
    m = np.abs(x).max(1); h = 480; e = np.array([m[i:i+h].max() for i in range(0, len(m), h)]); on = (e > .02).astype(float); k = int(hold*100); on = np.convolve(on, np.ones(2*k+1), "same") > 0; s = signal.filtfilt(*signal.butter(1, 3, fs=100), on.astype(float)); return np.clip(np.interp(np.arange(len(m))/h, np.arange(len(s)), s), 0, 1)[:, None]
def loudness(path):
    o = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",str(path),"-af","ebur128=peak=true","-f","null","-"], capture_output=True, text=True).stderr.split("Summary:")[-1]; g = lambda k: float(re.search(k+r":\s*(-?[\d.]+)", o)[1]); return {"I": g("I"), "LRA": g("LRA"), "peak": g("Peak")}
def master(x, path, target=-14.0):
    tmp = path.with_suffix(".tmp.wav"); g = 1.0
    for _ in range(3):                                      # the limiter eats a little level: converge
        sf.write(tmp, np.clip(x*g, -8, 8), SR, subtype="FLOAT"); subprocess.run(["ffmpeg","-v","error","-y","-i",str(tmp),"-af","alimiter=limit=0.84:attack=4:release=90:level=false:latency=true","-ar",str(SR),"-c:a","pcm_s24le",str(path)], check=True); m = loudness(path)
        if abs(m["I"]-target) < .3: break
        g *= 10**((target-m["I"])/20)
    tmp.unlink(); return m
