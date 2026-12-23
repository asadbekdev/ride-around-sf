"""What people call out to the rider: spoken by the open speech model Kokoro 82M (weights Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M; voices blended in pairs, nobody's own), raised to a call, put out of doors, understood by a speech recogniser, cut into public/sound/lines.m4a and src/features/sound/lines.json.
Needs an environment of its own, never the project's: uv venv env && uv pip install --python env/bin/python kokoro-onnx faster-whisper pyworld scipy 'setuptools<80'; in a folder `model` beside it kokoro-v1.0.onnx and voices-v1.0.bin (github.com/thewh1teagle/kokoro-onnx, releases).
Run: <env>/bin/python tools/sound/lines.py <folder of model> [--credit]      -> also shots/sound/calls/<line>-<w|m>.wav"""
import os, sys, json, re, subprocess
import numpy as np, pyworld
from scipy import signal
from scipy.io import wavfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'public/sound/lines.m4a'); SHOW = os.path.join(ROOT, 'shots/sound/calls'); R = 24000; os.makedirs(SHOW, exist_ok=True)
# when it is said: ok = friendly, am = friendly and only in the morning, walk = the rider is on the pavement, fast = too fast, near = too close
LINES = [('nice', 'ok', 'Nice scooter!'), ('ride', 'ok', 'Cool ride!'), ('goodone', 'ok', 'Have a good one!'), ('enjoy', 'ok', 'Enjoy the ride!'), ('helmet', 'ok', 'Nice helmet!'), ('hey', 'ok', 'Hey there!'), ('looking', 'ok', 'Looking good!'), ('going', 'ok', "Hey! How's it going?"), ('day', 'ok', 'Beautiful day, huh?'), ('want', 'ok', 'I want one of those!'), ('padre', 'ok', '¡Qué padre!'), ('morning', 'am', 'Good morning!'), ('dias', 'am', '¡Buenos días!'),
  ('lane', 'walk', 'Bike lane!'), ('off', 'walk', 'Get off the sidewalk!'), ('walking', 'walk', 'The sidewalk is for walking!'), ('slow', 'fast', 'Hey, slow down!'), ('easy', 'fast', 'Take it easy!'), ('despacio', 'fast', '¡Más despacio!'), ('watch', 'near', 'Watch it!'), ('careful', 'near', 'Careful!'), ('excuse', 'near', 'Excuse me!'), ('going2', 'near', "Watch where you're going!"), ('cuidado', 'near', '¡Cuidado!')]
# pairs of voices, how many semitones up they call: American, British, Indian, Chinese, Italian, French ways of speaking
W = [('af_sarah', 'af_kore', 2.5), ('af_bella', 'bf_emma', 2), ('hf_alpha', 'af_nova', 2), ('af_nova', 'af_river', 1.5), ('zf_xiaoxiao', 'af_kore', 1.5), ('bf_isabella', 'af_aoede', 2.5), ('ff_siwis', 'af_sarah', 2)]; M = [('am_michael', 'am_fenrir', 3), ('am_puck', 'am_liam', 2.5), ('hm_omega', 'am_eric', 3), ('bm_george', 'am_michael', 3), ('am_onyx', 'am_echo', 3.5), ('im_nicola', 'am_puck', 3), ('bm_lewis', 'am_onyx', 3)]; ES = {'w': [('ef_dora', 'af_bella', 2)], 'm': [('em_alex', 'am_puck', 3), ('em_alex', 'am_michael', 2.5)]}
def called(x, up, g):
    """Pitch higher and livelier, spectrum flatter: a voice that wants to be heard across a pavement."""
    f, t = pyworld.harvest(x, R, f0_floor=65, f0_ceil=520); f = pyworld.stonemask(x, f, t, R); s = pyworld.cheaptrick(x, f, t, R); a = pyworld.d4c(x, f, t, R); v = f > 0; m = np.exp(np.log(f[v]).mean()) if v.any() else 150; f2 = np.where(v, m * 2 ** (up / 12) * (np.maximum(f, 1) / m) ** 1.25, 0)
    hz = np.linspace(0, R / 2, s.shape[1]); wide = 2 ** (.35 * up / 12); s = np.stack([np.interp(hz / wide, hz, r) for r in s]); s = s * 10 ** (np.clip(np.log2(np.maximum(hz, 60) / 500), 0, 2.6) * 2.6 / 10); return pyworld.synthesize(f2, s, a, R)
