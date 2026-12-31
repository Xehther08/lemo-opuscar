"""Graphics and delivery wiring. No browser, network or Blender needed."""
import unittest
from pathlib import Path
from blipp import gfx, assemble, deliver

BEATS = {"T0": 2.0, "T5": 6.0, "total": 10.0}

class GfxT(unittest.TestCase):
    def test_beat_names_and_seconds(self):
        a, b = gfx.resolve([{"type": "label", "text": "a", "from": "T0", "to": 7.5}], BEATS)[0]["window"]
        self.assertEqual((a, b), (2.0, 7.5))
    def test_bad_items_are_refused(self):
        for bad in ({"type": "label", "text": "a", "from": "T9", "to": 3}, {"type": "label", "text": "a", "from": 4, "to": 3},
                    {"type": "label", "text": "a", "from": 1, "to": 11}, {"type": "spin", "from": 1, "to": 2}):
            self.assertRaises(ValueError, gfx.resolve, [bad], BEATS)
    def test_text_cannot_break_out_of_the_page(self):
        h = gfx.page(gfx.resolve([{"type": "label", "text": "</div><script>x()</script>", "from": 1, "to": 2}], BEATS), 10.0)
        self.assertNotIn("<script>x()", h); self.assertIn("&lt;script&gt;", h)
    def test_counter_carries_its_range(self):
        h = gfx.page(gfx.resolve([{"type": "counter", "start": 0, "end": 42, "unit": "km/h", "from": "T0", "to": "T5"}], BEATS), 10.0)
        self.assertIn('"start": 0', h); self.assertIn('"end": 42', h); self.assertIn('data-duration="10.0"', h)

class WiringT(unittest.TestCase):
    def test_overlay_only_when_there_are_graphics(self):
        plain = assemble.encode_cmd(24, Path("mix.wav"), Path("o.mp4"), False, None)
        self.assertNotIn("-filter_complex", plain); self.assertIn("-vf", plain)
        over = assemble.encode_cmd(24, Path("mix.wav"), Path("o.mp4"), False, Path("gfx.mov"))
        self.assertIn("gfx.mov", over); self.assertIn("overlay", over[over.index("-filter_complex")+1])
        self.assertEqual([over[i+1] for i, x in enumerate(over) if x == "-map"], ["[v]", "2:a"])
    def test_platform_files(self):
        c = deliver.commands(Path("/w/friction.mp4"))
        self.assertEqual([x[x.index("-o")+1] for x in c], ["/w/friction_tiktok.mp4", "/w/friction_shorts.mp4"])
        self.assertTrue(all("ffmpeg-skill@5.6.7" in x for x in c))
    def test_no_api_key_reaches_third_party_tools(self):
        import os; old = os.environ.get("ELEVENLABS_API_KEY"); os.environ["ELEVENLABS_API_KEY"] = "secret"
        try: e = gfx.tool_env()
        finally: os.environ.pop("ELEVENLABS_API_KEY") if old is None else os.environ.update(ELEVENLABS_API_KEY=old)
        self.assertNotIn("ELEVENLABS_API_KEY", e); self.assertEqual(e["HYPERFRAMES_NO_TELEMETRY"], "1")
if __name__ == "__main__": unittest.main()
