"""Cuts the field recordings into the small files of public/sound. Run: .venv/bin/python tools/sound/recordings.py [--credit]
Originals (public domain or CC0, from archive.org and Wikimedia Commons, no account) are kept in shots/sound/src and fetched again when missing.
Beds are plain stretches of 35-60 s: the game never loops them, it crossfades between random places (src/features/sound/beds.ts)."""
import os, sys, json, subprocess, urllib.request, urllib.parse
import numpy as np
from scipy import signal, ndimage as nd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); SRC = os.path.join(ROOT, 'shots/sound/src'); OUT = os.path.join(ROOT, 'public/sound'); os.makedirs(SRC, exist_ok=True); SR = 44100
IA, CO = 'https://archive.org/details/', 'https://commons.wikimedia.org/wiki/File:'
PD, C0 = 'public domain (Public Domain Mark 1.0)', 'CC0 1.0'
SOURCES = {     # name: page, title, by, licence
 'findis': (IA + 'aporee_20379_23701', 'Financial (Financial District, San Francisco)', 'radio aporee ::: maps contributor', PD), 'freeway': (IA + 'aporee_71000_82805', 'Highway from Bernal Heights Park, San Francisco', 'Virgile Loiseau, radio aporee', PD),
 'surfC': (IA + 'aporee_69842_81323', 'Rolling surf onto the beach', 'Adam Johnson, radio aporee', PD), 'surfB': (IA + 'aporee_15707_18266', 'Glassy Winter Surf, Silver Strand, California', 'Rolf Yngve, radio aporee', PD),
 'elpolin': (IA + 'aporee_13252_15487', 'Dawn Chorus, El Polin Spring, Presidio of San Francisco', 'Dan Dugan, radio aporee', PD), 'merced': (IA + 'aporee_64372_74288', 'Birds of Lake Merced, San Francisco', 'danaj33, radio aporee', PD),
 'castro': (IA + 'aporee_14922_17393', 'Sunday afternoon at Castro, San Francisco', 'radio aporee ::: maps contributor', PD), 'mktA': (IA + 'aporee_22925_26626', 'Walking through the market, Taipei', 'Wu, Tsan-Cheng, radio aporee', PD), 'mktB': (IA + 'aporee_22795_26454', 'Traditional Market, Taipei', 'Wu, Tsan-Cheng, radio aporee', PD), 'wanchai': (IA + 'aporee_58481_67104', 'Wan Chai Market, Hong Kong', 'radio aporee ::: maps contributor', PD),
 'boats': (IA + 'aporee_25598_29652', "Boats and Birds, Fisherman's Wharf, San Francisco", 'radio aporee ::: maps contributor', PD), 'wave3': (IA + 'aporee_25597_29651', 'Wave Organ, San Francisco', 'Kristine Rytter, radio aporee', PD), 'masts': (IA + 'aporee_50172_57246', 'Jangling masts', 'Bradley Davies, radio aporee', PD),
 'lionsA': (IA + 'aporee_74310_86958', 'California Sea Lions at Goodridge Point', 'sawvens, radio aporee', PD), 'parrots': (IA + 'aporee_64373_74289', 'Cherry-Top Parrots of San Francisco', 'danaj33, radio aporee', PD), 'parrots2': (IA + 'aporee_62968_72432', 'Parrots and Other Birds on Twin Peaks, San Francisco', 'dlabrecq, radio aporee', PD),
 'dogA': (IA + 'aporee_53327_60933', 'Dogs barking', 'Piotrek Zyla, radio aporee', PD), 'dogC': (IA + 'aporee_54167_61923', 'Dog barking at night', 'Piotrek Zyla, radio aporee', PD), 'gullA': (IA + 'aporee_54263_62038', 'Angry seagulls at noon', 'radio aporee ::: maps contributor', PD),
 'wgull': (CO + 'Western_Gull_Golden_Gate_National_Recreation_Area.ogg', 'Western Gull, Golden Gate National Recreation Area', 'U.S. National Park Service', 'public domain'),
 'heyB': (CO + 'LL-Q1860_(eng)-Wodencafe-hey.wav', 'hey (Lingua Libre)', 'Wodencafe', C0), 'whoaA': (CO + 'LL-Q1860_(eng)-Grendelkhan-whoa.wav', 'whoa, another voice (Lingua Libre)', 'Grendelkhan', C0), 'whoaB': (CO + 'LL-Q1860_(eng)-Wodencafe-whoa.wav', 'whoa (Lingua Libre)', 'Wodencafe', C0),
 'vox-en': (IA + 'spc203_2005_librivox', 'Short Poetry Collection 203', 'LibriVox volunteers', PD), 'vox-es': (IA + 'edad_de_oro_1001_librivox', 'La Edad de Oro', 'LibriVox volunteers', 'public domain (Creative Commons Public Domain Dedication)'), 'vox-zh': (IA + 'call_to_arms_jl_librivox', 'Call to Arms', 'LibriVox volunteers', PD), 'vox-zh2': (IA + 'three_hundred_tang_poems_volume_5_1501_librivox', 'Three Hundred Tang Poems, Volume 5', 'LibriVox volunteers', PD) }
