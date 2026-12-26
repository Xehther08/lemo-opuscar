"""Cars from CC0 models (Quaternius), rescaled to real sizes and given real paint, glass, rubber and lamps."""
from pathlib import Path
import bpy, math
from mathutils import Matrix, Vector
from . import materials as M
SPEC = {"sedan": ("cars__NormalCar1", 4.55, 1.80, 1.46), "hatch": ("cars__NormalCar2", 3.85, 1.72, 1.50), "suv": ("cars__SUV", 4.65, 1.92, 1.74),
        "coupe": ("cars__SportsCar2", 4.45, 1.84, 1.34), "taxi": ("cars__Taxi", 4.55, 1.80, 1.62)}
PAINT = {"white": (.80,.80,.78), "red": (.50,.02,.018), "blue": (.025,.09,.32), "silver": (.42,.44,.46), "black": (.015,.015,.018), "green": (.02,.13,.075),
         "yellow": (.86,.42,.02), "sand": (.50,.40,.26), "teal": (.03,.25,.27), "orange": (.70,.18,.02)}
_p = {}

def _mat(n, col):
    n = n.lower()
    if "window" in n: return M.plain("carglass", (.012,.015,.018), .03, 0, 0)
    if "headl" in n or "whitelights" in n: return M.plain("headlamp", (.85,.87,.9), .08, .3, 1)
    if "tail" in n: return M.plain("taillamp", (.45,.008,.006), .15, 0, 1)
    if "black" in n: return M.plain("rubber", (.018,.018,.019), .75)
    if "grey" in n: return M.plain("alloy", (.45,.46,.47), .3, .9)
    if "material" in n: return M.plain("plate", (.6,.6,.55), .5)
    return M.paint(f"paint_{col}", PAINT[col])

def mesh(lib, kind, col):
    if (kind, col) in _p: return _p[kind, col]
    f, L, W, H = SPEC[kind]; old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(Path(lib) / f"{f}.glb")); new = [o for o in bpy.data.objects if o not in old]
    ms = [o for o in new if o.type == "MESH" and not o.name.startswith("Icosphere")]; bpy.context.view_layer.update()
    import bmesh
    bm = bmesh.new(); names = []; lay = None
    for o in ms:
        me = o.data.copy(); me.transform(o.matrix_world); k = len(names); names += [m.name for m in me.materials]
        n0 = len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for q in bm.faces[n0:]: q.material_index += k
        bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    xs = [[v.co[i] for v in bm.verts] for i in range(3)]; lo = [min(x) for x in xs]; hi = [max(x) for x in xs]
    S = (W/(hi[0]-lo[0]), L/(hi[1]-lo[1]), H/(hi[2]-lo[2]))
    for v in bm.verts: v.co = Vector(((v.co.x-(lo[0]+hi[0])/2)*S[0], (v.co.y-(lo[1]+hi[1])/2)*S[1], (v.co.z-lo[2])*S[2]))
    me = bpy.data.meshes.new(f"car_{kind}_{col}"); 
    for e in bm.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(32)
    for q in bm.faces: q.smooth = True
    bm.to_mesh(me); bm.free()
    for n in names: me.materials.append(_mat(n, col))
    for o in new: bpy.data.objects.remove(o)
    _p[kind, col] = me; return me
