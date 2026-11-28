import { test, expect } from '@playwright/test';

test.use({ viewport: { width: 800, height: 600 } });

test('Space faces the target and stops auto-run, J jumps, Num Lock auto-runs', async ({ page }) => {
  await page.goto('/?autostart&class=wizard');
  await page.waitForFunction(() => (window as any).game?.world.player);
  const turned = await page.evaluate(() => {
    const { world: w } = (window as any).game;
    const p = w.player;
    const t = w.list.find((e: any) => e.kind === 'npc' && e.realm === p.realm);
    p.target = t.id;
    p.facing = Math.atan2(t.z - p.z, t.x - p.x) + Math.PI;
    return t.id;
  });
  expect(turned).toBeTruthy();
  await page.keyboard.press('NumLock');
  await expect.poll(() => page.evaluate(() => (window as any).game.controls.autorun)).toBe(true);
  await page.keyboard.press('Space');
  const r = await page.evaluate(() => {
    const { world: w, controls } = (window as any).game;
    const p = w.player, t = w.get(p.target);
    let d = Math.atan2(t.z - p.z, t.x - p.x) - p.facing;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    return { off: Math.abs(d), autorun: controls.autorun };
  });
  expect(r.autorun).toBe(false);
  expect(r.off).toBeLessThan(0.3);
  await page.keyboard.down('KeyJ');
  await expect.poll(() => page.evaluate(() => (window as any).game.world.player.vy), { timeout: 10_000 }).toBeGreaterThan(0);
  await page.keyboard.up('KeyJ');
});
