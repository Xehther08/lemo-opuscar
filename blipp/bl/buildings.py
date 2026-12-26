"""Procedural townhouses: real window openings with reveals, frames, sills and shutters,
shopfronts with awnings, balconies, cornices, tiled roofs, gutters and chimneys.
A house stands with its front face on y=0 looking towards -Y, x from 0 to w, ground at z=0
(its plinth runs below ground so it can stand on a slope)."""
import random
from mathutils import Matrix, Vector
from .mesh import MB
from . import materials as M

WALL, TRIM, GLASS, SHUT, DOOR, ROOF, METAL, AWN, PLINTH, WOOD, SIGN, DARK = range(12)
WALLS = {"ochre": (.93,.62,.30), "rose": (.90,.50,.38), "cream": (1.0,.88,.68), "white": (1.0,.97,.92), "terracotta": (.84,.38,.22),
         "sky": (.55,.72,.86), "sage": (.62,.74,.56), "lemon": (1.0,.82,.45)}
SHUTS = [(.05,.17,.13), (.06,.13,.24), (.25,.08,.05), (.11,.22,.24), (.34,.32,.28)]
AWNS = [((.62,.05,.04), (.9,.87,.8)), ((.04,.2,.13), (.9,.87,.8)), ((.05,.12,.34), (.9,.87,.8)), ((.85,.5,.08), (.92,.9,.84))]

def mats(rng, brick=False):
    k = rng.choice(list(WALLS)); s = rng.randrange(len(SHUTS)); a = rng.randrange(len(AWNS)); d = rng.randrange(len(SHUTS))
    wall = M.pbr("wall_brick", "brick_wall_006", 1.6, gain=.8, grime=.3) if brick else \
           M.pbr(f"wall_{k}", "white_plaster_02", 3.0, tint=WALLS[k], tint_amt=.96, gain=1.75, rough=.88, nor=.6, var=.14, grime=.24)
    return [wall, M.pbr("trim", "white_plaster_02", 2.0, tint=(1,.96,.88), gain=1.9, rough=.7, nor=.4, var=.08), M.window_glass(),
            M.plain(f"shut{s}", SHUTS[s], .5), M.plain(f"door{d}", SHUTS[d], .35, coat=.3),
            M.pbr("roof", "clay_roof_tiles_02", 2.2, gain=.62, nor=1.6, var=.3), M.plain("iron", (.03,.032,.035), .45, .6),
            M.stripes(f"awn{a}", *AWNS[a]), M.pbr("plinth", "stone_wall_04", 2.2, gain=.62), M.pbr("wood", "weathered_planks", 1.6, gain=1.3),
            M.plain(f"sign{a}", AWNS[a][0], .4), M.plain("interior", (.02,.018,.016), .9)]

def wall(b, T, w, h, holes, mat=WALL):
    """Wall in the plane T maps from (x,0,z); holes = (x0,x1,z0,z1). The reveals are 0.2 m deep."""
    P = lambda x, y, z: T @ Vector((x, y, z))
    xs = sorted({0, w, *[v for q in holes for v in q[:2]]}); zs = sorted({0, h, *[v for q in holes for v in q[2:]]})
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            cx, cz = (x0+x1)/2, (z0+z1)/2
            if any(a < cx < c and d < cz < e for a, c, d, e in holes): continue
            b.face([P(x0,0,z0), P(x1,0,z0), P(x1,0,z1), P(x0,0,z1)], mat)
    for a, c, d, e in holes:
        r = .2
        for q in ([(a,0,d),(a,r,d),(a,r,e),(a,0,e)], [(c,r,d),(c,0,d),(c,0,e),(c,r,e)], [(a,0,e),(a,r,e),(c,r,e),(c,0,e)], [(a,r,d),(a,0,d),(c,0,d),(c,r,d)]):
            b.face([P(*p) for p in q], mat)

def window(b, T, a, c, d, e, shutters=True, open_=1.0, sill=True, cols=2):
    bx = lambda p, q, m, s="": b.box(p, q, m, s, T); f = .06
    b.face([T @ Vector(p) for p in [(a,.17,d),(c,.17,d),(c,.17,e),(a,.17,e)]], GLASS)
    bx((a,.1,d),(a+f,.17,e),TRIM); bx((c-f,.1,d),(c,.17,e),TRIM); bx((a,.1,d),(c,.17,d+f),TRIM); bx((a,.1,e-f),(c,.17,e),TRIM)
    for k in range(1, cols): x = a + (c-a)*k/cols; bx((x-.03,.1,d),(x+.03,.17,e),TRIM)
    z = d + (e-d)*.66; bx((a,.12,z-.02),(c,.17,z+.02),TRIM)
    if sill: bx((a-.1,-.12,d-.1),(c+.1,.05,d),TRIM)
    bx((a-.1,-.05,e),(c+.1,.02,e+.14),TRIM)
    if shutters:
        w = (c-a)/2
        for x0, x1 in ((a-w-.03, a-.03), (c+.03, c+w+.03)):
            bx((x0,-.06,d),(x1,-.015,e),SHUT)
            n = int((e-d)/.13)
            for k in range(1, n): zz = d + (e-d)*k/n; bx((x0+.05,-.075,zz-.03),(x1-.05,-.06,zz+.012),SHUT,"+y")

