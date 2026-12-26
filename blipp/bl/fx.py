"""Effects as closed-form functions of world time, built in Geometry Nodes: every drop, puff and foam
ring knows where it is at any instant, so slow motion and re-renders are exact."""
import math
import bpy, numpy as np
from . import materials as M, keys
from .mesh import inst

def _attr(n, name, kind): return n("GeometryNodeInputNamedAttribute", {"Name": name}, data_type=kind).outputs[0]

def burst(name, pts, mat, shape, gravity=-9.81, drag=0.0, grow=0.0, floor=None, coll=None):
    """pts: list of (p0, v0, t0, life, size). Position = p0 + v(1-exp(-kt))/k + g t^2/2; size grows by `grow` per second^0.5; 'fade' goes 0..1..0."""
    me = bpy.data.meshes.new(name); me.from_pydata([p[0] for p in pts], [], []); N = len(pts)
    a = me.attributes.new("vel","FLOAT_VECTOR","POINT"); a.data.foreach_set("vector", np.array([p[1] for p in pts], np.float32).ravel())
    for nm, i in (("t0",2),("life",3),("size",4)): a = me.attributes.new(nm,"FLOAT","POINT"); a.data.foreach_set("value", np.array([p[i] for p in pts], np.float32))
    o = inst(name, me, coll); g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); n = M.NT(g); m = lambda op, a, b=0.0, c=0.0: n("ShaderNodeMath", {0: a, 1: b, 2: c}, operation=op).outputs[0]
    i, out = n("NodeGroupInput"), n("NodeGroupOutput"); T = n("ShaderNodeValue", name="T").outputs[0]; age = m("SUBTRACT", T, _attr(n,"t0","FLOAT")); life = _attr(n,"life","FLOAT"); u = m("DIVIDE", age, life)
    tt = m("DIVIDE", m("SUBTRACT", 1.0, m("EXPONENT", m("MULTIPLY", age, -drag))), drag) if drag else age
    mv = n("ShaderNodeVectorMath", {0: _attr(n,"vel","FLOAT_VECTOR"), "Scale": tt}, operation="SCALE").outputs[0]; z = m("MULTIPLY", m("MULTIPLY", age, age), gravity/2); off = n("ShaderNodeVectorMath", {0: mv, 1: n("ShaderNodeCombineXYZ", {2: z}).outputs[0]}, operation="ADD").outputs[0]
    sp = n("GeometryNodeSetPosition", {"Geometry": i.outputs[0], "Offset": off}); ok = n("FunctionNodeBooleanMath", {0: n("ShaderNodeMath", {0: age, 1: 0.0}, operation="GREATER_THAN").outputs[0], 1: n("ShaderNodeMath", {0: u, 1: 1.0}, operation="LESS_THAN").outputs[0]}).outputs[0]
    if floor is not None: pz = n("ShaderNodeSeparateXYZ", {0: n("GeometryNodeInputPosition").outputs[0]}).outputs[2]; ok = n("FunctionNodeBooleanMath", {0: ok, 1: m("GREATER_THAN", pz, floor)}).outputs[0]
    sep = n("GeometryNodeSeparateGeometry", {0: sp.outputs[0], 1: ok}); fade = m("MULTIPLY", n("ShaderNodeMapRange", {0: u, 1: 0.0, 2: .06}).outputs[0], n("ShaderNodeMapRange", {0: u, 1: .25, 2: 1.0, 3: 1.0, 4: 0.0}).outputs[0])
    st = n("GeometryNodeStoreNamedAttribute", {"Geometry": sep.outputs[0], "Name": "fade", "Value": fade}, data_type="FLOAT", domain="POINT"); sz = _attr(n,"size","FLOAT"); s = m("ADD", sz, m("MULTIPLY", m("SQRT", m("MAXIMUM", age, 0.0)), grow)) if grow else m("MULTIPLY", sz, m("SUBTRACT", 1.0, m("MULTIPLY", u, .55)))
    ob = n("GeometryNodeObjectInfo", {"Object": shape}); rnd = n("FunctionNodeRandomValue", data_type="FLOAT_VECTOR"); rnd.inputs[1].default_value = (0,0,6.28) if shape.name.startswith("disc") else (6.28,6.28,6.28)
    ip = n("GeometryNodeInstanceOnPoints", {"Points": st.outputs[0], "Instance": ob.outputs["Geometry"], "Rotation": rnd.outputs[0], "Scale": s}); n.l.new(ip.outputs[0], out.inputs[0]); md = o.modifiers.new("burst","NODES"); md.node_group = g; o["clock"] = 1; return o

