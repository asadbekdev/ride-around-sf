"""The scooter's materials, all procedural. Colours are linear."""
import bpy, math, numpy as np
from kit import Paint
def srgb(h): h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]; return tuple(x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
LIME, WHITE, GREY, BLACK = srgb('#86c62f'), srgb('#d9dbd6'), srgb('#4a4d50'), srgb('#2e3032')
def grime(p, col, rough, k=1., dist=.02, dust=(.20, .195, .18)):
    """Dirt that collects in corners, thin road dust in patches."""
    corner = p.math('SUBTRACT', 1, p.ramp(p.ao(dist), .25, .85)); patch = p.noise(p.obj(), 14, 5, .62); g = p.math('MULTIPLY', corner, p.ramp(patch, .25, .7)); low = p.math('MULTIPLY', p.ramp(patch, .52, .78), .10 * k)
    return p.mix(p.math('MULTIPLY', p.math('MAXIMUM', g, low), .42 * k, clamp=True), col, dust), p.lerp(p.math('MULTIPLY', g, .7 * k), rough, .8)
def paint(name, col, rough=.27, wear=1., under=(.42, .43, .44)):
    """Powder-coated metal: faint orange peel, scuffs, chips on the edges down to the metal."""
    p = Paint(name); n = p.noise(p.obj(), 6, 4); c = p.mix(p.ramp(n, .3, .7), tuple(x * .93 for x in col), tuple(min(x * 1.05, .85) for x in col)); s = p.scratches(wear); c = p.mix(p.math('MULTIPLY', s, .45), c, tuple(min(x * .6 + .28, .8) for x in col))
    edge = p.math('SUBTRACT', 1, p.ramp(p.ao(.0035, 8, True), .35, .8)); chip = p.math('MULTIPLY', edge, p.ramp(p.noise(p.obj(), 170, 4, .6), .60 - .05 * wear, .66)); c = p.mix(chip, c, under); r = p.lerp(p.ramp(p.noise(p.obj((1, 1, 1)), 21, 5, .6), .3, .75), rough * .8, rough * 1.45); r = p.lerp(s, r, .5); r = p.lerp(chip, r, .42); c, r = grime(p, c, r, wear)
    h = p.math('ADD', p.math('MULTIPLY', p.noise(p.obj(), 620, 2), .5), p.math('MULTIPLY', p.math('ADD', s, p.math('MULTIPLY', chip, 2)), -.5)); return p.done(c, r, p.math('MULTIPLY', chip, .8), p.bump(h, .00012, .55))
def plastic(name, col, rough=.52, grain=1., wear=1.):
    """Moulded plastic with a fine spark-eroded grain; rubbed smoother and greyer where hands and shoes go."""
    p = Paint(name); s = p.scratches(wear); c = p.mix(p.ramp(p.noise(p.obj(), 9, 5), .3, .75), tuple(x * .88 for x in col), tuple(x * 1.12 for x in col)); c = p.mix(p.math('MULTIPLY', s, .4), c, tuple(x * 1.7 + .05 for x in col)); edge = p.math('SUBTRACT', 1, p.ramp(p.ao(.003, 8, True), .3, .85)); c = p.mix(p.math('MULTIPLY', edge, .3), c, tuple(x * 1.6 + .02 for x in col)); r = p.lerp(p.ramp(p.noise(p.obj(), 16, 5), .3, .7), rough * .82, rough * 1.15); c, r = grime(p, c, r, .8 * wear)
    h = p.math('ADD', p.noise(p.obj(), 1500, 2, .6), p.math('MULTIPLY', s, -.7)); return p.done(c, r, 0., p.bump(h, .00016 * grain, .6))
def rubber(name, col=srgb('#2f3031'), pattern=None, rough=.78):
    """pattern(p, u, v) -> height 0..1 in metres of surface."""
    p = Paint(name); u, v = p.uvm(); h = pattern(p, u, v) if pattern else p.math('MULTIPLY', 1, .5); fine = p.noise(p.obj(), 900, 3); c = p.mix(p.ramp(p.noise(p.obj(), 11, 5), .3, .7), tuple(x * .85 for x in col), tuple(x * 1.25 + .004 for x in col)); c = p.mix(p.math('MULTIPLY', p.math('SUBTRACT', 1, h), .45), c, tuple(x * .45 for x in col)); dust = p.math('MULTIPLY', p.ramp(p.noise(p.obj(), 26, 6, .65), .42, .75), p.math('SUBTRACT', 1, p.math('MULTIPLY', h, .5))); c = p.mix(p.math('MULTIPLY', dust, .13), c, (.2, .19, .175)); r = p.lerp(h, rough * 1.08, rough * .88); return p.done(c, r, 0., p.bump(p.math('ADD', h, p.math('MULTIPLY', fine, .07)), .0011, .9))
def wave(p, x, period, a, b):
    """Rounded ridges across x: 0 in the groove, 1 on the ridge."""
    t = p.math('ABSOLUTE', p.math('SUBTRACT', p.math('FRACT', p.math('DIVIDE', x, period)), .5)); return p.math('SUBTRACT', 1, p.ramp(t, a, b))
def grip(p, u, v):
    """Diamond knurl in the palm, rings towards the ends."""
    a = p.math('ADD', p.math('MULTIPLY', u, .7071), p.math('MULTIPLY', v, .7071)); b = p.math('SUBTRACT', p.math('MULTIPLY', u, .7071), p.math('MULTIPLY', v, .7071)); d = p.math('MULTIPLY', wave(p, a, .0042, .28, .46), wave(p, b, .0042, .28, .46)); rings = wave(p, v, .0046, .2, .42)
    q = p.math('ABSOLUTE', p.math('SUBTRACT', v, .064)); far = p.ramp(q, .0385, .0395); return p.lerp(far, d, rings)
def mat(p, u, v):
    """Deck rubber: rows of small raised lozenges, and long ribs along the edges."""
    row = p.math('FLOOR', p.math('DIVIDE', v, .0125)); x = p.math('ADD', u, p.math('MULTIPLY', p.math('FRACT', p.math('MULTIPLY', row, .5)), .024)); lx = p.math('ABSOLUTE', p.math('SUBTRACT', p.math('FRACT', p.math('DIVIDE', x, .024)), .5)); ly = p.math('ABSOLUTE', p.math('SUBTRACT', p.math('FRACT', p.math('DIVIDE', v, .0125)), .5)); d = p.math('ADD', p.math('MULTIPLY', lx, .024 / .0095), p.math('MULTIPLY', ly, .0125 / .0048)); loz = p.math('SUBTRACT', 1, p.ramp(d, .62, .92)); ribs = wave(p, u, .006, .22, .42); return p.lerp(p.ramp(p.math('ABSOLUTE', u), .0565, .0572), loz, ribs)
def tread(p, u, v):
    """Street tyre: u runs round, v across."""
    m = p.math('SUBTRACT', v, .0525); am = p.math('ABSOLUTE', m); saw = p.math('ADD', u, p.math('MULTIPLY', am, .9)); g = p.math('SUBTRACT', 1, p.math('MULTIPLY', p.math('SUBTRACT', 1, p.ramp(p.math('ABSOLUTE', p.math('SUBTRACT', p.math('FRACT', p.math('DIVIDE', saw, .0225)), .5)), .055, .10)), p.math('MULTIPLY', p.ramp(am, .0045, .006), p.math('SUBTRACT', 1, p.ramp(am, .026, .030))))); mid = p.ramp(am, .0008, .0018); side = wave(p, am, .0034, .30, .46); return p.lerp(p.ramp(am, .033, .0335), p.math('MINIMUM', g, mid), p.lerp(.82, 1., side))
def metal(name, col, rough, brushed=0.):
    p = Paint(name); s = p.scratches(1.3); n = p.noise(p.obj(), 30, 6, .65); c = p.mix(p.ramp(n, .45, .8), col, tuple(x * .72 for x in col)); r = p.lerp(p.ramp(n, .3, .75), rough * .8, rough * 1.5); r = p.lerp(s, r, rough + .2); c, r = grime(p, c, r, .7, .01, (.12, .10, .08)); return p.done(c, r, 1., p.bump(p.math('MULTIPLY', s, -1), .00005, .5))
def lens(name, col, rough=.12, emit=None):
    """Prismatic reflector."""
    p = Paint(name); u, v = p.uvm(); h = p.math('MULTIPLY', wave(p, u, .0032, .05, .5), wave(p, v, .0032, .05, .5)); c = p.mix(h, tuple(x * .55 for x in col), col); return p.done(c, rough, 0., p.bump(h, .0007, .7), emit)
def qr():
    """A code to scan, of random dots: it says nothing."""
    r = np.random.default_rng(417); n = 29; a = (r.random((n, n)) < .48).astype(np.float32)
    for y, x in ((0, 0), (0, n - 7), (n - 7, 0)): a[max(y - 1, 0):y + 8, max(x - 1, 0):x + 8] = 0; a[y:y + 7, x:x + 7] = 1; a[y + 1:y + 6, x + 1:x + 6] = 0; a[y + 2:y + 5, x + 2:x + 5] = 1
    N = n + 6; b = np.zeros((N, N), np.float32); b[3:-3, 3:-3] = a; im = bpy.data.images.new('qr', N, N, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; q = np.ones((N, N, 4), np.float32); q[..., :3] = b[..., None]; im.pixels.foreach_set(q.ravel()); p = Paint('qr'); u = p.node('ShaderNodeUVMap', uv_map='m'); m = p.node('ShaderNodeMapping'); p.l.new(u.outputs[0], m.inputs[0]); m.inputs['Scale'].default_value = (1 / .036,) * 3; t = p.node('ShaderNodeTexImage', interpolation='Closest', image=im, name='code'); p.l.new(m.outputs[0], t.inputs[0]); s = p.scratches(1.4); c = p.mix(t.outputs[0], (.68, .69, .67), (.045, .046, .05)); c = p.mix(p.math('MULTIPLY', s, .5), c, (.5, .5, .5)); c, r = grime(p, c, .3, .8); return p.done(c, r)
def everything():
    return dict(lime=paint('lime', LIME), white=paint('white', WHITE, .3), band=paint('band', WHITE, .3, 0., WHITE), dark=paint('dark', GREY, .42, .8, (.4, .4, .4)), plast=plastic('plast', BLACK), shell=plastic('shell', srgb('#3a3d40'), .45, .8), black=paint('black', srgb('#303234'), .36, 1.2), rub=rubber('rub'), grip=rubber('grip', srgb('#333537'), grip, .72), mat=rubber('mat', srgb('#35373a'), mat, .8), tyre=rubber('tyre', srgb('#303030'), tread, .82),
        steel=metal('steel', (.56, .57, .58), .3), brass=metal('brass', (.80, .56, .24), .2), cable=plastic('cable', srgb('#262728'), .42, .3, .3), amber=lens('amber', srgb('#d9730d')), red=lens('red', srgb('#b3150f')), clear=lens('clear', (.62, .65, .68), .1), led=lens('led', (.78, .8, .82), .2), silver=lens('silver', (.6, .62, .64), .18), qr=qr())