VOX = {'en0': 'spc203_2005_librivox/spc203_ephemera_mlo_64kb.mp3', 'en1': 'spc203_2005_librivox/spc203_oldmenwater_ws_64kb.mp3', 'en2': 'spc203_2005_librivox/spc203_pansies_tg_64kb.mp3', 'en4': 'spc203_2005_librivox/spc203_whogoeswithfergus_kn_64kb.mp3', 'en8': 'spc203_2005_librivox/spc203_owhatislife_ss_64kb.mp3',
 'es0': 'edad_de_oro_1001_librivox/edaddeoro_02_marti_64kb.mp3', 'zh0': 'call_to_arms_jl_librivox/calltoarms_06_lu_64kb.mp3', 'zz1': 'three_hundred_tang_poems_volume_5_1501_librivox/300tangpoems5_10_various_64kb.mp3'}
def smooth(a, sig):     # as good as a gaussian, and quick
    n = max(1, int(sig * 2)); return nd.uniform_filter1d(nd.uniform_filter1d(nd.uniform_filter1d(a, n), n), n)
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-fetch/1.0 (generic client)'}), timeout=300).read()
def path(n):
    for e in ('.flac', '.wav', '.ogg', '.mp3'):
        if os.path.exists(p := os.path.join(SRC, n + e)): return p
    if n in VOX: u = 'https://archive.org/download/' + VOX[n]
    elif SOURCES[n][0].startswith(IA):
        i = SOURCES[n][0][len(IA):]; fs = json.loads(get('https://archive.org/metadata/' + i))['files']; f = next(f for fmt in ('Flac', 'VBR MP3') for f in fs if f.get('format') == fmt and int(f['size']) < 3e7); u = 'https://archive.org/download/' + i + '/' + urllib.parse.quote(f['name'])
    else: u = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + SOURCES[n][0][len(CO):]
    p = os.path.join(SRC, n + os.path.splitext(u)[1]); open(p, 'wb').write(get(u)); return p
def load(n, t0=0., d=None, ch=2, af=None):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), *(['-t', str(d)] if d else []), '-i', path(n), '-ac', str(ch), '-ar', str(SR), *(['-af', af] if af else []), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, np.float32).reshape(-1, ch).astype(np.float64)
def loud(x):     # LUFS, by ffmpeg
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode(); return float(r.rsplit('I:', 1)[1].split('LUFS')[0])
def to(x, lufs, peak=.8): x = x * 10 ** ((lufs - loud(x)) / 20); m = np.abs(x).max(); return x if m < peak else np.where(np.abs(x) < peak * .6, x, np.sign(x) * peak * (.6 + .4 * np.tanh((np.abs(x) / peak - .6) / .4)))
def level(x, win=3., k=.7):     # evens out slow swells and passing lumps, so that no spot is recognised when it comes back
    e = np.sqrt(smooth((x ** 2).mean(1), win * SR / 3)); return x * ((np.median(e) / np.maximum(e, 1e-6)) ** k)[:, None]
def save(n, x, kbps, sr=SR):
    p = os.path.join(OUT, n + '.m4a'); f = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / (.02 * SR)); x = x * f[:, None]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(x.shape[1]), '-i', '-', '-ar', str(sr), '-c:a', 'aac_at' if sys.platform == 'darwin' else 'aac', '-b:a', f'{kbps}k', '-map_metadata', '-1', '-movflags', '+faststart', p], input=x.astype(np.float32).tobytes(), check=True); print(f'{n:10} {len(x) / SR:6.1f} s {os.path.getsize(p) // 1024:5} KB  {loud(x):.1f} LUFS  peak {np.abs(x).max():.2f}', flush=True)