def outdoors(x, g):
    """Loud syllables pressed together a little, no chest and no studio air, walls that answer from a few metres off."""
    x = signal.sosfilt(signal.butter(2, [170, 8200], 'bandpass', fs=R, output='sos'), x); b = 10 ** (4 / 20); w = 2 * np.pi * 2500 / R; al = np.sin(w) / 1.8; A = np.sqrt(b); x = signal.lfilter([1 + al * A, -2 * np.cos(w), 1 - al * A], [1 + al / A, -2 * np.cos(w), 1 - al / A], x); x /= np.abs(x).max(); x = np.tanh(x * 1.7)
    on = np.where(np.abs(x) > .03)[0]; x = x[max(0, on[0] - 240):on[-1] + 700]; n = int(.012 * R); x[:240] *= np.linspace(0, 1, 240); x[-n:] *= np.linspace(1, 0, n); y = np.concatenate([x, np.zeros(int(.3 * R))]); far = signal.sosfilt(signal.butter(1, 2600, 'low', fs=R, output='sos'), x)
    for t, a in [(.019, .10), (.034, .13), (.057, .09), (.081, .07), (.118, .045)]: k = int(t * (1 + .3 * (g.random() - .5)) * R); y[k:k + len(x)] += far * a
    tail = g.standard_normal(int(.24 * R)) * np.exp(-np.arange(int(.24 * R)) / R * 22); q = signal.fftconvolve(far, tail)[:len(y)]; y[:len(q)] += q * .0075; y[-1200:] *= np.linspace(1, 0, 1200); return y * min(.12 / np.sqrt((y[np.abs(y) > .02] ** 2).mean()), .8 / np.abs(y).max())
plain = lambda s: re.sub(r'[^a-záéíóúñ ]', '', s.lower().replace("how's", 'hows').replace("you're", 'youre').replace("sidewalk's", 'sidewalk is')).split()
def main(folder):
    from kokoro_onnx import Kokoro; from faster_whisper import WhisperModel
    say = Kokoro(f'{folder}/kokoro-v1.0.onnx', f'{folder}/voices-v1.0.bin'); ear = WhisperModel('small', device='cpu', compute_type='int8', download_root=folder); gap = np.zeros(int(.09 * R)); out, t, table, bad = [gap], .09, [], 0; cw = cm = 0
    def heard(x, es): q = signal.resample_poly(np.concatenate([np.zeros(R // 2), x, np.zeros(R // 2)]), 2, 3).astype(np.float32); seg, _ = ear.transcribe(q, language='es' if es else 'en', beam_size=5, condition_on_previous_text=False, without_timestamps=True); l = list(seg); return ' '.join(s.text.strip() for s in l), float(np.mean([s.avg_logprob for s in l])) if l else -9
    for name, when, text in LINES:
        es = any(c in text for c in '¡¿')
        for sex in 'wm':
            best = None
            for k in range(3 if not es else 2):
                pool = ES[sex] if es else W if sex == 'w' else M; i = (cw if sex == 'w' else cm) + k; a, b, up = pool[i % len(pool)]; g = np.random.default_rng(hash_(name + sex + str(k))); style = say.get_voice_style(a) * .6 + say.get_voice_style(b) * .4; x, r = say.create(text, voice=style, speed=1.0 + .12 * g.random(), lang='es' if es else 'en-gb' if a[0] == 'b' else 'en-us'); assert r == R; y = outdoors(called(x.astype(np.float64), up + g.random() - .5, g), g); h, p = heard(y, es); ok = plain(h) == plain(text)
                if best is None or (ok, p) > best[0]: best = ((ok, p), y, h, f'{a}+{b}')
                if ok and p > -.35: break
            if sex == 'w': cw += 1
            else: cm += 1
            (ok, p), y, h, who = best; bad += not ok; print(f"{'  ' if ok else '??'} {name}-{sex} {len(y) / R:.2f} s {who:24s} said {text!r} heard {h!r} {p:.2f}", flush=True); wavfile.write(f'{SHOW}/{name}-{sex}.wav', R, (y * 32767).astype(np.int16)); table.append([name, when, 1 if sex == 'w' else 0, round(t, 4), round(len(y) / R, 4)]); out += [y, gap]; t += len(y) / R + .09
    x = np.concatenate(out); wav = os.path.join(SHOW, '.all.wav'); wavfile.write(wav, R, (x * 32767).astype(np.int16)); subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '48000', '-q', '127', '-s', '0', wav, OUT], check=True); os.remove(wav); y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', OUT, '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32); c = signal.correlate(y[:R * 4], x[:R * 4], 'full')
    json.dump(table, open(os.path.join(ROOT, 'src/features/sound/lines.json'), 'w'), separators=(',', ':')); print(f'{len(table)} calls, {bad} not understood, {len(x) / R:.0f} s, {os.path.getsize(OUT) / 1000:.0f} kB, the codec moved it by {int(np.argmax(c)) - (R * 4 - 1)} samples')
def hash_(s): h = 7; h = [h := (h * 31 + ord(c)) % 2147483647 for c in s][-1]; return h
main(sys.argv[1])
if '--credit' in sys.argv: subprocess.run(['node', os.path.join(ROOT, 'tools/credit.mjs'), json.dumps([{'for': 'sound', 'name': 'Kokoro 82M, speech model (people who call out)', 'by': 'hexgrad', 'url': 'https://huggingface.co/hexgrad/Kokoro-82M', 'licence': 'Apache 2.0', 'changed': 'voices blended, raised to a call, street echo added'}])], check=True)
