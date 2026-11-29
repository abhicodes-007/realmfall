import { dungeonAt, type Theme } from '../game/dungeon';
import { REALM_DEFS, type Zone } from '../game/geo';

export type Ambience = Theme | 'town' | 'meadow' | 'forest' | 'snow' | 'frontier';

export function ambienceAt(zone: Zone, x: number, z: number): Ambience {
  const dungeon = dungeonAt(x, z);
  if (dungeon) return dungeon.theme;
  if (zone.kind === 'frontier') return 'frontier';
  if (REALM_DEFS.some((realm) => realm.town === zone.name)) return 'town';
  return zone.realm === 1 ? 'forest' : zone.realm === 2 ? 'snow' : 'meadow';
}

// ---------------------------------------------------------------------------
// Layered synthesized soundscapes for each location. Every profile defines
// three layers — a wind bed, a harmonic drone, and a texture loop — that
// blend into something recognisable in a few seconds. All timing uses the
// AudioContext clock; nothing touches the DOM or requestAnimationFrame.
// ---------------------------------------------------------------------------

/** How a single oscillator voice drifts over time. */
interface DroneDef {
  freq: number;        // base frequency (Hz)
  detune: number;      // slow LFO cents range (±)
  wave: OscillatorType;
  gain: number;        // peak amplitude (small — many stack)
}

/** Parameters for the filtered‐noise wind bed. */
interface WindDef {
  cutoff: number;      // lowpass cutoff (Hz)
  Q: number;           // filter resonance
  gain: number;        // overall level
  lfoRate: number;     // cutoff modulation speed (Hz)
  lfoDepth: number;    // cutoff modulation depth (Hz)
  hiCut?: number;      // optional highpass to thin the bed
}

/** Short repeating pitched blips that give each scene its texture. */
interface ChimeDef {
  freq: number;
  interval: number;    // seconds between repetitions
  dur: number;
  gain: number;
  wave: OscillatorType;
  slide?: number;      // frequency multiplier at end (default 1)
}

interface Profile {
  wind: WindDef;
  drones: DroneDef[];
  chimes: ChimeDef[];
  /** master gain (0–1) applied after everything else */
  level: number;
}

// ----- per-location profiles ------------------------------------------------

const TOWN: Profile = {
  level: 0.55,
  wind: { cutoff: 700, Q: 0.3, gain: 0.03, lfoRate: 0.07, lfoDepth: 80, hiCut: 120 },
  drones: [
    // warm C-major pad: C3, E3, G3
    { freq: 130.81, detune: 6, wave: 'sine', gain: 0.028 },
    { freq: 164.81, detune: 8, wave: 'sine', gain: 0.022 },
    { freq: 196.00, detune: 5, wave: 'sine', gain: 0.020 },
    // airy octave shimmer
    { freq: 523.25, detune: 12, wave: 'sine', gain: 0.008 },
  ],
  chimes: [
    { freq: 784, interval: 4.7, dur: 1.2, gain: 0.012, wave: 'sine' },
    { freq: 659, interval: 6.3, dur: 1.0, gain: 0.010, wave: 'sine' },
    { freq: 1046, interval: 8.1, dur: 0.8, gain: 0.006, wave: 'sine' },
  ],
};

const MEADOW: Profile = {
  level: 0.5,
  wind: { cutoff: 1400, Q: 0.4, gain: 0.055, lfoRate: 0.13, lfoDepth: 300 },
  drones: [
    // open G-major: G3, B3, D4 — bright, pastoral
    { freq: 196.00, detune: 7, wave: 'sine', gain: 0.025 },
    { freq: 246.94, detune: 9, wave: 'sine', gain: 0.020 },
    { freq: 293.66, detune: 6, wave: 'sine', gain: 0.018 },
    // breathy fifth above
    { freq: 392.00, detune: 10, wave: 'triangle', gain: 0.009 },
  ],
  chimes: [
    // birdsong-like chirps
    { freq: 1800, interval: 3.2, dur: 0.08, gain: 0.015, wave: 'sine', slide: 1.5 },
    { freq: 2200, interval: 5.1, dur: 0.06, gain: 0.012, wave: 'sine', slide: 0.7 },
    { freq: 1400, interval: 7.7, dur: 0.10, gain: 0.010, wave: 'sine', slide: 1.3 },
    // gentle high bell
    { freq: 1046, interval: 9.3, dur: 1.5, gain: 0.006, wave: 'sine' },
  ],
};

