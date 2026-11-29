import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 640, height: 480 } });

test('the Warden swaps to its own model, wears its gear and animates', async ({ page }) => {
  // Hold the model so the hero is first drawn from blocks, then swapped.
  let deliver!: () => void;
  const held = new Promise<void>(resolve => { deliver = resolve; });
  await page.route('**/*warden*.glb', async route => {
    await held;
    await route.continue();
  });
  try {
    await page.goto('/?autostart&class=warden');
    await page.waitForFunction(() => (window as any).game?.world.player);
    await page.waitForFunction(() => { const g = (window as any).game; return g.renderer.views.has(g.world.player.id); });
    expect(await page.evaluate(() => { const g = (window as any).game; return g.renderer.views.get(g.world.player.id).rig.legs.length; })).toBe(2);
    deliver();
    await page.waitForFunction(() => { const g = (window as any).game; return g.renderer.views.get(g.world.player.id)?.rig.body.getObjectByName('Sallet'); });

    const result = await page.evaluate(() => {
      const { world, renderer } = (window as any).game;
      const p = world.player;
      const rig = renderer.views.get(p.id).rig;
      const body = rig.body;
      const shown = (name: string) => { const o = body.getObjectByName(name); let v = !!o; o?.traverse((c: any) => { if (c.isMesh) v = v && c.visible; }); return v; };
      const gear = { sword: shown('Sword'), shield: shown('Shield'), helmet: shown('Sallet'), tabard: shown('Tabard') };
      const arm = body.getObjectByName('UpperArm_R'), hips = body.getObjectByName('Hips');
      renderer.render(0.5);
      const rest = arm.quaternion.clone();
      rig.swingT = 0;
      renderer.render(0.05); renderer.render(0.05); renderer.render(0.05);
      const swing = arm.quaternion.angleTo(rest);
      renderer.render(1);
      rig.casting = 'test';
      renderer.render(0.3); renderer.render(0.3);
      const cast = arm.quaternion.angleTo(rest);
      rig.casting = null;
      const standing = hips.quaternion.clone();
      p.dead = true;
      renderer.render(0.4); renderer.render(0.5);
      const fall = hips.quaternion.angleTo(standing);
      p.dead = false;
      renderer.render(0.05); renderer.render(0.3);
      return { gear, swing, cast, fall, up: hips.quaternion.angleTo(standing) };
    });
    expect(result.gear).toEqual({ sword: true, shield: true, helmet: true, tabard: true });
    expect(result.swing).toBeGreaterThan(0.8);
    expect(result.cast).toBeGreaterThan(0.6);
    expect(result.fall).toBeGreaterThan(1.2);
    expect(result.up).toBeLessThan(0.3);

    await page.evaluate(() => {
      const { world, quit, start } = (window as any).game;
      quit();
      start(world.constructor.newChar('Next', 2, 'hunter', 7));
    });
    await page.waitForFunction(() => {
      const g = (window as any).game;
      const body = g.renderer.views.get(g.world.player.id)?.rig.body;
      return body?.getObjectByName('Bow')?.visible && !body.getObjectByName('Sallet');
    });
  } finally {
    deliver();
  }
});
