"""Platform copies of the checked master, made and verified by ffmpeg-skill."""
import subprocess
from pathlib import Path
from .gfx import tool_env

FFMPEG_SKILL = "ffmpeg-skill@5.6.7"
PLATFORMS = ("tiktok", "shorts")

def commands(master):
    return [["npx", "--yes", FFMPEG_SKILL, "edit", str(master), "-o", str(master.with_name(f"{master.stem}_{p}.mp4")), "--for", p] for p in PLATFORMS]

def make(ep, w, quality="final"):
    f = w/(f"{ep['slug']}.mp4" if quality == "final" else f"{ep['slug']}_{quality}.mp4")
    if not f.exists(): raise SystemExit(f"{f} not found: run assemble first")
    for c in commands(f):
        out = Path(c[c.index("-o")+1]); out.unlink(missing_ok=True)
        subprocess.run(c, check=True, env=tool_env())
        if not out.exists(): raise SystemExit(f"ffmpeg-skill finished without writing {out}")
