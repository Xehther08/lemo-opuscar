"""Blender test: the baked slide must match the textbook. blender -b --python blipp/tests/sim_check.py"""
import sys, math; sys.path.insert(0, __file__.rsplit("/blipp/", 1)[0])
import bpy; from mathutils import Matrix
from blipp.bl import sim, town; from blipp.bl.mesh import MB
bpy.ops.wm.read_factory_settings(use_empty=True)
b = sim.Bake(120); b.slabs("ramp", -10, 10, [20, 124], town.prof)
for k, (m, y) in enumerate(((1300, 100), (70, 100), (.15, 100))):
    a = town.slope(y); b.body(f"b{k}", sim.box_proxy(f"p{k}", .8, 1.6, .5), Matrix.Translation((-4+4*k, y, town.prof(y)+.006)) @ Matrix.Rotation(a, 4, "X"), m)
T = b.run(9.0); th = math.atan(.25); a = 9.81*math.sin(th); ok = True
for n in T.names:
    p, _ = T.at(n, [0, 1, 5, 8.9]); d = [math.dist(p[0], q) for q in p]; v = T.speed(n, [4.9, 8.8]); stop = (a*5)**2/2/(9.81*(.7*math.cos(th)-math.sin(th)))
    print(f"## {n}: 1 s {d[1]:.2f} m (theory {a/2:.2f}), 5 s {d[2]:.2f} m ({a*12.5:.2f}), speed {v[0]*3.6:.1f} km/h ({a*4.9*3.6:.1f}), braking {d[3]-d[2]:.1f} m ({stop:.1f}), end {v[1]:.2f} m/s")
    ok &= abs(d[2]/(a*12.5)-1) < .06 and abs((d[3]-d[2])/stop-1) < .25 and v[1] < .1
b.free()
# a car crossing the curved foot of the hill must keep its energy: v^2 = 2 g h
b = sim.Bake(120); b.slabs("quay", -10, 10, [-40, 0], town.prof, hi=5); b.slabs("road", -10, 10, [*range(9), 124], town.prof, lo=-39); y = 25
b.body("car", sim.box_proxy("c", 1.8, 4.5, 1.4), Matrix.Translation((0, y, town.prof(y)+.004)) @ Matrix.Rotation(town.slope(y), 4, "X"), 1300)
T = b.run(4.95); v = T.speed("car", 4.8)[0]; e = math.sqrt(2*9.81*town.prof(y)); print(f"## foot of the hill: {v:.2f} m/s, energy says {e:.2f}"); ok &= abs(v/e-1) < .05
print("## PASS" if ok else "## FAIL"); sys.exit(0 if ok else 1)
