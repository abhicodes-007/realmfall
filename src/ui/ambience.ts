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

// Original synthesized soundscapes: wind/rustle underneath soft, slowly moving
// harmonics. Frequencies, filter colour and pulse speed give each place its voice.
const profiles: Record<Ambience, { wind: number; level: number; notes: number[]; pulse: number }> = {
  town: { wind: 500, level: 0.025, notes: [196, 246.94, 293.66], pulse: 0.13 },
  meadow: { wind: 1100, level: 0.065, notes: [392, 587.33], pulse: 0.19 },
  forest: { wind: 1900, level: 0.08, notes: [293.66, 440], pulse: 0.27 },
  snow: { wind: 650, level: 0.13, notes: [146.83, 220], pulse: 0.09 },
  frontier: { wind: 300, level: 0.11, notes: [73.42, 110], pulse: 0.16 },
  crypt: { wind: 160, level: 0.09, notes: [55, 58.27, 82.41], pulse: 0.07 },
  grove: { wind: 1400, level: 0.1, notes: [174.61, 261.63], pulse: 0.31 },
  ice: { wind: 850, level: 0.1, notes: [523.25, 783.99], pulse: 0.11 },
  cinder: { wind: 90, level: 0.2, notes: [41.2, 61.74], pulse: 0.43 },
};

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
      old.gain.gain.setValueAtTime(Math.min(1, (now - old.started) / 1.5), now);
      old.gain.gain.linearRampToValueAtTime(0, now + 1.5);
      // onended also runs if the tab's JS timers are throttled. Disconnect every
      // node, including the modulation oscillator, after the fade completes.
      old.sources[0].onended = () => old.nodes.forEach((node) => node.disconnect());
      old.sources.forEach((source) => source.stop(now + 1.6));
      this.voice = null;
    }
    if (!location) return;
    const profile = profiles[location];
    const gain = c.createGain();
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(1, now + 1.5);
    gain.connect(this.output);
    const sources: AudioScheduledSourceNode[] = [];
    const nodes: AudioNode[] = [gain];
    const bed = c.createGain();
    bed.gain.value = 0.7;
    bed.connect(gain);
    const pulse = c.createOscillator(), depth = c.createGain();
    pulse.frequency.value = profile.pulse;
    depth.gain.value = 0.25;
    pulse.connect(depth).connect(bed.gain);
    sources.push(pulse);
    nodes.push(bed, pulse, depth);

    if (!this.wind) {
      // Reuse one quiet noise loop. Taper the join to avoid a repeating click.
      this.wind = c.createBuffer(1, c.sampleRate * 8, c.sampleRate);
      const data = this.wind.getChannelData(0);
      for (let i = 0; i < data.length; i++) {
        const edge = Math.min(1, i / 1000, (data.length - 1 - i) / 1000);
        data[i] = (Math.random() * 2 - 1) * edge;
      }
    }
    const wind = c.createBufferSource(), filter = c.createBiquadFilter(), windGain = c.createGain();
    wind.buffer = this.wind;
    wind.loop = true;
    filter.type = 'lowpass';
    filter.frequency.value = profile.wind;
    filter.Q.value = 0.5;
    windGain.gain.value = profile.level;
    wind.connect(filter).connect(windGain).connect(bed);
    sources.push(wind);
    nodes.push(wind, filter, windGain);
    for (const frequency of profile.notes) {
      const note = c.createOscillator(), volume = c.createGain();
      note.frequency.value = frequency;
      volume.gain.value = 0.018 / profile.notes.length;
      note.connect(volume).connect(bed);
      sources.push(note);
      nodes.push(note, volume);
    }
    sources.forEach((source) => source.start(now));
    this.voice = { started: now, gain, sources, nodes };
  }
}
