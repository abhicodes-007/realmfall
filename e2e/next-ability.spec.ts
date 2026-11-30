import { expect, test } from '@playwright/test';

test('each specialization line names the next ability it will unlock', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('/?autostart&class=warden&realm=0&level=1&seed=7');
  await page.waitForFunction(() => (window as any).game?.world?.player);
  const before = await page.evaluate(() => {
    const c = (window as any).game.world.char;
    return { specs: JSON.stringify(c.specs), hotbar: JSON.stringify(c.hotbar) };
  });

  await page.keyboard.press('k');
  const blades = page.locator('.line').filter({ hasText: 'Blades' }).first();
  await expect(blades.locator('.next')).toHaveText('Next: Backhand at 4');
  await blades.locator('.next').hover();
  await expect(blades.locator('.nextdetail')).toBeVisible();
  await expect(blades.locator('.nextdetail')).toContainText('Ranks 2, 3 and 4 cost 9 points.');
  await expect(blades.locator('.nextdetail')).toContainText('Reach level 4');
  await blades.locator('.next').focus();
  await expect(blades.locator('.nextdetail')).toBeVisible();
  await expect(blades.locator('.nextdetail')).toContainText('Backhand.');

  const afterHover = await page.evaluate(() => {
    const c = (window as any).game.world.char;
    return { specs: JSON.stringify(c.specs), hotbar: JSON.stringify(c.hotbar) };
  });
  expect(afterHover).toEqual(before);

  await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.specs.blades = 4;
    g.world.char.level = 8;
    g.panels.refresh('abilities');
  });
  await expect(blades.locator('.next')).toHaveText('Next: Flank Cut at 8');

  await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.specs.blades = 16;
    g.world.char.level = 16;
    g.panels.refresh('abilities');
  });
  await expect(blades.locator('.next')).toHaveText('No further ability');

  await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.cls = 'huskarl';
    g.world.char.realm = 2;
    g.world.char.level = 1;
    g.world.char.specs = { axes: 1, shields: 1, fury: 1 };
    g.panels.refresh('abilities');
  });
  const axes = page.locator('.line').filter({ hasText: 'Axes' }).first();
  await expect(axes.locator('.next')).toHaveText('Next: Gash at 4');

  await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.cls = 'warden';
    g.world.char.realm = 0;
    g.world.char.level = 2;
    g.world.char.specs = { blades: 2, shields: 1, defence: 1 };
    g.panels.refresh('abilities');
  });
  await expect(blades.locator('.next')).toHaveText('Next: Backhand at 4');
  await blades.locator('.next').hover();
  await expect(blades.locator('.nextdetail')).toContainText('Reach level 4');

  await page.evaluate(() => {
    const g = (window as any).game;
    g.world.respec();
    g.panels.refresh('abilities');
  });
  await expect(blades.locator('.next')).toHaveText('Next: Backhand at 4');
  const reset = await page.evaluate(() => (window as any).game.world.char.specs.blades);
  expect(reset).toBe(1);
});
