"""Narration: one ElevenLabs read of the whole script (natural flow), cut into lines by its own
character timings. Falls back to offline Kokoro, line by line. Writes vo/<id>.wav + vo/vo.json."""
import base64, json, os, subprocess, sys, urllib.error, urllib.request
from pathlib import Path
import numpy as np, soundfile as sf

SR = 48000

def _ffdecode(raw: bytes) -> np.ndarray:
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                       input=raw, stdout=subprocess.PIPE, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()

def elevenlabs(lines, cfg):
    text = "\n\n".join(l["text"] for l in lines)
    body = {"text": text, "model_id": cfg["model_id"], "voice_settings": cfg.get("settings", {})}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}/with-timestamps?output_format=mp3_44100_128",
        json.dumps(body).encode(),
        # A network proxy may replace this header with the real key; otherwise it comes from the environment.
        {"content-type": "application/json", "xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "injected-by-proxy")})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs {e.code}: {e.read()[:400]!r}")
    a = _ffdecode(base64.b64decode(r["audio_base64"]))
    al = r["alignment"]; st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, i = [], 0
    for k, l in enumerate(lines):
        j = i + len(l["text"])
        words, w0 = [], None
        for c in range(i, j + 1):
            ch = text[c] if c < j else " "
            if ch.isspace():
                if w0 is not None: words.append([text[w0:c], st[w0], en[c - 1]]); w0 = None
            elif w0 is None: w0 = c
        t0 = max(0, st[i] - .04); t1 = en[j - 1] + .12
        if j + 2 < len(st): t1 = min(t1, st[j + 2] - .02)
        out.append((l["id"], a[int(t0 * SR):int(t1 * SR)], [[w, s - t0, e - t0] for w, s, e in words]))
        i = j + 2
    return out

def kokoro(lines, cfg):
    from kokoro_onnx import Kokoro
    d = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache/kokoro"))
    k = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin")); out = []
    for l in lines:
        a, sr = k.create(l["text"], voice=cfg["voice"], speed=cfg.get("speed", 1), lang="en-us")
        n = int(len(a) * SR / sr); a = np.interp(np.arange(n) * sr / SR, np.arange(len(a)), a).astype(np.float32)
        ws = l["text"].split(); tot = sum(len(w) + 2 for w in ws); t = 0; words = []
        for w in ws:                                    # no timings offline: share the line out by length
            d_ = (len(w) + 2) / tot * n / SR; words.append([w, t, t + d_ * .9]); t += d_
        out.append((l["id"], a, words))
    return out

def tighten(ep: dict, out: Path):
    """Free edits after the paid read: `tempo` for the whole voice, `cut_words: [from, to)` per line."""
    raw = json.loads((out / "vo.json").read_text()); tempo = ep["voice"].get("tempo", 1.0); info = {}
    for l in ep["lines"]:
        a, sr = sf.read(out / f"{l['id']}.wav", dtype="float32"); words = [list(w) for w in raw["lines"][l["id"]]["words"]]
        if "cut_words" in l:
            i, j = l["cut_words"]; s, e = words[i][1] - .03, words[j][1] - .03; f = int(.012 * sr)
            x, y = a[:int(s * sr)].copy(), a[int(e * sr):].copy()
            x[-f:] *= np.linspace(1, 0, f); y[:f] *= np.linspace(0, 1, f); a = np.concatenate([x, y])
            words = words[:i] + [[w, p - (e - s), q - (e - s)] for w, p, q in words[j:]]
        tmp = out / "_t.wav"; sf.write(tmp, a, sr)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"atempo={tempo}", out / f"{l['id']}.final.wav"], check=True)
        tmp.unlink()
        info[l["id"]] = {"dur": len(a) / sr / tempo, "text": " ".join(w[0] for w in words),
                         "words": [[w, p / tempo, q / tempo] for w, p, q in words]}
    d = {"provider": raw["provider"], "lines": info}
    (out / "vo.final.json").write_text(json.dumps(d, indent=1)); return d

def make(ep: dict, out: Path, force=False):
    out.mkdir(parents=True, exist_ok=True); meta = out / "vo.json"
    key = json.dumps([[l["id"], l["text"]] for l in ep["lines"]] + [{k: v for k, v in ep["voice"].items() if k != "tempo"}], sort_keys=True)
    if meta.exists() and not force and json.loads(meta.read_text())["key"] == key:
        return json.loads(meta.read_text())              # never pay twice for the same read
    v = ep["voice"]; provider = v["provider"]
    try: res = elevenlabs(ep["lines"], v)
    except Exception as e:
        print(f"[voice] {e}\n[voice] falling back to offline Kokoro", file=sys.stderr)
        provider = "kokoro"; res = kokoro(ep["lines"], v["fallback"])
    info = {}
    for id_, a, words in res:
        a = a * min(1, .89 / max(1e-6, np.abs(a).max())); f = min(len(a) // 4, 480)
        a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
        sf.write(out / f"{id_}.wav", a, SR); info[id_] = {"dur": len(a) / SR, "words": words}
    d = {"key": key, "provider": provider, "lines": info}
    meta.write_text(json.dumps(d, indent=1)); return d
