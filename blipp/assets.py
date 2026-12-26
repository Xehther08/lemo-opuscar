"""Downloads the CC0 asset library listed in assets.json and checks every file against its SHA-256."""
import hashlib, json, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def fetch(dest: Path):
    L = json.loads((Path(__file__).parent/"assets.json").read_text()); good = lambda p, a: p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == a["sha256"]
    def one(a):
        p = dest/a["path"]
        if good(p, a): return "kept"
        p.parent.mkdir(parents=True, exist_ok=True); t = p.with_name(p.name+f".{os.getpid()}.part")
        with urllib.request.urlopen(urllib.request.Request(a["url"], headers={"User-Agent": "asset-fetch/1"}), timeout=120) as r: t.write_bytes(r.read())
        if not good(t, a): t.unlink(); raise SystemExit(f"{a['path']}: checksum differs from the one this library was built with")
        os.replace(t, p); return "fetched"
    with ThreadPoolExecutor(6) as e: r = list(e.map(one, L))
    print(f"assets: {r.count('fetched')} fetched, {r.count('kept')} already there, in {dest}")
