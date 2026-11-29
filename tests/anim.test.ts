import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { fromZero } from '../src/render/anim';

describe('animation clips', () => {
  it('start at time 0, so a loop doesn’t hold its first pose for a frame', () => {
    const f = 1 / 24;
    const clip = new THREE.AnimationClip('Idle', -1, [
      new THREE.NumberKeyframeTrack('Chest.rotation[x]', [f, 13 * f, 49 * f], [0, 1, 0]),
      new THREE.NumberKeyframeTrack('Neck.rotation[x]', [f, 49 * f], [0, 0]),
    ]);
    expect(clip.duration).toBeCloseTo(49 * f);
    fromZero([clip]);
    expect(clip.tracks.map((t) => t.times[0])).toEqual([0, 0]);
    expect(clip.duration).toBeCloseTo(48 * f);
    expect(clip.tracks[0].times[1]).toBeCloseTo(12 * f);
  });

  it('moves tracks that share one times array only once each', () => {
    const f = 1 / 24, times = new Float32Array([f, 9 * f]);
    const clip = new THREE.AnimationClip('Bite', -1, [
      new THREE.NumberKeyframeTrack('Jaw.rotation[x]', times, [0, 1]),
      new THREE.NumberKeyframeTrack('Neck.rotation[x]', times, [0, 1]),
      new THREE.NumberKeyframeTrack('Head.rotation[x]', times, [0, 1]),
    ]);
    clip.tracks.forEach((t) => { t.times = times; }); // as GLTFLoader leaves them
    fromZero([clip]);
    for (const t of clip.tracks) expect([...t.times].map((x) => +x.toFixed(4))).toEqual([0, +(8 * f).toFixed(4)]);
  });
});
