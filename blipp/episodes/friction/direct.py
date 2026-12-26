"""Episode director: "What if friction disappeared for 5 seconds?"
Builds the town, bakes the physics once in world time, and lays people, boats, effects and cameras on one clock."""
import json, math, random, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
from blipp.clock import Clock
from blipp.bl import materials as M, town, scene, nature, vehicles as V, props as P, people as H, sim, fx, keys
from blipp.bl.mesh import inst, coll, TRS
prof, slope, QUAY, SEA = town.prof, town.slope, town.QUAY, town.WATER
smooth = lambda x: (x := np.clip(x, 0, 1))*x*(3-2*x)
A5 = 9.81*math.sin(math.atan(town.GRADE))

# kind, colour, x, y at world 0
CARS = [("hatch","blue",-3.95,12.5),("sedan","sand",-3.95,18.3),("coupe","red",-3.95,24),("suv","white",-3.95,36.5),("sedan","teal",-3.95,50),("hatch","yellow",-3.95,56),("coupe","black",-3.95,68),("suv","green",-3.95,74.5),("sedan","silver",-3.95,87),("hatch","red",-3.95,93),
        ("suv","silver",3.95,14.6),("taxi","yellow",3.9,28.5),("sedan","white",3.95,53),("hatch","orange",3.95,59),("sedan","black",3.95,65.5),("suv","blue",3.95,78),("coupe","white",3.95,84),("hatch","teal",3.95,97)]
MASS = {"sedan": 1350, "hatch": 1050, "suv": 1800, "coupe": 1400, "taxi": 1450}
# kind, x, y at world 0, heading (deg, 0 = downhill), walking speed, late position (x, y, heading)
FOLK = [("f",5.55,32.6,8,0,(5.2,-4.2,0)),("m",7.45,35.2,90,0,(7.4,-2.8,15)),("m",8.1,49,180,1.2,(1.6,-5.0,28)),("f",7.1,62,0,1.25,(-.7,-4.6,-20)),("m",6.3,71,180,1.4,(3.0,-2.2,0)),("f",7.3,82,0,1.2,(-3.4,-5.2,12)),
        ("m",-6.4,62,180,1.4,(-5.6,-5.6,35)),("f",-7.0,76,0,1.3,(-1.9,.7,-32)),("m",-6.3,90,0,1.35,(.4,-0.7,3)),
        ("f",11.5,-6.2,90,0,(8.8,-5.6,30)),("m",13.0,-5.9,-60,0,(9.9,-4.4,35)),("m",20,-1.0,-90,1.3,(-7.0,-5.5,-20)),("f",-10.4,-1.6,90,1.25,(-6.2,-2.4,-12)),("m",-15,-4.1,-90,1.3,(-8.6,-3.6,-25)),("f",-19,-6.6,10,0,(-19,-6.6,20)),("m",-20.2,-6.4,-30,0,(-20.2,-6.4,10)),("f",28,-3.6,90,1.2,(12.5,-6.0,40))]

TAXI = f"car{next(i for i, c in enumerate(CARS) if c[0] == 'taxi'):02d}"

