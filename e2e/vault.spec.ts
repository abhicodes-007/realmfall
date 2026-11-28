import { expect, test } from '@playwright/test';

test.use({ viewport: { width: 800, height: 600 } });
const eventually = expect.configure({ timeout: 30_000 });

test('Highcrown opens the stair and the party can escape after losing it', async ({ page }) => {
  await page.goto('/?autostart&class=warden&level=20');
  await page.waitForFunction(() => (window as any).game?.world.player);
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const stair = w.entrances.find((e: any) => e.dungeon.id === 'cinder_vault' && e.realm === w.char.realm);
    w.player.x = stair.x;
    w.player.z = stair.z;
  });
  await eventually(page.locator('#prompt')).toContainText('Enter The Cinder Vault');
  await page.keyboard.press('f');
  const enter = page.getByRole('button', { name: 'Go in' });
  await eventually(enter).toBeDisabled();
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const crown = w.keeps.find((k: any) => k.site.id === 'keepC');
    w.war.lordSlain(w.get(crown.lordId), w.player);
  });
  await eventually(enter).toBeEnabled();
  await enter.click();
  await eventually(page.locator('#mm .zone')).toContainText('The Cinder Vault');
  await page.evaluate(() => {
    const w = (window as any).game.world;
    const crown = w.keeps.find((k: any) => k.site.id === 'keepC');
    const rival = w.list.find((e: any) => e.kind === 'soldier' && e.realm === 1);
    w.war.lordSlain(w.get(crown.lordId), rival);
  });
  await eventually(page.locator('#prompt')).toContainText('Leave The Cinder Vault');
  await page.keyboard.press('f');
  await page.getByRole('button', { name: 'Climb out' }).click();
  await eventually(page.locator('#prompt')).toContainText('Enter The Cinder Vault');
  await page.keyboard.press('f');
  await eventually(enter).toBeDisabled();
  await eventually(page.locator('[data-vault-status]')).toContainText('Eldwyn holds Highcrown');
});
