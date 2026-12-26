"""Blipp Stories information overlay, drawn at delivery size from the same clock as the picture.
One read-out (top left), one thin countdown bar, captions in the lower third, one end card. Nothing else."""
from functools import lru_cache
import glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, X0 = 1080, 1920, 84
INK, ACCENT = (250, 249, 245), (255, 176, 46)

@lru_cache(None)
def font(size, wght="Medium", family="InterDisplay"):
    import subprocess
    p = subprocess.run(["fc-match", "-f", "%{file}|%{index}", f"{'Inter Display' if family == 'InterDisplay' else 'Inter'}:style={wght}"], capture_output=True, text=True).stdout.split("|"); i = int(p[1] or 0)
    f = ImageFont.truetype(p[0], size, index=i & 0xffff)
    try: f.set_variation_by_name(wght)
    except Exception: pass
    return f

def tracked(d, xy, s, f, fill, tr=0):
    x, y = xy
    for c in s: d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f)+tr
    return x-tr
def width(d, s, f, tr=0): return sum(d.textlength(c, font=f) for c in s)+tr*(len(s)-1)

def digits(d, xy, s, f, fill):
    """tabular figures: the number never jitters while it runs"""
    x, y = xy; w = max(d.textlength(c, font=f) for c in "0123456789")
    for c in s:
        cw = d.textlength(c, font=f); a = w if c.isdigit() else cw; d.text((x+(a-cw)/2, y), c, font=f, fill=fill); x += a
    return x

@lru_cache(8)
def _shade():
    """soft dark corner behind the read-out and band behind captions: legibility without boxes"""
    yy, xx = np.mgrid[0:H, 0:W]; a = .56*np.exp(-(((xx-260)/500.)**2+((yy-310)/200.)**2)); return a.astype(np.float32)
def shade_caption(y, k):
    yy = np.arange(H)[:, None]; return (k*.42*np.exp(-((yy-y)/110.)**2)).astype(np.float32)*np.ones((1, W), np.float32)

def phrases(words, limit=46):
    """[(word, t0, t1)] -> caption phrases: whole sentences where they fit, else split at the comma or evenly, never leaving one word behind"""
    txt = lambda p: " ".join(w[0] for w in p); S, cur = [], []
    for w in words:
        cur.append(w)
        if w[0][-1] in ".?!:": S.append(cur); cur = []
    if cur: S.append(cur)
    def cut(p):
        if len(txt(p)) <= limit or len(p) < 4: return [p]
        L = len(txt(p)); k = min(range(2, len(p)-1), key=lambda k: abs(len(txt(p[:k]))-L/2)-(14 if p[k-1][0][-1] == "," else 0)); return cut(p[:k])+cut(p[k:])
    return [(txt(q), q[0][1], q[-1][2]) for p in S for q in cut(p)]

