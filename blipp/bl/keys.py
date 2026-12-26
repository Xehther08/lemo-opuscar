"""Fast keyframes: whole numpy tracks written straight into Blender 5 layered actions."""
import bpy, numpy as np

def _bag(idb, kind):
    ad = idb.animation_data or idb.animation_data_create()
    if ad.action is None:
        a = bpy.data.actions.new(idb.name+"_act"); s = a.slots.new(kind, idb.name[:60]); ad.action = a; ad.action_slot = s; a.layers.new("L").strips.new(type="KEYFRAME")
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)

def curve(idb, path, index, frames, vals, kind="OBJECT", const=False, group=None):
    vals = np.asarray(vals, np.float32); frames = np.asarray(frames, np.float32)
    if len(vals) > 2:                                   # drop keys inside flat stretches
        d = np.abs(np.diff(vals)) > 1e-6; keep = np.ones(len(vals), bool); keep[1:-1] = d[1:] | d[:-1]; frames, vals = frames[keep], vals[keep]
    b = _bag(idb, kind); f = b.fcurves.find(path, index=index) or b.fcurves.new(path, index=index); f.keyframe_points.clear(); f.keyframe_points.add(len(vals))
    f.keyframe_points.foreach_set("co", np.stack([frames, vals], 1).ravel()); f.keyframe_points.foreach_set("interpolation", np.full(len(vals), 0 if const else 1, np.int32)); f.update()

def move(o, frames, P, Q=None, S=None):
    o.rotation_mode = "QUATERNION"
    for i in range(3): curve(o, "location", i, frames, P[:, i])
    if Q is not None:
        for i in range(4): curve(o, "rotation_quaternion", i, frames, Q[:, i])
    if S is not None:
        for i in range(3): curve(o, "scale", i, frames, S if S.ndim == 1 else S[:, i])

def show(o, frames, on):
    """on: bool per frame"""
    v = 1-np.asarray(on, np.float32); curve(o, "hide_render", 0, frames, v, const=True); curve(o, "hide_viewport", 0, frames, v, const=True)

def node_value(tree, node, frames, vals): curve(tree, f'nodes["{node}"].outputs[0].default_value', 0, frames, vals, kind="NODETREE")