def shapes(coll):
    import bmesh; S = {}
    def ico(nm, sub, mat):
        me = bpy.data.meshes.new(nm); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); [setattr(f,"smooth",True) for f in b.faces]; b.to_mesh(me); b.free(); me.materials.append(mat); o = inst(nm, me, coll); o.location = (0,0,-500); return o
    dm, n, p = M.new("spray", Base_Color=(.92,.95,.97,1), Roughness=.35); p.inputs["Emission Color"].default_value = (.8,.9,1,1); p.inputs["Emission Strength"].default_value = .12
    def soft(nm, col, dens, scale):
        m = bpy.data.materials.new(nm); m.use_nodes = True; q = M.NT(m.node_tree); q.n.clear(); lw = q("ShaderNodeLayerWeight", {0: .5}); inv = q("ShaderNodeMath", {0: 1.0, 1: lw.outputs["Facing"]}, operation="SUBTRACT"); pw = q("ShaderNodeMath", {0: inv.outputs[0], 1: 2.6}, operation="POWER")
        tc = q("ShaderNodeTexCoord"); oi = q("ShaderNodeObjectInfo"); ad = q("ShaderNodeVectorMath", {0: tc.outputs["Object"], 1: oi.outputs["Random"]}, operation="ADD"); ns = q("ShaderNodeTexNoise", {"Vector": ad.outputs[0], "Scale": scale, "Detail": 4.0}); mr = q("ShaderNodeMapRange", {0: ns.outputs[0], 1: .36, 2: .68})
        at = q("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="fade"); a = q("ShaderNodeMath", {0: pw.outputs[0], 1: mr.outputs[0]}, operation="MULTIPLY"); a = q("ShaderNodeMath", {0: a.outputs[0], 1: at.outputs["Fac"]}, operation="MULTIPLY"); a = q("ShaderNodeMath", {0: a.outputs[0], 1: dens}, operation="MULTIPLY"); a.use_clamp = True; near = q("ShaderNodeMapRange", {0: q("ShaderNodeCameraData").outputs["View Distance"], 1: 1.5, 2: 5.0}); a = q("ShaderNodeMath", {0: a.outputs[0], 1: near.outputs[0]}, operation="MULTIPLY")
        d = q("ShaderNodeBsdfDiffuse", {0: (*col,1)}); t = q("ShaderNodeBsdfTranslucent", {0: (*col,1)}); mx = q("ShaderNodeMixShader", {0: .5, 1: d.outputs[0], 2: t.outputs[0]}); x = q("ShaderNodeMixShader", {0: a.outputs[0], 1: q("ShaderNodeBsdfTransparent").outputs[0], 2: mx.outputs[0]}); q("ShaderNodeOutputMaterial", {0: x.outputs[0]}); m["haze"] = 1; return m
    S["drop"] = ico("drop", 1, dm); S["mist"] = ico("mist", 3, soft("mistm", (.93,.96,.98), .62, 1.4)); S["smoke"] = ico("smoke", 3, soft("smokem", (.80,.80,.80), .34, 1.3)); S["dust"] = ico("dust", 3, soft("dustm", (.66,.58,.47), .30, 1.3))
    fm = bpy.data.materials.new("foam"); fm.use_nodes = True; q = M.NT(fm.node_tree); q.n.clear(); tc = q("ShaderNodeTexCoord"); ln = q("ShaderNodeVectorMath", {0: tc.outputs["Object"]}, operation="LENGTH").outputs["Value"]; g = q("ShaderNodeNewGeometry"); ns = q("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": 5.5, "Detail": 8.0, "Roughness": .72, "Distortion": .9})
    th = q("ShaderNodeMapRange", {0: ln, 1: .10, 2: 1.0, 3: .46, 4: .72}); e = q("ShaderNodeMath", {0: ns.outputs[0], 1: th.outputs[0]}, operation="SUBTRACT"); e = q("ShaderNodeMath", {0: e.outputs[0], 1: 5.0}, operation="MULTIPLY"); e.use_clamp = True; at = q("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="fade"); a = q("ShaderNodeMath", {0: e.outputs[0], 1: at.outputs["Fac"]}, operation="MULTIPLY"); a = q("ShaderNodeMath", {0: a.outputs[0], 1: .72}, operation="MULTIPLY")
    x = q("ShaderNodeMixShader", {0: a.outputs[0], 1: q("ShaderNodeBsdfTransparent").outputs[0], 2: q("ShaderNodeBsdfDiffuse", {0: (.85,.9,.92,1)}).outputs[0]}); q("ShaderNodeOutputMaterial", {0: x.outputs[0]}); fm["haze"] = 1
    me = bpy.data.meshes.new("disc"); k = 28; me.from_pydata([(math.cos(6.2832*i/k),math.sin(6.2832*i/k),0) for i in range(k)], [], [tuple(range(k))]); me.materials.append(fm); S["disc"] = inst("disc", me, coll); S["disc"].location = (0,0,-500)
    return S

def splash(S, ev, level, rng, coll, name="splash"):
    """Crown, spray column, mist and foam for each body that hits the water; energy sets the size."""
    dr, mi, fo = [], [], []
    for e in ev:
        x, y, _ = e["pos"]; big = e["mass"] > 200; k = (.45+.085*e["speed"]) if big else .16; t = e["t"]
        for _ in range(int(3200*k) if big else 40):
            a = rng.uniform(0, 6.283); up = rng.gamma(3.0, 1.0)*k*1.35+1; out = abs(rng.normal(0, 1.9*k))+.35; r = rng.uniform(.2, 1.5)*k; dr.append(((x+math.cos(a)*r*.8, y+math.sin(a)*r*1.4, level), (math.cos(a)*out, math.sin(a)*out-1.2*k, up*1.25), t+rng.uniform(0,.28), 3.2, (.004+.014*rng.random()**2.4)*(1 if big else .6)))
        if big:
            for _ in range(26): a = rng.uniform(0, 6.283); mi.append(((x+rng.normal(0,.8), y+rng.normal(0,1.2), level+.1), (math.cos(a)*1.3*k, math.sin(a)*1.3*k-.8, rng.uniform(1.5,6.5)*k), t+rng.uniform(0,.3), rng.uniform(1.6,3.2), rng.uniform(.5,1.0)*k))
        for q in range(3 if big else 1): fo.append(((x+rng.normal(0,.5), y-.6*q, level+.02+.004*len(fo)%.05), (0,-.25,0), t+.05+.25*q, 11 if big else 2.5, .9*k))
    if not dr: return []
    return [burst(name+"_drops", dr, None, S["drop"], -9.81, .22, 0, level-.05, coll), burst(name+"_mist", mi, None, S["mist"], -2.2, 1.1, .75, None, coll), burst(name+"_foam", fo, None, S["disc"], 0, .4, 1.25, None, coll)]

def skids(name, tracks, coll):
    """tracks: list of (points[(x,y,z)], times): tyre marks that appear as they are made and then stay."""
    v, f, birth = [], [], []; w = .10
    for P, Tm in tracks:
        P = np.asarray(P); i0 = len(v)
        for i, p in enumerate(P):
            d = P[min(i+1,len(P)-1)]-P[max(i-1,0)]; L = math.hypot(d[0],d[1]) or 1; nx, ny = -d[1]/L*w, d[0]/L*w; v += [(p[0]+nx,p[1]+ny,p[2]),(p[0]-nx,p[1]-ny,p[2])]; birth += [Tm[i]]*2
            if i: j = i0+2*i; f.append((j-2,j-1,j+1,j))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); a = me.attributes.new("birth","FLOAT","POINT"); a.data.foreach_set("value", np.array(birth, np.float32)); m = bpy.data.materials.new("skid"); m.use_nodes = True; n = M.NT(m.node_tree); n.n.clear()
    T = n("ShaderNodeValue", name="T"); at = n("ShaderNodeAttribute", attribute_name="birth"); on = n("ShaderNodeMath", {0: T.outputs[0], 1: at.outputs["Fac"]}, operation="GREATER_THAN"); g = n("ShaderNodeNewGeometry"); ns = n("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": 9.0, "Detail": 3.0}); r = n("ShaderNodeMapRange", {0: ns.outputs[0], 1: .3, 2: .7, 3: .45, 4: .9}); a = n("ShaderNodeMath", {0: on.outputs[0], 1: r.outputs[0]}, operation="MULTIPLY")
    x = n("ShaderNodeMixShader", {0: a.outputs[0], 1: n("ShaderNodeBsdfTransparent").outputs[0], 2: n("ShaderNodeBsdfDiffuse", {0: (.012,.012,.013,1)}).outputs[0]}); n("ShaderNodeOutputMaterial", {0: x.outputs[0]}); m["haze"] = 1; me.materials.append(m); return inst(name, me, coll)

def set_clock(frames, world, sea):
    """Hands the world clock to every node tree that has a value node called T."""
    for g in bpy.data.node_groups:
        if g.bl_idname == "GeometryNodeTree" and "T" in g.nodes: keys.node_value(g, "T", frames, world)
    for m in bpy.data.materials:
        if m.node_tree and "T" in m.node_tree.nodes: keys.node_value(m.node_tree, "T", frames, sea if m.name == "sea" else world)
