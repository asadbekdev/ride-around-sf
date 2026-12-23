"""Cuts the noises of streetcars, buses, carts and pigeons (public/sound/road.m4a) and of building sites (works.m4a) out of open recordings; where each lies goes to src/features/sound/road.json.
Run: .venv/bin/python tools/sound/road.py [--credit] [--keep folder]   (--keep: also each cut as a WAV). The recordings (radio aporee on archive.org, Public Domain Mark; two CC0 bells and a CC BY saw from Wikimedia Commons) are kept in shots/sound/src and fetched again when missing.
Loops are closed by a crossfade and written with a little of themselves before and after, so that the codec does not spoil the seam."""
import os, sys, json, subprocess, urllib.request, urllib.parse
import numpy as np
from scipy import signal
from scipy.io import wavfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SRC = os.path.join(ROOT, 'shots/sound/src'); SR, R = 44100, 32000; os.makedirs(SRC, exist_ok=True)
REC = {'porto': ('aporee_20129_23437', 'Tram ride, Foz do Douro, Porto', 'Maciej Janasik, radio aporee'), 'depot': ('aporee_19056_22101', 'Bus idling and departing, bus depot, Poznan', 'Maciej Janasik, radio aporee'), 'bus90': ('aporee_41247_47063', 'Squeaky bus 90, Poznan', 'Maciej Janasik, radio aporee'), 'cart': ('aporee_58822_67489', 'Shopping cart sound walk, Monheim am Rhein', 'Frank Schulte, radio aporee'), 'bastion': ('aporee_64613_74566', 'Pigeon bastion, Barcelona', 'Maciej Janasik, radio aporee'), 'halle': ('aporee_68092_78849', 'The pigeons always come back to the same spots, Cordes-sur-Ciel', 'kaoss012, radio aporee'),
  'bell1': ('https://upload.wikimedia.org/wikipedia/commons/6/68/Bicycle-bell-1.wav', 'Bicycle bell 1', 'Soundscape_Leuphana, Wikimedia Commons'), 'bell2': ('https://upload.wikimedia.org/wikipedia/commons/c/ce/Rotating-bicycle-bell.wav', 'Rotating bicycle bell', 'AntumDeluge, Wikimedia Commons'),
  'jack': ('aporee_56865_65045', 'Loud building site, Queen Victoria Street, London', 'Peter Cusack, radio aporee'), 'far': ('aporee_62918_77257', 'Pneumatic drill, Rue des Hirondelles, Brussels', 'Flavien Gillié, radio aporee'), 'roof': ('aporee_14326_17268', 'From behind the window, Maribor', 'OR poiesis, radio aporee'), 'mitre': ('https://upload.wikimedia.org/wikipedia/commons/5/56/WWS_Boschslidingmitresaw.ogg', 'Bosch sliding mitre saw', 'Work With Sounds / Werstas, Wikimedia Commons')}
# name: recording, from (s), seconds, lowest and highest Hz kept, is it a loop. (Taking the noise of the place away was tried: it made doors and pigeons chirp.)
JOIN = {'cutting': ('mitre', [(8.12, 2.6), (33.6, 7.1)], 160, 11000), 'squeaks': ('bus90', [(223.75, 1.8), (122.42, 1.7), (222.1, 1.2), (224.3, 1.2), (122.5, 1.5)], 1400, 13000)}      # squeaks of one recording, made equally loud and laid one after another: what a flange does in a curve
CUTS = {'tram': ('porto', 231.4, 4.4, 45, 9000, True), 'flange': ('squeaks', .25, 5.2, 1400, 13000, True), 'diesel': ('depot', 14, 6, 34, 9000, True), 'basket': ('cart', 78.2, 5, 90, 14000, True),
  'dooropen': ('bus90', 96.33, 2.25, 170, 13000, False), 'doorshut': ('bus90', 52.95, 1.25, 120, 13000, False), 'puff': ('bus90', 213.5, .62, 700, 14000, False),
  'coo0': ('bastion', 107, 2.2, 230, 3500, False), 'coo1': ('halle', 76, 2.2, 230, 3500, False), 'coo2': ('halle', 104, 2.2, 230, 3500, False), 'wings': ('bastion', 70.3, 2.6, 120, 13000, False), 'trill0': ('bell1', 0, 1.35, 500, 14500, False), 'trill1': ('bell2', 0, 1.34, 500, 14500, False)}
WORKS = {'jack': ('jack', 88.0, 2.05, 70, 9000, True), 'breaker': ('far', 176.6, 5.1, 45, 7000, True), 'saw': ('cutting', 0, 9.5, 160, 10000, False), **{f'blow{k}': ('roof', a, l, 90, 9000, False) for k, (a, l) in enumerate([(40.64, .62), (41.96, .62), (42.62, .66), (116.86, .7), (117.54, .5)])}}
def recording(n):
    if n in JOIN:
        o = np.zeros(0); q = int(.18 * SR); v = np.sin(np.linspace(0, np.pi / 2, q))
        for a, l in JOIN[n][1]:
            x = band(part(JOIN[n][0], a, l), *JOIN[n][2:]); x = .25 * np.tanh(x * .4 / np.sqrt((x ** 2).mean())); x[:q] *= v; x[-q:] *= v[::-1]; o = np.concatenate([o, np.zeros(len(x) - (q if len(o) else 0))]); o[-len(x):] += x
        return (np.clip(o, -1, 1) * 32767).astype(np.int16)
    p = os.path.join(SRC, 'road-' + n + '.wav')
    if not os.path.exists(p):
        H = {'User-Agent': 'asset-fetch/1.0 (generic client)'}; get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=300).read(); i = REC[n][0]; web = i.startswith('http'); fs = [] if web else [f for f in json.loads(get('https://archive.org/metadata/' + i))['files'] if f['name'].lower().endswith(('.mp3', '.flac', '.wav', '.ogg')) and f.get('source') == 'original']; q = p + '.raw'; open(q, 'wb').write(get(i if web else f"https://archive.org/download/{i}/{urllib.parse.quote(fs[0]['name'])}")); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', q, '-ac', '1', '-ar', str(SR), p], check=True); os.remove(q)
    r, x = wavfile.read(p, mmap=True); return x