def shapes_of(L, S):
    """Every loose object: (name, visible mesh, proxy, matrix, mass, shape, grip)"""
    rng = random.Random(5); B = []; add = lambda *a: B.append(a); ground = lambda x, y: prof(y)+(.14 if abs(x) > town.ROAD+.1 and y > 2 else 0)
    for i, (k, c, x, y) in enumerate(CARS):
        _, l, w, h = V.SPEC[k]; add(f"car{i:02d}", V.mesh(S["lib"], k, c), sim.box_proxy("p", w, l, h, 0.0, (.80,h*.56)), Matrix.Translation((x,y,ground(x,y)+.004)) @ Matrix.Rotation(slope(y),4,"X") @ Matrix.Rotation(rng.uniform(-.012,.012),4,"Z"), MASS[k], "CONVEX_HULL", .70)
    # scaffold on the left, against a house, standing on the slope
    y0, y1, xi, xo = 38.9, 45.5, -8.05, -6.95; top = prof(y1)+.14; ys = np.linspace(y0, y1, 4); n = 0
    def tube(a, b, clamps=None):
        nonlocal n; a, b = Vector(a), Vector(b); d = b-a; me = P.clamped_tube(round(d.length,2), clamps) if clamps else P.tube(round(d.length,2)); pm = P.tube(round(d.length,2), n=10); add(f"pipe{n:02d}", me, pm, Matrix.Translation((a+b)/2) @ d.to_track_quat("Z","Y").to_matrix().to_4x4(), 4.4*d.length, "CONVEX_HULL", .45); n += 1
    for y in ys:
        for x in (xi, xo): tube((x+rng.uniform(-.01,.01),y,prof(y)+.17),(x+rng.uniform(-.03,.03),y+rng.uniform(-.03,.03),top+6.9), [2.05*l-6.9+(top+6.9-prof(y)-.17)/2+q for l in (1,2,3) for q in (0,.064)])
    for l in range(1, 4):
        z = top+2.05*l
        for x, s in ((xi,-1),(xo,1)): tube((x-s*.066,y0-.4,z),(x-s*.066,y1+.4,z+.0))
        tube((xo+.066,y0-.3,z+1.0),(xo+.066,y1+.3,z+1.0)); tube((xo+.066,y0-.3,z+.5),(xo+.066,y1+.3,z+.5))
        for y in ys: tube((xi-.15,y+.066,z+.064),(xo+.2,y+.066,z+.064))
        for q in range(3):
            for h_, yy in enumerate((y0+1.62, y1-1.62)): add(f"board{l}{q}{h_}", P.board(3.4), P.board(3.4), Matrix.Translation((xi+.27+q*.27,yy,z+.122)) @ Matrix.Rotation(math.pi/2,4,"Z"), 14, "CONVEX_HULL", .5)
    tube((xo+.14,y0,top+.3),(xo+.14,y0+2.2,top+4.1)); tube((xo+.14,y1,top+.3),(xo+.14,y1-2.2,top+4.1))
    # fruit stall on the right pavement
    sx, sy = 6.3, 35.2; z = prof(sy)+.14; add("stall", P.stall(), (lambda b: b)(P.stall()), Matrix.Translation((sx,sy,z+.004)), 38, "CONVEX_HULL", .6); k = 0; om = P.orange()
    for q in range(3):
        ty = sy-.84+q*.84; tz = z+.806; add(f"tray{q}", P.tray(), P.tray(), Matrix.Translation((sx,ty,tz)), 2.5, "BOX", .5)
        for lay in range(4):
            for i in range(6-lay):
                for j in range(5-lay): p = Vector((sx-.255+.102*(i+lay/2), ty-.205+.102*(j+lay/2), tz+.082+.0725*lay)); add(f"orange{k:03d}", om, om, Matrix.Translation(p) @ Matrix.Rotation(rng.random()*3,4,"X"), .16, "SPHERE", .5); k += 1
    # cafe on the left, bins and planters
    for t, (x, y) in enumerate(((-6.7,16),(-7.0,18.6),(-6.7,21.2))):
        g = ground(x,y)+.004; R = Matrix.Rotation(slope(y),4,"X"); add(f"table{t}", P.cafe_table(), P.cafe_table(), Matrix.Translation((x,y,g)) @ R, 14, "CONVEX_HULL", .5)
        for s in (-1,1): add(f"chair{t}{s}", P.chair(t), sim.box_proxy("p",.42,.42,.88,0,(.95,.45)), Matrix.Translation((x,y+s*.72,ground(x,y+s*.72)+.004)) @ R @ Matrix.Rotation(math.pi if s < 0 else 0,4,"Z"), 4, "CONVEX_HULL", .5)
    for i, (x, y) in enumerate(((5.7,24),(-5.7,30.5),(5.7,50),(-5.7,71))): add(f"bin{i}", P.bin_(), P.bin_(), Matrix.Translation((x,y,ground(x,y)+.004)) @ Matrix.Rotation(slope(y),4,"X"), 16, "CONVEX_HULL", .5)
    for i, (x, y) in enumerate(((7.6,18),(7.6,26),(-7.7,27),(7.5,58),(-7.6,65))): add(f"planter{i}", P.planter(i), sim.box_proxy("p",.6,1.2,.55), Matrix.Translation((x,y,ground(x,y)+.004)) @ Matrix.Rotation(slope(y),4,"X") @ Matrix.Rotation(math.pi/2,4,"Z") @ Matrix.Rotation(0,4,"Z"), 120, "CONVEX_HULL", .6)
    return B

