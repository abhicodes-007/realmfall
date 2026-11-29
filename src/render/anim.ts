import type * as THREE from 'three';

/**
 * Moves each clip's keys so it starts at time 0. Blender keys our clips from frame 1, which
 * exports as 1/24 s; three.js would hold the first pose for that long, so every loop hitched for
 * a frame at the wrap and every one-shot started a frame late.
 */
export function fromZero(clips: THREE.AnimationClip[]) {
  for (const clip of clips) {
    const start = Math.min(...clip.tracks.map((t) => t.times[0] ?? 0));
    if (start > 0) {
      for (const t of clip.tracks) {
        // glTF tracks often share one times array; give each its own before moving it
        t.times = t.times.slice();
        t.shift(-start);
      }
    }
    clip.resetDuration();
  }
  return clips;
}
