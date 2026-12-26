"""Environment template: a steep harbour-town street that ends at a quay.
+Y is uphill, the sea is at -Y. The street runs down the middle (x = 0). Reusable by any episode:
build() returns the layout (ground profile, moorings, collections) that directors and simulations read."""
import math, random
import bpy, numpy as np
from mathutils import Matrix, Vector
from .mesh import MB, inst, coll, TRS
from . import materials as M, buildings as B, nature as N, props as P

GRADE, CURVE, QUAY, WATER, ROAD, WALK = .25, 8.0, -9.5, -1.7, 5.0, 8.5
def prof(y):
    """Ground height along the street: flat quay, smooth foot, then a constant 25 % grade."""
    if y <= 0: return 0.0
    if y < CURVE: return GRADE*y*y/(2*CURVE)
    if y < 125: return GRADE*(y-CURVE/2)
    return GRADE*(125-CURVE/2) + .34*(y-125)
def slope(y, e=.05): return math.atan2(prof(y+e)-prof(y-e), 2*e)

def strip(b, x0, x1, y0, y1, dz=0, mat=0, step=1.0, z=prof):
    n = max(1, round((y1-y0)/step))
    for k in range(n):
        a, c = y0+(y1-y0)*k/n, y0+(y1-y0)*(k+1)/n; b.face([(x0,a,z(a)+dz),(x1,a,z(a)+dz),(x1,c,z(c)+dz),(x0,c,z(c)+dz)], mat, [(x0,a),(x1,a),(x1,c),(x0,c)], True)