def bake(B, L, cache, dur=11.5):
    if cache.exists():
        T = sim.Track.load(cache)
        if T.names == [b[0] for b in B]: return T
    b = sim.Bake(120, 6, 24); foot = list(range(0, 9)); b.slabs("quay", -60, 60, [QUAY, 0], prof, thick=.9, hi=5); b.slabs("road", -town.ROAD-.1, town.ROAD+.1, foot+[124], prof, lo=QUAY+.3)
    for s in (-1, 1): b.slabs(f"walk{s}", min(s*5,s*9), max(s*5,s*9), [2,3,4,5,6,7,8,124], prof, .14)
    def solid(x0,x1,y0,y1,z0,z1,nm): me = sim.box_proxy(nm, x1-x0, y1-y0, z1-z0); b.ground(nm, me, Matrix.Translation(((x0+x1)/2,(y0+y1)/2,z0)), "BOX", .5)
    for s in (-1, 1):
        for k in range(12): y = 6+8*k; solid(min(s*8.5,s*14),max(s*8.5,s*14),y,y+8,prof(y)-3,prof(y)+13,f"house{s}{k}")
    for x, y in L["posts"]: solid(x-.08,x+.08,y-.08,y+.08,prof(y)-.5,prof(y)+4,"post")
    for s, ys_ in ((-1,(66,82,98)),(1,(74,90,106))):
        for y in ys_: solid(s*6.3-.13,s*6.3+.13,y-.13,y+.13,prof(y)-.5,prof(y)+3,"trunk")
    for nm, _, px, Mx, m, sh, g in B: b.body(nm, px, Mx, m, sh, g, margin=.001 if sh == "SPHERE" else .003)
    T = b.run(dur); T.save(cache); b.free(); return T

def slide(y0, v0, t, grip=.92):
    """1-D motion along the street of something that slides exactly like the baked bodies: (y, speed) at world times t."""
    dt = 1/480; n = int(12/dt); Y = np.zeros(n); W = np.zeros(n); y, v = y0, v0
    for i in range(n):
        Y[i], W[i] = y, v; th = slope(y); a = -9.81*math.sin(th)
        if i*dt >= 5:
            f = 9.81*math.cos(th)*grip
            if abs(v) < f*dt*1.5: v = 0; a = 0
            else: a -= math.copysign(f, v)
        v += a*dt; y += v*math.cos(th)*dt
    k = np.clip((np.asarray(t)/dt).astype(int), 0, n-1); return np.where(np.asarray(t) < 0, y0+v0*np.asarray(t), Y[k]), W[k]