const FOREST: Profile = {
  level: 0.55,
  wind: { cutoff: 900, Q: 0.6, gain: 0.07, lfoRate: 0.09, lfoDepth: 200, hiCut: 80 },
  drones: [
    // A-minor: A2, C3, E3 — mysterious, deep
    { freq: 110.00, detune: 8, wave: 'sine', gain: 0.030 },
    { freq: 130.81, detune: 10, wave: 'sine', gain: 0.022 },
    { freq: 164.81, detune: 6, wave: 'triangle', gain: 0.018 },
    // sub-bass presence
    { freq: 55.00, detune: 4, wave: 'sine', gain: 0.020 },
  ],
  chimes: [
    // creaking wood
    { freq: 180, interval: 6.5, dur: 0.5, gain: 0.018, wave: 'sawtooth', slide: 0.85 },
    // insect-like trill
    { freq: 3200, interval: 4.0, dur: 0.12, gain: 0.006, wave: 'sine' },
    // owl hoot (descending)
    { freq: 440, interval: 11.0, dur: 0.6, gain: 0.010, wave: 'sine', slide: 0.6 },
  ],
};

const SNOW: Profile = {
  level: 0.55,
  wind: { cutoff: 1800, Q: 0.7, gain: 0.12, lfoRate: 0.05, lfoDepth: 500 },
  drones: [
    // sparse fifths: D3 and A3 — cold, open, Nordic
    { freq: 146.83, detune: 5, wave: 'sine', gain: 0.025 },
    { freq: 220.00, detune: 7, wave: 'sine', gain: 0.020 },
    // high ice shimmer
    { freq: 880.00, detune: 15, wave: 'sine', gain: 0.006 },
    { freq: 1318.51, detune: 18, wave: 'sine', gain: 0.004 },
  ],
  chimes: [
    // icicle clinks
    { freq: 4000, interval: 7.3, dur: 0.04, gain: 0.010, wave: 'sine' },
    { freq: 3400, interval: 5.9, dur: 0.05, gain: 0.008, wave: 'sine' },
    // distant horn
    { freq: 147, interval: 14.0, dur: 2.0, gain: 0.012, wave: 'sawtooth', slide: 1.02 },
  ],
};

const FRONTIER: Profile = {
  level: 0.6,
  wind: { cutoff: 400, Q: 0.5, gain: 0.09, lfoRate: 0.11, lfoDepth: 100, hiCut: 50 },
  drones: [
    // low, tense: D2 power chord with a flattened fifth — brooding
    { freq: 73.42, detune: 4, wave: 'sawtooth', gain: 0.020 },
    { freq: 103.83, detune: 6, wave: 'sawtooth', gain: 0.014 },
    { freq: 110.00, detune: 5, wave: 'sine', gain: 0.018 },
    // distant brass swell
    { freq: 146.83, detune: 10, wave: 'sawtooth', gain: 0.008 },
  ],
  chimes: [
    // war drums (low thuds)
    { freq: 55, interval: 3.5, dur: 0.3, gain: 0.030, wave: 'sine', slide: 0.5 },
    { freq: 50, interval: 3.5, dur: 0.2, gain: 0.020, wave: 'sine', slide: 0.4 },
    // banner snapping
    { freq: 2800, interval: 2.1, dur: 0.03, gain: 0.008, wave: 'sawtooth' },
  ],
};

const CRYPT: Profile = {
  level: 0.55,
  wind: { cutoff: 250, Q: 0.8, gain: 0.06, lfoRate: 0.04, lfoDepth: 60 },
  drones: [
    // tritone horror: E2, Bb2 — deeply unsettling
    { freq: 82.41, detune: 3, wave: 'sine', gain: 0.028 },
    { freq: 116.54, detune: 5, wave: 'sine', gain: 0.022 },
    // ghost tone
    { freq: 55.00, detune: 2, wave: 'triangle', gain: 0.020 },
    // dissonant whisper
    { freq: 233.08, detune: 20, wave: 'sine', gain: 0.006 },
  ],
  chimes: [
    // dripping water
    { freq: 2400, interval: 2.3, dur: 0.02, gain: 0.014, wave: 'sine', slide: 0.3 },
    { freq: 3100, interval: 3.7, dur: 0.015, gain: 0.010, wave: 'sine', slide: 0.25 },
    // bone rattle
    { freq: 300, interval: 8.0, dur: 0.08, gain: 0.015, wave: 'square', slide: 0.5 },
    // distant moan
    { freq: 165, interval: 12.0, dur: 1.5, gain: 0.008, wave: 'sawtooth', slide: 0.9 },
  ],
};

