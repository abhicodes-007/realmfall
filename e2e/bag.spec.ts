import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';

const bag = (page: Page) => page.evaluate(() => (window as any).game.world.char.bag.map((it: any) => ({ uid: it.uid, slot: it.slot })));

test('the backpack shows gear as icons, compares, sorts and equips upgrades', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/?autostart&class=warden&level=8');
  await page.waitForFunction(() => (window as any).game?.world.player, null, { timeout: 90_000 });
  // Fill the bag with some loot: a fine helm upgrade, a weak weapon, a superior one too high to wear.
  await page.evaluate(() => {
    const { world } = (window as any).game;
    const ch = world.char;
    const base = (slot: string, extra: object) => ({ ...ch.equip[slot], ...extra });
    ch.bag.push(base('weapon', { uid: 9001, name: 'Blunt Sword', dps: 0.5, rarity: 0 }));
    ch.bag.push(base('helm', { uid: 9002, name: 'Fine Helm', af: (ch.equip.helm.af ?? 0) + 20, rarity: 1, bonuses: { con: 3 } }));
    ch.bag.push(base('weapon', { uid: 9003, name: 'Runeblade', dps: 99, level: 30, rarity: 2 }));
  });
  await page.keyboard.press('i');
  const panel = page.locator('.panel.bag');
  await expect(panel).toBeVisible();
  await expect(panel.locator('.baggrid .tile')).toHaveCount(30);
  await expect(panel.locator('.baggrid .tile[data-uid]')).toHaveCount(3);
  await expect(panel.locator('.worn .tile[data-uid]')).toHaveCount(6);
  await expect(panel.locator('.tile[data-uid="9002"]')).toHaveClass(/up/);
  await expect(panel.locator('.tile[data-uid="9003"]')).toHaveClass(/locked/);
  await expect(page.locator('[data-b="bag"]')).toHaveClass(/has-up/);

  // Selecting compares it with what is worn; a too-high item can't be equipped.
  await panel.locator('.tile[data-uid="9003"]').click();
  await expect(panel.locator('.bagsel')).toContainText('Requires level 28');
  await expect(panel.locator('.bagsel [data-a="equip"]')).toHaveCount(0);
  await expect(panel.locator('.wornslot.cmp')).toHaveAttribute('data-worn', 'weapon');

  await panel.locator('[data-a="sort"]').click();
  expect((await bag(page))[0].uid).toBe(9002);
  await page.screenshot({ path: 'test-results/bag.png' });

  await panel.locator('[data-a="wearall"]').click();
  expect(await page.evaluate(() => (window as any).game.world.char.equip.helm.uid)).toBe(9002);
  await expect(panel.locator('[data-a="wearall"]')).toHaveCount(0);
  // The glow clears on the bag poll, which needs a few frames. A cold software renderer can take longer than five seconds.
  await expect(page.locator('[data-b="bag"]')).not.toHaveClass(/has-up/, { timeout: 20_000 });

  // Double-click equips straight away (the blunt sword swaps with the worn one).
  await panel.locator('.tile[data-uid="9001"]').dblclick();
  expect(await page.evaluate(() => (window as any).game.world.char.equip.weapon.uid)).toBe(9001);
  expect(errors).toEqual([]);
});