def balcony(b, T, a, c, z):
    bx = lambda p, q, m: b.box(p, q, m, "", T); d = .85
    bx((a-.25,-d,z-.14),(c+.25,0,z),TRIM); bx((a-.25,-d,z+.92),(c+.25,-d+.05,z+.97),METAL)
    for x in (a-.25, c+.2): bx((x,-d,z+.92),(x+.05,0,z+.97),METAL)
    n = int((c-a+.5)/.13)
    for k in range(n+1): x = a-.25 + (c-a+.46)*k/n; bx((x,-d+.01,z),(x+.022,-d+.032,z+.93),METAL)
    for x in (a-.25, c+.22):
        for k in range(1, 6): y = -d*k/6; bx((x,y,z),(x+.022,y+.022,z+.93),METAL)

def awning(b, T, a, c, z, d=1.35):
    n = max(1, int((c-a)/.35)); P = lambda x, y, zz: T @ Vector((x, y, zz))
    b.face([P(a,-d,z-.55),P(c,-d,z-.55),P(c,0,z),P(a,0,z)], AWN, [(0,0),(c-a,0),(c-a,1.4),(0,1.4)])
    b.face([P(a,0,z-.02),P(c,0,z-.02),P(c,-d,z-.57),P(a,-d,z-.57)], AWN, [(0,1.4),(c-a,1.4),(c-a,0),(0,0)])
    for k in range(n):
        x0, x1 = a+(c-a)*k/n, a+(c-a)*(k+1)/n; u = (k*.35+.01, k*.35+.34); m = (x0+x1)/2
        b.face([P(x0,-d,z-.72),P(m,-d,z-.80),P(x1,-d,z-.72),P(x1,-d,z-.55),P(x0,-d,z-.55)], AWN, [(u[0],0),(sum(u)/2,0),(u[1],0),(u[1],.2),(u[0],.2)])
    for x in (a, c-.03): b.box((x,-d,z-.57),(x+.03,-d+.03,z-.54),METAL,"",T); b.cyl(T@Vector((x,-d,z-.56)),T@Vector((x,0,z-.75)),.015,METAL,6)