def build(S):
    """S: paths (lib, tex, sky, work), clock knots, film length, beats, render settings."""
    scene.clear(); M.TEX = S["tex"]; work = Path(S["work"]); fps = S["fps"]; C = Clock(S["knots"]); N = int(round(S["frames"])); F = np.arange(1, N+2); ft = (F-1)/fps; W = np.array([C.world(t) for t in ft]); late = W > 60
    rate = np.array([C.rate(t) for t in ft]); st = np.cumsum(np.clip(rate, .25, 1.4))/fps                      # sea and boats never freeze or race
    L = town.build(houses={"L4": dict(shop=False, balconies=False, floors=3, roof="gable", brick=False), "R3": dict(shop=True, floors=3), "L1": dict(shop=True, floors=4), "R1": dict(shop=False)}); K = {k: coll(k) for k in ("loose","people","fx","cams","ropes")}
    nature.sky(S["sky"], math.radians(230), strength=1.25, sun=6.2)
    # --- physics
    B = shapes_of(L, S); T = bake(B, L, work/"bake.npz"); ev = T.water(SEA, lambda p: p[1] < QUAY, floats=lambda n: n.startswith(("orange","tray","board","stall","chair"))); hits = T.impacts(1.6, lambda n: not n.startswith(("orange","tray"))); wt = np.clip(W, 0, 11.4); obj = {}
    for nm, me, px, Mx, *_ in B:
        o = obj[nm] = inst(nm, me, K["loose"], Mx); p, q = T.at(nm, wt)
        if nm.startswith("car") and p[-1, 2] < SEA: p[late, 2] = -6                                                 # long sunk twelve minutes later
        if np.abs(p-p[0]).max() > 1e-3: keys.move(o, F, p, q)
    # --- people
    folk = []; rg = random.Random(11)
    for i, (k, x, y0, hd, v, lp) in enumerate(FOLK):
        h = H.Person(S["lib"], k, i+1, K["people"]); hr = math.radians(hd); d = Vector((math.sin(hr), -math.cos(hr))); vy = d.y*v; street = y0 > 5; Y, vv = slide(y0, vy, W) if street else (y0+vy*np.minimum(W, 5.6), np.full(len(W), vy)); X = x+d.x*v*np.minimum(W, 5.6 if not street else 0 if v == 0 else .6)
        falls = street or v > 0; t0, t1 = rg.uniform(.22,.5), rg.uniform(1.15,1.6); g = smooth((W-t0)/(t1-t0)) if falls else np.zeros(len(W)); ph = {"m": .56, "f": .52}[k]*g; cyc = {"m": 1.02, "f": 1.12}[k]
        walk = h.pose("walk", (np.maximum(np.minimum(W, .35)*1.0, W*(W < 0))/cyc+i*.37) % 1.0); idle = h.pose("idle", (st*.12+i*.21) % 1.0); fall = h.pose("fall", ph); wv = (smooth((.45-W)/.35) if v > 0 else np.zeros(len(W)))[:, None, None]; a = idle*(1-wv)+walk*wv; w2 = smooth((W-.12)/.4)[:, None, None] if falls else np.zeros((len(W),1,1)); pose = a*(1-w2)+fall*w2; pose[late] = idle[late]
        z = np.array([prof(y)+(.14 if abs(x) > 5 and y > 2 else 0) for y in Y]); Pp = np.stack([X, Y, z], 1); Qq = np.zeros((len(W), 4)); R0 = Matrix.Rotation(hr, 4, "Z")
        for j in range(len(W)): Qq[j] = (Matrix.Rotation(slope(Y[j])*g[j], 4, "X") @ R0).to_quaternion()
        Pp[late] = (lp[0], lp[1], 0); Qq[late] = Matrix.Rotation(math.radians(lp[2]), 4, "Z").to_quaternion(); h.write(F, Pp, Qq, pose); folk.append((h, Pp))
    # --- boats: tied up until 0; afterwards the offshore breeze has them
    rg = random.Random(4); coilr = []
    for i, m in enumerate(L["moorings"]):
        o = m["obj"]; sp, dx, tw = rg.uniform(.055,.125), rg.uniform(-.045,.045), rg.uniform(-1.3,1.3); w5 = np.maximum(W-3, 0); f1, f2, a1 = rg.uniform(.10,.16), rg.uniform(.17,.24), rg.uniform(0,6)
        clear = np.where(w5 > 60, 1, 0); P_ = np.stack([m["x"]+dx*w5, m["y"]-sp*w5, SEA+.05*np.sin(6.283*f1*st+a1)+.02*np.sin(6.283*f2*st)], 1); Qb = np.zeros((len(W),4)); tu = tw*(1-np.exp(-w5/420))
        for j in range(len(W)): Qb[j] = (Matrix.Rotation(m["h"]+tu[j],4,"Z") @ Matrix.Rotation(.035*math.sin(6.283*f2*st[j]+a1),4,"Y") @ Matrix.Rotation(.012*math.sin(6.283*f1*st[j]),4,"X")).to_quaternion()
        keys.move(o, F, P_, Qb); Mb = TRS(m["x"], m["y"], SEA, m["h"])
        for s, bp in zip((-1,1), m["bollards"]):
            e = Mb @ Vector((0, s*(m["half"]-.35), .95)); b_ = Vector(bp)+Vector((0,0,.38)); d = e-b_; pts = [b_+d*u-Vector((0,0,.35*4*u*(1-u)*min(1,d.length/4))) for u in np.linspace(0,1,14)]; r = inst("line", P.rope(pts), K["ropes"]); keys.show(r, F, W < .3)
            c = Vector(bp); out = Vector((d.x, d.y, 0)).normalized(); an = math.atan2(out.y, out.x); lo = [c+Vector((math.cos(q)*(.27+.018*q), math.sin(q)*(.25+.015*q), .03+.012*(q%3))) for q in np.linspace(an+7.6, an+.4, 34)][::1]; ed = 1.0 if bp[1] > QUAY else .5
            tail = [c+out*(ed*.6)+Vector((.06,0,.03)), c+out*ed*1.02+Vector((0,0,.0)), c+out*(ed+.06)+Vector((.02,0,-.5)), c+out*(ed+.12)+Vector((.05,0,SEA-c.z-.3))]; r = inst("slack", P.rope([lo[0]]+lo+tail), K["ropes"]); keys.show(r, F, W >= .3)
    # --- effects
    rn = np.random.default_rng(3); SH = fx.shapes(K["fx"]); fx.splash(SH, ev, SEA, rn, K["fx"]); smoke, dust, tr = [], [], []
    for i, (k, *_r) in enumerate(CARS):
        tt = np.arange(5, 9.5, 1/30); p, q = T.at(f"car{i:02d}", tt); v = T.speed(f"car{i:02d}", tt); _, l, w, _h = V.SPEC[k]
        for sx in (-.42,.42):
            for sy in (-.31,.31):
                pts, tm = [], []
                for a, b_, t, s in zip(p, q, tt, v):
                    c = Vector(a)+Quaternion(b_) @ Vector((sx*w, sy*l, .0)); gz = prof(c.y)+.016
                    if s < .5 or c.y < QUAY+.1 or abs(c.z-gz) > .12: break
                    pts.append((c.x,c.y,gz)); tm.append(t)
                    if s > 3 and rn.random() < .30: smoke.append(((c.x,c.y,gz+.1),(rn.normal(0,.35),rn.normal(0,.35)-.12*s*0,rn.uniform(.25,.8)),t,rn.uniform(.9,2.0),rn.uniform(.14,.26)))
                if len(pts) > 3: tr.append((pts, tm))
    fx.skids("skids", tr, K["fx"]); fx.burst("tyresmoke", smoke, None, SH["smoke"], .12, 1.2, .42, None, K["fx"])
    for t, nm, dv, p in hits:
        if nm.startswith(("pipe","board")) and p[1] > QUAY and dv > 3: dust += [((p[0]+rn.normal(0,.3),p[1]+rn.normal(0,.4),prof(p[1])+.2),(rn.normal(0,.6),rn.normal(0,.6),rn.uniform(.1,.6)),t,rn.uniform(.8,1.8),rn.uniform(.1,.22)) for _ in range(2)]
    if dust: fx.burst("dust", dust[:160], None, SH["dust"], -.05, 1.4, .34, None, K["fx"])
    fx.set_clock(F, W, st)
    # --- cameras
    tx, _ = T.at(TAXI, wt); hero, _ = slide(FOLK[0][2], 0, W); b = S["beats"]; sh = []
    def shot(name, t0, t1, pos, look, lens=30, dof=None):
        """pos/look: functions of (u 0..1 eased, frame index)"""
        i0, i1 = int(round(t0*fps)), int(round(t1*fps)); idx = np.arange(max(0,i0-1), min(N,i1)+1); o = scene.camera(name, (0,0,0), (0,1,0), lens if not isinstance(lens, tuple) else lens[0], K["cams"]); Pc, Qc = np.zeros((len(idx),3)), np.zeros((len(idx),4))
        for n_, i in enumerate(idx):
            u = np.clip((i-i0)/max(1,i1-i0), 0, 1); e = u+.55*(float(smooth(u))-u); p, a = Vector(pos(e,i)), Vector(look(e,i)); t = i/fps; j = Vector((math.sin(t*1.31+len(name)), math.sin(t*1.73+2), math.sin(t*1.1+4)))*.006; Pc[n_] = p+j; Qc[n_] = (a-p+j*.8).to_track_quat("-Z","Y"); Qc[n_] *= -1 if n_ and (Qc[n_]*Qc[n_-1]).sum() < 0 else 1
        keys.move(o, idx+1, Pc, Qc); mk = bpy.context.scene.timeline_markers.new(name, frame=i0+1); mk.camera = o; sh.append((name, i0, i1)); return o
    mix = lambda a, c: (lambda e, i: Vector(a).lerp(Vector(c), e)); G = lambda x, y, h: (x, y, prof(y)+h)
    shot("A_arrive", 0, b["B1"], mix(G(3.5,104,17), G(.6,74,8.5)), mix((0,10,2), (0,6,0)), 27)
    shot("B1_street", b["B1"], b["B2"], mix(G(6.9,42.6,1.85), G(5.35,38.9,1.6)), mix(G(5.7,31,1.6), G(5.2,28,1.7)), 28)
    shot("B2_quay", b["B2"], b["C"], mix((10,-33,5.2), (7.0,-27.5,3.6)), mix((-.5,8,3.4), (0,10,3.8)), 27)
    zc = prof(45.5)+.14+2.05
    o = shot("C1_clamps", b["C"], b["C2"], mix((-4.5,45.4,zc+.55), (-6.05,44.25,zc+.22)), mix((-7.0,42.4,zc+.35), (-6.95,43.2,zc+.02)), 38)
    f = bpy.data.objects.new("focus", None); f.location = (-6.95,43.3,zc); K["cams"].objects.link(f); o.data.dof.use_dof = True; o.data.dof.focus_object = f; o.data.dof.aperture_fstop = 1.8
    li = bpy.data.lights.new("fill", "AREA"); li.shape = "DISK"; li.size = 7; li.color = (1,.95,.88); fo = bpy.data.objects.new("fill", li); fo.visible_glossy = False; fo.location = (2.5,46,zc+4.5); fo.rotation_euler = (Vector((-7,42.5,zc))-fo.location).to_track_quat("-Z","Y").to_euler(); K["cams"].objects.link(fo)          # bounce for the shaded side, only while the scaffold is the subject
    for fr_, en in ((1,0),(int(b["C"]*fps),0),(int(b["C"]*fps)+1,1000),(int(b["D1"]*fps),1000),(int(b["D1"]*fps)+1,0)): li.energy = en; li.keyframe_insert("energy", frame=fr_)
    for ly in li.animation_data.action.layers:
        for sp_ in ly.strips:
            for cb in sp_.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    shot("C2_collapse", b["C2"], b["D1"], mix(G(-1.6,33.2,1.5), G(-1.0,32.2,1.7)), mix(G(-6.4,42.4,4.4), G(-5.6,41,2.9)), 27)
    shot("D1_wide", b["D1"], b["D2"], mix(G(-.4,66,8.5), G(.2,59,7.0)), mix((0,18,1), (.4,10,0)), 29)
    shot("D2_track", b["D2"], b["E1"], lambda e, i: Vector((8.05-1.0*e, hero[i]+6.6-1.0*e, prof(hero[i]+6.0-1.0*e)+2.35-.35*e)), lambda e, i: Vector((4.6-.3*e, hero[i]-2.2, prof(max(-3,hero[i]-2.2))+.55)), 26)
    shot("E1_oncoming", b["E1"], b["E2"], mix((.7,-1.4,.75), (.3,-3.8,.62)), mix((.2,22,5.6), (0,14,3.3)), 34)
    shot("E2_launch", b["E2"], b["F1"], mix((12.0,-21.2,.7), (9.2,-20.2,.3)), mix((1.6,-6.5,2.3), (.6,-10.0,1.0)), 31)
    shot("F1_skid", b["F1"], b["F2"], mix((-8.2,-6.8,6.4), (-7.4,-8.2,4.9)), mix((1.6,7,.8), (2.2,-.5,.3)), 26)
    shot("F2_edge", b["F2"], b["G"], mix((-.9,-17.4,.15), (.5,-16.2,-.1)), mix((3.2,-7.0,1.1), (3.7,-7.6,.95)), 30)
    shot("G_crowd", b["G"], b["H1"], mix((1.6,8.5,3.7), (.6,4.5,9.5)), mix((0,-18,.4), (-1.0,-58,-1.5)), 27)
    shot("H1_knot", b["H1"], b["H2"], mix((24.35,QUAY-10.6,.42), (24.15,QUAY-10.2,.62)), mix((25.15,QUAY-13.1,-.02), (25.35,QUAY-14.0,.12)), 28)
    shot("H2_fleet", b["H2"], b["end"], mix((-3,-14,12), (4,10,34)), mix((2,-80,-6), (3,-95,-4)), 27)
    sc = scene.setup(S["w"], S["h"], S["pct"], S["spp"], fps, S["blur"], threads=S.get("threads", 0)); scene.haze(); sc.frame_start = 1; sc.frame_end = N; bpy.context.scene.camera = sc.timeline_markers[0].camera
    rep = {"splashes": ev, "impacts": hits, "shots": sh, "bodies": len(B), "speed": {"taxi": [float(v) for v in T.speed(TAXI, np.arange(0, 11.4, .05))], "street": np.max([T.speed(f"car{i:02d}", np.arange(0, 11.4, .05)) for i in range(len(CARS))], 0).tolist()}, "taxi_end": tx[np.argmin(abs(W-11))].tolist(), "end": {f"car{i:02d}": [round(float(z),2) for z in T.P[-1, T.ix[f"car{i:02d}"]]] for i in range(len(CARS))}}
    (work/"report.json").write_text(json.dumps(rep)); return rep
