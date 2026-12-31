"""Blipp Stories pipeline.   python3 -m blipp <step> <episode> [options]
steps: assets  voice  plan  build  still  preview  render  audio  gfx  assemble  check  deliver  all"""
import argparse, importlib, json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
QUALITY = {"draft": dict(pct=30, spp=4, blur=False), "preview": dict(pct=36, spp=8, blur=False), "final": dict(pct=67, spp=6, blur=True)}

def ctx(a):
    e = ROOT/"blipp/episodes"/a.episode; ep = json.loads((e/"episode.json").read_text()); work = Path(a.work or ROOT/"films"/a.episode); work.mkdir(parents=True, exist_ok=True)
    return e, ep, work, Path(a.assets or os.environ.get("BLIPP_ASSETS", ROOT/"films/_assets"))

def blender(script, args, log, **kw):
    cmd = [os.environ.get("BLENDER", "blender"), "-b", "--python-exit-code", "1", "--python", str(ROOT/"blipp/bl"/script), "--", *map(str, args)]
    with open(log, "w") as f: r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, **kw)
    out = Path(log).read_text(errors="replace"); print("\n".join(l for l in out.splitlines() if l.startswith("##") or "Error" in l and "EGL" not in l)[-3000:])
    if r.returncode: sys.exit(f"Blender failed ({r.returncode}); see {log}")

def do_assets(a):
    from . import assets; assets.fetch(ctx(a)[3])
def do_voice(a):
    from . import voice
    e, ep, w, _ = ctx(a); voice.make(ep, w/"vo"); d = voice.tighten(ep, w/"vo"); print("voice:", d["provider"], round(sum(v["dur"] for v in d["lines"].values()), 1), "s")
def do_plan(a):
    e, ep, w, _ = ctx(a); m = importlib.import_module(f"blipp.episodes.{a.episode}.plan"); p = m.plan(ep, json.loads((w/"vo/vo.final.json").read_text())); (w/"plan.json").write_text(json.dumps(p, indent=1)); print({k: round(v, 2) for k, v in p["beats"].items()}, p["frames"], "frames"); return p
def do_build(a):
    e, ep, w, A = ctx(a); p = json.loads((w/"plan.json").read_text()); q = QUALITY[a.quality]
    S = dict(episode=a.episode, root=str(ROOT), lib=str(A/"models"), tex=str(A/"textures"), sky=str(A/"sky/kloofendal_48d_partly_cloudy_puresky_8k.png"), work=str(w), w=1080, h=1920, fps=p["fps"], frames=p["frames"], knots=p["knots"], beats=p["beats"], **q)
    (w/"settings.json").write_text(json.dumps(S)); blender("build.py", [w/"settings.json", w/"scene.blend"], w/"build.log")
def do_still(a):
    e, ep, w, _ = ctx(a); q = QUALITY[a.quality]; (w/"stills").mkdir(exist_ok=True); fps = json.loads((w/"plan.json").read_text())["fps"]
    fr = [int(round(float(t)*fps))+1 for t in a.times.split(",")]; blender("render.py", [w/"scene.blend", w/"stills", ",".join(map(str, fr)), a.pct or q["pct"], a.spp or q["spp"], 0, 1], w/f"still{os.getpid()}.log")
def do_render(a):
    e, ep, w, _ = ctx(a); q = QUALITY[a.quality]; n = json.loads((w/"plan.json").read_text())["frames"]; out = w/f"frames_{a.quality}"; out.mkdir(exist_ok=True); s = a.step
    f0, f1 = map(int, a.range.split(":")) if a.range else (1, n); blender("render.py", [w/"scene.blend", out, f"{f0}:{f1}:{s}", a.pct or q["pct"], a.spp or q["spp"], int(q["blur"]), 0], w/f"render_{a.quality}_{f0}.log")
def do_preview(a): a.quality = "preview"; do_render(a)
def do_audio(a):
    e, ep, w, _ = ctx(a); importlib.import_module(f"blipp.episodes.{a.episode}.sound").make(ep, w)
def do_gfx(a):
    from . import gfx; e, ep, w, _ = ctx(a); gfx.make(ep, w)
def do_assemble(a):
    from . import assemble; e, ep, w, _ = ctx(a); assemble.make(ep, w, a.quality, a.step)
def do_check(a):
    from . import check; e, ep, w, _ = ctx(a); check.run(ep, w, a.quality, a.step) or sys.exit(1)
def do_deliver(a):
    from . import deliver; e, ep, w, _ = ctx(a); deliver.make(ep, w, a.quality)
def do_all(a): [f(a) for f in (do_assets, do_voice, do_plan, do_build, do_render, do_audio, do_gfx, do_assemble, do_check, do_deliver)]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd", metavar="step", choices=[k[3:] for k in dict(globals()) if k.startswith("do_")]); p.add_argument("episode")
    p.add_argument("--quality", default="final", choices=QUALITY); p.add_argument("--work"); p.add_argument("--assets"); p.add_argument("--range", help="first:last frame"); p.add_argument("--step", type=int, default=1); p.add_argument("--times", default="1", help="film seconds, comma separated (still)"); p.add_argument("--pct", type=int); p.add_argument("--spp", type=int)
    a = p.parse_args(); t = time.time(); globals()["do_"+a.cmd](a); print(f"[{a.cmd}] {time.time()-t:.0f} s")
