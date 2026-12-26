"""Trees from leaf cards, open water, terrain and sky."""
import math, random
import bpy, numpy as np
from mathutils import Vector, Matrix, noise
from .mesh import MB
from . import materials as M

def leaf_mat(name, c1, c2):
    if name in M._c: return M._c[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n = M.NT(m.node_tree); n.n.clear()
    g = n("ShaderNodeNewGeometry"); r = n("ShaderNodeValToRGB", {0: g.outputs["Random Per Island"]}); e = r.color_ramp.elements; e[0].color = (*c1,1); e[1].color = (*c2,1)
    d = n("ShaderNodeBsdfDiffuse", {0: r.outputs[0]}); t = n("ShaderNodeBsdfTranslucent", {0: r.outputs[0]}); gl = n("ShaderNodeBsdfGlossy", {"Roughness": .35, 0: (.6,.7,.5,1)})
    a = n("ShaderNodeMixShader", {0: .35, 1: d.outputs[0], 2: t.outputs[0]}); b = n("ShaderNodeMixShader", {0: .06, 1: a.outputs[0], 2: gl.outputs[0]})
    o = n("ShaderNodeOutputMaterial", {0: b.outputs[0]}); M._c[name] = m; return m

def tree(seed=0, h=6.5, r=2.3, leaves=5200, kind="plane"):
    rng = np.random.default_rng(seed); b = MB(); R = random.Random(seed)
    if kind == "cypress":
        b.cyl((0,0,0),(0,0,1.2),.13,0,8); t = rng.random(leaves)**.8; ang = rng.random(leaves)*6.283; rad = r*np.sin(np.pi*np.clip(t*.93+.07,0,1))**.7*(1-t*.55)*(.75+.35*rng.random(leaves))
        c = np.stack([rad*np.cos(ang), rad*np.sin(ang), .5+t*h], 1); size = .17; nr = c-np.array([0,0,h*.3]); nr[:,2] = rad*.4+.3
    else:
        tr = h*.42; b.cyl((0,0,-.3),(.05,0,tr),.15,0,10,.11); cl = []
        for k in range(8):
            a = 2*math.pi*k/8 + R.uniform(-.3,.3); el = R.uniform(.35,1.2); L = r*R.uniform(.62,.9)
            e = Vector((math.cos(a)*math.cos(el)*L, math.sin(a)*math.cos(el)*L, tr+.4+math.sin(el)*L*1.05)); b.cyl((.05,0,tr-.25*(k%3)),e,.06,0,6,.025); cl.append((e, r*R.uniform(.42,.58)))
        cl += [(Vector((0,0,tr+r*.95)), r*.62), (Vector((R.uniform(-.4,.4),R.uniform(-.4,.4),tr+r*1.45)), r*.5)]
        w = np.array([q[1]**2 for q in cl]); idx = rng.choice(len(cl), leaves, p=w/w.sum()); u = rng.normal(size=(leaves,3)); u /= np.linalg.norm(u,axis=1,keepdims=True)
        C = np.array([list(q[0]) for q in cl])[idx]; Rr = np.array([q[1] for q in cl])[idx]; c = C + u*(Rr*(.72+.36*rng.random(leaves)))[:,None]*np.array([1,1,.82]); size = .19; nr = u+np.array([0,0,.35])
    nr = nr/np.linalg.norm(nr,axis=1,keepdims=True)+rng.normal(size=(leaves,3))*.45; nr /= np.linalg.norm(nr,axis=1,keepdims=True)
    t1 = np.cross(nr, rng.normal(size=(leaves,3))); t1 /= np.linalg.norm(t1,axis=1,keepdims=True); t2 = np.cross(nr,t1); s = size*(.7+.6*rng.random((leaves,1)))
    P = np.stack([c-t1*s, c-t2*s*.6, c+t1*s, c+t2*s*.6], 1)
    for q in P: b.face([tuple(x) for x in q], 1, [(0,0),(1,0),(1,1),(0,1)])
    lm = leaf_mat("leaf_cy", (.018,.05,.016), (.04,.085,.022)) if kind == "cypress" else leaf_mat("leaf_pl", (.045,.11,.018), (.13,.20,.035))
    return b.mesh(f"tree_{kind}_{seed}", [M.pbr("bark","bark_brown_02",.9,gain=.9), lm])

def water(coll, size=2600, z=-1.7, y1=-12):
    """Sea surface: a plane whose waves live in the shader, driven by the value node 'T' (seconds)."""
    b = MB(); b.face([(-size,-size,z),(size,-size,z),(size,y1,z),(-size,y1,z)]); m, n, p = M.new("sea", Roughness=.06, IOR=1.33, Specular_IOR_Level=.5)
    T = n("ShaderNodeValue", name="T", label="T"); g = n("ShaderNodeNewGeometry"); cam = n("ShaderNodeCameraData"); P = g.outputs["Position"]
    def nz(scale, sp, det, stretch=(1,1,1), dist=0):
        mv = n("ShaderNodeMath", {0: T.outputs[0], 1: sp}, operation="MULTIPLY"); mp = n("ShaderNodeMapping", {"Vector": P, "Scale": stretch, "Rotation": (0,0,.5)})
        return n("ShaderNodeTexNoise", {"Vector": mp.outputs[0], "W": mv.outputs[0], "Scale": scale, "Detail": det, "Distortion": dist}, noise_dimensions="4D").outputs[0]
    h1, h2, h3 = nz(.16,.28,2.0,(1,2.2,1)), nz(.75,.55,3.0,(1,1.7,1),.4), nz(3.1,1.1,2.0)
    s1 = n("ShaderNodeMath", {0: h1, 1: 1.0, 2: 0.0}, operation="MULTIPLY_ADD"); s2 = n("ShaderNodeMath", {0: h2, 1: .32, 2: s1.outputs[0]}, operation="MULTIPLY_ADD"); s3 = n("ShaderNodeMath", {0: h3, 1: .055, 2: s2.outputs[0]}, operation="MULTIPLY_ADD")
    fade = n("ShaderNodeMapRange", {0: cam.outputs["View Distance"], 1: 20.0, 2: 700.0, 3: .55, 4: .16}); bp = n("ShaderNodeBump", {"Distance": 1.0, "Height": s3.outputs[0], "Strength": fade.outputs[0]}); n.l.new(bp.outputs[0], p.inputs["Normal"])
    sp = n("ShaderNodeSeparateXYZ", {0: P}); d = n("ShaderNodeMapRange", {0: sp.outputs[1], 1: float(y1), 2: -190.0}); cr = n("ShaderNodeValToRGB", {0: d.outputs[0]}); e = cr.color_ramp.elements
    e[0].color = (.017,.088,.098,1); e[1].color = (.004,.028,.055,1); q = e.new(.35); q.color = (.010,.060,.080,1)
    pt = n("ShaderNodeMapRange", {0: h1, 1: .35, 2: .7, 3: .7, 4: 1.35}); n.l.new(n("ShaderNodeVectorMath", {0: cr.outputs[0], "Scale": pt.outputs[0]}, operation="SCALE").outputs[0], p.inputs["Base Color"])
    return b.obj("sea", [m], coll)

def sky(pano, sun_az, sun_el=46, strength=1.0, sun=4.2, pano_sun=2.5135, tint=(1,.985,.96)):
    """World = CC0 panorama turned so its sun sits at sun_az (radians from +X), plus a real sun lamp for shadows."""
    sc = bpy.context.scene; w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; n = M.NT(w.node_tree); bg = n.n["Background"]
    tc = n("ShaderNodeTexCoord"); mp = n("ShaderNodeMapping", {"Vector": tc.outputs["Generated"], "Rotation": (0,0,pano_sun-sun_az)})
    im = n("ShaderNodeTexEnvironment", {"Vector": mp.outputs[0]}, image=M._img(pano)); hs = n("ShaderNodeHueSaturation", {"Color": im.outputs[0], "Saturation": .88, "Value": 1.0}); n.l.new(hs.outputs[0], bg.inputs[0])
    lp = n("ShaderNodeLightPath"); st = n("ShaderNodeMapRange", {0: lp.outputs["Is Camera Ray"], 3: strength, 4: strength*1.12}); n.l.new(st.outputs[0], bg.inputs[1])
    L = bpy.data.lights.new("sun","SUN"); L.energy = sun; L.angle = math.radians(.7); L.color = (1,.945,.86); o = bpy.data.objects.new("sun",L); sc.collection.objects.link(o)
    e = math.radians(sun_el); v = Vector((math.cos(sun_az)*math.cos(e), math.sin(sun_az)*math.cos(e), math.sin(e))); o.rotation_euler = v.to_track_quat("Z","Y").to_euler(); return o

def ridge(coll, x0, x1, y, h, seed, col, depth=260, z=-3, n=90):
    """Distant headland: one noisy strip of hills."""
    b = MB(); rows = 14; g = []
    for j in range(rows):
        v = j/(rows-1); g.append([])
        for i in range(n):
            u = i/(n-1); x = x0+(x1-x0)*u; env = math.sin(math.pi*u)**.55*math.sin(math.pi*min(1,v*.98+.02))**.8
            f = noise.fractal(Vector((x*.006+seed, v*2.2, seed)), .9, 2.1, 6)*.5+.62; g[-1].append((x, y-depth*v, z+h*env*max(.08,f)))
    for j in range(rows-1):
        for i in range(n-1): b.face([g[j][i],g[j+1][i],g[j+1][i+1],g[j][i+1]][::-1], 0, None, True)
    return b.obj(f"ridge{seed}", [M.pbr(f"ridge_{seed}","coast_sand_rocks_02",60,tint=col,tint_amt=.75,gain=2.4,rough=.95,nor=.6,var=.4)], coll, weld=True)