const GROVE: Profile = {
  level: 0.55,
  wind: { cutoff: 1200, Q: 0.5, gain: 0.08, lfoRate: 0.15, lfoDepth: 350 },
  drones: [
    // Dorian flavour: D3, F3, A3 — earthy, fey
    { freq: 146.83, detune: 8, wave: 'sine', gain: 0.025 },
    { freq: 174.61, detune: 10, wave: 'triangle', gain: 0.020 },
    { freq: 220.00, detune: 7, wave: 'sine', gain: 0.018 },
    // root-crawl sub
    { freq: 73.42, detune: 4, wave: 'sine', gain: 0.015 },
  ],
  chimes: [
    // creaking roots
    { freq: 120, interval: 4.5, dur: 0.6, gain: 0.016, wave: 'sawtooth', slide: 0.7 },
    // spore pops
    { freq: 1600, interval: 2.8, dur: 0.03, gain: 0.012, wave: 'sine' },
    // fey whistle
    { freq: 880, interval: 9.5, dur: 0.8, gain: 0.008, wave: 'sine', slide: 1.4 },
  ],
};

const ICE: Profile = {
  level: 0.55,
  wind: { cutoff: 3000, Q: 1.0, gain: 0.06, lfoRate: 0.03, lfoDepth: 800 },
  drones: [
    // crystalline fifths: E4, B4 — bright and alien
    { freq: 329.63, detune: 12, wave: 'sine', gain: 0.015 },
    { freq: 493.88, detune: 15, wave: 'sine', gain: 0.012 },
    // sub rumble
    { freq: 65.41, detune: 3, wave: 'sine', gain: 0.022 },
    // icy harmonic
    { freq: 987.77, detune: 20, wave: 'sine', gain: 0.005 },
  ],
  chimes: [
    // ice cracks
    { freq: 5000, interval: 5.5, dur: 0.01, gain: 0.018, wave: 'square' },
    { freq: 4200, interval: 8.2, dur: 0.015, gain: 0.014, wave: 'square' },
    // glacial groan
    { freq: 80, interval: 10.0, dur: 1.2, gain: 0.015, wave: 'sawtooth', slide: 0.85 },
    // crystal ring
    { freq: 2637, interval: 13.0, dur: 2.0, gain: 0.006, wave: 'sine' },
  ],
};

const CINDER: Profile = {
  level: 0.6,
  wind: { cutoff: 200, Q: 0.6, gain: 0.10, lfoRate: 0.18, lfoDepth: 50, hiCut: 30 },
  drones: [
    // volcanic: Ab1 and Eb2 — heavy, molten
    { freq: 51.91, detune: 3, wave: 'sawtooth', gain: 0.025 },
    { freq: 77.78, detune: 5, wave: 'sawtooth', gain: 0.020 },
    // heat shimmer
    { freq: 103.83, detune: 8, wave: 'triangle', gain: 0.015 },
    // infernal overtone
    { freq: 155.56, detune: 15, wave: 'sine', gain: 0.008 },
  ],
  chimes: [
    // lava bubbles
    { freq: 90, interval: 1.8, dur: 0.15, gain: 0.022, wave: 'sine', slide: 0.3 },
    { freq: 70, interval: 2.6, dur: 0.20, gain: 0.018, wave: 'sine', slide: 0.25 },
    // ember crackle
    { freq: 3500, interval: 1.2, dur: 0.01, gain: 0.010, wave: 'square' },
    // forge clang
    { freq: 220, interval: 7.0, dur: 0.4, gain: 0.014, wave: 'triangle', slide: 0.5 },
  ],
};

