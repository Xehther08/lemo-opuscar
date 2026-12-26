"""python3 -m unittest discover -s blipp/tests   (no Blender needed)"""
import json, math, unittest
from pathlib import Path
from blipp.clock import Clock
from blipp import overlay
from blipp.episodes.friction import plan as P
ROOT = Path(__file__).resolve().parents[1]; EP = json.loads((ROOT/"episodes/friction/episode.json").read_text())

def fake_voice():
    """same shape as vo.final.json, spoken at 0.3 s a word"""
    L = {}
    for l in EP["lines"]: w = l["text"].split(); L[l["id"]] = {"dur": .3*len(w)+.1, "text": l["text"], "words": [[x, .3*i, .3*i+.27] for i, x in enumerate(w)]}
    return {"lines": L}

class ClockT(unittest.TestCase):
    def test_inverse(self):
        c = Clock([(0,-4),(4,0),(24,5),(28,7)])
        for t in (0, 3.9, 4, 11.3, 24, 27): self.assertAlmostEqual(c.film(c.world(t)), t, 9)
    def test_slow_motion_rate(self): self.assertAlmostEqual(Clock([(0,-4),(4,0),(24,5)]).rate(10), .25)
    def test_never_backwards(self): self.assertRaises(ValueError, Clock, [(0,0),(1,2),(2,1)])
class PlanT(unittest.TestCase):
    def setUp(self): self.p = P.plan(EP, fake_voice()); self.c = Clock(self.p["knots"])
    def test_beats_in_order(self): v = list(self.p["beats"].values()); self.assertEqual(v, sorted(v))
    def test_event_is_exactly_five_seconds(self): b = self.p["beats"]; self.assertAlmostEqual(self.c.world(b["T0"]), 0, 6); self.assertAlmostEqual(self.c.world(b["T5"]), 5, 6)
    def test_voice_never_overlaps(self):
        q = self.p["cues"]
        for a, b in zip(q, q[1:]): self.assertLessEqual(a["t"]+a["to"]-a["from"], b["t"]+1e-6, (a["id"], b["id"]))
class CaptionT(unittest.TestCase):
    def test_every_word_once_and_no_orphans(self):
        for l in EP["lines"]:
            w = [(x, i, i+.9) for i, x in enumerate(l["text"].split())]; q = overlay.phrases(w); self.assertEqual(" ".join(x[0] for x in q), l["text"]); self.assertTrue(all(len(x[0]) <= 46 for x in q))
class ScienceT(unittest.TestCase):
    def test_numbers_in_the_script(self):
        a = 9.81*math.sin(math.atan(.25)); self.assertAlmostEqual(a, 2.38, 2); self.assertGreater(a*5*3.6, 40); self.assertLess(a*5*3.6, 45)
if __name__ == "__main__": unittest.main()
