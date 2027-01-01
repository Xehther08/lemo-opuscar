"""Narration for this film with the free stock voice Fenrir (Kokoro v1.0, Apache 2.0), shaped to the measured pitch, pauses and
tone of the "Earth split" narration. Needs KOKORO (model folder) and REF (that film's voice.mp3). Writes voice.wav and timing.json;
every sentence starts where it did before, so the finished picture still fits."""
import difflib, json, os, subprocess, sys
import numpy as np, soundfile as sf, parselmouth as pm
from parselmouth.praat import call
from scipy.signal import firwin2, fftconvolve, resample_poly, butter, sosfiltfilt
import sherpa_onnx as so
H = os.path.dirname(os.path.abspath(__file__)); C_ = H + '/../../..'; sys.path[:0] = [C_ + '/documentary-voice', C_ + '/../kit', C_ + '/skills/documentary-voice', C_ + '/kit']
import documentary as D, words as K
M = os.environ['KOKORO'] + '/'; REF = os.environ['REF']; W = os.path.expanduser('~/shorts/films/newyear'); SR = 48000; PITCH = 149; GAP = .44
OLD = json.load(open(W + '/willvoice/timing.json')); Q = OLD['Q']
g = {}; exec(open(H + '/script.py').read(), g); ch = [[(q.split('~')[0].strip(), q.split('~')[-1].strip().replace("'", '\u2019')) for q in l.split('|')] for l in g['L']]
SENT = []                                             # (text, start, slot)
for l, q in zip(ch, Q):
    cur = None
    for (a, _), t in zip(l, q):
        if cur is None: cur = [a, t]
        else: cur[0] += ' ' + a
        if a[-1] in '.?!': SENT.append(cur); cur = None
