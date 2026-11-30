import { test, expect } from '@playwright/test';

test('the character sheet names the next realm level, as Realm Abilities does', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('/?autostart&class=warden&realm=0&level=16&seed=70');
  await page.waitForFunction(() => (window as any).game?.world?.player);

  const line = (id: string) => page.locator(`.panel[data-id="${id}"] .body > p.muted`).first();

  await page.keyboard.press('c');
  await expect(line('char')).toHaveText('Recruit · realm rank 1L0 · 0 realm points · next realm level at 40 RP');
  await expect(page.locator('#xp span')).toContainText('Realm rank 1L0');
  await expect(page.locator('#xp span')).not.toContainText('next at');

  await page.keyboard.press('l');
  await expect(line('realm')).toHaveText(/Recruit · realm rank 1L0 · 0 RP · next realm level at 40 RP/);

  const mid = await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.rp = 160;
    g.panels.refresh('char');
    g.panels.refresh('realm');
    return {
      char: document.querySelector('.panel[data-id="char"] .body > p.muted')!.textContent,
      realm: document.querySelector('.panel[data-id="realm"] .body > p.muted')!.textContent,
    };
  });
  expect(mid.char).toBe('Recruit · realm rank 1L4 · 160 realm points · next realm level at 200 RP');
  expect(mid.realm).toContain('next realm level at 200 RP');
  expect(mid.char).not.toContain('400');
  expect(mid.realm).not.toContain('next at 400');

  const last = await page.evaluate(() => {
    const g = (window as any).game;
    g.world.char.rp = 50000;
    g.panels.refresh('char');
    g.panels.refresh('realm');
    g.hud.update(0.2);
    return {
      char: document.querySelector('.panel[data-id="char"] .body > p.muted')!.textContent,
      realm: document.querySelector('.panel[data-id="realm"] .body > p.muted')!.textContent,
      xp: document.querySelector('#xp span')!.textContent,
    };
  });
  expect(last.char).toBe('Hero of Valmora · realm rank 10L0 · 50,000 realm points');
  expect(last.realm).toContain('Hero of Valmora · realm rank 10L0 · 50,000 RP');
  expect(last.char).not.toContain('next');
  expect(last.realm).not.toContain('next realm level');
  expect(last.xp).toContain('Realm rank 10L0');
  expect(last.xp).not.toContain('next at');
});
