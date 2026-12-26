"""One clock for everything. Film time (what the viewer watches) maps to world time (what physics
runs on) through knots, so slow motion, the countdown, sound and captions can never disagree."""
import bisect

class Clock:
    def __init__(s, knots):
        s.k = [(float(a), float(b)) for a, b in knots]
        for (a, b), (c, d) in zip(s.k, s.k[1:]):
            if c <= a or d < b: raise ValueError(f"clock runs backwards between {a} and {c}")
    def _seg(s, t): return max(0, min(len(s.k) - 2, bisect.bisect_right([a for a, _ in s.k], t) - 1))
    def world(s, t):
        """film seconds -> world seconds (extrapolates at the end speeds)"""
        (a, b), (c, d) = s.k[(i := s._seg(t))], s.k[i + 1]; return b + (d - b) * (t - a) / (c - a)
    def rate(s, t): (a, b), (c, d) = s.k[(i := s._seg(t))], s.k[i + 1]; return (d - b) / (c - a)
    def film(s, w):
        """world seconds -> film seconds"""
        for (a, b), (c, d) in zip(s.k, s.k[1:]):
            if b <= w <= d and d > b: return a + (c - a) * (w - b) / (d - b)
        a, b = s.k[-1] if w > s.k[-1][1] else s.k[0]; return a + (w - b)
