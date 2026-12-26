"""People from two CC0 rigged models (Quaternius): recoloured by body part, scaled to real heights,
and posed from sampled clips so any mix of walk / slip / sit / stand can follow the world clock."""
import math, random
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
from . import materials as M, keys

FILES = {"m": ("animatedmen__Smooth_Male_Casual", 1.78, {"walk":"Man_Walk","fall":"Man_Death","idle":"Man_Idle","run":"Man_Run"}),
         "f": ("animatedwoman__Animated-Woman_smooth", 1.67, {"walk":"Walking","fall":"Death","idle":"Idle","run":"Running"})}
SKIN = [(.62,.38,.26), (.42,.23,.14), (.72,.48,.36), (.20,.10,.06), (.52,.31,.20)]; HAIR = [(.03,.018,.012), (.10,.05,.02), (.35,.22,.09), (.012,.011,.012), (.30,.29,.28)]
TOP = [(.75,.74,.70), (.55,.05,.04), (.05,.15,.38), (.80,.52,.10), (.08,.24,.16), (.62,.33,.40), (.10,.10,.12), (.25,.48,.60)]; LEG = [(.045,.07,.14), (.38,.31,.21), (.03,.03,.035), (.22,.24,.26), (.10,.13,.20)]
SHOE = [(.75,.74,.72), (.03,.025,.022), (.22,.10,.05)]
_proto = {}

def load(lib, k):
    if k in _proto: return _proto[k]
    f, H, clips = FILES[k]; old = set(bpy.data.objects); oa = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=str(Path(lib)/f"{f}.glb")); new = [o for o in bpy.data.objects if o not in old]
    arm = next(o for o in new if o.type == "ARMATURE"); mesh = next(o for o in new if o.type == "MESH" and not o.name.startswith("Icos"))
    for o in new:
        if o not in (arm, mesh): bpy.data.objects.remove(o)
    for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
    acts = {a.name.split(".")[0]: a for a in bpy.data.actions if a not in oa}; bones = [b.name for b in arm.pose.bones]; sc = bpy.context.scene; S = {}
    for b in arm.pose.bones: b.rotation_mode = "QUATERNION"
    for c, an in clips.items():
        a = acts[an]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; r0, r1 = a.frame_range; n = 49; X = np.zeros((n, len(bones), 10), np.float32)
        for i in range(n):
            x = r0+(r1-r0)*i/(n-1); sc.frame_set(int(x), subframe=x-int(x))
            for j, b in enumerate(arm.pose.bones): X[i, j, :3] = b.location; X[i, j, 3:7] = b.rotation_quaternion; X[i, j, 7:] = b.scale
        for i in range(1, n): X[i, :, 3:7] *= np.where((X[i, :, 3:7]*X[i-1, :, 3:7]).sum(1) < 0, -1, 1)[:, None]
        S[c] = (X, (r1-r0)/24)
    arm.animation_data.action = acts[clips["idle"]]; arm.animation_data.action_slot = acts[clips["idle"]].slots[0]; sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); e = mesh.evaluated_get(dg)
    zs = [(e.matrix_world @ v.co).z for v in e.data.vertices]; base = arm.matrix_world.copy(); k_ = H/(max(zs)-min(zs)); lift = -min(zs)
    arm.animation_data_clear()
    names = {g.index: g.name for g in mesh.vertex_groups}; me = mesh.data; dom = [names.get(max(v.groups, key=lambda g: g.weight).group, "") if v.groups else "" for v in me.vertices]; mn = [m.name.split(".")[0] for m in me.materials]
    head = [me.vertices[i].co for i, d in enumerate(dom) if d == "Head"]; part = []
    ax = [max(c[i] for c in head)-min(c[i] for c in head) for i in range(3)]
    for p in me.polygons:
        ds = [dom[v] for v in p.vertices]; d = max(set(ds), key=ds.count)
        if k == "m":
            q = mn[p.material_index]; part.append({"Skin":0,"Eyes":4,"Hair":1,"Shirt":2,"Pants":3,"Socks":5}.get(q,0) if not (q == "Skin" and "LowerLeg" in d) else 6)
        else:
            if d.startswith("Head"): part.append(7)
            elif "Neck" in d: part.append(0)
            elif "ForeArm" in d: part.append(8)
            elif "Hand" in d: part.append(0)
            elif "Foot" in d or "Toe" in d: part.append(5)
            elif "Leg" in d: part.append(3)
            elif d == "Hips": part.append(3)
            else: part.append(2)
    if k == "f":                                        # hair: head faces that are on top, behind, or beside the face
        co = np.array([list(me.vertices[v].co) for v in range(len(me.vertices))]); hv = np.array([d.startswith("Head") for d in dom]); lo, hi = co[hv].min(0), co[hv].max(0); up = 1 if (hi-lo)[1] > 1 and abs(lo[1]) > abs(lo[2]) else 2; fw = 3-up; nose = -1 if up == 2 else 1
        for i, p in enumerate(me.polygons):
            if part[i] == 7:
                c = co[list(p.vertices)].mean(0); u = (c-lo)/(hi-lo+1e-9); f = u[fw] if nose > 0 else 1-u[fw]; part[i] = 0 if f > .56 and u[up] < .74 and .16 < u[0] < .84 else 1
    # clean hem: a height mask on the rest pose, so shirt and trousers meet in a line and not along polygon edges
    zc = np.array([list(v.co) for v in me.vertices]); top_v = {v for i, p in enumerate(me.polygons) if part[i] == 2 for v in p.vertices}; leg_v = {v for i, p in enumerate(me.polygons) if part[i] == 3 for v in p.vertices}; seam = list(top_v & leg_v)
    if seam:
        ft = zc[[i for i, d in enumerate(dom) if "Foot" in d or "Toe" in d]].mean(0); hd_ = np.array([list(c) for c in head]).mean(0); up_ = hd_-ft; H_ = np.linalg.norm(up_); hgt = (zc-ft) @ (up_/H_)/H_; at = me.attributes.new("hem", "FLOAT", "POINT"); at.data.foreach_set("value", (hgt-(hgt[seam].min()*.6+hgt[seam].mean()*.4)).astype(np.float32))
    _proto[k] = dict(arm=arm, mesh=mesh, clips=S, bones=bones, base=base, k=k_, lift=lift, part=np.array(part, np.int32)); arm.hide_render = mesh.hide_render = True; arm.hide_viewport = mesh.hide_viewport = True; return _proto[k]

