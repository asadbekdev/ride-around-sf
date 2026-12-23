/** What one hears on the flight in, before the city's own sounds (features/sound) take over: the wind of the flight itself, the fog horns of the Gate, the south tower going by, gulls over the Marina, the hum of the city, a cable car's bell at the end.
 *  Wind, horns, tower and bell are worked out on the spot, so the first second is never silent; gulls, bay and city are recordings of features/sound, fetched while the title stands, and simply missing if they come too late.
 *  Everything hangs on the flight's own clock (`fly`), which slows down when the ground is late. Small loudspeakers give nothing below 300 Hz: each of these can be heard above that too. */
import { keep } from '../sound/bytes';
const clamp = (v: number, a = 0, b = 1) => v < a ? a : v > b ? b : v, ramp = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
/** Cuts from public/sound: file, start and length in seconds (recordings.json). */
const CUTS = { bay: ['bay', 3, 20], town: ['downtown', 12, 24], gull1: ['calls', 13.298, 2.283], gull2: ['calls', 18.499, 2.575], gull3: ['calls', 16.411, .993], gull4: ['calls', 21.324, 4.65] } as const;
type Cut = keyof typeof CUTS;
export class Air {
  private ac: BaseAudioContext | null = null; private out!: GainNode; private bus!: GainNode; private echo!: GainNode; private noise!: AudioBuffer; private low!: BiquadFilterNode; private mid!: BiquadFilterNode; private deep!: GainNode; private hiss!: GainNode; private bay!: GainNode; private town!: GainNode; private beds = new Set<Cut>();
  private tape: Partial<Record<Cut, AudioBuffer>> = {}; private asked = false; private done = false; private next = 0; private last = -1; private loud = .8;
  get on() { return !!this.ac; }
  /** Fetches the recordings. `base` is the folder public/sound. */
  load(base: string) {
    if (this.asked || this.done) return; this.asked = true;
    return Promise.all((['calls', 'bay', 'downtown'] as const).map(async f => { try {
      const b = await new OfflineAudioContext(1, 1, 32000).decodeAudioData(await keep(`${base}${f}.m4a`)); if (this.done) return;
      for (const k in CUTS) { const [of, at, len] = CUTS[k as Cut]; if (of !== f) continue; const n = Math.min(Math.round(len * b.sampleRate), b.length - Math.round(at * b.sampleRate)), c = new AudioBuffer({ length: n, numberOfChannels: b.numberOfChannels, sampleRate: b.sampleRate }); for (let q = 0; q < b.numberOfChannels; q++) c.copyToChannel(b.getChannelData(q).subarray(Math.round(at * b.sampleRate), Math.round(at * b.sampleRate) + n) as Float32Array<ArrayBuffer>, q); this.tape[k as Cut] = c; }
    } catch (e) { console.warn('flight sound', e); } }));
  }
  private gain(v: number, to: AudioNode | AudioParam) { const g = this.ac!.createGain(); g.gain.value = v; g.connect(to as AudioNode); return g; }
  private filter(type: BiquadFilterType, hz: number, q: number, to: AudioNode) { const f = this.ac!.createBiquadFilter(); f.type = type; f.frequency.value = hz; f.Q.value = q; f.connect(to); return f; }
  /** On the page's own context (window.journeyTitle.ac), or on an offline one in tests. The wind rises at once. */
  start(ac: BaseAudioContext, volume: number) {
    if (this.ac || this.done) return; this.ac = ac; this.loud = volume; const t = ac.currentTime + .03, press = ac.createDynamicsCompressor(); press.threshold.value = -9; press.knee.value = 6; press.ratio.value = 8; press.attack.value = .004; press.release.value = .2; press.connect(ac.destination);
    this.out = this.gain(0, press); this.out.gain.setValueAtTime(0, t); this.out.gain.linearRampToValueAtTime(volume, t + .9); this.bus = this.gain(1, this.out);
    // the water and the headlands give things back
    const wait = ac.createDelay(1), dull = this.filter('lowpass', 900, .5, this.gain(.55, this.out)); wait.delayTime.value = .43; wait.connect(dull); dull.connect(this.gain(.4, wait)); this.echo = this.gain(1, wait);
    // wind: one long noise through two filters, the body of it below, the rush above; both swell in two slow beats that never meet twice the same way
    const n = this.noise = ac.createBuffer(2, ac.sampleRate * 5, ac.sampleRate); for (let c = 0; c < 2; c++) { const x = n.getChannelData(c); for (let i = 0; i < x.length; i++) x[i] = Math.random() * 2 - 1; } const s = ac.createBufferSource(); s.buffer = n; s.loop = true; s.start(t);
    this.deep = this.gain(.3, this.bus); this.hiss = this.gain(.02, this.bus); this.low = this.filter('lowpass', 320, .4, this.filter('highpass', 60, .7, this.deep)); this.mid = this.filter('bandpass', 700, .55, this.hiss); s.connect(this.low); s.connect(this.mid);
    for (const [hz, a, b] of [[.13, 90, .16], [.31, 60, .12]]) { const o = ac.createOscillator(); o.frequency.value = hz; o.connect(this.gain(a, this.low.frequency)); o.connect(this.gain(a * 2.4, this.mid.frequency)); o.connect(this.gain(b * .5, this.deep.gain)); o.connect(this.gain(b * .22, this.hiss.gain)); o.start(t); }
    this.bay = this.gain(0, this.bus); this.town = this.gain(0, this.bus);
  }
  /** Every frame. t: seconds of the flight, below zero before it begins; v: the camera's speed in m/s; high: metres over the ground; T: when it is over and one looks down the street. */
  fly(t: number, v: number, high: number, T: number) {
    const ac = this.ac; if (!ac || this.done) return; const now = ac.currentTime; if (now - this.last < .045 && now > this.last) return; this.last = now; const set = (p: AudioParam, x: number, tau = .14) => p.setTargetAtTime(x, now, tau), k = clamp(Math.log10(1 + v) / 2.85), near = clamp(1 - high / 130), still = ramp(T - 1, T + 1.2, t);
    set(this.deep.gain, (.16 + .54 * k * k) * (1 - .55 * still)); set(this.low.frequency, 240 + 420 * k); set(this.hiss.gain, .012 + (.085 + .2 * near) * k * k * k * (1 - .6 * still)); set(this.mid.frequency, 480 + 1250 * k + 500 * near * k);
    this.bed('bay', this.bay); this.bed('town', this.town); set(this.bay.gain, .8 * ramp(-1, 3, t) * (1 - .85 * ramp(8, 12, t)), .4); set(this.town.gain, .95 * ramp(7.5, 14, t), .4);
    while (this.next < CUES.length && t >= CUES[this.next][0]) { const [at, f] = CUES[this.next++]; if (t - at < 1.5) f(this, now + .02); }
  }
  private bed(n: Cut, to: GainNode) { const b = this.tape[n]; if (!b || this.beds.has(n)) return; this.beds.add(n); const s = this.ac!.createBufferSource(); s.buffer = b; s.loop = true; s.connect(to); s.start(); }
  private side(x: number, back = 0) { const p = this.ac!.createStereoPanner?.() ?? this.ac!.createGain(); if ('pan' in p) p.pan.value = x; p.connect(this.bus); if (back) p.connect(this.gain(back, this.echo)); return p; }
  /** A diaphone: three reeds a hair apart, with the growl that carries them over the water. */
  horn(at: number, s: number, notes: number[], loud: number, x: number, bright: number) {
    const ac = this.ac!, g = this.gain(0, this.side(x, .7)), f = this.filter('lowpass', bright, .6, g), body = this.filter('peaking', bright * .55, .8, f); body.gain.value = 8; const e = g.gain; e.setValueAtTime(0, at); e.linearRampToValueAtTime(loud, at + .14); e.setValueAtTime(loud, at + s - .24); e.linearRampToValueAtTime(0, at + s);
    for (const hz of notes) { const o = ac.createOscillator(), q = o.frequency; o.type = 'sawtooth'; q.setValueAtTime(hz * .94, at); q.linearRampToValueAtTime(hz, at + .13); q.setValueAtTime(hz, at + s - .27); q.linearRampToValueAtTime(hz * .96, at + s); o.connect(body); o.start(at); o.stop(at + s + .05); }
  }
  /** Something big goes by on one side. */
  pass(at: number, up: number, down: number, loud: number, from: number, to: number) {
    const ac = this.ac!, s = ac.createBufferSource(), p = this.side(from), g = this.gain(0, p), f = this.filter('bandpass', 260, .7, g), e = g.gain, q = f.frequency; s.buffer = this.noise; if ('pan' in p) { p.pan.setValueAtTime(from, at); p.pan.linearRampToValueAtTime(to, at + up + down * .5); }
    e.setValueAtTime(.0001, at); e.exponentialRampToValueAtTime(loud, at + up); e.exponentialRampToValueAtTime(.0001, at + up + down); q.setValueAtTime(260, at); q.exponentialRampToValueAtTime(1500, at + up); q.exponentialRampToValueAtTime(240, at + up + down); s.connect(f); s.start(at, 1); s.stop(at + up + down + .05);
  }
  /** A recording, once. */
  call(n: Cut, at: number, loud: number, x: number, rate = 1) { const b = this.tape[n]; if (!b) return; const s = this.ac!.createBufferSource(); s.buffer = b; s.playbackRate.value = rate; s.connect(this.gain(loud, this.side(x, .3))); s.start(at); }
  /** The gripman's bell, stroke by stroke. */
  bell(at: number, strokes: number[], loud: number, x: number) { const to = this.side(x, .25); for (const [i, d] of strokes.entries()) { const l = loud * (i % 2 ? .8 : 1); for (const [hz, a, s] of [[587, .8, 1.3], [592, .4, 1.2], [1236, 1, 1.1], [1875, .7, .7], [2610, .5, .5], [3480, .3, .3]]) { const o = this.ac!.createOscillator(), g = this.gain(0, to), t = at + d; o.frequency.value = hz; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(l * a, t + .002); g.gain.exponentialRampToValueAtTime(.0001, t + s); o.connect(g); o.start(t); o.stop(t + s + .02); } } }
  /** Holds its breath while the flight waits. */
  hush(yes: boolean) { const ac = this.ac; if (!ac || this.done) return; const g = this.out.gain, t = ac.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(yes ? 0 : this.loud, t, .08); if (!yes) void (ac as AudioContext).resume?.(); }
  /** Dies away; whoever rides hears the city. The context stays, it is the city's too. */
  stop(seconds: number) { if (this.done) return; this.done = true; this.tape = {}; const ac = this.ac; if (!ac) return; const g = this.out.gain, t = ac.currentTime, o = this.out; g.cancelScheduledValues(t); g.setTargetAtTime(0, t, seconds / 4); setTimeout(() => { o.disconnect(); this.ac = null; }, seconds * 1000 + 400); }
}
/** What happens when, in seconds of the flight: the towers are passed at 3.6, the Marina's shore at 6, Nob Hill at 11; from 15.5 on one looks down California Street, from 18.9 on one rides. */
const CUES: [number, (a: Air, t: number) => void][] = [
  [.5, (a, t) => a.horn(t, 2.5, [58.3, 116.5, 117.1], .12, .25, 1100)], [2.95, (a, t) => a.pass(t, .75, 1.3, .8, .25, .95)], [4.5, (a, t) => a.horn(t, 1.3, [174.6, 175.2], .085, -.45, 1300)], [5.5, (a, t) => a.call('gull1', t, 1.05, -.4)], [6.6, (a, t) => a.horn(t, 1.35, [138.6, 139.1], .055, .4, 900)], [7.2, (a, t) => a.call('gull2', t, 1.1, .5)],
  [8.9, (a, t) => a.call('gull3', t, .8, -.2, 1.04)], [11.2, (a, t) => a.pass(t, 1.5, 1.6, .4, -.5, .4)], [14.1, (a, t) => a.bell(t, [0, .21, .62, .83, 1.04], .12, -.35)], [16.3, (a, t) => a.horn(t, 2.3, [58.3, 116.5, 117.1], .035, .1, 700)], [17, (a, t) => a.call('gull4', t, .3, .55)]
];
