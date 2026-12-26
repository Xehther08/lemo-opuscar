"""blender -b --python render.py -- scene.blend outdir frames pct spp blur overwrite
Resumable: finished frames are skipped, half-written ones never count (written to .part, then renamed)."""
import os, sys, time
import bpy
b, out, fr, pct, spp, blur, over = sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=b); sc = bpy.context.scene; sc.render.resolution_percentage = int(pct); sc.cycles.samples = int(spp); sc.render.use_motion_blur = blur == "1"
if ":" in fr: x = list(map(int, fr.split(":"))); L = range(x[0], x[1]+1, x[2])
else: L = list(map(int, fr.split(",")))
mk = sorted(sc.timeline_markers, key=lambda m: m.frame); t0 = time.time(); n = 0
for f in L:
    p = os.path.join(out, f"{f:05d}.png")
    if over == "0" and os.path.exists(p): continue
    sc.camera = [m.camera for m in mk if m.frame <= f][-1]; sc.frame_set(f); sc.render.filepath = p+".part.png"; bpy.ops.render.render(write_still=True); os.replace(p+".part.png", p); n += 1
    print(f"## {f} {(time.time()-t0)/n:.1f} s/frame", flush=True)