class Person:
    def __init__(s, lib, kind, seed, coll):
        p = s.p = load(lib, kind); r = random.Random(seed); s.r = r; s.arm = p["arm"].copy(); s.mesh = p["mesh"].copy(); s.mesh.data = p["mesh"].data.copy(); s.name = f"person{seed}"; s.arm.name = s.name
        for o in (s.arm, s.mesh): coll.objects.link(o); o.hide_render = o.hide_viewport = False
        s.mesh.parent = s.arm; [setattr(m, "object", s.arm) for m in s.mesh.modifiers if m.type == "ARMATURE"]
        mt = lambda n, L, rough: M.plain(f"{n}{(i := r.randrange(len(L)))}", L[i], rough); sk, ha, tp, lg, sh = mt("skin",SKIN,.55), mt("hair",HAIR,.6), M.plain(f"top{TOP.index(top_c := r.choice(TOP))}", top_c, .85), M.plain(f"leg{LEG.index(leg_c := r.choice(LEG))}", leg_c, .85), mt("shoe",SHOE,.5)
        ms = [sk, ha, tp, lg, M.plain("eye",(.01,.01,.01),.2), sh, lg if r.random() < .7 else sk, sk, tp if r.random() < .5 else sk]; me = s.mesh.data
        if "hem" in me.attributes:
            fit, n, b = M.new(f"outfit{seed}", Roughness=.85); at = n("ShaderNodeAttribute", attribute_name="hem"); st = n("ShaderNodeMath", {0: at.outputs["Fac"], 1: 0.0}, operation="GREATER_THAN"); mx = n("ShaderNodeMix", data_type="RGBA"); n.l.new(st.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*leg_c, 1); mx.inputs[7].default_value = (*top_c, 1); n.l.new(mx.outputs[2], b.inputs["Base Color"]); ms[2] = ms[3] = fit
        me.materials.clear(); [me.materials.append(m) for m in ms]
        me.polygons.foreach_set("material_index", p["part"]); s.sc = r.uniform(.94,1.05)
    def pose(s, clip, ph): X, _ = s.p["clips"][clip]; x = np.clip(ph, 0, 1)*(len(X)-1.001); i = x.astype(int); u = (x-i)[:, None, None]; return X[i]*(1-u)+X[i+1]*u
    def write(s, frames, P, Q, X):
        """P, Q: feet position and orientation (facing local -Y); X: pose array per frame."""
        X = X.copy(); X[:, :, 3:7] /= np.linalg.norm(X[:, :, 3:7], axis=2, keepdims=True)
        k = s.p["k"]*s.sc; b = s.p["base"]; _, bq, bs = b.decompose(); Pq = np.zeros_like(Q); L = np.zeros_like(P)
        for i in range(len(P)): q = Quaternion(Q[i]); Pq[i] = q @ bq; L[i] = P[i]+np.array(q @ Vector((0, 0, s.p["lift"]*k)))
        for i in range(1, len(P)): Pq[i] *= -1 if (Pq[i]*Pq[i-1]).sum() < 0 else 1
        s.arm.scale = bs*k; keys.move(s.arm, frames, L, Pq)
        for j, bn in enumerate(s.p["bones"]):
            x = X[:, j]; e = bn.replace('"', '\\"')
            if np.ptp(x[:, :3], axis=0).max() > 1e-5 or np.abs(x[0, :3]).max() > 1e-5: [keys.curve(s.arm, f'pose.bones["{e}"].location', c, frames, x[:, c]) for c in range(3)]
            [keys.curve(s.arm, f'pose.bones["{e}"].rotation_quaternion', c, frames, x[:, 3+c]) for c in range(4)]