def join(*p, over=4.):     # one stretch after another, crossfaded with equal power
    n = int(over * SR); o = p[0]
    for q in p[1:]: t = np.linspace(0, np.pi / 2, n)[:, None]; o = np.concatenate([o[:-n], o[-n:] * np.cos(t) + q[:n] * np.sin(t), q[n:]])
    return o
def layer(*p): n = min(map(len, p)); return sum(q[:n] for q in p)
def bursts(x, gap=.45, lo=.25, hi=3.2, over=9.):     # single calls, cut out where they stand clear of the background
    e = 10 * np.log10(smooth((x ** 2).mean(1), .02 * SR) + 1e-12); on = e > np.percentile(e, 35) + over; n = int(gap * SR); on = nd.maximum_filter1d(on.astype(np.uint8), n); on = nd.minimum_filter1d(on, n) > 0; l, n = nd.label(on); r = []
    for s in nd.find_objects(l): a, b = max(0, s[0].start - int(.05 * SR)), min(len(x), s[0].stop + int(.12 * SR)); (lo < (b - a) / SR < hi) and r.append((float(e[a:b].max()), a, b))
    return sorted(r, reverse=True)
def babble(n, secs, rng, af='highpass=f=110,lowpass=f=9000'):     # speech without words: cut at the quiet spots between syllables, dealt out in another order, in breaths of 5 to 12
    x = load(n, 14, 90, 1, af)[:, 0]; e = smooth(np.abs(x), .012 * SR); v = signal.find_peaks(-e, distance=int(.11 * SR))[0]; g = [(a, b) for a, b in zip(v[:-1], v[1:]) if .09 < (b - a) / SR < .34 and e[a:b].max() > np.percentile(e, 60)]
    o = np.zeros(int(secs * SR)); t = int(.05 * SR); f = int(.014 * SR); last = -9
    while t < len(o) - SR // 2:
        for _ in range(rng.integers(5, 13)):
            k = rng.integers(len(g)); k = (k + 7) % len(g) if abs(k - last) < 4 else k; last = k; a, b = g[k]; s = x[max(0, a - f):b + f].copy(); w = np.minimum(1, np.minimum(np.arange(len(s)), np.arange(len(s))[::-1]) / (2 * f)); s *= w * (.6 + .5 * rng.random())
            if t + len(s) > len(o) - 2000: break
            o[t:t + len(s)] += s; t += len(s) - 2 * f
        t += int(rng.uniform(.18, .75) * SR)
    return o[:, None]
def pitch(x):     # middle pitch of a voice, Hz
    r = []
    for o in range(0, len(x) - 2048, 1024):
        y = x[o:o + 2048] * np.hanning(2048)
        if (y ** 2).mean() < 1e-4 * np.abs(x).max() ** 2: continue
        c = np.fft.irfft(np.abs(np.fft.rfft(y, 4096)) ** 2)[:700]; k = 105 + c[105:640].argmax()
        if c[k] > .45 * c[0]: r.append(SR / k)
    return float(np.median(r)) if r else 0.
