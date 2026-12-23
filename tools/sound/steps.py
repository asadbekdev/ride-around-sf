"""Cuts single footsteps, rubs of a jacket and breaths out of CC0 recordings (BigSoundBank by Joseph Sardin; Fantozzi's sand steps on OpenGameArt) into public/sound/steps.m4a; where each lies goes to src/features/sound/steps.json.
Run: .venv/bin/python -I tools/sound/steps.py <folder for the downloads, outside the project> [--credit]
Of the many steps in a recording those are taken that stand alone: quiet before and after, none much louder or duller than its neighbours. All come out equally loud; feet.ts says how loud each ground is."""
import os, sys, json, subprocess, tempfile, urllib.request
import numpy as np
from scipy import signal
from scipy.io import wavfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SRC = sys.argv[1]; SR, R = 48000, 32000; os.makedirs(SRC, exist_ok=True); FANT = 'Fantozzi-footsteps'
# ground: recording, how many, seconds, lowest and highest Hz, seconds from the first touch back to the start of the cut
SETS = {'walk': ('1318', 10, .36, 70, 9000, .02), 'run': ('1319', 10, .3, 70, 9000, .02), 'road': ('0514', 9, .3, 95, 8000, .03), 'grass': ('0854', 9, .5, 110, 7500, .1), 'path': ('3202', 9, .42, 90, 9000, .06), 'leaves': ('0137', 9, .5, 160, 10000, .06), 'wood': ('1845', 9, .34, 60, 8000, .02), 'sand': (FANT, 6, .34, 80, 5200, .01), 'cloth': ('1104', 8, .3, 300, 7000, .1), 'breath': ('1103', 8, .62, 180, 6500, 0)}
PAGE = {'1318': ('Fast Steps on Concrete', 'fast-steps-on-concrete-s1318'), '1319': ('Fast Steps on Concrete (running)', 'fast-steps-on-concrete-s1319'), '0514': ('Footsteps, Shoe on Concrete', 'footsteps-shoe-on-concrete-s0514'), '0854': ('Steps in the short grass', 'steps-in-the-short-grass-s0854'), '3202': ('Footsteps on Gravels #3', 'footsteps-on-gravels-3-s3202'), '0137': ('Feet in Leaves #1', 'feet-in-leaves-s0137'), '1845': ('Walk on Pontoon', 'walk-on-pontoon-s1845'), '1104': ('Synthetic Coat Rubbed', 'synthetic-coat-rubbed-s1104'), '1103': ('Breathless Man', 'breathless-man-s1103')}
def get(url, to):
    if not os.path.exists(to) or not os.path.getsize(to): open(to, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0 (generic client)'}), timeout=300).read())
    return to
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
def band(x, lo, hi): return signal.sosfiltfilt(signal.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def level(x, n=240): return 10 * np.log10(np.add.reduceat(x * x, np.arange(0, len(x) - n + 1, n)) / n + 1e-12)      # every 5 ms
def quieter(x, floor):
    """Takes the noise of the place down by up to 14 dB, softly in time and pitch, so that a step ends in silence without chirping."""
    f, t, S = signal.stft(x, SR, nperseg=1024, noverlap=768); P = signal.convolve2d(np.abs(S) ** 2, np.ones((5, 5)) / 25, 'same', 'symm'); g = np.clip(1 - 1.6 * floor[:, None] / (P + 1e-15), .2, 1); return signal.istft(S * g, SR, nperseg=1024, noverlap=768)[1][:len(x)]
def noise(x):
    f, t, S = signal.stft(x, SR, nperseg=1024, noverlap=768); return np.percentile(np.abs(S) ** 2, 15, axis=1) * 1.6
def events(x, wide):
    """Where steps begin, and how clean each is."""
    e = level(x); s = signal.sosfiltfilt(signal.butter(2, 7 if wide else 12, fs=200, output='sos'), e); pk, _ = signal.find_peaks(s, prominence=6, distance=44); r = []
    for p in pk:
        top = e[max(0, p - 12):p + 12].max(); a = p
        while a > 0 and p - a < 60 and e[a - 2:a].max(initial=-120) > top - (15 if wide else 13): a -= 1
        r.append((a / 200, top, p))
    return r, e
table, out, t = {}, [np.zeros(int(.08 * R))], .08; used = []
for name, (rec, many, long, lo, hi, back) in SETS.items():
    cuts = []
    if rec == FANT:
        z = get('https://opengameart.org/sites/default/files/Fantozzi-footsteps.7z', os.path.join(SRC, FANT + '.7z')); d = os.path.join(SRC, 'sand'); os.makedirs(d, exist_ok=True); subprocess.run(['bsdtar', '-xf', z, '-C', d], check=True)
        for k in range(6): x = band(np.concatenate([np.zeros(2400), load(os.path.join(d, FANT, 'flac', f"Fantozzi-Sand{'LR'[k % 2]}{k // 2 + 1}.flac")), np.zeros(SR)]), lo, hi); e = level(x); a = int(np.argmax(e > e.max() - 24)) * 240; cuts.append(x[max(0, a - 480):][:int(long * SR)])
    else:
        x = band(load(get(f'https://bigsoundbank.com/UPLOAD/ogg/{rec}.ogg', os.path.join(SRC, rec + '.ogg'))), lo, hi); n = noise(x)
        if name == 'breath':      # in and out by turns: from one quiet moment to the next
            s = signal.sosfiltfilt(signal.butter(2, 4, fs=200, output='sos'), level(x)); lows = [q for q in signal.find_peaks(-s, prominence=4, distance=70)[0]]; x = quieter(x, n); pick = [(a, b) for a, b in zip(lows, lows[1:]) if .5 < (b - a) / 200 < .85][2:2 + many]; cuts = [x[a * 240:b * 240][:int(long * SR)] for a, b in pick]
        else:
            ev, e = events(x, name in ('grass', 'leaves', 'path', 'cloth')); mid = np.median([q[1] for q in ev]); x = quieter(x, n); good = []
            for k, (a, top, p) in enumerate(ev):
                i = int((a - back) * 200); j = i + int(long * 200)
                if i < 4 or j + 4 >= len(e): continue
                before = e[max(0, i - 8):i + 2].mean() - top; after = e[min(p + 24, j - 10):j].max() - top; w = np.abs(np.fft.rfft(x[i * 240:j * 240])) ** 2; c = np.log2((w * np.arange(len(w))).sum() / w.sum() + 1); good.append([before + after + 1.2 * abs(top - mid), a, i * 240, c])
            c = np.median([g[3] for g in good]); good = sorted(good, key=lambda g: g[0] + 9 * abs(g[3] - c))[:many]; cuts = [x[g[2]:g[2] + int(long * SR)] for g in sorted(good, key=lambda g: g[1])]
    table[name] = []
    for x in cuts:
        x = signal.resample_poly(np.pad(x, (0, max(0, int(long * SR) - len(x)))), 2, 3); u, d = int((.12 if name == 'breath' else .004) * R), int((.3 if name == 'breath' else .45) * len(x)); x[:u] *= np.linspace(0, 1, u) ** (1 if name == 'breath' else 2); x[-d:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, d))
        w = signal.sosfilt(signal.butter(1, 500, 'hp', fs=R, output='sos'), x) + .4 * x; w = np.sqrt(np.sort(np.convolve(w ** 2, np.ones(1280) / 1280, 'same'))[-1]); x = x / w * .16; m = np.abs(x); x = np.where(m > .55, np.sign(x) * (.55 + .3 * np.tanh((m - .55) / .3)), x)      # equally loud in their loudest 40 ms, the hardest clicks rounded
        table[name].append([round(t, 4), round(len(x) / R, 4)]); g = np.zeros(int(.05 * R)); out += [x, g]; t += (len(x) + len(g)) / R
    f = [np.concatenate(cuts)]; P = np.abs(np.fft.rfft(f[0])) ** 2; q = np.cumsum(P) / P.sum(); print(f'{name}: {len(cuts)} cuts, half of it below {np.searchsorted(q, .5) / len(f[0]) * SR:.0f} Hz')
x = np.concatenate(out); OUT = os.path.join(ROOT, 'public/sound/steps.m4a')
with tempfile.TemporaryDirectory() as d: w = os.path.join(d, 'a.wav'); wavfile.write(w, R, (x * 32767).astype(np.int16)); subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '56000', '-q', '127', '-s', '0', w, OUT], check=True)
y = load(OUT); y = signal.resample_poly(y, 2, 3); c = signal.correlate(y[:R * 4], x[:R * 4], 'full'); print(f'{len(x) / R:.1f} s, {os.path.getsize(OUT) / 1000:.0f} kB, the codec moved it by {int(np.argmax(c)) - (R * 4 - 1)} samples, peak {np.abs(y).max():.2f}')
json.dump(table, open(os.path.join(ROOT, 'src/features/sound/steps.json'), 'w'), separators=(',', ':'))
if '--credit' in sys.argv: subprocess.run(['node', os.path.join(ROOT, 'tools/credit.mjs'), json.dumps([{'for': 'sound', 'name': n, 'by': 'Joseph Sardin, BigSoundBank.com', 'url': f'https://bigsoundbank.com/{u}.html', 'licence': 'CC0 1.0', 'changed': 'single steps cut out, filtered'} for n, u in PAGE.values()] + [{'for': 'sound', 'name': "Fantozzi's Footsteps (Grass/Sand & Stone)", 'by': 'Fantozzi, OpenGameArt', 'url': 'https://opengameart.org/content/fantozzis-footsteps-grasssand-stone', 'licence': 'CC0 1.0', 'changed': 'six steps on sand, filtered'}])], check=True)
