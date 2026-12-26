"""Rigid-body bake on Blender's own Bullet world. Physics runs once, in world time, at a high rate;
its trajectories are then sampled at any film speed. Material properties may change while it runs:
phases = [(until_world_time, {"friction": f}), ...]."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion

def box_proxy(name, w, l, h, z0=0.0, taper=None):
    """Convex proxy with its origin at the ground contact centre; taper = (cabin scale, cabin start height)."""
    me = bpy.data.meshes.new(name); v = [(sx*w/2, sy*l/2, z) for z in (z0, z0+h if not taper else z0+taper[1]) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    if taper: v += [(sx*w/2*taper[0], sy*l/2*taper[0]*.72, z0+h) for sx, sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    f = [(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]; me.from_pydata(v, [], f if not taper else []); return me

class Bake:
    def __init__(s, fps=120, substeps=6, iters=20):
        s.sc = bpy.data.scenes.new("sim"); s.fps = fps; s.sc.render.fps = fps; s.items = []; s.c = bpy.data.collections.new("rb"); s.sc.collection.children.link(s.c)
        w = bpy.context.window
        with bpy.context.temp_override(scene=s.sc): bpy.ops.rigidbody.world_add()
        s.w = s.sc.rigidbody_world; s.w.collection = s.c; s.w.substeps_per_frame = substeps; s.w.solver_iterations = iters
    def _add(s, name, me, M, kind, shape, mass, fr, rest, margin):
        o = bpy.data.objects.new("rb_"+name, me); o.matrix_world = M; s.c.objects.link(o); r = o.rigid_body; r.type = kind; r.collision_shape = shape; r.friction = fr; r.restitution = rest
        if kind == "ACTIVE": r.mass = mass; r.use_deactivation = False; r.linear_damping = 0.0; r.angular_damping = .06
        r.use_margin = True; r.collision_margin = margin; return o
    def ground(s, name, me, M=Matrix(), shape="MESH", friction=1.0, rest=.1): return s._add(name, me, M, "PASSIVE", shape, 1, friction, rest, .0)
    def slabs(s, name, x0, x1, ys, z, dz=0.0, thick=1.5, lo=None, hi=None, over=40.0, **kw):
        """Smooth-running ground: one convex slab per stretch of constant slope. On a profile that curves upwards the
        slabs overrun each other along their own tangents (within lo..hi), so no edge is left for a sliding body to catch on."""
        lo = ys[0] if lo is None else lo; hi = ys[-1] if hi is None else hi
        for k, (a, b) in enumerate(zip(ys, ys[1:])):
            me = bpy.data.meshes.new(name); za, zb = z(a)+dz, z(b)+dz; g = (zb-za)/(b-a); a2, b2 = max(lo, a-over), min(hi, b+over); za += g*(a2-a); zb += g*(b2-b); a, b = a2, b2
            me.from_pydata([(x0,a,za),(x1,a,za),(x1,b,zb),(x0,b,zb),(x0,a,za-thick),(x1,a,za-thick),(x1,b,zb-thick),(x0,b,zb-thick)], [], [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]); s.ground(f"{name}{k}", me, shape="CONVEX_HULL", **kw)
    def body(s, name, me, M, mass, shape="CONVEX_HULL", grip=.7, rest=.08, margin=.004, start=0.0): o = s._add(name, me, M, "ACTIVE", shape, mass, 1.0, rest, margin); s.items.append((name, o, mass, grip)); return o
    def run(s, dur, off=(0.0, 5.0)):
        """Friction is zero for off[0] <= t < off[1], and each body's own grip afterwards. Everything is at rest at t = 0."""
        n = int(dur*s.fps)+1; s.sc.frame_start = 1; s.sc.frame_end = n+1; s.w.point_cache.frame_start = 1; s.w.point_cache.frame_end = n+1
        vl = s.sc.view_layers[0]; k0, k1 = round(off[0]*s.fps), round(off[1]*s.fps); P = np.zeros((n, len(s.items), 3), np.float32); Q = np.zeros((n, len(s.items), 4), np.float32)
        def grip(on):
            for _, o, _, g in s.items: o.rigid_body.friction = g if on else 0.0
        grip(k0 > 0)
        for f in range(n):
            if f == k0: grip(False)
            if f == k1: grip(True)
            s.sc.frame_set(f+1); dg = vl.depsgraph; dg.update()
            for i, (_, o, _, _) in enumerate(s.items): m = o.evaluated_get(dg).matrix_world; P[f, i] = m.translation; Q[f, i] = m.to_quaternion()
        for f in range(1, n): Q[f][(Q[f]*Q[f-1]).sum(1) < 0] *= -1
        return Track([x[0] for x in s.items], [x[2] for x in s.items], P, Q, s.fps)
    def free(s):
        for o in list(s.c.objects): bpy.data.objects.remove(o)
        bpy.data.scenes.remove(s.sc); bpy.data.collections.remove(s.c)

