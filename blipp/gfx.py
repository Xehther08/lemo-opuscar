"""Extra graphics over the 3D picture: labels with leader lines, and counters, rendered by HyperFrames
as a transparent video and composited by `assemble`. Listed per episode in episode.json:

  "graphics": [{"type": "label", "text": "SCAFFOLD", "from": "D1", "to": "E1", "x": 120, "y": 760, "point": [420, 980]},
               {"type": "counter", "start": 0, "end": 42, "unit": "km/h", "from": "T0", "to": "T5", "x": 660, "y": 300}]

from/to are beat names from plan.json or film seconds, so graphics stay on the one clock. x, y and point are
pixels in 1080x1920. Keep clear of the read-out (top left) and the captions (lower third)."""
import html, json, os, subprocess
from pathlib import Path

HYPERFRAMES = "hyperframes@0.10.83"

def tool_env():
    """environment for third-party tools: no API keys, no telemetry"""
    e = {k: v for k, v in os.environ.items() if not k.endswith(("_API_KEY", "_TOKEN", "_SECRET"))}
    e.update(HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1"); return e

def resolve(items, beats):
    out = []
    for it in items:
        if it.get("type") not in ("label", "counter"): raise ValueError(f"unknown graphic type: {it.get('type')!r}")
        w = []
        for k in ("from", "to"):
            v = it[k]
            if isinstance(v, str):
                if v not in beats: raise ValueError(f"unknown beat {v!r}")
                v = beats[v]
            w.append(float(v))
        if not 0 <= w[0] < w[1] <= beats["total"]: raise ValueError(f"bad time window {w} (film is {beats['total']} s)")
        out.append({**it, "window": tuple(w)})
    return out

def page(items, duration):
    els, data = [], []
    for i, it in enumerate(items):
        x, y = int(it.get("x", 120)), int(it.get("y", 760))
        if "point" in it:
            px, py = (int(v) for v in it["point"])
            els.append(f'<svg class="g g{i}" width="1080" height="1920"><line x1="{x+20}" y1="{y+70}" x2="{px}" y2="{py}"/><circle cx="{px}" cy="{py}" r="9"/></svg>')
        text = html.escape(str(it.get("text", "")))
        els.append(f'<div class="g g{i} box" style="left:{x}px;top:{y}px">{text}</div>')
        d = {"from": it["window"][0], "to": it["window"][1]}
        if it["type"] == "counter": d.update(counter=True, start=it["start"], end=it["end"], unit=str(it.get("unit", "")), decimals=int(it.get("decimals", 0)))
        data.append(d)
    js = json.dumps(data).replace("<", "\\u003c")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:transparent}}#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:Inter,sans-serif}}
.g{{position:absolute;opacity:0}}svg.g{{left:0;top:0}}line{{stroke:#faf9f5;stroke-width:4}}circle{{fill:#ffb02e}}
.box{{color:#faf9f5;font-weight:700;font-size:54px;line-height:70px;padding:0 20px;white-space:nowrap;text-shadow:0 2px 16px rgba(0,0,0,.7)}}
</style></head><body><div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{duration}">
<div class="clip" data-start="0" data-duration="{duration}" data-track-index="1">{''.join(els)}</div></div><script>
const G={js};let T=0;
const clamp=x=>Math.max(0,Math.min(1,x));
function draw(t){{T=t;G.forEach((g,i)=>{{const a=t<g.from||t>g.to?0:Math.min(clamp((t-g.from)/.25),clamp((g.to-t)/.25));
document.querySelectorAll(".g"+i).forEach(e=>{{e.style.opacity=a;
if(g.counter&&e.classList.contains("box"))e.textContent=(g.start+(g.end-g.start)*clamp((t-g.from)/(g.to-g.from))).toFixed(g.decimals)+" "+g.unit;}});}});}}
window.__timelines=window.__timelines||{{}};
window.__timelines.main={{duration:()=>{duration},time:()=>T,totalTime:draw,seek:draw,pause(){{}},play(){{}},paused:()=>true,getChildren:()=>[]}};
draw(0);</script></body></html>"""

def make(ep, w):
    """-> path of the transparent overlay, or None when the episode lists no graphics"""
    out = w/"gfx.mov"; out.unlink(missing_ok=True)
    if not ep.get("graphics"): print("no graphics listed for this episode"); return None
    p = json.loads((w/"plan.json").read_text()); d = w/"gfx"; d.mkdir(exist_ok=True)
    (d/"index.html").write_text(page(resolve(ep["graphics"], p["beats"]), round(p["beats"]["total"], 3)))
    subprocess.run(["npx", "--yes", HYPERFRAMES, "render", str(d), "--format", "mov", "--fps", str(p["fps"]), "--output", str(out.resolve())], check=True, env=tool_env())
    if not out.exists(): raise SystemExit("HyperFrames finished without writing gfx.mov")
    return out
