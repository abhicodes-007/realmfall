import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 640, height: 480 } });

// Sculpted creatures that don't live by the starting town: each is brought to the hero.
for (const [id, name] of [['bear', 'moss bear'], ['rat', 'river rat']] as const) test(`a ${name} swaps to its model, moves, bites and falls`, async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/?autostart&class=warden&level=12');
  await page.waitForFunction(() => (window as any).game?.world.player);
  const mob = await page.evaluate(async (id) => {
    const data: string = '/src/game/data.ts'; // served by Vite, not resolved by TypeScript
    const { MOB_BY_ID } = await import(data);
    const { world } = (window as any).game;
    const p = world.player;
    const e = world.makeMob({ ...MOB_BY_ID[id], aggro: 0, flees: false }, 12, p.x + 4, p.z);
    world.add(e);
    return e.id;
  }, id);
  await page.waitForFunction(id => (window as any).game.renderer.views.get(id)?.rig.body.getObjectByName('Jaw'), mob, { timeout: 90_000 });

  const poses = await page.evaluate(([id, tint]) => {
    const { world, renderer } = (window as any).game;
    const bear = world.get(id); // the creature under test
    const body = renderer.views.get(id).rig.body;
    const coat = (() => { let found = ''; body.traverse((o: any) => { if (o.isMesh && o.material?.name === tint) found = o.material.color.getHexString(); }); return found; })();
    const leg = body.getObjectByName('ForeNear0'), spine = body.getObjectByName('Body'), neck = body.getObjectByName('Neck');
    const planted = leg.quaternion.clone();
    bear.x += 0.3;
    renderer.render(0.16);
    const legTurn = leg.quaternion.angleTo(planted);

    renderer.render(0.5);
    const level = neck.quaternion.clone();
    world.swing(bear, world.player, false);
    renderer.handle(world.events.splice(0));
    renderer.render(0.3);
    const swipeTurn = neck.quaternion.angleTo(level);

    const standing = spine.quaternion.clone();
    world.kill(bear, world.player);
    renderer.render(0.9);
    const fallen = spine.quaternion.clone();
    renderer.render(0.2);
    return { coat, legTurn, swipeTurn, fallTurn: fallen.angleTo(standing), restTurn: spine.quaternion.angleTo(fallen) };
  }, [mob, id === 'bear' ? 'Moss' : 'Belly'] as const);
  expect(poses.coat).not.toBe(''); // the second material is dyed with the creature's second colour
  expect(poses.legTurn).toBeGreaterThan(0.03);
  expect(poses.swipeTurn).toBeGreaterThan(0.1);
  expect(poses.fallTurn).toBeGreaterThan(1);
  expect(poses.restTurn).toBeLessThan(0.01);
  expect(errors).toEqual([]);
});