def build(seed=7, detail=1.0, houses=None):
    rng = random.Random(seed); C = {k: coll(k) for k in ("ground","houses","trees","harbour","props")}; L = {"coll": C, "moorings": [], "prof": prof}
    # --- ground
    b = MB(); strip(b, -ROAD, ROAD, 2, 124); b.obj("road", [M.pbr("asphalt","asphalt_04",4.0,gain=.36,nor=.8,var=.25)], C["ground"])
    b = MB(); wl = .012
    for y in np.arange(9, 120, 4.5): strip(b, -.07, .07, y, y+2.2, wl)
    for s in (-1,1):
        for y in np.arange(10, 118, 6.0): strip(b, min(s*2.75,s*5), max(s*2.75,s*5), y-.05, y+.05, wl)
        strip(b, s*2.75-.05, s*2.75+.05, 10, 118, wl)
    for k in range(9): strip(b, -4.6+k*1.08, -4.05+k*1.08, 3.0, 5.6, wl)
    b.obj("markings", [M.pbr("roadpaint","asphalt_04",2.0,tint=(1,1,.97),gain=1.5,rough=.7,var=.3)], C["ground"])
    b = MB()
    for s in (-1,1):
        x0, x1 = (ROAD+.25, WALK+.3) if s > 0 else (-WALK-.3, -ROAD-.25); strip(b, x0, x1, 2, 124, .14, 0)
        a, c = (ROAD, ROAD+.25) if s > 0 else (-ROAD-.25, -ROAD); strip(b, a, c, 2, 124, .15, 1)
        n = 122
        for k in range(n):
            y0, y1 = 2+k, 3+k; x = s*ROAD; q = [(x,y0,prof(y0)-.05),(x,y1,prof(y1)-.05),(x,y1,prof(y1)+.15),(x,y0,prof(y0)+.15)]; b.face(q if s < 0 else q[::-1], 1)
        b.box((min(x0,a),1.98,-.05),(max(x1,c),2.0,prof(2)+.15),1)
    b.obj("sidewalks", [M.pbr("paving","concrete_pavers_02",2.0,gain=1.25,nor=.8), M.pbr("kerb","white_plaster_02",1.5,tint=(.86,.86,.84),gain=1.2,rough=.8)], C["ground"])
    b = MB(); strip(b, -90, 90, QUAY+.5, 2, 0, 0, 14); b.box((-90,QUAY-.05,-6),(90,QUAY+.5,.02),1,"+y,-z"); b.box((-90,QUAY-.12,-.28),(90,QUAY+.5,.03),2,"+y")
    b.obj("quay", [M.pbr("cobbles","cobblestone_floor_08",2.2,gain=.62,nor=1.1), M.pbr("quaywall","stone_wall_04",2.6,gain=.5,nor=1.5), M.pbr("coping","white_plaster_02",1.8,tint=(.8,.78,.72),gain=1.15,rough=.8)], C["ground"])
    b = MB(); xs = [8.6,20,36,60,90,140,220,340]; ys = [2,14,30,50,75,100,125,160,200,260,340]
    hz = lambda x, y: prof(y) + (0 if y < 100 else 6*math.sin(x*.021+1)*(y-100)/120) - .02
    for s in (-1,1):
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                q = [(s*x0,y0,hz(s*x0,y0)),(s*x1,y0,hz(s*x1,y0)),(s*x1,y1,hz(s*x1,y1)),(s*x0,y1,hz(s*x0,y1))]; b.face(q if s > 0 else q[::-1], 0, None, True)
    b.face([(-340,340,hz(-340,340)),(340,340,hz(340,340)),(340,500,hz(340,340)-8),(-340,500,hz(-340,340)-8)][::1], 0); q = [(-9,124,prof(124)),(9,124,prof(124)),(9,340,prof(340)),(-9,340,prof(340))]; b.face(q, 0)
    for s in (-1,1): b.box((min(s*90,s*340),1.5,-6),(max(s*90,s*340),2,.0),1); 
    b.obj("hill", [M.pbr("grass","aerial_grass_rock",9.0,tint=(.55,.62,.30),tint_amt=.55,gain=1.1,rough=.95), M.pbr("quaywall","stone_wall_04",2.6)], C["ground"], weld=True)
    # --- houses along the street, door at the uphill end, stepping with the slope
    W = 8.0; hid = 0
    for s in (-1,1):
        for k in range(12 if detail >= 1 else 8):
            y0 = 6 + k*W; hid += 1; kw = dict(floors=rng.choice([3,3,4]), shop=rng.random() < .42, brick=rng.random() < .16, roof=rng.choice(["gable","gable","flat"])); kw.update((houses or {}).get(f"{'R' if s>0 else 'L'}{k}", {})); h = B.house(100+hid, W, 9, door_end=0 if s > 0 else 1, **kw); z = prof(y0+W*.72)+.1
            inst(f"house_{'R' if s>0 else 'L'}{k}", h, C["houses"], TRS(WALK, y0+W, z, -math.pi/2) if s > 0 else TRS(-WALK, y0, z, math.pi/2))
    front = [B.house(300+i, 8, 9, [3,4,3,3][i], True, i == 2, ["gable","flat","gable","gable"][i]) for i in range(4)]; back = [B.house(400+i, 8+i%2, 9, 2+i%3, False, i == 3, ["gable","gable","flat"][i%3], simple=True) for i in range(6)]
    for s in (-1,1):
        x = 18.0
        while x < 84: inst("front", front[rng.randrange(4)], C["houses"], TRS(x if s > 0 else -x-8, 5.5, .05)); x += 8.0 if rng.random() < .8 else 11
        for row, y in enumerate([24,43,62,81,100,118]):
            x = 20 + rng.uniform(0,5)
            while x < 120 - row*4:
                q = rng.randrange(6); inst("back", back[q], C["houses"], TRS(x if s > 0 else -x-8, y+rng.uniform(-1.5,1.5), prof(y)+1.0, rng.uniform(-.05,.05))); x += rng.choice([8,9,9,13,17])
    # --- planting
    TR = [N.tree(i, 6.2+.5*i, 2.2+.15*i, int(4200*detail)) for i in range(3)]; CY = [N.tree(10+i, 7.5+i, .85, int(2600*detail), "cypress") for i in range(2)]; tr = lambda me, x, y, z, sc: inst("tree", me, C["trees"], TRS(x, y, z, rng.uniform(0,6.28), sc))
    for x in (-62,-52,-42,-32,-21,-12.5,12.5,21,32,42,52,62): tr(TR[rng.randrange(3)], x+rng.uniform(-.6,.6), .8, 0, rng.uniform(.75,.95))
    for s, ys_ in ((-1,(66,82,98)),(1,(74,90,106))):
        for y in ys_: tr(TR[rng.randrange(3)], s*6.3, y, prof(y)+.1, rng.uniform(.62,.74))
    for _ in range(int(240*detail)):
        s = rng.choice([-1,1]); y = rng.uniform(16, 330); x = s*rng.uniform(19.5, 130 if y < 125 else 260); y = y if y > 125 else 24+19*round((y-24)/19)-4+rng.uniform(-2,2)
        if y < 14: continue
        tr(CY[rng.randrange(2)] if rng.random() < .35 else TR[rng.randrange(3)], x, y, hz(x,y)-.1, rng.uniform(.8,1.35)*(1 if y < 125 else 1.4))
    for _ in range(int(60*detail)): y = rng.uniform(128,230); tr(TR[rng.randrange(3)], rng.uniform(-24,24), y, prof(y)-.2, rng.uniform(1.0,1.6))
    # --- fixed street furniture (cast into the ground)
    lm, bo = P.lamp(), P.bollard()
    L["posts"] = [(-5.6,10),(5.6,45),(-5.6,57),(5.6,75),(-5.6,87),(5.6,104)]
    for x, y in L["posts"]: inst("lamp", lm, C["props"], TRS(x, y, prof(y)+.14, 0, 1.12))
    for x in range(-84, 85, 14): 
        if abs(x) > 6: inst("lamp", lm, C["props"], TRS(x+3, QUAY+1.6, 0, 0, 1.15))
    be = P.bench()
    for x in (-56,-45,-34,-23.5,-14,14.5,24,35,46,57): inst("bench", be, C["props"], TRS(x, QUAY+3.2, 0, math.pi))
    # --- harbour
    b = MB(); piers = [(-30,38),(24,38),(-62,30),(60,30)]
    for px, ln in piers:
        b.box((px-1.4,QUAY-ln,-.42),(px+1.4,QUAY,-.28),0); b.box((px-1.45,QUAY-ln,-.62),(px-1.25,QUAY,-.4),1); b.box((px+1.25,QUAY-ln,-.62),(px+1.45,QUAY,-.4),1)
        for y in np.arange(QUAY-ln+.4, QUAY, 4.6):
            for s in (-1.35,1.35): b.cyl((px+s,y,-6),(px+s,y,.15),.14,1,8)
    b.obj("piers", [M.pbr("pierdeck","weathered_planks",1.7,gain=1.9,rot=1.5708), M.pbr("wood","weathered_planks",1.6)], C["harbour"])
    fleet = [P.sailboat(0), P.fishing(0), P.sailboat(1,10), P.rowboat(0), P.fishing(1), P.sailboat(2,8.2), P.rowboat(1), P.fishing(2)]; i = 0
    ln_ = {"sail": 4.6, "fish": 4.4, "rowb": 2.2}
    def moor(me, x, y, h, bols):
        o = inst(f"boat{len(L['moorings']):02d}", me, C["harbour"], TRS(x, y, WATER, h)); L["moorings"].append({"obj": o, "x": x, "y": y, "h": h, "bollards": bols, "half": ln_[me.name[:4]]})
        for q in bols: inst("bollard", bo, C["harbour"], TRS(*q, 0, .8))
    for px, ln in piers:
        for s in (-1,1):
            for k in range(3 if ln < 35 else 4):
                me = fleet[(i*3+k) % len(fleet)]; hl = ln_[me.name[:4]]; i += 1; y = QUAY-5.5-k*8.2
                if rng.random() < .12: continue
                moor(me, px+s*(1.9+hl), y, -s*math.pi/2 if s < 0 else math.pi/2, [(px+s*1.15,y-1.2,-.28),(px+s*1.15,y+1.2,-.28)])
    for x, me in ((-46,fleet[1]),(-17,fleet[4]),(12.5,fleet[7]),(41,fleet[1]),(-10.5,fleet[3])): moor(me, x, QUAY-2.0, math.pi/2, [(x-3.4,QUAY+.55,.02),(x+3.4,QUAY+.55,.02)])
    b = MB()
    for s, x0, x1 in ((-1,-230,-26),(1,34,230)):
        for k in range(int((x1-x0)/3.0)):
            for r_ in range(3):
                c = Vector((x0+3*k+rng.uniform(-.8,.8), -150+(r_-1)*2.6+rng.uniform(-.5,.5), WATER+(.9 if r_ == 1 else .1))); R = Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(0,6),4,Vector((rng.random(),rng.random(),1)).normalized()); q = rng.uniform(1.2,1.9); b.box((-q,-q,-q),(q,q,q),0,"",R)
    b.obj("breakwater", [M.pbr("rockb","rock_face_03",4,tint=(.62,.6,.56),tint_amt=.8,gain=1.3,rough=.9)], C["harbour"]); inst("lighthouse", P.lighthouse(), C["harbour"], TRS(-24,-150,WATER+1.2)); inst("lighthouse2", P.lighthouse(), C["harbour"], TRS(33,-150,WATER+1.2,0,.7))
    N.ridge(C["harbour"], -1500, -260, -520, 120, 1, (.30,.40,.42)); N.ridge(C["harbour"], 330, 1500, -700, 150, 2, (.34,.44,.48)); N.ridge(C["harbour"], -700, 800, 640, 210, 3, (.30,.36,.22), depth=-260)
    L["sea"] = N.water(C["harbour"], z=WATER, y1=QUAY); return L
