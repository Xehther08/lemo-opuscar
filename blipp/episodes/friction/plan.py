"""Timing of the episode, derived from the narration that was actually recorded. Everything else reads this."""
def plan(ep, vo):
    L = vo["lines"]; cues, caps = [], []
    def say(id_, t, i=0, j=None, at=None):
        """place words i..j of a line at film time t; returns its end"""
        w = L[id_]["words"][i:j]; s = w[0][1]-.05 if i else 0.0; e = L[id_]["dur"] if j is None else w[-1][2]+.10
        cues.append({"id": id_, "t": t, "from": s, "to": e}); W = [(x[0], t+x[1]-s, t+x[2]-s) for x in w]; caps.append(W); return t+e-s
    t = say("hook", .45); B1 = t+.25
    t = say("street", B1+.25); B2 = next(w[1] for w in caps[-1] if w[0].startswith("Friction"))-.15
    C = t+.15; t = say("clamps", C+.2, 0, 9)
    t = say("gone", t+.55); T0 = next(w[1] for w in caps[-1] if w[0].startswith("gone"))
    C2 = T0-.45; t = say("clamps", T0+1.5, 9); D1 = t+.35
    t = say("slide", D1+.1); D2 = next(w[1] for w in caps[-1] if w[0] == "A")-.25; E1 = t+.15
    t = say("brakes", E1+.1); E2 = next(w[1] for w in caps[-1] if w[0] == "And")-.55; T5 = t+.35
    F1 = T5+2.25; t = say("back", T5+.3); F2 = t+.1; t = say("bite", F2+.25); G = t+.35
    t = say("leaving", G+.35); H1 = t+.25; t = say("knot", H1+.2); H2 = next(w[1] for w in caps[-1] if w[0] == "Five")-.2
    end = t+.35; t = say("shoes", end+.25); total = t+2.3
    knots = [(0, -T0), (T0, 0), (D1, 1.25), (T5, 5), (F1, 6.05), (F2, 6.6), (G, 9.6), (G+.02, 725), (end, 885), (end+4, 985)]
    beats = dict(B1=B1, B2=B2, C=C, C2=C2, T0=T0, D1=D1, D2=D2, E1=E1, E2=E2, T5=T5, F1=F1, F2=F2, G=G, H1=H1, H2=H2, end=end, total=total)
    return {"fps": ep["fps"], "beats": beats, "knots": knots, "frames": round(end*ep["fps"]), "cues": cues, "captions": caps}
