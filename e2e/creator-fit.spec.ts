import { expect, test } from '@playwright/test';

/** The title, the name, the dice and Enter are all inside the window, without having scrolled. */
async function fits(page: import('@playwright/test').Page) {
  return page.evaluate(() => {
    const title = document.querySelector('#title') as HTMLElement;
    const boxes = ['.logo h1', '.namerow input', '.dice', '[data-go]'].map((sel) => {
      const r = document.querySelector(sel)!.getBoundingClientRect();
      return r.top >= 0 && r.bottom <= window.innerHeight;
    });
    return title.scrollTop === 0 && boxes.every(Boolean);
  });
}

test('the hero creator fits a 1280×800 screen', async ({ page }) => {
  await page.goto('/?seed=7');
  await page.waitForSelector('[data-go]');
  expect(await fits(page)).toBe(true);
  for (let i = 0; i < await page.locator('.realm').count(); i++) {
    await page.locator('.realm').nth(i).click();
    expect(await fits(page)).toBe(true);
  }
  for (let i = 0; i < await page.locator('.race').count(); i++) {
    await page.locator('.race').nth(i).click();
    expect(await fits(page)).toBe(true);
  }
  for (let i = 0; i < await page.locator('.cls').count(); i++) {
    await page.locator('.cls').nth(i).click();
    expect(await fits(page)).toBe(true);
  }
});

test('a shorter window can still scroll to the start button', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 640 });
  await page.goto('/?seed=7');
  await page.waitForSelector('[data-go]');
  const room = await page.evaluate(() => {
    const title = document.querySelector('#title') as HTMLElement;
    return { scroll: title.scrollHeight, client: title.clientHeight, overflow: getComputedStyle(title).overflowY };
  });
  expect(room.scroll).toBeGreaterThan(room.client);
  expect(room.overflow).toBe('auto');
  await page.locator('#title').evaluate((el) => { el.scrollTop = el.scrollHeight; });
  const go = await page.locator('[data-go]').boundingBox();
  expect(go).toBeTruthy();
  expect(go!.y).toBeGreaterThanOrEqual(0);
  expect(go!.y + go!.height).toBeLessThanOrEqual(640);
});