def part(n, a, l): x = np.array(recording(n)[max(0, int(a * SR)):int((a + l) * SR)]).astype(float) / 32768; b = max(0, -int(a * SR)); return np.concatenate([np.zeros(b), x, np.zeros(max(0, int(l * SR) - b - len(x)))])
def band(x, lo, hi): return signal.sosfiltfilt(signal.butter(2, [lo, min(hi, SR * .47)], 'bandpass', fs=SR, output='sos'), x)
def rate(x): return signal.resample_poly(x, 320, 441)
gap = np.zeros(int(.08 * R)); table = {}
for file, cuts in [('road', CUTS), ('works', WORKS)]:
    OUT = os.path.join(ROOT, f'public/sound/{file}.m4a'); t = .08; out = [gap]; mine = table[file] = {}
    for n, (rec, a, l, lo, hi, loop) in cuts.items():
        if not loop: x = part(rec, a - .3, l + .6); x = band(x, lo, hi)[int(.3 * SR):int((.3 + l) * SR)]; x = rate(x); u, d = int(.012 * R), int(min(.3, l * .3) * R); x[:u] *= np.linspace(0, 1, u) ** 2; x[-d:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, d)); x *= .8 / np.abs(x).max(); w = [x]; at = t; k = len(x)
        else:
            f = .6
            if n in ('jack', 'breaker'):      # a whole number of blows, so that the beat goes on over the seam
                q = np.abs(rate(part(rec, a, l + f + .3))); q = signal.sosfiltfilt(signal.butter(2, 30, 'low', fs=R, output='sos'), q)[::32]; w = int(f * 1000); q0 = q[:w] - q[:w].mean(); l = max(range(int(l * 1000) - 250, int(l * 1000) + 250), key=lambda m: np.corrcoef(q0, q[m:m + w])[0, 1]) / 1000
            x = rate(band(part(rec, a - .5, l + f + 1), lo, hi)[int(.5 * SR):int((.5 + l + f) * SR)]); k, q = int(l * R), int(f * R); v = np.linspace(0, np.pi / 2, q); y = x[:k].copy(); y[:q] = y[:q] * np.sin(v) + x[k:k + q] * np.cos(v)
            e = np.sqrt(signal.convolve(np.concatenate([y[-R:], y, y[:R]]) ** 2, np.ones(R) / R, 'same')[R:-R]); y = y / e ** .8; y *= .1 / np.sqrt((y ** 2).mean()); p = np.abs(y); y = np.where(p > .5, np.sign(y) * (.5 + .3 * np.tanh((p - .5) / .3)), y); m = int(.06 * R); w = [y[-m:], y, y[:m]]; at = t + m / R; d = np.abs(np.diff(y)); print(f'  {n}: seam {abs(y[0] - y[-1]) / np.sqrt((d ** 2).mean()):.1f} usual steps, peak {np.abs(y).max():.2f}'); x = y
        mine[n] = [round(at, 5), round(k / R, 5)]; out += [*w, gap]; t += sum(map(len, w)) / R + .08
        if '--keep' in sys.argv: wavfile.write(os.path.join(sys.argv[sys.argv.index('--keep') + 1], n + '.wav'), R, (x * 32767).astype(np.int16))
    x = np.concatenate(out); wav = os.path.join(SRC, f'{file}-all.wav'); wavfile.write(wav, R, (x * 32767).astype(np.int16)); subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '64000', '-q', '127', '-s', '0', wav, OUT], check=True)
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', OUT, '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); m = min(len(x), len(y)); c = signal.correlate(y[:R * 4], x[:R * 4], 'full'); shift = int(np.argmax(c)) - (R * 4 - 1); print(f'{file}: {len(x) / R:.1f} s, {os.path.getsize(OUT) / 1000:.0f} kB, the codec moved it by {shift} samples')
json.dump(table, open(os.path.join(ROOT, 'src/features/sound/road.json'), 'w'), separators=(',', ':'))
if '--credit' in sys.argv: subprocess.run(['node', os.path.join(ROOT, 'tools/credit.mjs'), json.dumps([{'for': 'sound', 'name': t, 'by': b, 'url': 'https://commons.wikimedia.org/wiki/File:' + i.split('/')[-1] if i.startswith('http') else 'https://archive.org/details/' + i, 'licence': 'CC BY 4.0' if 'WWS_' in i else 'CC0 1.0' if i.startswith('http') else 'public domain (Public Domain Mark 1.0)', 'changed': 'a few seconds cut out, filtered, closed to a loop'} for i, t, b in REC.values()])], check=True)