const profiles: Record<Ambience, Profile> = {
  town: TOWN,
  meadow: MEADOW,
  forest: FOREST,
  snow: SNOW,
  frontier: FRONTIER,
  crypt: CRYPT,
  grove: GROVE,
  ice: ICE,
  cinder: CINDER,
};

// Make sure tests (and anything else) can still inspect what locations exist.
export { profiles as ambienceProfiles };

// ---------------------------------------------------------------------------
// Playback engine — builds and crossfades the three layers per location.
// ---------------------------------------------------------------------------

interface Voice {
  started: number;
  gain: GainNode;
  sources: AudioScheduledSourceNode[];
  nodes: AudioNode[];
}

/** Owns looping sources; transitions use the audio clock, not frame/timer timing. */
export class AmbientAudio {
  private current: Ambience | null = null;
  private voice: Voice | null = null;
  private wind: AudioBuffer | null = null;

  constructor(private context: AudioContext, private output: AudioNode) {}

  set(location: Ambience | null) {
    if (location === this.current) return;
    this.current = location;
    const c = this.context, now = c.currentTime;
    if (this.voice) {
      const old = this.voice;
      // Hold the current fade-in level, including during rapid travel. Avoid
      // cancelAndHoldAtTime, which is missing in some desktop browsers.
      old.gain.gain.cancelScheduledValues(now);
      old.gain.gain.setValueAtTime(Math.min(1, (now - old.started) / 2.5), now);
      old.gain.gain.linearRampToValueAtTime(0, now + 2.5);
      // onended also runs if the tab's JS timers are throttled. Disconnect every
      // node, including the modulation oscillators, after the fade completes.
      old.sources[0].onended = () => old.nodes.forEach((node) => node.disconnect());
      old.sources.forEach((source) => source.stop(now + 2.6));
      this.voice = null;
    }
    if (!location) return;
    const profile = profiles[location];
    const gain = c.createGain();
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(profile.level, now + 2.5);
    gain.connect(this.output);
    const sources: AudioScheduledSourceNode[] = [];
    const nodes: AudioNode[] = [gain];

    // --- Wind bed --------------------------------------------------------
    if (!this.wind) {
      // Reuse one noise buffer. Taper the join to avoid a repeating click.
      const len = c.sampleRate * 10;
      this.wind = c.createBuffer(1, len, c.sampleRate);
      const data = this.wind.getChannelData(0);
      for (let i = 0; i < len; i++) {
        const edge = Math.min(1, i / 2000, (len - 1 - i) / 2000);
        data[i] = (Math.random() * 2 - 1) * edge;
      }
    }
    const w = profile.wind;
    const windSrc = c.createBufferSource();
    windSrc.buffer = this.wind;
    windSrc.loop = true;
    const lp = c.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = w.cutoff;
    lp.Q.value = w.Q;
    // Modulate the cutoff for movement
    const lfo = c.createOscillator();
    lfo.type = 'sine';
    lfo.frequency.value = w.lfoRate;
    const lfoGain = c.createGain();
    lfoGain.gain.value = w.lfoDepth;
    lfo.connect(lfoGain).connect(lp.frequency);
    sources.push(lfo);
    nodes.push(lfo, lfoGain);

    let windChain: AudioNode = windSrc;
    // Optional highpass to thin the bed (towns, frontier, cinder)
    if (w.hiCut) {
      const hp = c.createBiquadFilter();
      hp.type = 'highpass';
      hp.frequency.value = w.hiCut;
      hp.Q.value = 0.5;
      windSrc.connect(hp);
      windChain = hp;
      nodes.push(hp);
    }
    const windGain = c.createGain();
    windGain.gain.value = w.gain;
    windChain.connect(lp).connect(windGain).connect(gain);
    sources.push(windSrc);
    nodes.push(windSrc, lp, windGain);

    // --- Harmonic drones -------------------------------------------------
    for (const d of profile.drones) {
      const osc = c.createOscillator();
      osc.type = d.wave;
      osc.frequency.value = d.freq;
      // Slow detune LFO for organic movement
      const dLfo = c.createOscillator();
      dLfo.type = 'sine';
      // Each drone drifts at a slightly different rate so they don't beat together.
      dLfo.frequency.value = 0.03 + d.detune * 0.004;
      const dLfoGain = c.createGain();
      dLfoGain.gain.value = d.detune;
      dLfo.connect(dLfoGain).connect(osc.detune);
      sources.push(dLfo);
      nodes.push(dLfo, dLfoGain);

      // Soft shaping: a gentle lowpass on sawtooth/triangle to avoid harshness
      let chain: AudioNode = osc;
      if (d.wave === 'sawtooth' || d.wave === 'square') {
        const shape = c.createBiquadFilter();
        shape.type = 'lowpass';
        shape.frequency.value = d.freq * 3;
        shape.Q.value = 0.5;
        osc.connect(shape);
        chain = shape;
        nodes.push(shape);
      }
      const dGain = c.createGain();
      dGain.gain.value = d.gain;
      chain.connect(dGain).connect(gain);
      sources.push(osc);
      nodes.push(osc, dGain);
    }

    // --- Chime / texture layer -------------------------------------------
    // Each chime is a looping oscillator gated by a gain node whose value
    // is modulated by a very slow square-ish wave (via a periodic wave that
    // approximates a soft on/off). We shape the envelope with a custom
    // PeriodicWave so the chime fades in and out naturally within its period.
    for (const ch of profile.chimes) {
      const osc = c.createOscillator();
      osc.type = ch.wave;
      osc.frequency.value = ch.freq;
      if (ch.slide && ch.slide !== 1) {
        // Slide the frequency back and forth over each interval
        const target = ch.freq * ch.slide;
        // Use a triangle LFO routed to frequency for organic pitch movement
        const slideLfo = c.createOscillator();
        slideLfo.type = 'triangle';
        slideLfo.frequency.value = 1 / ch.interval;
        const slideGain = c.createGain();
        slideGain.gain.value = (target - ch.freq) * 0.5;
        slideLfo.connect(slideGain).connect(osc.frequency);
        sources.push(slideLfo);
        nodes.push(slideLfo, slideGain);
      }
      // Softening filter for non-sine chimes
      let chain: AudioNode = osc;
      if (ch.wave !== 'sine') {
        const f = c.createBiquadFilter();
        f.type = 'lowpass';
        f.frequency.value = Math.min(ch.freq * 4, 8000);
        f.Q.value = 0.3;
        osc.connect(f);
        chain = f;
        nodes.push(f);
      }
      // Amplitude envelope: a triangle LFO gates the chime on and off.
      // The duty is set by clipping with the gain range.
      const duty = ch.dur / ch.interval;        // fraction of time the chime is "on"
      const envOsc = c.createOscillator();
      envOsc.type = 'sine';
      envOsc.frequency.value = 1 / ch.interval;
      // Bias + scale so only the top (duty) fraction of the sine peeks above 0.
      // sin ranges -1..1; we want output 0 when sin < threshold, rising to `ch.gain`
      // at sin = 1. threshold = 1 - 2*duty (clamped).
      const bias = c.createGain();
      bias.gain.value = 0;
      // We'll use a waveshaper to soft-clip the sine into a gate.
      const shaper = c.createWaveShaper();
      const n = 256;
      const curve = new Float32Array(n);
      for (let i = 0; i < n; i++) {
        const x = (i / (n - 1)) * 2 - 1; // -1..1
        // soft gate: ramp from 0 to 1 over the top `duty` fraction of the sine
        const threshold = 1 - 2 * Math.min(duty, 0.5);
        curve[i] = x > threshold ? Math.min(1, (x - threshold) / (Math.max(0.1, 1 - threshold))) : 0;
      }
      shaper.curve = curve;
      envOsc.connect(shaper);
      const envGain = c.createGain();
      envGain.gain.value = ch.gain;
      chain.connect(envGain);
      // The shaper output (0..1) modulates the envGain's gain.
      // We need a constant signal * shaper to gate the audio.
      // Simpler approach: use the shaper output as a multiplier node.
      const gateGain = c.createGain();
      gateGain.gain.value = 0; // controlled by shaper
      shaper.connect(gateGain.gain);
      envGain.connect(gateGain).connect(gain);
      sources.push(envOsc);
      nodes.push(envOsc, shaper, envGain, gateGain);
      sources.push(osc);
      nodes.push(osc);
    }

    sources.forEach((source) => source.start(now));
    this.voice = { started: now, gain, sources, nodes };
  }
}
