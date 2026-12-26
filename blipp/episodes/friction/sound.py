"""Sound of the episode: everything is placed by world time from the bake, so a hit is heard when it is seen."""
import json
import numpy as np, soundfile as sf
from scipy import signal
from blipp import sfx, score, mix
from blipp.sfx import SR, noise, env, clank, thud, tick, riser, sub_drop, slow, generate
from blipp.clock import Clock

EFFECTS = {"pipes": ("Steel scaffolding pipes and wooden planks collapsing onto a stone street, many metallic clangs and clatter, outdoors, no voices", 6),
           "skid": ("Several cars braking hard, long tyre screech skidding on wet cobblestones, close, outdoors, no music", 5), "splash": ("A car plunging off a harbour quay into deep water, huge heavy splash then water raining down", 5),
           "harbour": ("Calm Mediterranean harbour ambience, small waves lapping on stone, distant seagulls, light breeze, faint boat rigging clinking", 12), "bump": ("Car body bumping into another parked car, metal crunch, single hit", 2)}

def make(ep, w):
    plan = json.loads((w/"plan.json").read_text()); rep = json.loads((w/"report.json").read_text()); b = plan["beats"]; C = Clock(plan["knots"]); D = b["total"]; c = w/"sfx"; B = sfx.Bus(D); A = sfx.Bus(D); at = lambda x: C.film(x); pan = lambda x: max(-.7, min(.7, x/9))
    pipes = generate("pipes", *EFFECTS["pipes"], c); skid = generate("skid", *EFFECTS["skid"], c); splash = generate("splash", *EFFECTS["splash"], c); harbour = generate("harbour", *EFFECTS["harbour"], c); bump = generate("bump", *EFFECTS["bump"], c)
    # --- ambience: normal street, hollow while friction is off, open harbour afterwards
    n = len(A.x); t = np.arange(n)/SR
    if harbour is not None:
        f = int(.5*SR); h = harbour.copy(); h[:f] = h[:f]*np.linspace(0,1,f)[:,None]+h[-f:]*np.linspace(1,0,f)[:,None]; h = h[:-f]; L = np.tile(h, (n//len(h)+1, 1))[:n]
    else: L = noise(n, 150, 900, 4)*(.6+.4*np.sin(t*.8))[:, None]*.06
    low = signal.sosfilt(signal.butter(3, 320, fs=SR, output="sos"), L, axis=0); off = np.interp(t, [b["T0"]-.05, b["T0"]+.15, b["T5"], b["T5"]+.4], [0,1,1,0])[:, None]; g = np.interp(t, [0,.6,b["C"],b["T0"],b["T5"],b["G"],b["G"]+.8,b["end"],D], [.0,.8,.55,.5,.4,.4,1.0,.9,.0])[:, None]; A.x += (L*(1-off)+low*1.4*off)*g*.55
    # --- friction goes
    B.add(riser(2.2), b["T0"]-2.2, .5); B.add(sub_drop(), b["T0"], .85)
    v = np.interp([C.world(x) for x in t[::480]], np.arange(len(s := next(iter(rep["speed"].values()))))*.05, s); v = np.repeat(v, 480)[:n]; v = np.pad(v, (0, n-len(v))); on = ((t > b["T0"]) & (t < b["G"]))[:, None]; B.x += noise(n, 45, 190, 6)*(v/12)[:, None]**1.5*.30*on+noise(n, 500, 2600, 7)*(v/12)[:, None]**2*.022*on
    for k in range(1, 5): B.add(tick(1500 if k < 4 else 1900), at(k), .30)
    for q in np.arange(4.2, 5, .2): B.add(tick(2100), at(q), .22)
    hits = rep["impacts"]; ph = [h for h in hits if h[1].startswith(("pipe","board")) and h[2] > 1.7]; last = -9
    if pipes is not None and ph: B.add(slow(pipes, 1.45), at(.62)-.05, .50, -.25, .05)
    for i, (tw, nm, dv, p) in enumerate(ph):
        f = at(tw)
        if f-last < .055 or f > b["G"]: continue
        last = f; near = 1 if b["C"] < f < b["D1"] else .32; x = clank(500+(i*173) % 700, .35, i) if nm.startswith("pipe") else thud(170, .06)*.8; B.add(slow(x, 1.5), f, min(.28, .035*dv)*near, pan(p[0]))
    for tw, nm, dv, p in hits:
        if nm.startswith("car") and dv > 1.2 and 5 < tw < 11: B.add(bump if bump is not None else thud(60, .3), at(tw), min(.6, .1*dv), pan(p[0]))
    # --- friction returns
    B.add(thud(46, .5), b["T5"], .9); B.add(sub_drop(1.2), b["T5"], .5)
    if skid is not None: B.add(slow(skid, 1.25), b["T5"]+.10, .42, -.2, .06); B.add(slow(skid, 1.1), b["F1"]+.02, .40, .25, .08)
    for i, e in enumerate(e for e in rep["splashes"] if e["mass"] > 200):
        if splash is not None: x = slow(splash, 1.35); B.add(x, at(e["t"])-.10, .75-.12*i, pan(e["pos"][0]), .03); B.add(slow(thud(52, .4), 1.4), at(e["t"]), .7)
    for e in rep["splashes"]:
        if e["mass"] < 200 and e["t"] < 9.6: B.add(noise(int(.25*SR), 700, 5000, int(e["t"]*100))*env(int(.25*SR), .004, .06), at(e["t"]), .05+.0004*e["mass"], pan(e["pos"][0]))
    for i, q in enumerate(np.arange(b["H1"]+.3, b["H2"], .9)): x = noise(int(.7*SR), 180+40*i, 520, 40+i)*env(int(.7*SR), .18, .16); B.add(x, q, .16, .3)          # rope and timber creak
    # --- music
    m = c/"music.mp3"; sec = [(0,"curious"),(b["C"],"tense"),(b["T0"],"hush"),(b["D1"],"build"),(b["T5"],"impact"),(b["G"],"wonder"),(b["end"]+.2,"end")]
    M = np.zeros((n, 2)); x = sfx.load(m) if m.exists() else score.bed(sec, D); k = min(n, len(x)); M[:k] = x[:k]; dip = np.interp(t, [b["T0"]-.35, b["T0"]-.02, b["T0"]+.7, b["T0"]+1.6, D-1.6, D-.05], [1,.12,.25,1,1,0])[:, None]
    V = mix.voice_bus(plan, w/"vo", D)[:n]; e = mix.level(V); rms = lambda y: np.sqrt((y[np.abs(y).max(1) > .01]**2).mean()); V = V/rms(V)*.13; M = M/rms(M)*.060; sp = e[:, 0] > .9; q = lambda y: float(20*np.log10(np.sqrt((y[sp]**2).mean())+1e-9))
    parts = {"music": M*dip*(1-.60*e), "ambience": A.x*(1-.45*e), "effects": B.x*.50*(1-.60*e)}; rest = sum(parts.values()); X = V+rest
    X = X[:int(D*SR)]; r = mix.master(X, w/"mix.wav"); r["music"] = "file" if m.exists() else "composed"; r["voice_over_db"] = {k: round(q(V)-q(y), 1) for k, y in {**parts, "everything": rest}.items()}; (w/"mix.json").write_text(json.dumps(r)); print("mix:", r); return r
