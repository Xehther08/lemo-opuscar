"""Frames + overlay + mix -> the 1080x1920 file. Overlay is drawn after upscaling, so type is always sharp."""
import importlib, json, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFilter
from . import overlay
_g = {}

def _init(slug, work, folder, step):
    from pathlib import Path
    w = Path(work); p = json.loads((w/"plan.json").read_text()); m = importlib.import_module(f"blipp.episodes.{slug}.readouts"); _g.update(p=p, ov=overlay.Overlay(p, m.make(p, w), m.TITLE, m.END), dir=w/folder, step=step)
def frame(i):
    """i: 0-based output frame"""
    p, s = _g["p"], _g["step"]; k = min(i, p["frames"]-1); k = k//s*s+1; im = Image.open(_g["dir"]/f"{k:05d}.png").convert("RGB")
    if im.size != (overlay.W, overlay.H): im = im.resize((overlay.W, overlay.H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 55, 2))
    return _g["ov"].draw(np.asarray(im), i/p["fps"]).tobytes()

def encode_cmd(fps, wav, out, fast, gfx):
    """raw overlaid frames on stdin (+ optional transparent graphics video) + mix -> H.264"""
    colour = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{overlay.W}x{overlay.H}","-r",str(fps),"-i","-"]
    if gfx: cmd += ["-i",str(gfx),"-i",str(wav),"-filter_complex",f"[0:v][1:v]overlay=eof_action=pass:format=auto,{colour}[v]","-map","[v]","-map","2:a"]
    else: cmd += ["-i",str(wav),"-vf",colour]
    return cmd + ["-c:v","libx264","-preset","veryfast" if fast else "slow","-crf","23" if fast else "17","-profile:v","high","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","256k","-shortest","-movflags","+faststart",str(out)]

def make(ep, w, quality="final", step=1, workers=4):
    p = json.loads((w/"plan.json").read_text()); fps = p["fps"]; n = int(round(p["beats"]["total"]*fps)); d = w/f"frames_{quality}"; miss = [k for k in range(1, p["frames"]+1, step) if not (d/f"{k:05d}.png").exists()]
    if miss: raise SystemExit(f"{len(miss)} frames are missing in {d} (first: {miss[0]}). Run the render step first.")
    out = w/(f"{ep['slug']}.mp4" if quality == "final" else f"{ep['slug']}_{quality}.mp4"); fast = quality != "final"
    gfx = w/"gfx.mov" if ep.get("graphics") else None
    if gfx and not gfx.exists(): raise SystemExit("this episode lists graphics: run the gfx step first")
    enc = subprocess.Popen(encode_cmd(fps, w/"mix.wav", out, fast, gfx), stdin=subprocess.PIPE)
    with Pool(workers, _init, (ep["slug"], str(w), d.name, step)) as P:
        for b in P.imap(frame, range(n), 4): enc.stdin.write(b)
    enc.stdin.close()
    if enc.wait(): raise SystemExit("ffmpeg failed")
    print(out, f"{out.stat().st_size/1e6:.1f} MB"); return out
