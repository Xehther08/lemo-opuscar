"""MB: a small mesh builder. Everything is in metres; UVs are in metres too, so any
tiling material keeps its real-world scale on any object."""
import math
import bpy, numpy as np
from mathutils import Vector, Matrix

class MB:
    def __init__(s): s.v, s.f, s.m, s.uv, s.sm = [], [], [], [], []

    def face(s, pts, mat=0, uv=None, smooth=False):
        i = len(s.v); pts = [tuple(p) for p in pts]; s.v += pts
        s.f.append(tuple(range(i, i + len(pts)))); s.m.append(mat); s.sm.append(smooth)
        if uv is None:
            a, b, c = Vector(pts[0]), Vector(pts[1]), Vector(pts[2]); n = (b - a).cross(c - a)
            ax = max(range(3), key=lambda k: abs(n[k]))
            uv = [(p[0], p[1]) if ax == 2 else ((p[1], p[2]) if ax == 0 else (p[0], p[2])) for p in pts]
            if ax == 2 and abs(n[2]) < .98 * n.length:            # sloped (roofs): stretch along the slope
                k = n.length / max(1e-6, abs(n[2]))
                uv = [(p[0], p[1] * k) for p in pts] if abs(n[1]) > abs(n[0]) else [(p[1], p[0] * k) for p in pts]
        s.uv += [tuple(u) for u in uv]

    def box(s, a, b, mat=0, skip="", m=None):
        (x0, y0, z0), (x1, y1, z1) = a, b
        q = {"-z": [(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)], "+z": [(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
             "-y": [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], "+y": [(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],
             "-x": [(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)], "+x": [(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)]}
        for k, p in q.items():
            if k in skip.split(","): continue
            s.face([m @ Vector(c) for c in p] if m else p, mat)

    def cyl(s, p0, p1, r0, mat=0, n=10, r1=None, caps=True):
        p0, p1 = Vector(p0), Vector(p1); r1 = r0 if r1 is None else r1; d = p1 - p0; L = d.length
        q = d.to_track_quat("Z", "Y").to_matrix(); ring = lambda c, r: [c + q @ Vector((r*math.cos(t), r*math.sin(t), 0)) for t in [2*math.pi*k/n for k in range(n)]]
        A, B = ring(p0, r0), ring(p1, r1); per = 2 * math.pi * max(r0, r1)
        for k in range(n):
            j = (k + 1) % n; u0, u1 = per*k/n, per*(k+1)/n
            s.face([A[k], A[j], B[j], B[k]], mat, [(u0, 0), (u1, 0), (u1, L), (u0, L)], True)
        if caps: s.face(A[::-1], mat); s.face(B, mat)

    def lathe(s, prof, c=(0, 0, 0), mat=0, n=16):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for k in range(n):
                a, b = 2*math.pi*k/n, 2*math.pi*(k+1)/n
                P = lambda r, t, z: (c[0]+r*math.cos(t), c[1]+r*math.sin(t), c[2]+z)
                pts = [P(r0,a,z0), P(r0,b,z0), P(r1,b,z1), P(r1,a,z1)]
                if r0 < 1e-5: pts = [pts[0], pts[2], pts[3]]
                elif r1 < 1e-5: pts = pts[:3]
                s.face(pts, mat, [(p[0]+p[1], p[2]) for p in pts], True)

    def loft(s, rings, mat=0, closed=True, cap=True, smooth=True):
        n = len(rings[0])
        for A, B in zip(rings, rings[1:]):
            for k in range(n if closed else n - 1):
                j = (k + 1) % n; s.face([A[k], A[j], B[j], B[k]], mat, None, smooth)
        if cap: s.face(rings[0][::-1], mat); s.face(rings[-1], mat)

    def add(s, o, M=Matrix(), matmap=None):
        i = len(s.v); s.v += [tuple(M @ Vector(p)) for p in o.v]; s.f += [tuple(k + i for k in f) for f in o.f]
        s.m += [matmap[k] if matmap else k for k in o.m]; s.uv += o.uv; s.sm += o.sm

    def mesh(s, name, mats, weld=False):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", s.m); me.polygons.foreach_set("use_smooth", s.sm)
        u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", np.array(s.uv, np.float32).ravel())
        if weld:
            import bmesh
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
        me.update(); return me

    def obj(s, name, mats, coll=None, M=None, weld=False): return inst(name, s.mesh(name, mats, weld), coll, M)

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c

def inst(name, me, c=None, M=None):
    o = bpy.data.objects.new(name, me); (c or bpy.context.scene.collection).objects.link(o)
    if M is not None: o.matrix_world = M
    return o

def TRS(x=0, y=0, z=0, rz=0, s=1): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(s, 4)