class Track:
    def __init__(s, names, mass, P, Q, fps): s.names, s.mass, s.P, s.Q, s.fps = list(names), list(mass), P, Q, fps; s.ix = {n: i for i, n in enumerate(s.names)}
    def save(s, p): np.savez_compressed(p, names=s.names, mass=s.mass, P=s.P, Q=s.Q, fps=s.fps)
    @classmethod
    def load(c, p): d = np.load(p); return c([str(x) for x in d["names"]], d["mass"], d["P"], d["Q"], int(d["fps"]))
    def at(s, name, t):
        """(position, quaternion) at world times t; still before 0 and after the end."""
        i = s.ix[name]; x = np.clip(np.asarray(t, float)*s.fps, 0, len(s.P)-1.001); k = x.astype(int); u = (x-k)[:, None]
        p = s.P[k, i]*(1-u)+s.P[k+1, i]*u; q = s.Q[k, i]*(1-u)+s.Q[k+1, i]*u; return p, q/np.linalg.norm(q, axis=1, keepdims=True)
    def speed(s, name, t, w=.05): a, _ = s.at(name, np.atleast_1d(t)-w); b, _ = s.at(name, np.atleast_1d(t)+w); return np.linalg.norm(b-a, axis=1)/(2*w)

    def water(s, level, inside, float_z=-.55, sink=.05, tau=.7, floats=lambda name: True):
        """Bullet has no water. From the instant a body crosses the surface: drag eats its speed, buoyancy brings
        it to a slow bob, it pitches nose-down and settles. Returns splash events."""
        ev = []; n = len(s.P); rest = []
        first = lambda i: next((f for f in range(2, n) if s.P[f, i, 2] < level-.15 and inside(s.P[f, i])), n)
        for i in sorted(range(len(s.names)), key=first):
            nm = s.names[i]; f0 = first(i)
            if f0 >= n-8: continue
            p0 = s.P[f0, i].copy(); v = (s.P[f0, i]-s.P[f0-4, i])*s.fps/4; q0 = Quaternion(s.Q[f0, i]); m = s.mass[i]; big = m > 200; ft, tip = f0, p0
            if big:                                         # the splash starts when the first bumper touches, not when the middle does
                for f in range(max(1, f0-60), f0+1):
                    e = [s.P[f, i]+np.array(Quaternion(s.Q[f, i]) @ Vector((0, y, .2))) for y in (-2.1, 2.1)]; k = min(e, key=lambda c: c[2])
                    if k[2] < level: ft, tip = f, k; break
            ev.append({"t": ft/s.fps, "pos": np.asarray(tip).tolist(), "speed": float(np.linalg.norm(v)), "mass": float(m), "name": nm})
            zf = level+(float_z if big else -.02); t = np.arange(n-f0)/s.fps; tv = tau if big else .25; w = 2*math.pi*(.42 if big else 1.1); z0 = p0[2]-zf; vz = max(v[2], -9)*.75; d = 1.1 if big else 2.0
            s.P[f0:, i, 0] = p0[0]+v[0]*tv*(1-np.exp(-t/tv)); s.P[f0:, i, 1] = p0[1]+v[1]*tv*(1-np.exp(-t/tv))
            s.P[f0:, i, 2] = zf+np.exp(-d*t)*(z0*np.cos(w*t)+(vz+d*z0)/w*np.sin(w*t))-(sink*np.maximum(0, t-1.2)**1.15 if big else 0)
            if not big and not floats(nm): s.P[f0:, i, 2] = p0[2]-.9*t+(v[2]+.9)*.18*(1-np.exp(-t/.18))          # steel and stone go down
            if big:                                     # hulls do not share the same water: later cars settle beside earlier ones
                end = [p0[0]+v[0]*tv, p0[1]+v[1]*tv]; dx = 0.0
                for (a, b) in rest:
                    if abs(end[0]+dx-a) < 2.2 and abs(end[1]-b) < 4.9: dx += math.copysign(2.3, -a if abs(a) > 1 else 1)
                rest.append((end[0]+dx, end[1])); s.P[f0:, i, 0] += dx*(1-np.exp(-t/.8))
            fwd = q0 @ Vector((0,-1,0)); yaw = math.atan2(fwd.x, -fwd.y); tgt = (Matrix.Rotation(yaw+.12*((i%3)-1), 4, "Z") @ Matrix.Rotation(-(.34 if big else 0)*(-1), 4, "X")).to_quaternion()
            if q0.dot(tgt) < 0: tgt.negate()
            for k in range(n-f0): e = 1-math.exp(-t[k]/.9); s.Q[f0+k, i] = q0.slerp(tgt, e)
        return ev

    def impacts(s, min_dv=1.2, only=None):
        """Sudden velocity changes = collisions: (t, name, delta-v, position), for sound and dust."""
        V = np.diff(s.P, axis=0)*s.fps; out = []; g = 9.81/s.fps
        for i, nm in enumerate(s.names):
            if only and not only(nm): continue
            dv = np.linalg.norm(V[3:, i]-V[:-3, i], axis=1); last = -99
            for f in np.where(dv > min_dv)[0]:
                if f-last > s.fps*.12: k = f+np.argmax(dv[f:f+10]); out.append((float((k+2)/s.fps), nm, float(dv[k]), s.P[min(k+2, len(s.P)-1), i].tolist())); last = f
        return sorted(out)
