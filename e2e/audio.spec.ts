import { test, expect } from '@playwright/test';

test('ambience unlocks, follows travel, mutes and releases looping sources', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.addInitScript(() => {
    const loops: AudioBufferSourceNode[] = [];
    const gains: GainNode[] = [];
    const contexts: AudioContext[] = [];
    const NativeContext = window.AudioContext;
    window.AudioContext = class extends NativeContext {
      constructor() { super(); contexts.push(this); }
      createBufferSource() {
        const source = super.createBufferSource();
        loops.push(source);
        source.addEventListener('ended', () => loops.splice(loops.indexOf(source), 1));
        return source;
      }
      createGain() { const gain = super.createGain(); gains.push(gain); return gain; }
    };
    (window as any).audioProbe = {
      loops, gains, contexts,
      count: () => loops.filter((source) => source.loop).length,
    };
  });
  await page.goto('/?autostart');
  await page.waitForFunction(() => (window as any).game, null, { timeout: 90_000 });
  expect(await page.evaluate(() => (window as any).audioProbe.contexts.length)).toBe(0);
  await page.keyboard.press('Shift');
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(1);
  expect(await page.evaluate(() => (window as any).audioProbe.contexts[0].state)).toBe('running');

  // Keep a reference to the town loop: travel must replace it, and subsequent
  // frames in the same dungeon must not keep allocating new loops.
  await page.evaluate(() => {
    const probe = (window as any).audioProbe;
    probe.town = probe.loops.find((source: AudioBufferSourceNode) => source.loop);
    const p = (window as any).game.world.player;
    p.x = 2600; p.z = 0;
  });
  await expect.poll(() => page.evaluate(() => {
    const probe = (window as any).audioProbe;
    return probe.count() === 1 && !probe.loops.includes(probe.town);
  })).toBe(true);
  await page.evaluate(() => {
    const probe = (window as any).audioProbe;
    probe.dungeon = probe.loops.find((source: AudioBufferSourceNode) => source.loop);
  });
  await page.keyboard.press('Escape');
  await page.locator('[data-s="muted"]').check();
  expect(await page.evaluate(() => (window as any).audioProbe.gains[0].gain.value)).toBe(0);
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(0);
  await page.locator('[data-s="muted"]').uncheck();
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(1);

  // Exercise the visibility event without relying on headless tab focus behavior.
  await page.evaluate(() => {
    Object.defineProperty(document, 'hidden', { configurable: true, value: true });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  expect(await page.evaluate(() => (window as any).audioProbe.gains[0].gain.value)).toBe(0);
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(0);
  await page.evaluate(() => {
    Object.defineProperty(document, 'hidden', { configurable: true, value: false });
    document.dispatchEvent(new Event('visibilitychange'));
  });
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(1);
  await page.evaluate(() => (window as any).game.quit());
  await expect.poll(() => page.evaluate(() => (window as any).audioProbe.count())).toBe(0);
  expect(errors).toEqual([]);
});