SENT = [(a, t, (SENT[i + 1][1] if i + 1 < len(SENT) else t + 1.9) - t) for i, (a, t) in enumerate(SENT)]
SAY = {'BC': 'B C'}
# words the engine's dictionary lacks (it silently drops them)
NEW = {"finishes": 'f ˈ ɪ n ɪ ʃ ᵻ z', "year's": 'j ˈ ɪ ɹ z', "that's": 'ð ˈ æ t s', 'gets': 'ɡ ˈ ɛ t s', 'waited': 'w ˈ A ɾ ᵻ d'}
lex = W + '/lexicon.txt'; base = open(M + 'lexicon-us-en.txt', encoding='utf8').read(); open(lex, 'w', encoding='utf8').write(base.rstrip('\n') + '\n' + ''.join(f'{a} {b}\n' for a, b in NEW.items() if f'\n{a} ' not in base))
tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=M + 'model.onnx', voices=M + 'voices.bin', tokens=M + 'tokens.txt', data_dir=M + 'espeak-ng-data', dict_dir=M + 'dict', lexicon=lex), num_threads=4)))
def say(t, speed):
    for a, b in SAY.items(): t = t.replace(a, b)
    a = tts.generate(t, sid=14, speed=speed); x = resample_poly(np.array(a.samples, float), SR // a.sample_rate, 1); e = np.convolve(abs(x), np.ones(480) / 480, 'same'); i = np.flatnonzero(e > .012 * e.max()); return x[max(0, i[0] - 480):i[-1] + 1800]
parts = []
for t, at, slot in SENT:
    want = max(slot - GAP, .72 * slot); x = say(t, 1.0); sp = float(np.clip(len(x) / SR / want, .86, 1.16)); x = say(t, sp); parts.append(x); print(f'{at:6.2f} slot {slot:.2f} speech {len(x) / SR:.2f} speed {sp:.2f}', 'LONG' if len(x) / SR > slot - .1 else '', t)
f0 = lambda x: (lambda f: f[f > 0])(pm.Sound(x, SR).to_pitch_ac(.01, 60, pitch_ceiling=450).selected_array['frequency'])
k = PITCH / np.median(np.concatenate([f0(x) for x in parts])); print('pitch raised by %.2f semitones' % (12 * np.log2(k)))
def lift(x):                                          # same factor everywhere: the voice's own melody, a little higher
    m = call(pm.Sound(x, SR), 'To Manipulation', .01, 60, 400); p = call(m, 'Extract pitch tier'); call(p, 'Multiply frequencies', 0, len(x) / SR, k); call([p, m], 'Replace pitch tier'); return call(m, 'Get resynthesis (overlap-add)').values[0]
parts = [lift(x) for x in parts]
PH = []                                               # the phrases of each sentence: (words, old start)
for l, q in zip(ch, Q):
    for (a, _), t in zip(l, q):
        if any(round(t, 2) == round(u, 2) for _, u, _ in SENT): PH.append([])
        PH[-1].append((a, t))
def starts(x, ph):                                    # where each phrase begins inside the recording
    sf.write(W + '/_s.wav', np.r_[np.zeros(SR // 4), x / abs(x).max() * .7, np.zeros(SR // 4)], SR); w = K.follow_script(K.recognise(K.load(W + '/_s.wav')), ' '.join(a for a, _ in ph)); n = 0; r = []
    for a, _ in ph: r.append(max(0, float(w[n][1]) - .25)); n += len(a.split())
    r[0] = 0; return r
TIMED = []; fixed = []
for (t, at, slot), x, ph in zip(SENT, parts, PH):
    st = starts(x, ph); quiet = D.silences(x, 34, .05)
    for j in range(1, len(ph)):                       # a comma may breathe longer, so that the next phrase meets its picture
        late = (ph[j][1] - at) - st[j]; room = slot - .30 - len(x) / SR; add = min(late, room, .45)
        gap = [s for s in quiet if abs(s[1] - st[j]) < .25]
        if ph[j - 1][0][-1] == ',' and add > .05 and gap:
            i = int(np.mean(gap[0]) * SR); x = np.r_[x[:i], np.zeros(int(add * SR)), x[i:]]; st = [u + add if k >= j else u for k, u in enumerate(st)]; quiet = [(a + add, b + add) if b > i / SR + .01 else (a, b) for a, b in quiet]
    late = np.mean([p[1] - at - u for p, u in zip(ph, st)]); sh = float(np.clip(late, 0, max(0, min(.5, slot - .30 - len(x) / SR)))) if at > 1 else 0
    TIMED.append((t, at + sh, slot - sh)); fixed.append((x, st))
SENT = TIMED; parts = [x for x, _ in fixed]; NEWQ = iter([round(at + u, 2) for (_, at, _), (_, st) in zip(SENT, fixed) for u in st])
def spec(x):
    N = 4096; fr = np.lib.stride_tricks.sliding_window_view(x, N)[::N // 2]; v = np.sqrt((fr ** 2).mean(1)); fr = fr[v > np.percentile(v, 40)]; return (abs(np.fft.rfft(fr * np.hanning(N))) ** 2).mean(0)
ref = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', REF, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
fr = np.fft.rfftfreq(4096, 1 / SR); B = np.geomspace(70, 11500, 26); band = lambda P: np.array([10 * np.log10(P[(fr >= b / 1.16) & (fr < b * 1.16)].mean() + 1e-15) for b in B])
d = band(spec(ref)) - band(spec(np.concatenate(parts))); d -= np.average(d[(B > 200) & (B < 3000)]); d = np.clip(np.convolve(np.pad(d, 1, 'edge'), [.25, .5, .25], 'valid'), -7, 10); print('tone', dict(zip(B.astype(int).tolist(), d.round(1).tolist())))
h = firwin2(2049, np.r_[0, B, 13000, SR / 2], 10 ** (np.r_[d[0], d, d[-1] - 6, -30] / 20), fs=SR)
DUR = OLD['D']; v = np.zeros(int(DUR * SR)); n = 0
for (t, at, slot), x in zip(SENT, parts): i = int((at + .03) * SR); x = x / np.sqrt(np.mean(x[abs(x) > .01 * abs(x).max()] ** 2)) * .12; r = int(.008 * SR); x[:r] *= np.linspace(0, 1, r); x[-r * 4:] *= np.linspace(1, 0, r * 4); e = min(len(v), i + len(x)); v[i:e] += x[:e - i]
v = sosfiltfilt(butter(2, 75, 'high', fs=SR, output='sos'), fftconvolve(v, h, 'same')); v = (v / abs(v).max() * .8).astype(np.float32)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-af', 'deesser=i=0.3:m=0.5:f=0.5,acompressor=threshold=-18dB:ratio=1.6:attack=12:release=140,alimiter=limit=0.8:level=0', '-ac', '1', '-ar', str(SR), W + '/voice.wav'], input=v.tobytes(), check=True)
full = ' '.join(a for l in ch for a, _ in l); heard = K.recognise(K.load(W + '/voice.wav')); ws = K.follow_script(heard, full); NQ = []; C = []; off = []; starts_ = {round(t, 2) for _, t, _ in SENT}
for l, q in zip(ch, Q):
    r = []
    for (a, c), o in zip(l, q): s = next(NEWQ); off.append((round(s - o, 2), a)); r.append(s); C.append([s, 0, c])
    NQ.append(r)
sEnd = lambda t: next(at + .03 + len(x) / SR for (_, at, sl), x in zip(SENT, parts) if at - .02 <= t < at + sl - .01)
for j, c in enumerate(C): nx = C[j + 1][0] if j + 1 < len(C) else 99; c[1] = round(min(nx, max(sEnd(c[0]) + .35, c[0] + .5)) if round(nx, 2) in starts_ or nx == 99 else nx, 2)
json.dump(dict(D=DUR, Q=NQ, CAP=C, WORDS=[[a, round(float(b), 2)] for a, b, *_ in ws]), open(W + '/timing.json', 'w'))
a, b = D.words(full), D.words(' '.join(q[0] for q in heard)); r = difflib.SequenceMatcher(None, a, b, autojunk=False); print('match %.3f' % r.ratio(), [(' '.join(a[i:j]), ' '.join(b[k_:l])) for o, i, j, k_, l in r.get_opcodes() if o != 'equal']); print('moved phrases', [q for q in off if abs(q[0]) > .25])
