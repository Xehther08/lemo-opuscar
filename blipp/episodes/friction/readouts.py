"""What the information overlay says at each instant. Numbers come from the clock and the baked simulation, never from hand-typed values."""
import json
import numpy as np
from blipp.clock import Clock

TITLE = "What if friction disappeared for 5 seconds?"
END = ["Check your shoes.", "Only friction holds a shoelace knot.", "Simulated. Assumes only contact friction vanishes;", "gravity, air drag and water drag stay."]

def make(plan, work):
    b, C = plan["beats"], Clock(plan["knots"]); rep = json.loads((work/"report.json").read_text()); taxi = np.array(next(iter(rep["speed"].values())))*3.6; kmh = lambda w: float(np.interp(w, np.arange(len(taxi))*.05, taxi))
    ramp = lambda t, a, z, f=.25: max(0, min(1, (t-a)/f))*max(0, min(1, (z-t)/f)); slow = lambda t: f"SHOWN {1/C.rate(t):.1f}× SLOWER"
    def r(t):
        w = C.world(t)
        if t < b["B1"]+.15: return None
        if t < b["C"]: return dict(label="FRICTION", value="ON", sub="STREET SLOPE  25%", alpha=ramp(t, b["B1"]+.15, b["C"]))
        if t < b["T0"]: return dict(label="FRICTION DISAPPEARS IN", value=f"{max(0, -w):.1f}", unit="s", bar=None, sub="ASSUMPTION: ONLY CONTACT FRICTION VANISHES", alpha=ramp(t, b["C"], b["T0"]+1))
        if t < b["T5"]: v = kmh(w); return dict(label="FRICTION RETURNS IN", value=f"{max(0, 5-w):.2f}", unit="s", bar=1-w/5, sub=slow(t), sub2=f"STREET IS SLIDING AT {v:.0f} KM/H" if v >= 1 else "", color=(255,176,46) if w > 4 else (250,249,245), alpha=1)
        if t < b["G"]: v = kmh(w); return dict(label="FRICTION IS BACK", value=f"+{w-5:.2f}", unit="s", sub=slow(t), sub2=f"TAXI  {v:.0f} KM/H" if v > .5 else "TAXI  STOPPED", alpha=ramp(t, b["T5"]-1, b["G"]))
        s = int(w-5); return dict(label="FRICTION IS BACK", value=f"+{s//60}:{s%60:02d}", unit="min", sub=f"SHOWN {C.rate(t):.0f}× FASTER", alpha=ramp(t, b["G"], b["end"]))
    return r