def house(seed, w=8.0, d=9.0, floors=3, shop=False, brick=False, roof="gable", simple=False, door_end=None, balconies=True):
    rng = random.Random(seed); b = MB(); G, F = 3.5, 3.0; H = G + F*(floors-1) + .35; I = Matrix()
    n = 3 if w >= 7.5 and rng.random() < .75 else 2; ww = 1.05; pitch = w/n; shutters = rng.random() < .8; holes, wins = [], []
    for fl in range(1, floors):
        z = G + F*(fl-1) + .85; tall = fl == 1 and rng.random() < .55 and balconies
        for k in range(n):
            x = pitch*(k+.5); q = (x-ww/2, x+ww/2, z-(.8 if tall else 0), z+1.55); holes.append(q); wins.append((q, tall and (k == n//2)))
    door = rng.choice([0, n-1]) if door_end is None else (0 if door_end == 0 else n-1)
    if shop:
        dx = (.5, 1.55) if door == 0 else (w-1.55, w-.5); gx = (2.0, w-.5) if door == 0 else (.5, w-2.0)
        holes += [(*dx, .05, 2.4), (*gx, .55, 2.65)]
    else:
        for k in range(n):
            x = pitch*(k+.5)
            if k == door: dx = (x-.55, x+.55); holes.append((*dx, .05, 2.45))
            else: q = (x-ww/2, x+ww/2, .95, 2.5); holes.append(q); wins.append((q, False))
    wall(b, I, w, H, holes)
    for q, bal in wins:
        window(b, I, *q, shutters=shutters and not simple, sill=not bal)
        if bal: balcony(b, I, q[0]-.1, q[1]+.1, q[2])
    b.box((dx[0],.12,.05),(dx[1],.18,2.4),DOOR); b.box((dx[0]+.15,.1,1.3),(dx[1]-.15,.125,2.2),GLASS)
    b.box((dx[0]-.12,-.05,0),(dx[0],.03,2.55),TRIM); b.box((dx[1],-.05,0),(dx[1]+.12,.03,2.55),TRIM); b.box((dx[0]-.15,-.35,-2.5),(dx[1]+.15,0,.05),PLINTH)
    if shop:
        window(b, I, *gx, .55, 2.65, False, cols=4)
        b.box((.3,-.1,2.72),(w-.3,.0,3.2),SIGN); b.box((.3,-.14,3.2),(w-.3,0,3.28),TRIM); awning(b, I, gx[0]-.1, gx[1]+.1, 2.72)
    b.box((-.02,-.05,G-.12),(w+.02,.0,G+.05),TRIM)                               # string course
    # sides and back
    S = Matrix.Translation((0,d,0)) @ Matrix.Rotation(-1.5707963,4,"Z"); R = Matrix.Translation((w,0,0)) @ Matrix.Rotation(1.5707963,4,"Z"); K = Matrix.Translation((w,d,0)) @ Matrix.Rotation(3.14159265,4,"Z")
    for T, L in ((S, d), (R, d), (K, w)):
        hs = [(L*f-.45, L*f+.45, G+F*(fl-1)+.9, G+F*(fl-1)+2.2) for fl in range(1, floors) for f in (.3, .7)]
        wall(b, T, L, H, hs)
        for q in hs: window(b, T, *q, shutters=False)
        b.box((0,-.01,-4),(L,.0,.0),PLINTH,"+y,+z",T)
    b.box((-.03,-.03,-4),(w+.03,.02,.45),PLINTH,"+y"); b.face([(0,0,H),(w,0,H),(w,d,H),(0,d,H)],TRIM)
    if roof == "gable":
        o = .45; rh = d*.24; e = .12
        for y0, y1 in ((-o, d/2), (d+o, d/2)):
            z0 = H - rh*(o/(d/2)); p = [(-.25,y0,z0),(w+.25,y0,z0),(w+.25,y1,H+rh),(-.25,y1,H+rh)]
            if y0 > y1: p = [p[1],p[0],p[3],p[2]]
            b.face([(x,y,z+e) for x,y,z in p], ROOF); b.face([p[1],p[0],p[3],p[2]], WOOD)
            b.face([p[0],p[1],(p[1][0],p[1][1],p[1][2]+e),(p[0][0],p[0][1],p[0][2]+e)], ROOF)
        for x, s in ((0,1),(w,-1)):
            t = [(x,0,H),(x,d,H),(x,d/2,H+rh)]; b.face(t[::-1] if s > 0 else t, WALL)
            for y0, y1 in ((-o,d/2),(d+o,d/2)):
                z0 = H - rh*(o/(d/2)); xx = -.25 if s > 0 else w+.25; q = [(xx,y0,z0),(xx,y1,H+rh),(xx,y1,H+rh+e),(xx,y0,z0+e)]; b.face(q, ROOF)
        b.cyl((-.25,d/2,H+rh+e),(w+.25,d/2,H+rh+e),.13,ROOF,8)
        b.cyl((-.25,-o-.05,H-rh*o/(d/2)+.02),(w+.25,-o-.05,H-rh*o/(d/2)+.02),.07,METAL,8)
        cx = rng.uniform(1.2, w-1.8); b.box((cx,d*.62,H),(cx+.7,d*.62+.6,H+rh+1.1),WALL); b.box((cx-.06,d*.62-.06,H+rh+1.1),(cx+.76,d*.62+.66,H+rh+1.2),TRIM)
        for k in (0,1): b.cyl((cx+.2+.3*k,d*.62+.3,H+rh+1.2),(cx+.2+.3*k,d*.62+.3,H+rh+1.55),.1,ROOF,8)
    else:
        b.box((-.15,-.28,H-.1),(w+.15,.05,H+.12),TRIM); b.box((-.05,-.1,H-.35),(w+.05,.0,H-.1),TRIM)
        for (x0,y0,x1,y1) in ((0,0,w,.22),(0,d-.22,w,d),(0,.22,.22,d-.22),(w-.22,.22,w,d-.22)): b.box((x0,y0,H),(x1,y1,H+.85),WALL); b.box((x0-.04,y0-.04,H+.85),(x1+.04,y1+.04,H+.93),TRIM)
        b.box((w*.55,d*.5,H),(w*.55+2.2,d*.5+2.4,H+2.2),WALL); b.box((w*.2,d*.6,H),(w*.2+.9,d*.6+.7,H+.8),METAL)
    b.cyl((.18,-.1,0),(.18,-.1,H-.1),.045,METAL,8)
    return b.mesh(f"house_{seed}", mats(rng, brick))