if __name__ == '__main__':
    rng = np.random.default_rng(3); J = {}
    if '--credit' in sys.argv:
        subprocess.run(['node', os.path.join(ROOT, 'tools/credit.mjs'), json.dumps([{'for': 'sound', 'name': t, 'by': b, 'url': u, 'licence': l, 'changed': 'cut, cleaned, mixed; speech cut into syllables and shuffled' if 'LibriVox' in b else 'cut, cleaned, mixed'} for u, t, b, l in SOURCES.values()])], check=True); sys.exit()
    # beds: stereo, all at -23 LUFS; the game sets the mix
    B = lambda n, x, k=72, sr=SR: (save(n, to(x, -23), k, sr), J.setdefault('beds', {}).__setitem__(n, round(len(x) / SR, 2)))
    B('downtown', level(join(load('findis', 140, 32, af='highpass=f=35'), load('findis', 232, 27, af='highpass=f=35')), k=.5))
    B('freeway', level(load('freeway', 128, 36, af='highpass=f=30')), 64)
    B('surf', layer(load('surfC', 38, 58, af='highpass=f=40') * 4, load('surfB', 12, 58, af='highpass=f=30') * .55))
    B('park', level(layer(load('elpolin', 14, 44, af='highpass=f=900,afftdn=nr=16:nf=-62:tn=1') * 40), k=.5))
    B('homes', level(load('merced', 0, 43.5, af='highpass=f=420,afftdn=nr=10:nf=-50:tn=1')[int(1.5 * SR):] * 3))
    st = 'highpass=f=190,lowpass=f=9500'; B('street', level(layer(load('castro', 6, 46, af=st), load('castro', 96, 46, af=st)[:, ::-1] * .8, load('castro', 48, 46, af=st) * .7)))
    mk = 'highpass=f=160'; B('market', level(layer(load('mktB', 66, 46, af=mk), load('mktA', 52, 46, af=mk)[:, ::-1] * 1.4, load('mktB', 16, 46, af=mk) * .9, load('wanchai', 28, 46, af=mk) * .8)))
    B('bay', level(layer(load('boats', 8, 42, af='highpass=f=120'), load('wave3', 44, 42, af='highpass=f=140,lowpass=f=5000') * .22), k=.8), 64)
    m = 'highpass=f=700,afftdn=nr=14:nf=-48:tn=1'; save('masts', to(load('masts', 6, 30, 1, m), -26), 40, 32000); J['masts'] = 30
    li = join(load('lionsA', 21, 34, 1, 'highpass=f=130'), load('lionsA', 146, 16, 1, 'highpass=f=130'), over=1.5); save('sealions', to(li, -20), 48, 32000); J['sealions'] = round(len(li) / SR, 2)
    # single calls, all in one file with a table of where each begins
    X, T, C = [], 0, {}
    def add(k, x, lufs=-16.):
        global T
        n = np.abs(x).max(); x = x * (.5 / n); a = int(.008 * SR); x = x * np.minimum(1, np.minimum(np.arange(len(x)) / a, np.arange(len(x))[::-1] / (.06 * SR)))[:, None]; C.setdefault(k, []).append([round(T / SR + .1, 3), round(len(x) / SR, 3), *([int(pitch(x[:, 0]) > (165 if k != 'shout' else 210))] if k in ('en', 'es', 'zh', 'shout') else [])]); k in ('en', 'es', 'zh', 'shout') and print(k, round(pitch(x[:, 0])), 'Hz'); X.extend([np.zeros((int(.1 * SR), 1)), x, np.zeros((int(.15 * SR), 1))]); T += int(.1 * SR) + len(x) + int(.15 * SR)
    for n, k, c in (('dogA', 'dog', 4), ('dogC', 'dogbig', 4)):
        x = load(n, 0, None, 1, 'highpass=f=220'); [add(k, x[a:b]) for _, a, b in bursts(x, .5)[:c]]
    x = load('gullA', 0, 58, 1, 'highpass=f=500,afftdn=nr=10:nf=-40'); [add('gull', x[a:b]) for _, a, b in bursts(x, .3, .3, 3.0, 8)[:6]]; add('gull', load('wgull', 0, None, 1, 'highpass=f=400'))
    x = load('parrots2', 30, 12, 1, 'highpass=f=600,afftdn=nr=10:nf=-40'); [add('crow', x[a:b]) for _, a, b in bursts(x, .5, .3, 3.5, 8)[:3]]; add('parrots', load('parrots', 8, 9, 1, 'highpass=f=1100')); add('parrots', load('parrots2', 66, 8, 1, 'highpass=f=1100'))
    for n, up, size in (('heyB', 1.95, 1.), ('whoaA', 1.8, 1.), ('heyB', 2.5, 1.17), ('whoaB', 2.4, 1.2)):     # called out, not said: an octave up in the same throat, pressed; the last two in a smaller throat
        x = load(n, 0, None, 1, f'silenceremove=start_periods=1:start_threshold=-38dB,rubberband=pitch={up}:tempo={.8 / size}:formant=preserved,asetrate={int(SR * size)},aresample={SR},highpass=f=240,equalizer=f=1500:t=q:w=.8:g=8,equalizer=f=2900:t=q:w=1:g=7,acompressor=threshold=.08:ratio=6:attack=2:release=60'); x = np.tanh(x / np.abs(x).max() * 2.6); add('shout', x[:int(.8 * SR)])
    save('calls', np.concatenate(X), 48, 32000); J['calls'] = C
    X, T, C = [], 0, {}     # voices
    for k, n in (('en', 'en0'), ('en', 'en2'), ('en', 'en4'), ('en', 'en8'), ('es', 'es0'), ('es', 'en1'), ('zh', 'zh0'), ('zh', 'zz1')): x = babble(n, 7, rng); add(k, x / np.sqrt((x ** 2).mean()) * .1)
    save('voices', to(np.concatenate(X), -20), 40, 24000); J['voices'] = C
    json.dump(J, open(os.path.join(OUT, 'recordings.json'), 'w'), separators=(',', ':')); print(J); print('all', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, 'KB')
