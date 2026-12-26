"""Checks the finished file, not the intentions: format, length, sound, dead frames, countdown against the clock."""
import importlib, json, subprocess
import numpy as np
from . import mix
from .clock import Clock

def run(ep, w, quality="final", step=1):
    f = w/(f"{ep['slug']}.mp4" if quality == "final" else f"{ep['slug']}_{quality}.mp4"); p = json.loads((w/"plan.json").read_text()); b = p["beats"]; C = Clock(p["knots"]); R = []; ok = lambda n, c, v="": R.append((bool(c), n, v))
    q = json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(f)], capture_output=True, text=True, check=True).stdout); v = next(s for s in q["streams"] if s["codec_type"] == "video"); a = next((s for s in q["streams"] if s["codec_type"] == "audio"), None); d = float(q["format"]["duration"])
    ok("1080x1920", (v["width"], v["height"]) == (1080, 1920), f"{v['width']}x{v['height']}"); ok("frame rate", v["r_frame_rate"] == f"{p['fps']}/1", v["r_frame_rate"]); ok("yuv420p", v["pix_fmt"] == "yuv420p"); ok("length matches plan", abs(d-b["total"]) < .15, f"{d:.2f} s"); ok("has sound", a is not None)
    m = mix.loudness(f); ok("loudness -14 +-1 LUFS", abs(m["I"]+14) < 1, f"{m['I']} LUFS"); ok("true peak below -0.5 dB", m["peak"] < -.5, f"{m['peak']} dBTP")
    W, H = 90, 160; x = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",str(f),"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","gray","pipe:1"], stdout=subprocess.PIPE).stdout, np.uint8).reshape(-1, H, W).astype(np.float32); n3 = p["frames"]-10; mean = x[:n3].mean((1, 2)); ok("no black frames in the 3D part", mean.min() > 25, f"darkest {mean.min():.0f}/255")
    mv = np.abs(np.diff(x[:n3, 45:115], axis=0)).mean((1, 2)); run_ = best = 0
    for z in mv < .04: run_ = run_+1 if z else 0; best = max(best, run_)
    ok("picture never freezes (>0.4 s)", best < .4*p["fps"], f"longest still run {best} frames")
    med = np.array([np.median(mv[max(0, i-12):i+13]) for i in range(len(mv))]); cuts = np.flatnonzero((mv > 5) & (mv > 2.5*med+2))+1; want = sorted(round(b[k]*p["fps"]) for k in ("B1","B2","C","C2","D1","D2","E1","E2","F1","F2","G","H1","H2")); near = [min(abs(c-z) for c in cuts) if len(cuts) else 99 for z in want]; ok("cuts fall on the beats", all(z <= step for z in near), f"{sum(z <= step for z in near)}/{len(want)} found")
    r = importlib.import_module(f"blipp.episodes.{ep['slug']}.readouts").make(p, w); ts = np.arange(b["T0"]+.05, b["T5"], 1/p["fps"]); err = max(abs(float(r(t)["value"])-(5-C.world(t))) for t in ts); ok("countdown equals the simulation clock", err < .006, f"max error {err:.3f} s"); vals = [float(r(t)["value"]) for t in ts]; ok("countdown only goes down", all(i >= j for i, j in zip(vals, vals[1:])))
    ws = [z for c in p["captions"] for z in c]; ok("captions in order", all(i[1] <= j[1] for i, j in zip(ws, ws[1:]))); 
    for c, n, z in R: print("PASS" if c else "FAIL", n, z)
    (w/"check.json").write_text(json.dumps([[bool(c), n, str(z)] for c, n, z in R])); return all(c for c, *_ in R)
