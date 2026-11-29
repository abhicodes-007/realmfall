import { expect, test } from '@playwright/test';

test('the creation screen shows the hero you are choosing', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/');
  await page.waitForFunction(() => (window as any).game, null, { timeout: 90_000 });
  const drawn = () => page.evaluate(() => (window as any).game.title.preview?.drawn);
  const preview = () => page.evaluate(() => {
    const p = (window as any).game.title.preview;
    return { drawn: p.drawn, height: p.rig.height, race: p.e.race, cls: p.e.cls };
  });
  await expect(page.locator('.preview canvas')).toBeVisible();
  await expect.poll(drawn, { timeout: 60_000 }).toBe('warden');
  await expect(page.locator('.preview-cap')).toHaveText('Valmoran Warden');
  const plain = await preview();
  await page.screenshot({ path: 'test-results/preview-warden.png' });

  await page.locator('.race[data-race="ironborn"]').click();
  await expect(page.locator('.preview-cap')).toHaveText('Ironborn Warden');
  const big = await preview();
  expect(big.race).toBe('ironborn');
  expect(big.height).toBeGreaterThan(plain.height * 1.1);

  await page.locator('.realm[data-r="2"]').click();
  await page.locator('.race[data-race="troll"]').click();
  await page.locator('.cls[data-c="huskarl"]').click();
  await expect.poll(drawn, { timeout: 60_000 }).toBe('huskarl');
  await expect(page.locator('.preview-cap')).toHaveText('Troll Huskarl');
  // the troll's tusks are on the preview's head, as they will be in game
  expect(await page.evaluate(() => (window as any).game.title.preview.rig.body.getObjectByName('Head').children.filter((c: any) => c.name === 'Tusk').length)).toBe(2);
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'test-results/preview-troll.png' });

  // The hero enters with the face the preview showed.
  await page.locator('#title input').fill('Grunhild');
  const face = await page.evaluate(() => (window as any).game.title.preview.rig.body.getObjectByName('Head').children.find((c: any) => c.name === 'Brow')?.material.color.getHexString());
  await page.locator('[data-go]').click();
  await page.waitForFunction(() => {
    const g = (window as any).game;
    return g.world.player && g.renderer.views.get(g.world.player.id)?.rig.body.getObjectByName('Hips');
  }, null, { timeout: 90_000 });
  const ingame = await page.evaluate(() => {
    const g = (window as any).game;
    return g.renderer.views.get(g.world.player.id).rig.body.getObjectByName('Head').children.find((c: any) => c.name === 'Brow')?.material.color.getHexString();
  });
  expect(ingame).toBe(face);
  expect(errors).toEqual([]);
});