class Overlay:
    def __init__(s, plan, readouts, title, end_lines, handle="BLIPP STORIES"):
        """readouts: function(film time) -> dict(label, value, sub, bar (0..1 or None), alpha)"""
        s.r, s.title, s.endl, s.handle, s.b = readouts, title, end_lines, handle, plan["beats"]; s.caps = [p for w in plan["captions"][1:] for p in phrases(w)]
        for i in range(len(s.caps)-1): t, a, b = s.caps[i]; s.caps[i] = (t, a, min(max(b+.25, a+.9), s.caps[i+1][1]-.02))
    @staticmethod
    def wrap(d, s, f, w):
        L, c = [], ""
        for x in s.split():
            if d.textlength((c+" "+x).strip(), font=f) > w: L.append(c); c = x
            else: c = (c+" "+x).strip()
        L.append(c); ws = s.split()
        if len(L) == 3: m = lambda a, b: d.textlength(" ".join(ws[a:b]), font=f); a, b = min(((a, b) for a in range(1, len(ws)-1) for b in range(a+1, len(ws))), key=lambda q: max(m(0, q[0]), m(*q), m(q[1], len(ws)))+(200 if ws[q[1]-1].isdigit() or ws[q[0]-1].isdigit() else 0)); L = [" ".join(ws[:a]), " ".join(ws[a:b]), " ".join(ws[b:])]
        if len(L) == 2 and len(L[1]) < len(L[0])*.45:           # balance two lines
            ws = s.split(); k = min(range(1, len(ws)), key=lambda k: abs(d.textlength(" ".join(ws[:k]), font=f)-d.textlength(" ".join(ws[k:]), font=f))); L = [" ".join(ws[:k]), " ".join(ws[k:])]
        return L
    def draw(s, img, t):
        """img: HxWx3 uint8 at delivery size"""
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); dark = np.zeros((H, W), np.float32); A = lambda c, a: (*c, int(255*max(0, min(1, a))))
        end = s.b["end"]; q = s.r(t)
        if q and q["alpha"] > 0 and t < end:
            a = q["alpha"]; dark = np.maximum(dark, _shade()*a); y = 196; tracked(d, (X0+3, y), q["label"], font(30, "SemiBold", "Inter"), A(INK, .96*a), 3.0); f = font(108, "Medium"); x = digits(d, (X0-3, y+34), q["value"], f, A(q.get("color", INK), a))
            if q.get("unit"): d.text((x+14, y+34+58), q["unit"], font=font(44, "Medium"), fill=A(INK, .85*a))
            yy = y+178
            if q.get("bar") is not None:
                n = q.get("ticks", 5); L = 430; g = 8; w = (L-g*(n-1))/n
                for k in range(n):
                    x0 = X0+k*(w+g); d.rounded_rectangle((x0, yy, x0+w, yy+7), 3, fill=A(INK, .28*a)); u = max(0, min(1, q["bar"]*n-k))
                    if u > .02: d.rounded_rectangle((x0, yy, x0+w*u, yy+7), 3, fill=A(ACCENT, a))
                yy += 26
            if q.get("sub"): tracked(d, (X0+3, yy), q["sub"], font(27, "SemiBold", "Inter"), A(INK, .92*a), 1.6)
            if q.get("sub2"): tracked(d, (X0+3, yy+42), q["sub2"], font(27, "SemiBold", "Inter"), A(ACCENT, a), 1.6)
        ha = min(1, (t+.35)/.35)*max(0, min(1, (s.b["B1"]+.05-t)/.3))
        if ha > 0:
            f = font(84, "SemiBold"); L = s.wrap(d, s.title, f, 900); y = 560; dark = np.maximum(dark, .46*ha*np.exp(-((np.arange(H)[:, None]-y-len(L)*48)/230.)**2)*np.ones((1, W), np.float32))
            for l in L: d.text(((W-d.textlength(l, font=f))/2, y), l, font=f, fill=A(INK, ha)); y += 98
        for txt, a0, b0 in s.caps:
            k = min(1, (t-a0+.10)/.12)*min(1, (b0-t)/.12)
            if k > 0 and t < end:
                f = font(56, "SemiBold"); L = s.wrap(d, txt, f, 850); y = 1330-34*len(L); dark = np.maximum(dark, shade_caption(1335, k))
                for l in L: d.text(((W-d.textlength(l, font=f))/2, y), l, font=f, fill=A(INK, k)); y += 70
        im = img.astype(np.float32)
        if t >= end-.35:                                        # end card
            k = min(1, (t-end+.35)/.6); im *= 1-.93*k; c = max(0, min(1, (t-end)/.5)); f = font(92, "SemiBold"); txt = s.endl[0]; d.text(((W-d.textlength(txt, font=f))/2, 800), txt, font=f, fill=A(INK, c)); y = 960
            c2 = max(0, min(1, (t-end-.9)/.5))
            for l in s.endl[1:]: f2 = font(29, "Medium", "Inter"); d.text(((W-d.textlength(l, font=f2))/2, y), l, font=f2, fill=A(INK, .68*c2)); y += 46
            f3 = font(34, "SemiBold", "Inter"); w = width(d, s.handle, f3, 9); tracked(d, ((W-w)/2, 1180), s.handle, f3, A(ACCENT, c2), 9)
        im *= (1-dark)[..., None]; o = np.asarray(lay, np.float32); sh = np.asarray(lay.getchannel("A").filter(ImageFilter.GaussianBlur(9)), np.float32)[..., None]/255*.45; im *= 1-sh; a = o[..., 3:]/255; return np.clip(im*(1-a)+o[..., :3]*a, 0, 255).astype(np.uint8)
