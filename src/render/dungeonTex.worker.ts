/** Bakes dungeon textures off the main thread: each request answers with its pixels. */
import { bakeTex, type TexPart } from './dungeonTexGen';
import type { Theme } from '../game/dungeon';

self.onmessage = (e: MessageEvent<{ id: number; theme: Theme; part: TexPart }>) => {
  const { id, theme, part } = e.data;
  const t = bakeTex(theme, part);
  const transfer = [t.map.buffer, t.normal.buffer, ...(t.emissive ? [t.emissive.buffer] : [])];
  (self as unknown as Worker).postMessage({ id, ...t }, transfer as ArrayBuffer[]);
};
