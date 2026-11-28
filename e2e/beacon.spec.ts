import { test, expect } from '@playwright/test';

test.use({ viewport: { width: 800, height: 600 } });
const eventually = expect.configure({ timeout: 30_000 });

test('the Captain offers a recruit and the brazier answers the use key', async ({ page }) => {
  await page.goto('/?autostart&class=cleric');
  await page.waitForFunction(() => (window as any).game?.world.player);
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const c = w.list.find((e: any) => e.realm === w.player.realm && e.role === 'captain');
    w.player.x = c.x;
    w.player.z = c.z;
  });
  await eventually(page.locator('#prompt')).toContainText('Captain');
  await page.keyboard.press('f');
  await page.getByRole('button', { name: 'Take a Warden with me' }).click();
  await eventually(page.locator('#task')).toContainText('Watchpost');
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const c = w.list.find((e: any) => e.realm === w.player.realm && e.role === 'healer');
    // The healer stands on the road axis, fourteen metres from the town centre.
    w.player.x = c.x + Math.cos(c.facing - Math.PI) * 81;
    w.player.z = c.z + Math.sin(c.facing - Math.PI) * 81;
  });
  await eventually(page.locator('#prompt')).toContainText('Deliver the warning');
  await page.keyboard.press('f');
  await eventually(page.locator('#task')).toContainText('Protect the signal runner');
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const runner = w.list.find((e: any) => e.name === 'Signal runner');
    // Mend whoever is hurt worse, as a player would: healing draws the scouts
    // onto the cleric, and a test that only heals the runner can lose its hero.
    for (let i = 0; i < 17; i++) {
      const p = w.player;
      w.useAbility(p, 'mend', p.hp / p.maxHp < runner.hp / runner.maxHp ? p.id : runner.id);
      w.run(1);
    }
  });
  await eventually(page.locator('#prompt')).toContainText('Light the beacon');
  await page.keyboard.press('f');
  await eventually.poll(() => page.evaluate(() => (window as any).game.world.char.beacon)).toBe('lit');
});
