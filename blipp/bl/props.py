"""Street and harbour props, all in metres."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from .mesh import MB, TRS
from . import materials as M

def _m(): return dict(iron=M.plain("iron",(.03,.032,.035),.45,.6), galv=M.plain("galv",(.55,.57,.58),.38,.85), wood=M.pbr("wood","weathered_planks",1.6,gain=1.3), white=M.plain("white",(.78,.77,.74),.45),
    glow=M.plain("lamp",(.95,.92,.8),.2), rope=M.plain("rope",(.42,.33,.20),.9), stone=M.pbr("trim","white_plaster_02",2.0), dark=M.plain("rubber",(.018,.018,.019),.75))

def lamp():
    m = _m(); b = MB(); b.lathe([(.16,0),(.16,.12),(.11,.2),(.075,.9),(.055,1.0),(.045,3.6),(.07,3.65),(.03,3.8)], mat=0, n=10)
    b.lathe([(.0,3.8),(.10,3.82),(.17,4.2),(.16,4.22)], mat=1, n=6); b.lathe([(.22,4.2),(.12,4.36),(.03,4.46),(0,4.6)], mat=0, n=6); return b.mesh("lamp", [m["iron"], m["glow"]])

def bench():
    m = _m(); b = MB()
    for k in range(4): b.box((-.8,-.2+k*.12,.42),(.8,-.1+k*.12,.46),1)
    for k in range(3): b.box((-.8,.27+k*.03,.52+k*.13),(.8,.30+k*.03,.62+k*.13),1)
    for x in (-.65,.6): b.box((x,-.2,0),(x+.05,-.15,.42),0); b.box((x,.22,0),(x+.05,.28,.9),0); b.box((x,-.2,.38),(x+.05,.28,.42),0)
    return b.mesh("bench", [m["iron"], m["wood"]])

def bollard():
    m = _m(); b = MB(); b.lathe([(.24,0),(.24,.05),(.15,.09),(.13,.38),(.2,.45),(.21,.52),(.14,.58),(0,.6)], mat=0, n=40); return b.mesh("bollard", [m["iron"]])

def bin_():
    m = _m(); b = MB(); b.lathe([(.24,0),(.27,.85),(.29,.87),(.29,.92),(.2,.93),(.19,.8),(0,.8)], mat=0, n=14); return b.mesh("bin", [M.plain("bin",(.03,.12,.075),.4)])

def planter(seed=0):
    b = MB(); b.box((-.6,-.28,0),(.6,.28,.55),0); R = random.Random(seed)
    from .nature import leaf_mat
    for _ in range(420):
        c = Vector((R.uniform(-.58,.58),R.uniform(-.3,.3),.55+abs(R.gauss(0,.2)))); n = Vector((R.gauss(0,1),R.gauss(0,1),1+R.random())).normalized(); a = n.orthogonal().normalized(); a.rotate(Matrix.Rotation(R.random()*6.28,3,n)); t = n.cross(a); s = R.uniform(.05,.1)
        b.face([c-a*s,c-t*s*.6,c+a*s,c+t*s*.6], 2 if R.random() < .22 else 1, [(0,0),(1,0),(1,1),(0,1)])
    return b.mesh(f"planter{seed}", [M.pbr("trim","white_plaster_02",2.0), leaf_mat("leaf_pl",(.045,.11,.018),(.13,.20,.035)), M.plain(f"petal{seed%3}",[(.7,.05,.12),(.8,.35,.03),(.75,.65,.75)][seed%3],.6)])

def cafe_table():
    m = _m(); b = MB(); b.lathe([(0,.72),(.36,.72),(.36,.75),(0,.75)], mat=1, n=20); b.cyl((0,0,.02),(0,0,.72),.03,0,8); b.lathe([(.24,0),(.24,.03),(0,.05)], mat=0, n=14); return b.mesh("table", [m["iron"], m["white"]])

def chair(k=0):
    c = [(.45,.04,.03),(.04,.16,.30)][k%2]; b = MB(); b.box((-.21,-.21,.43),(.21,.21,.46),0); b.box((-.21,.19,.62),(.21,.215,.88),0)
    for x in (-.2,.18):
        for y in (-.2,.18): b.box((x,y,0),(x+.022,y+.022,.43 if y<0 else .9),1)
    return b.mesh(f"chair{k}", [M.plain(f"chair{k%2}",c,.4), _m()["iron"]])

def parasol(k=0):
    from .buildings import AWNS
    b = MB(); b.cyl((0,0,0),(0,0,2.5),.025,1,8); b.lathe([(.28,0),(.28,.06),(0,.1)], mat=1, n=12); n = 8; r = 1.35
    for i in range(n):
        a0, a1 = 2*math.pi*i/n, 2*math.pi*(i+1)/n; P = lambda a, q, z: (q*math.cos(a), q*math.sin(a), z); mt = 0 if i%2 else 2
        b.face([P(a0,r,2.08),P(a1,r,2.08),(0,0,2.55)], mt); b.face([P(a1,r,2.07),P(a0,r,2.07),(0,0,2.54)], mt); b.face([P(a0,r,1.93),P(a1,r,1.93),P(a1,r,2.08),P(a0,r,2.08)], mt)
    c = AWNS[k%4]; return b.mesh(f"parasol{k}", [M.plain(f"para{k%4}",c[0],.85), _m()["iron"], M.plain("paraw",c[1],.85)])

def crate(w=.6, d=.4, h=.2):
    b = MB(); t = .015
    for z in (0,.075,.15):
        b.box((-w/2,-d/2,z),(w/2,-d/2+t,z+.055),0); b.box((-w/2,d/2-t,z),(w/2,d/2,z+.055),0); b.box((-w/2,-d/2,z),(-w/2+t,d/2,z+.055),0); b.box((w/2-t,-d/2,z),(w/2,d/2,z+.055),0)
    b.box((-w/2,-d/2,0),(w/2,d/2,.012),0); return b.mesh("crate", [M.pbr("cratewood","brown_planks_05",.5,tint=(.85,.6,.33),gain=1.4,rough=.8)])

def stall_table(w=2.6, d=1.0, h=.72):
    b = MB(); b.box((-w/2,-d/2,h-.05),(w/2,d/2,h),0)
    for x in (-w/2+.05,w/2-.11):
        for y in (-d/2+.05,d/2-.11): b.box((x,y,0),(x+.06,y+.06,h-.05),0)
    b.box((-w/2+.02,-d/2-.01,h-.42),(w/2-.02,-d/2,h),1); return b.mesh("stall", [_m()["wood"], M.stripes("awn2",(.05,.12,.34),(.9,.87,.8))])

def orange():
    import bpy, bmesh
    if "orange" in bpy.data.meshes: return bpy.data.meshes["orange"]
    me = bpy.data.meshes.new("orange"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.05); [setattr(f,"smooth",True) for f in bm.faces]; bm.to_mesh(me); bm.free()
    m, n, p = M.new("orange", Base_Color=(.85,.22,.012,1), Roughness=.38, Subsurface_Weight=.08); g = n("ShaderNodeTexCoord"); ns = n("ShaderNodeTexNoise", {"Vector": g.outputs["Object"], "Scale": 160.0}); n.l.new(n("ShaderNodeBump", {"Strength": .25, "Distance": .002, "Height": ns.outputs[0]}).outputs[0], p.inputs["Normal"]); me.materials.append(m); return me

def tube(L, r=.03, n=28): b = MB(); b.cyl((0,0,-L/2),(0,0,L/2),r,0,n); return b.mesh(f"tube{L:.2f}", [_m()["galv"]])
def board(L=2.0): b = MB(); b.box((-L/2,-.115,-.02),(L/2,.115,.02),0); return b.mesh(f"board{L:.1f}", [M.pbr("scaffboard","brown_planks_05",1.0,tint=(.80,.60,.36),gain=1.35,rough=.85)])

# ---- boats: bow towards +Y, waterline at z=0 ----
def _hull(b, L, W, H, draft, mat, deck, stripe=None, n=18, sheer=.35):
    R = []
    for k in range(n):
        u = k/(n-1); y = -L/2+L*u; w = W/2*(1-max(0,(u-.45)/.55)**2.4)*(.86+.14*min(1,u/.35)); w = max(w,.02); z1 = H*(1+sheer*max(0,u-.3)**1.6); zb = -draft*(1-max(0,(u-.6)/.4)**2)
        R.append([(-w,y,z1),(-w*.97,y,z1*.55),(-w*.86,y,0),(-w*.45,y,zb*.8),(0,y,zb),(w*.45,y,zb*.8),(w*.86,y,0),(w*.97,y,z1*.55),(w,y,z1)])
    for A, B in zip(R, R[1:]):
        for i in range(8): b.face([A[i],A[i+1],B[i+1],B[i]][::-1], stripe if stripe is not None and i in (0,7) else mat, None, True)
        b.face([(A[0][0]*.95,A[0][1],A[0][2]-.1),(A[8][0]*.95,A[8][1],A[8][2]-.1),(B[8][0]*.95,B[8][1],B[8][2]-.1),(B[0][0]*.95,B[0][1],B[0][2]-.1)], deck)
        for s, i in ((1,0),(-1,8)):
            q = [A[i],B[i],(B[i][0]*.95,B[i][1],B[i][2]-.1),(A[i][0]*.95,A[i][1],A[i][2]-.1)]; b.face(q if s > 0 else q[::-1], mat); b.face(q[::-1] if s > 0 else q, mat)
    b.face(R[0], mat)

def sailboat(k=0, L=9.0):
    m = _m(); b = MB(); _hull(b, L, 2.9, .95, .45, 0, 1, 2); c = [(-.95,-1.6,.85),(.95,-1.6,.85),(.62,2.2,1.0),(-.62,2.2,1.0)]; t = [(-.8,-1.5,1.42),(.8,-1.5,1.42),(.42,1.7,1.36),(-.42,1.7,1.36)]
    b.face(t, 0)
    for i in range(4): j = (i+1)%4; b.face([c[i],c[j],t[j],t[i]], 0); 
    for s in (-1,1):
        for y0, y1 in ((-1.1,-.3),(0,.8)): x = lambda y: s*(.93-(y+1.6)*.075); b.face([(x(y0),y0,1.05),(x(y1),y1,1.08),(x(y1)*.95,y1,1.27),(x(y0)*.93,y0,1.27)][::s], 3)
    b.cyl((0,.9,1.0),(0,.9,11.0),.07,4,8,.045); b.cyl((0,.85,2.1),(0,-3.4,2.0),.05,4,8); b.cyl((0,.75,2.25),(0,-3.2,2.15),.15,5,8,.10); b.cyl((-1.1,.9,6.2),(1.1,.9,6.2),.025,4,6)
    for p in ((0,L/2-.1,1.25),(0,-L/2+.1,1.0),(-1.35,.6,.95),(1.35,.6,.95)): b.cyl(p,(0,.9,10.8),.012,4,4,caps=False)
    for s in (-1,1):
        for i in range(6): y = -L/2+.4+i*1.45; w = 1.35*(1-max(0,((y+L/2)/L-.45)/.55)**2.4); b.cyl((s*w,y,.9),(s*w,y,1.55),.014,4,5)
    return b.mesh(f"sailboat{k}", [M.plain("gel",(.82,.82,.80),.18,0,.6), M.pbr("teak","brown_planks_05",.6,tint=(.8,.52,.28),gain=1.3,rough=.7), M.plain(f"stripe{k}",[(.03,.09,.28),(.5,.04,.03),(.03,.22,.2)][k%3],.2,0,.6), M.plain("carglass",(.012,.015,.018),.03), m["galv"], M.plain(f"cover{k}",[(.04,.1,.3),(.35,.05,.05),(.05,.2,.2)][k%3],.85)])

def fishing(k=0, L=8.5):
    m = _m(); b = MB(); _hull(b, L, 3.0, 1.05, .5, 0, 1, 2, sheer=.7); x = .85
    b.box((-x,-1.9,.9),(x,.5,2.9),3,"-z"); b.box((-x-.15,-2.1,2.9),(x+.15,.75,3.0),0)
    for s in (-1,1): b.face([(s*(x+.005),-1.5,1.95),(s*(x+.005),.2,1.95),(s*(x+.005),.2,2.65),(s*(x+.005),-1.5,2.65)][::s], 4)
    b.face([(x-.15,.505,1.95),(-x+.15,.505,1.95),(-x+.15,.505,2.65),(x-.15,.505,2.65)], 4)
    b.cyl((0,-1.2,3.0),(0,-1.2,5.6),.05,5,8); b.cyl((0,-1.2,5.0),(0,-3.6,3.6),.035,5,6); b.box((-.6,1.4,.95),(.6,2.3,1.35),1)
    for i in range(5): b.lathe([(.10,0),(.14,.12),(.10,.24),(0,.26)], (-1.25+.02*i,-3.2+i*.5,.95), 6, 8)
    return b.mesh(f"fishing{k}", [M.plain(f"fhull{k}",[(.05,.22,.42),(.62,.10,.05),(.08,.33,.22)][k%3],.4), M.pbr("deck","brown_planks_05",.6,gain=.9), M.plain("fstripe",(.85,.83,.76),.4), M.plain("white",(.78,.77,.74),.45), M.plain("carglass",(.012,.015,.018),.03), m["galv"], M.plain("buoy",(.8,.2,.03),.5)])

def rowboat(k=0):
    b = MB(); _hull(b, 4.2, 1.5, .5, .2, 0, 1, None); 
    for y in (-1.0,.1,1.0): b.box((-.62,y-.13,.36),(.62,y+.13,.4),1)
    return b.mesh(f"rowboat{k}", [M.plain(f"row{k}",[(.75,.72,.64),(.1,.28,.4),(.5,.09,.05)][k%3],.5), M.pbr("deck","brown_planks_05",.6,gain=.9)])

def lighthouse():
    b = MB(); b.lathe([(2.0,0),(1.9,3),(1.65,3.0)], mat=0, n=24); b.lathe([(1.65,3),(1.5,5)], mat=1, n=24); b.lathe([(1.5,5),(1.38,7)], mat=0, n=24); b.lathe([(1.38,7),(1.25,9),(1.8,9.1),(1.8,9.3),(.95,9.3)], mat=1, n=24)
    b.lathe([(.95,9.3),(.95,11)], mat=2, n=12); b.lathe([(1.2,11),(.5,11.9),(0,12.2)], mat=1, n=16); return b.mesh("lighthouse", [M.plain("white",(.78,.77,.74),.45), M.plain("lred",(.55,.05,.035),.45), M.plain("carglass",(.012,.015,.018),.03)])

def stall(w=2.6, d=1.0, h=.8, grade=.25):
    """Market stall built level on a slope: w runs along the street (+Y uphill), legs are cut to the grade."""
    b = MB(); z = lambda y: grade*y; b.box((-d/2,-w/2,h-.05),(d/2,w/2,h),0)
    for x in (-d/2+.03,d/2-.09):
        for y in (-w/2+.05,w/2-.11): b.box((x,y,z(y)),(x+.06,y+.06,h-.05),0)
    for x, s in ((-d/2-.01,1),(d/2+.01,-1)):
        q = [(x,-w/2,h-.45),(x,w/2,h-.3),(x,w/2,h),(x,-w/2,h)]; b.face(q[::-s], 1, [(0,0),(w,0),(w,.4),(0,.4)])
    return b.mesh("stall", [_m()["wood"], M.stripes("awn2",(.05,.12,.34),(.9,.87,.8))])

def tray(): b = MB(); b.box((-.34,-.29,0),(.34,.29,.03),0); return b.mesh("tray", [M.pbr("cratewood","brown_planks_05",.5,tint=(.85,.6,.33),gain=1.4,rough=.8)])

def rope(pts, r=.022, n=6, name="rope"):
    b = MB(); P = [Vector(p) for p in pts]; R = []
    for i, p in enumerate(P):
        d = (P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); a = d.cross(Vector((0,0,1))); a = a.normalized() if a.length > 1e-3 else Vector((1,0,0)); c = d.cross(a); R.append([p+(a*math.cos(6.2832*k/n)+c*math.sin(6.2832*k/n))*r for k in range(n)])
    b.loft(R, 0); return b.mesh(name, [_m()["rope"]])

def clamped_tube(L, zs, r=.03):
    """standard with couplers: a band round the tube, a jaw to the side and the bolt that squeezes it"""
    m = _m(); t = tube(L); b = MB()
    for i, z in enumerate(zs):
        z = max(-L/2+.06, min(L/2-.06, z)); q = 1.5708*(i % 2)
        b.cyl((0,0,z-.028), (0,0,z+.028), r+.012, 0, 12); c, s = math.cos(q), math.sin(q); R = Matrix.Translation((0,0,z)) @ Matrix.Rotation(q,4,"Z"); b.box((.02,-.03,-.03),(.10,.03,.03),0,"",R); b.cyl(tuple(R @ Vector((.055,-.075,0))), tuple(R @ Vector((.055,.06,0))), .009, 0, 6)
    c = b.mesh("couplers", [M.plain("coupler",(.62,.42,.14),.38,.8)]); me = bpy.data.meshes.new(f"standard{L}"); g = bmesh.new(); g.from_mesh(t); n0 = len(g.faces); k = len(t.materials); g.from_mesh(c); g.faces.ensure_lookup_table()
    for f in g.faces[n0:]: f.material_index = k
    g.to_mesh(me); g.free(); [me.materials.append(x) for x in list(t.materials)+list(c.materials)]; return me
