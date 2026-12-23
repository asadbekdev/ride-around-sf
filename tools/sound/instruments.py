"""Cuts single notes out of the CC0 instrument banks of the FreePats project into public/sound/band-*.m4a, for the loops of the shops (src/features/sound/shop.ts).
Run: .venv/bin/python -I tools/sound/instruments.py <folder with the unpacked banks: accordion guitar eguitar piano bass perc> [--credit]
Each note is brought to its exact pitch (its real one is measured), to the same loudness as its neighbours, cut to the length the songs need and written after the last one; where they lie goes to src/features/sound/band.json."""
import os, sys, re, json, glob, subprocess
import numpy as np
from scipy import signal
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'public/sound'); SRC = sys.argv[1]; SR, MR = 48000, 24000
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(n): m = re.match(r'([A-G])(#?)(\d)$', n); return PC[m[1]] + bool(m[2]) + 12 * (int(m[3]) + 1)
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float)
def find(d, pat): r = sorted(glob.glob(os.path.join(glob.escape(os.path.join(SRC, d)), '*', pat))); return r
def onset(x, db=-32): e = np.abs(signal.hilbert(x[:SR * 3])); k = max(1, SR // 500); e = np.convolve(e, np.ones(k) / k, 'same'); return int(np.argmax(e > e.max() * 10 ** (db / 20)))
def pitch(x, m):
    """The real pitch in cents off the note m: where the first few overtones lie, each weighed by its strength (two reeds beside each other give their middle)."""
    seg = x[int(.12 * SR):int(1.1 * SR)]; seg = seg * np.hanning(len(seg)); n = 1 << 19; S = np.abs(np.fft.rfft(seg, n)) ** 2; f = np.fft.rfftfreq(n, 1 / SR); f0 = 440 * 2 ** ((m - 69) / 12); c, w = [], []
    for h in (1, 2, 3, 4):
        a, b = f0 * h * 2 ** (-70 / 1200), f0 * h * 2 ** (70 / 1200); i = slice(np.searchsorted(f, a), np.searchsorted(f, b)); s = S[i]; p = s > s.max() * .1; c.append(1200 * np.log2((f[i][p] * s[p]).sum() / s[p].sum() / (f0 * h))); w.append(s.max())
    w = np.sqrt(np.array(w)); return float((np.array(c) * w).sum() / w.sum()), w / w.max()
def tuned(x, cents):
    """Played slower or faster by so much, down to 24 kHz: four times finer first, then read in between."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[f > 11000] = 0; y = np.fft.irfft(np.pad(X, (0, (len(x) * 4) // 2 + 1 - len(X))), len(x) * 4) * 4; step = 2 ** (-cents / 1200) * SR * 4 / MR; t = np.arange(0, len(y) - 2, step); i = t.astype(int); u = t - i; return y[i] * (1 - u) + y[i + 1] * u
def cut(x, sec, level, tail=.25, body=.3):
    n = int(sec * MR); x = np.concatenate([x[:n], np.zeros(max(0, n - len(x)))]); t = int(tail * n); x[-t:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, t)); x[:24] *= np.linspace(0, 1, 24); r = np.sqrt((x[:int(body * MR)] ** 2).mean()); x = x * level / r; p = np.abs(x).max(); return x * min(1, .92 / p), p
# instrument: folder, notes wanted (lowest, highest, step), seconds, bit rate, and how the names in the bank lie against what one hears (the accordion's lower reeds sound an octave under the name)
G = 'samples/%s.flac'
SETS = {'accordion': ('accordion', '*HN %s.flac', 54, 79, 1, 1.2, 56, 12), 'nylon': ('guitar', G, 40, 88, 3, 2, 48, 0), 'electric': ('eguitar', 'samples/bridge/small/%s_*.flac', 41, 90, 1, 1.9, 48, 0), 'piano': ('piano', 'samples/%svH.flac', 51, 95, 1, .9, 56, 0), 'bass': ('bass', 'samples/finger/%s.flac', 28, 39, 2, 1.7, 40, 0)}
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
SKINS = {'congaOpen': ['Conga/v3_01_01', 'Conga/v3_02_01', 'Conga/v2_01_01'], 'congaLow': ['LowConga/v3_01_01', 'LowConga/v3_02_01'], 'congaMute': ['MutedConga/v2_02_01', 'MutedConga/v2_02_02', 'MutedConga/v1_02_01'], 'bongo': ['Bongos/1_01', 'Bongos/1_06', 'Bongos/1_10'], 'bongoLow': ['Bongos/2_10', 'Bongos/2_13', 'Bongos/2_16'], 'clave': ['Claves/01', 'Claves/02', 'Claves/03'], 'maraca': ['Maracas/01_01', 'Maracas/01_03', 'Maracas/01_05', 'Maracas/02_01', 'Maracas/02_04', 'Maracas/02_08']}
table = {}
def write(name, parts, kbps):
    """parts: (what, samples). A tenth of a second of silence between them; the first loud sample tells the player how far the codec has pushed everything."""
    gap = np.zeros(int(.1 * MR)); t = .1; rows, l = [], [gap]
    for what, x in parts: rows.append([what, round(t, 5), round(len(x) / MR, 4)]); l += [x, gap]; t += len(x) / MR + .1
    x = np.concatenate(l); wav = os.path.join(SRC, name + '.wav'); m4a = os.path.join(OUT, f'band-{name}.m4a'); from scipy.io import wavfile; wavfile.write(wav, MR, (x * 32767).astype(np.int16)); subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', str(kbps * 1000), '-q', '127', '-s', '0', wav, m4a], check=True)
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', m4a, '-ac', '1', '-ar', str(MR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); first = int(np.argmax(np.abs(x) > .1)); got = int(np.argmax(np.abs(y) > .1)); n = min(len(x), len(y) - got + first); e = y[got - first:][:n] - x[:n]
    table[name] = {'first': round(first / MR, 5), 'notes': rows}; print(f'{name}: {len(parts)} notes, {len(x) / MR:.1f} s, {os.path.getsize(m4a) / 1000:.0f} kB, codec moved it by {(got - first) / MR * 1000:.1f} ms, error {10 * np.log10((e ** 2).mean() / (x ** 2).mean()):.0f} dB')
for name, (d, pat, lo, hi, step, sec, kbps, up) in SETS.items():
    parts, last = [], -99
    for m in range(lo, hi + 1):
        n = NAMES[m % 12] + str((m + up) // 12 - 1) if name != 'bass' else NAMES[m % 12]; f = find(d, pat % n)
        if not f or m - last < step: continue
        x = load(f[0]); on = onset(x); x = x[max(0, on - int(.004 * SR)):]
        c, w = pitch(x, m); y, p = cut(tuned(x, c), sec * min(1, (72 / m) ** 1.2 if name in ('nylon', 'electric') else 1), .16); parts.append((m, y)); last = m
        print(f'  {name} {n} ({m}): {c:+.0f} cents, overtones {np.round(w, 2)}, onset {on / SR:.3f} s, long {len(x) / SR:.1f} s, peak {p:.2f}')
    write(name, parts, kbps)
parts = []
for what, l in SKINS.items():
    for n in l:
        x = load(find('perc', f'samples/{n}.flac')[0]); on = onset(x, -36); x = tuned(x[max(0, on - int(.002 * SR)):], 0); e = np.cumsum(x[::-1] ** 2)[::-1]; end = np.argmax(e < e[0] * 1e-4) / MR; y, p = cut(x, min(.6 if 'Low' in what or 'Open' in what else .3, max(.06, end)), .2, .3, .05); y *= .85 / np.abs(y).max(); parts.append((what, y)); print(f'  {what} {n}: {len(y) / MR:.2f} s')
write('skins', parts, 56); open(os.path.join(ROOT, 'src/features/sound/band.json'), 'w').write(json.dumps(table, separators=(',', ':')))
if '--credit' in sys.argv:
    U = 'https://freepats.zenvoid.org/'; C = 'single notes cut out, tuned, made even and packed for the music from shop doors'
    L = [('Button accordion HN', 'Jeff Stauffer, michael02022, Piotr Barz, FreePats', U + 'Organ/accordion.html'), ('Spanish classical guitar', 'roberto@zenvoid.org, FreePats'.replace('roberto@zenvoid.org', 'Roberto'), U + 'Guitar/acoustic-guitar.html'), ('Electric Guitar FSBS (clean)', 'FreePats', U + 'ElectricGuitar/clean-electric-guitar.html'), ('Upright piano KW', 'Gonzalo and Roberto, FreePats', U + 'Piano/acoustic-grand-piano.html'), ('Finger Bass YR', 'Andrea Biasior, FreePats', U + 'ElectricGuitar/clean-electric-bass.html'), ('World percussion', 'Xavimart, Gonzalo and Roberto, Versilian Studios, FreePats', U + 'Percussion/world-and-rare-percussion.html')]
    subprocess.run(['node', os.path.join(ROOT, 'tools/credit.mjs'), json.dumps([{'for': 'sound', 'name': n, 'by': b, 'url': u, 'licence': 'CC0 1.0', 'changed': C} for n, b, u in L])], check=True)
