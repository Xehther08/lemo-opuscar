"""Render set-up shared by every episode: engine, colour, haze, bloom, vertical format."""
import math, bpy
from mathutils import Vector
from . import materials as M

def clear(): bpy.ops.wm.read_factory_settings(use_empty=True); M._c.clear()

def setup(w=1080, h=1920, pct=100, spp=12, fps=24, blur=True, exposure=.35, threads=0):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, pct; r.fps = fps
    c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.adaptive_min_samples = 4; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 64; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 12
    c.use_light_tree = False; r.use_persistent_data = True; r.use_motion_blur = blur; r.motion_blur_shutter = .42
    if threads: r.threads_mode = "FIXED"; r.threads = threads
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 20
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = t; t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n = M.NT(t)
    rl = n("CompositorNodeRLayers"); out = n("NodeGroupOutput")
    gl = n("CompositorNodeGlare", {"Image": rl.outputs["Image"]})
    try: gl.inputs["Type"].default_value = "Bloom"; gl.inputs["Threshold"].default_value = 1.6; gl.inputs["Strength"].default_value = .18; gl.inputs["Size"].default_value = .45
    except Exception as e: print("glare", e)
    n.l.new(gl.outputs[0], out.inputs[0]); r.use_compositing = True; return sc

def camera(name, loc, at, lens=35, coll=None):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.clip_end = 6000; c.clip_start = .1; o = bpy.data.objects.new(name, c); (coll or bpy.context.scene.collection).objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(at)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return o

def haze(dist=1500.0, col=(.50,.63,.78), amt=.92, start=25.0):
    """Aerial perspective inside every material (camera rays only): clean edges, no compositing masks."""
    for m in bpy.data.materials:
        if not m.node_tree or m.get("haze"): continue
        o = next((x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if not o or not o.inputs[0].links: continue
        n = M.NT(m.node_tree); src = o.inputs[0].links[0].from_socket; c = n("ShaderNodeCameraData"); lp = n("ShaderNodeLightPath")
        d = n("ShaderNodeMath", {0: start, 1: c.outputs["View Distance"], }, operation="SUBTRACT"); e = n("ShaderNodeMath", {0: d.outputs[0], 1: dist}, operation="DIVIDE"); e.use_clamp = False
        x = n("ShaderNodeMath", {0: e.outputs[0]}, operation="EXPONENT"); f = n("ShaderNodeMath", {0: 1.0, 1: x.outputs[0]}, operation="SUBTRACT"); f.use_clamp = True
        a = n("ShaderNodeMath", {0: f.outputs[0], 1: amt}, operation="MULTIPLY"); k = n("ShaderNodeMath", {0: a.outputs[0], 1: lp.outputs["Is Camera Ray"]}, operation="MULTIPLY")
        n.l.new(n("ShaderNodeMixShader", {0: k.outputs[0], 1: src, 2: n("ShaderNodeEmission", {0: (*col,1)}).outputs[0]}).outputs[0], o.inputs[0]); m["haze"] = 1
