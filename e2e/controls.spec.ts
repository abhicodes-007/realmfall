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

test('underground the camera stays close and level, and the outdoor view comes back on leaving', async ({ page }) => {
  await page.goto('/?autostart&class=warden&level=15');
  await page.waitForFunction(() => (window as any).game?.world.player);
  const cam = () => page.evaluate(() => { const c = (window as any).game.controls; return { d: c.distance, p: c.pitch }; });
  await page.evaluate(() => { const c = (window as any).game.controls; c.distance = 34; c.pitch = 1.3; });
  expect(await page.evaluate(() => (window as any).game.world.enterDungeon('barrowdeep'))).toBeNull();
  await expect.poll(async () => (await cam()).d).toBeLessThanOrEqual(17);
  expect((await cam()).p).toBeLessThanOrEqual(0.95);
  // zooming out further stops at the limit
  await page.mouse.move(400, 300);
  for (let i = 0; i < 6; i++) await page.mouse.wheel(0, 200);
  await expect.poll(async () => (await cam()).d).toBeLessThanOrEqual(17);
  expect(await page.evaluate(() => { const w = (window as any).game.world; w.player.lastCombat = -99; return w.leaveDungeon(); })).toBeNull();
  // The outdoor distance comes back on the next drawn frame. Software WebGL can take a while to draw one.
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve(undefined)))));
  await expect.poll(async () => (await cam()).d, { timeout: 20_000 }).toBe(34);
  expect((await cam()).p).toBeCloseTo(1.3);
});

test('a dungeon starts dark beyond the first rooms and opens up as the hero sees into it', async ({ page }) => {
  await page.goto('/?autostart&class=warden&level=15');
  await page.waitForFunction(() => (window as any).game?.world.player);
  expect(await page.evaluate(() => (window as any).game.world.enterDungeon('barrowdeep'))).toBeNull();
  await page.waitForFunction(() => (window as any).game.renderer.explored);
  const boss = () => page.evaluate(() => {
    const { world: w, renderer: r } = (window as any).game;
    const b = w.list.find((e: any) => e.rank === 'boss');
    return { covered: r.dungeons.covered(b.x, b.z), seen: r.explored.seen.filter(Boolean).length, rooms: r.explored.seen.length, x: b.x, z: b.z };
  });
  const start = await boss();
  expect(start.covered).toBe(true);
  expect(start.seen).toBeLessThan(start.rooms / 2);
  await page.evaluate(({ x, z }) => { const p = (window as any).game.world.player; p.x = x - 12; p.z = z; }, start);
  await expect.poll(async () => (await boss()).covered).toBe(false);
});
