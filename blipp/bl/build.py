"""blender -b --python build.py -- settings.json scene.blend"""
import importlib, json, sys, time
a = sys.argv[sys.argv.index("--")+1:]; S = json.load(open(a[0])); sys.path.insert(0, S["root"]); import bpy
t = time.time(); r = importlib.import_module(f"blipp.episodes.{S['episode']}.direct").build(S); print("## build", round(time.time()-t, 1), "s; rigid bodies", r["bodies"])
for e in r["splashes"]:
    if e["mass"] > 200: print("## splash", e["name"], round(e["t"], 2), "s", round(e["speed"]*3.6), "km/h")
print("## taxi ends at", [round(x, 2) for x in r["taxi_end"]]); print("## cars", r["end"]); print("## shots", r["shots"])
bpy.ops.wm.save_as_mainfile(filepath=a[1], compress=True)
