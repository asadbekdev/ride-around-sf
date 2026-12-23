/** The desk: buses, rooms, limiter, and the strips that put a sound somewhere around the head. Works the same live and offline. */
export type Lib = Record<string, AudioBuffer | undefined>;
/** Turns a dial smoothly, and only when it really has moved. */
export class Knob { private v = NaN; constructor(private p: AudioParam, private tau = .05, /** What counts as a move: 1.2 % in loudness, much less in pitch. */ private fine = .012) {} to(v: number, t: number) { if (Math.abs(v - this.v) <= Math.abs(this.v) * this.fine + 1e-5) return; this.v = v; this.p.setTargetAtTime(v, t, this.tau); } }
/** Where the listener's head is, which way it looks, how it moves. */
export class Ear { x = 0; y = 0; z = 0; fx = 0; fz = -1; vx = 0; vz = 0; }
export const clamp = (v: number, a = 0, b = 1) => v < a ? a : v > b ? b : v, ramp = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const dice = { f: Math.random }; export const rnd = () => dice.f(), seedDice = (f: () => number) => { const o = dice.f; dice.f = f; return () => { dice.f = o; }; };
const /** Loudness of the rider's own bus. */ OWN = 1.4, VOICES = 24, ROOMS = ['canyon', 'row', 'open', 'under'] as const;
/** A room has to run at the rate of the loudspeaker, 44.1 kHz on many headphones, or the browser refuses it and there is no sound at all. */
const fit = (b: AudioBuffer, rate: number) => { if (b.sampleRate === rate) return b; const k = b.sampleRate / rate, o = new AudioBuffer({ length: Math.max(1, Math.floor(b.length / k)), numberOfChannels: b.numberOfChannels, sampleRate: rate }); for (let c = 0; c < b.numberOfChannels; c++) { const x = b.getChannelData(c), y = o.getChannelData(c); for (let i = 0; i < y.length; i++) { const p = i * k, q = p | 0, f = p - q; y[i] = (x[q] * (1 - f) + (x[q + 1] ?? 0) * f) * k; } } return o; };
export class Mix {
  dry: GainNode; wet: GainNode; own: GainNode; out: GainNode; /** The wind at the rider's ears. */ gust: GainNode; private town: GainNode; private rooms: Knob[] = []; private vol: GainNode; private ownSend: Knob; /** The body of a car around the ear: takes the brightness out of everything outside. */ private shell: BiquadFilterNode; private shut: Knob; private low: Knob; strips = 0;
  constructor(public ac: BaseAudioContext, public lib: Lib, private hrtf: number) {
    const g = (v: number) => { const n = ac.createGain(); n.gain.value = v; return n; }; this.dry = g(1); this.wet = g(1); this.own = g(OWN); this.out = g(1); this.vol = g(0); this.gust = g(1); this.town = g(1); this.gust.connect(this.out); this.town.connect(this.out);
    const hp = ac.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 28; const lim = ac.createDynamicsCompressor(); lim.threshold.value = -7; lim.knee.value = 5; lim.ratio.value = 12; lim.attack.value = .002; lim.release.value = .16;
    const soft = ac.createWaveShaper(), c = new Float32Array(2049); for (let i = 0; i < c.length; i++) { const v = i / 1024 - 1, a = Math.abs(v); c[i] = a < .75 ? v : Math.sign(v) * (.75 + .2 * Math.tanh((a - .75) / .2)); } soft.curve = c;
    this.shell = this.filter('highshelf', 700, .7, 0); this.shut = new Knob(this.shell.gain, .09); const less = g(1); this.low = new Knob(less.gain, .09); this.shell.connect(less).connect(this.town); this.dry.connect(this.shell); this.own.connect(this.out); const send = g(0); this.own.connect(send).connect(this.wet); this.ownSend = new Knob(send.gain, .3); this.out.connect(hp).connect(this.vol).connect(lim).connect(soft).connect(ac.destination);
    for (const r of ROOMS) { const v = g(0), b = lib[r]; if (b) { const conv = ac.createConvolver(); conv.normalize = false; conv.buffer = fit(b, ac.sampleRate); this.wet.connect(v).connect(conv).connect(this.shell); } this.rooms.push(new Knob(v.gain, .35)); }
  }
  /** Master, 0..1, bent so that the middle of the slider sounds like the middle. */
  volume(v: number, t = this.ac.currentTime, tau = .06) { this.vol.gain.setTargetAtTime(v * v * 1.22, t, tau); }
  /** The city, and what the rider makes himself (scooter, steps, wind), 0..1 each. */
  share(city: number, rider: number, t = this.ac.currentTime) { this.town.gain.setTargetAtTime(city * city, t, .06); this.own.gain.setTargetAtTime(OWN * rider * rider, t, .06); this.gust.gain.setTargetAtTime(rider * rider, t, .06); }
  /** How much of each room the surroundings give back; `mine` is how much of the rider's own noise comes back too. */
  room(canyon: number, street: number, open: number, under: number, mine: number, t: number) { const k = this.rooms; k[0].to(canyon, t); k[1].to(street, t); k[2].to(open, t); k[3].to(under, t); this.ownSend.to(mine, t); }
  /** 0: in the open; 1: in a car with its doors shut. */ cabin(k: number, t: number) { this.shut.to(-19 * k, t); this.low.to(1 - .38 * k, t); }
  gain(v = 0, to?: AudioNode) { const n = this.ac.createGain(); n.gain.value = v; if (to) n.connect(to); return n; }
  filter(type: BiquadFilterType, f: number, q = .7, db = 0) { const n = this.ac.createBiquadFilter(); n.type = type; n.frequency.value = f; n.Q.value = q; n.gain.value = db; return n; }
  /** Starts a loop somewhere in the middle, so that two of the same never run in step. */
  loop(name: string, to: AudioNode, t = this.ac.currentTime, rate = 1) { const b = this.lib[name]; if (!b) return null; const s = this.ac.createBufferSource(); s.buffer = b; s.loop = true; s.playbackRate.value = rate; s.connect(to); s.start(t, rnd() * b.duration); return s; }
  /** Plays something once, straight to a bus. */
  once(name: string, to: AudioNode, level: number, rate = 1, t = this.ac.currentTime, from = 0, len = 0) { const b = this.lib[name]; if (!b || level < .0004) return null; const s = this.ac.createBufferSource(), g = this.gain(level, to); s.buffer = b; s.playbackRate.value = rate; s.connect(g); if (len) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(level, t + .012); g.gain.setValueAtTime(level, t + Math.max(.02, len / rate - .06)); g.gain.linearRampToValueAtTime(0, t + len / rate); s.start(t, from, len + .05); } else s.start(t); return s; }
  strip() { if (this.strips >= VOICES) throw new Error('sound: more than 24 voices'); return new Strip(this, this.strips++ < this.hrtf ? 'HRTF' : 'equalpower'); }
}
/** One placed voice. It says itself how loud and dull a thing is at its distance; the panner only turns it around the head (its position is given head-relative, so there is no listener to move). */
export class Strip {
  in: GainNode; private lp: BiquadFilterNode; private pan: PannerNode; private gain: Knob; private cut: Knob; private send: Knob; private px: Knob; private py: Knob; private pz: Knob; dist = 0;
  constructor(m: Mix, model: PanningModelType) {
    this.in = m.gain(0); this.lp = m.filter('lowpass', 8000, .4); const p = this.pan = m.ac.createPanner(); p.panningModel = model; p.distanceModel = 'linear'; p.rolloffFactor = 0; p.positionZ.value = -1; const s = m.gain(0, m.wet); this.in.connect(this.lp); this.lp.connect(p).connect(m.dry); this.lp.connect(s);
    this.gain = new Knob(this.in.gain, .035); this.cut = new Knob(this.lp.frequency, .06); this.send = new Knob(s.gain, .1); this.px = new Knob(p.positionX, .03); this.py = new Knob(p.positionY, .05); this.pz = new Knob(p.positionZ, .03);
  }
  /** `ref`: how near one must be for full loudness. `dull`: lowpass of the thing itself. `echo`: how much of it the surroundings send back. */
  put(e: Ear, x: number, y: number, z: number, level: number, ref: number, dull: number, echo: number, t: number) {
    const dx = x - e.x, dy = y - e.y, dz = z - e.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz) + .001, k = 1 / Math.max(d, 1.2), f = (dx * e.fx + dz * e.fz) * k, r = (dz * e.fx - dx * e.fz) * k; this.dist = d;
    this.px.to(r, t); this.py.to(dy * k, t); this.pz.to(-f - (d < 1.2 ? .3 : 0), t); this.gain.to(level * ref / Math.max(ref, d), t); this.cut.to(Math.max(220, Math.min(dull, 19000 / (1 + d / 55)) * (f < 0 ? 1 + f * .35 : 1)), t); this.send.to(echo * Math.sqrt(Math.max(ref, d) / ref), t); return d;
  }
  hush(t: number) { this.gain.to(0, t); }
}
