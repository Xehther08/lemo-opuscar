# Blipp Stories: "What if…" simulations in Blender 5

A command-line pipeline that turns one episode folder into a finished 9:16 video: narration → timing → one simulated 3D world → frames → overlay and sound → checks. Blender 5 is the only 3D engine; everything in the picture is modelled, simulated, lit and filmed through `bpy`.

It is self-contained: nothing else in this repository imports it, and it imports nothing from the rest of the repository.

```
python3 -m blipp all friction                      # everything, final quality
python3 -m blipp render friction --quality draft --step 2     # quick moving preview
python3 -m blipp still friction --quality preview --times 5,21.5,43
```

| Step | What it does | Output in `films/<episode>/` |
|---|---|---|
| `assets` | downloads the CC0 models, textures and sky, checked by SHA-256 | `../_assets/` |
| `voice` | one ElevenLabs read with word timings, cached so it is paid for once (Kokoro offline if there is no access) | `vo/` |
| `plan` | derives every beat, cut and slow-motion ramp from the recorded voice | `plan.json` |
| `build` | builds the town, bakes the physics, keys everything on one clock | `scene.blend`, `bake.npz`, `report.json` |
| `still` / `render` | frames; an interrupted render resumes where it stopped | `stills/`, `frames_<quality>/` |
| `audio` | speech, effects placed by the simulation, music, loudness | `mix.wav` |
| `gfx` | optional labels and counters (HyperFrames), from `graphics` in `episode.json`; format in `gfx.py` | `gfx.mov` |
| `assemble` | overlay drawn at 1080×1920, encode | `<episode>.mp4` |
| `check` | inspects the finished file | `check.json` |
| `deliver` | TikTok and Shorts copies (ffmpeg-skill), after `check` passes | `<episode>_tiktok.mp4`, `_shorts.mp4` |

After changing which loose objects exist, or the physics itself, delete `bake.npz` so it is baked again.

**Needs:** Node 22+ for `gfx` and `deliver` (both fetch a pinned package with `npx` on first use); Blender 5.0 (`blender` on the path, or `BLENDER=…`), FFmpeg, the Inter fonts, Python 3.11+ with numpy, scipy, pillow and soundfile. ElevenLabs reads `ELEVENLABS_API_KEY`.

**Quality:** `draft` 324×576, 4 samples. `preview` 389×691, 8 samples. `final` 724×1286, 6 samples, denoised, with motion blur, then upscaled to 1080×1920; the overlay is drawn after upscaling. On 4 CPU cores the final takes roughly 12 s a frame. On a GPU machine, raise it with `--pct 100 --spp 64`.

## How it stays one world

- **One clock** (`clock.py`). Film time maps to world time through a few knots. Physics, countdown, captions, sounds, water and particles all read the same clock, so slow motion cannot put them out of step.
- **One bake** (`bl/sim.py`). Cars, scaffolding, oranges, tables and bins are bodies in a single rigid-body simulation, run once in world time with friction switched off from 0 to 5 s. Every shot films that same event, so nothing resets at a cut, and the aftermath is where things really ended up.
- **Read-outs are measured.** The speeds on screen come from the bake; the countdown comes from the clock. `check` compares them again on the finished film.

What Bullet does not simulate is computed separately: people slide by the same slope equation as the bodies with animated falls on top, water entry uses a drag and buoyancy formula, and the drifting boats follow a simple breeze model.

## House style

- **Picture:** real materials with real-world texture scale, midday sun, haze with distance, AgX tone mapping. No empty ground filling the frame.
- **Camera:** eased moves with a reason (follow the taxi, reveal the edge). One idea per shot. The event is shown wide, close, tracked and from the receiving end.
- **Overlay:** Inter, white, one amber accent. One read-out top left, captions in the lower third, nothing else.
- **Story:** question (0–4 s) → why the thing matters here → countdown → event in slow motion → it ends but the damage continues → the consequence nobody expected → one short last line.
- **Honesty:** `episode.json` has a `science` block that separates the assumption, the facts and the fiction. The assumption is also shown on screen.
- **Sound:** speech about 8 dB above everything else, −14 LUFS. Put a track at `sfx/music.mp3` to use it; otherwise `score.py` composes one to the beats.

## Making another episode

1. Pick an idea ([`IDEAS.md`](IDEAS.md)) and copy `episodes/friction/`.
2. `episode.json`: script, voice, science notes.
3. `plan.py`: beats from the voice, and the world-clock knots.
4. `direct.py`: loose objects, what the event does to them, cameras.
5. `readouts.py` and `sound.py`: overlay values and effects.

Reusable parts are in `bl/`: `town.py` (the harbour-town environment, with overrides per house), `buildings.py`, `props.py`, `nature.py`, `vehicles.py`, `people.py`, `fx.py` (spray, smoke, dust, foam, skid marks). A new environment is another module with the same `build()` contract as `town.py`: a ground profile plus the positions a director needs.

## Tests

```
python3 -m unittest discover -s blipp/tests        # clock, timing, captions, script numbers
blender -b --python blipp/tests/sim_check.py       # frictionless slide and braking against theory
```

## Assets

All CC0: cars and people by Quaternius, textures and sky by Poly Haven. Exact files are in [`assets.json`](assets.json). Houses, boats, harbour, trees, stall and scaffolding are generated by the code here.
