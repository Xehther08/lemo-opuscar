"""Physically based materials. Image textures are CC0 (Poly Haven), tiled at real scale through metre UVs."""
from pathlib import Path
import bpy
TEX = None     # set by the build script: folder holding <name>_{diff,rough,nor_gl}_1k.jpg
_c = {}

def _img(p, data=False):
    im = bpy.data.images.load(str(p), check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im

class NT:
    """Terse node wiring."""
    def __init__(s, t): s.t = t; s.n = t.nodes; s.l = t.links
    def __call__(s, kind, inp=None, **props):
        n = s.n.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inp or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.l.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n

def new(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
    return m, NT(m.node_tree), b

def plain(name, col, rough=.5, metal=0, coat=0, **kw):
    if name in _c: return _c[name]
    m, n, b = new(name, Base_Color=(*col, 1), Roughness=rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.05, **kw)
    _c[name] = m; return m

def pbr(name, tex, size=2.0, tint=None, tint_amt=1.0, gain=1.0, rough=None, nor=1.0, var=.18, grime=0.0, rot=0.0):
    """tint: recolours by luminance (painted plaster); var: large soft tone variation that hides tiling;
    grime: darker towards the ground of the object."""
    if name in _c: return _c[name]
    m, n, b = new(name); L = n.l
    uv = n("ShaderNodeUVMap", uv_map="UV"); mp = n("ShaderNodeMapping", {"Vector": uv.outputs[0], "Scale": (1/size,)*3, "Rotation": (0, 0, rot)})
    P = Path(TEX); d = n("ShaderNodeTexImage", {"Vector": mp.outputs[0]}, image=_img(P / f"{tex}_diff_1k.jpg")); col = d.outputs[0]
    if tint:
        bw = n("ShaderNodeRGBToBW", {0: col}); k = n("ShaderNodeMath", {0: bw.outputs[0], 1: gain}, operation="MULTIPLY")
        mul = n("ShaderNodeVectorMath", {0: tint, "Scale": k.outputs[0]}, operation="SCALE"); t = n("ShaderNodeMix", data_type="RGBA")
        t.inputs[0].default_value = tint_amt; L.new(col, t.inputs[6]); L.new(mul.outputs[0], t.inputs[7]); col = t.outputs[2]
    elif gain != 1: col = n("ShaderNodeVectorMath", {0: col, "Scale": gain}, operation="SCALE").outputs[0]
    if var:
        g = n("ShaderNodeNewGeometry"); ns = n("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": .16, "Detail": 3.0})
        r = n("ShaderNodeMapRange", {0: ns.outputs[0], 1: .3, 2: .7, 3: 1 - var, 4: 1 + var * .6})
        col = n("ShaderNodeVectorMath", {0: col, "Scale": r.outputs[0]}, operation="SCALE").outputs[0]
    if grime:
        tc = n("ShaderNodeTexCoord"); sp = n("ShaderNodeSeparateXYZ", {0: tc.outputs["Object"]})
        ns = n("ShaderNodeTexNoise", {"Vector": tc.outputs["Object"], "Scale": 1.3, "Detail": 4.0})
        h = n("ShaderNodeMath", {0: ns.outputs[0], 1: 2.2, 2: sp.outputs[2]}, operation="MULTIPLY_ADD")
        r = n("ShaderNodeMapRange", {0: h.outputs[0], 1: .6, 2: 3.2, 3: 1 - grime, 4: 1.0})
        col = n("ShaderNodeVectorMath", {0: col, "Scale": r.outputs[0]}, operation="SCALE").outputs[0]
    L.new(col, b.inputs["Base Color"])
    if rough is None: L.new(n("ShaderNodeTexImage", {"Vector": mp.outputs[0]}, image=_img(P / f"{tex}_rough_1k.jpg", True)).outputs[0], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rough
    if nor:
        t = n("ShaderNodeTexImage", {"Vector": mp.outputs[0]}, image=_img(P / f"{tex}_nor_gl_1k.jpg", True))
        L.new(n("ShaderNodeNormalMap", {"Strength": nor, "Color": t.outputs[0]}, uv_map="UV").outputs[0], b.inputs["Normal"])
    _c[name] = m; return m

def window_glass():
    """Dark room behind reflective glass, a little different in every pane (curtains, lamps)."""
    if "glass" in _c: return _c["glass"]
    m, n, b = new("glass", Roughness=.04, Specular_IOR_Level=.8)
    g = n("ShaderNodeNewGeometry"); r = n("ShaderNodeValToRGB", {0: g.outputs["Random Per Island"]}); e = r.color_ramp.elements
    e[0].color = (.012, .016, .02, 1); e[1].position = .6; e[1].color = (.03, .034, .038, 1)
    x = e.new(.8); x.color = (.30, .27, .22, 1); x = e.new(.97); x.color = (.16, .15, .14, 1)
    n.l.new(r.outputs[0], b.inputs["Base Color"])
    ns = n("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": .7}); bp = n("ShaderNodeBump", {"Strength": .04, "Height": ns.outputs[0]})
    n.l.new(bp.outputs[0], b.inputs["Normal"]); _c["glass"] = m; return m

def stripes(name, c1, c2, w=.35):
    if name in _c: return _c[name]
    m, n, b = new(name, Roughness=.85)
    uv = n("ShaderNodeUVMap", uv_map="UV"); sp = n("ShaderNodeSeparateXYZ", {0: uv.outputs[0]})
    f = n("ShaderNodeMath", {0: sp.outputs[0], 1: w * 2}, operation="FLOORED_MODULO"); s = n("ShaderNodeMath", {0: f.outputs[0], 1: w}, operation="GREATER_THAN")
    x = n("ShaderNodeMix", data_type="RGBA"); n.l.new(s.outputs[0], x.inputs[0]); x.inputs[6].default_value = (*c1, 1); x.inputs[7].default_value = (*c2, 1)
    n.l.new(x.outputs[2], b.inputs["Base Color"]); _c[name] = m; return m

def paint(name, col):
    """Car paint: metallic base under clear coat."""
    return plain(name, col, .42, .25, 1.0)
