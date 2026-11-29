import { test, expect } from '@playwright/test';

/**
 * The charge sits in the same place on a 34×40 creator shield and on the war map's
 * MAP_SHIELD (36×42). Sampling that square in luminance ignores hue.
 */
const CREATOR = { w: 34, h: 40 };
const MAP = { w: 36, h: 42 };

test('crests match across the creator and the map, and follow a keep’s owner', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto('/?seed=7');
  await page.waitForFunction(() => (window as any).game, null, { timeout: 90_000 });
  await page.waitForSelector('#title .realm .crest');

  const creator = await page.evaluate(async ({ CREATOR }) => {
    const box = (w: number, h: number) => {
      const size = Math.min(w * 0.8, h * 0.54);
      return { size, x: (w - size) / 2, y: h * 0.3 - size / 2 };
    };
    const maskOf = (ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number) => {
      const img = ctx.getImageData(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
      const n = 12;
      const m: number[] = [];
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const ix = Math.min(img.width - 1, Math.floor(((i + 0.5) / n) * img.width));
        const iy = Math.min(img.height - 1, Math.floor(((j + 0.5) / n) * img.height));
        const p = (iy * img.width + ix) * 4;
        const L = 0.2126 * img.data[p] + 0.7152 * img.data[p + 1] + 0.0722 * img.data[p + 2];
        m.push(L < 60 ? 1 : 0);
      }
      return m;
    };
    const urls = [...document.querySelectorAll('#title .realm .crest')].map((el) => {
      const bg = getComputedStyle(el).backgroundImage;
      const m = bg.match(/url\(["']?(data:[^"')]+)/);
      if (!m) throw new Error(`crest has no image: ${bg}`);
      return m[1];
    });
    const scale = 4;
    const masks: number[][] = [];
    for (const url of urls) {
      const img = new Image();
      img.src = url;
      await img.decode();
      const c = document.createElement('canvas');
      c.width = CREATOR.w * scale;
      c.height = CREATOR.h * scale;
      const g = c.getContext('2d')!;
      g.drawImage(img, 0, 0, c.width, c.height);
      const b = box(CREATOR.w, CREATOR.h);
      masks.push(maskOf(g, b.x * scale, b.y * scale, b.size * scale, b.size * scale));
    }
    return { urls, masks };
  }, { CREATOR });

  expect(new Set(creator.urls).size).toBe(3);
  const ham = (a: number[], b: number[]) => a.reduce((n, v, i) => n + (v === b[i] ? 0 : 1), 0) / a.length;
  expect(ham(creator.masks[0], creator.masks[1])).toBeGreaterThan(0.12);
  expect(ham(creator.masks[0], creator.masks[2])).toBeGreaterThan(0.12);
  expect(ham(creator.masks[1], creator.masks[2])).toBeGreaterThan(0.12);
  for (const m of creator.masks) expect(m.some((v) => v === 1)).toBe(true);

  await page.locator('[data-go]').click();
  await page.waitForFunction(() => (window as any).game.world.player);
  await page.evaluate(() => {
    const w = (window as any).game.world;
    w.keeps[0].lastAttacked = w.t;
  });
  await page.keyboard.press('m');
  await page.waitForSelector('.panel[data-id="map"] canvas');

  const map = await page.evaluate(({ MAP, masks }) => {
    const canvas = document.querySelector('.panel[data-id="map"] canvas') as HTMLCanvasElement;
    const g = canvas.getContext('2d')!;
    const S = canvas.width;
    const k = S / 2400;
    const toS = (x: number, z: number) => [(x + 1200) * k, (z + 1200) * k];
    const box = (w: number, h: number) => {
      const size = Math.min(w * 0.8, h * 0.54);
      return { size, x: (w - size) / 2, y: h * 0.3 - size / 2 };
    };
    const maskOf = (x: number, y: number, w: number, h: number) => {
      const img = g.getImageData(Math.round(x), Math.round(y), Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
      const n = 12;
      const m: number[] = [];
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const ix = Math.min(img.width - 1, Math.floor(((i + 0.5) / n) * img.width));
        const iy = Math.min(img.height - 1, Math.floor(((j + 0.5) / n) * img.height));
        const p = (iy * img.width + ix) * 4;
        const L = 0.2126 * img.data[p] + 0.7152 * img.data[p + 1] + 0.0722 * img.data[p + 2];
        m.push(L < 60 ? 1 : 0);
      }
      return m;
    };
    const ham = (a: number[], b: number[]) => a.reduce((n, v, i) => n + (v === b[i] ? 0 : 1), 0) / a.length;
    const w = (window as any).game.world;
    const perKeep = w.keeps.map((kk: { owner: number; site: { x: number; z: number; name: string }; lastAttacked: number }) => {
      const [cx, cy] = toS(kk.site.x, kk.site.z);
      const b = box(MAP.w, MAP.h);
      const charge = maskOf(cx - MAP.w / 2 + b.x, cy - MAP.h / 2 + b.y, b.size, b.size);
      const scores = masks.map((m: number[]) => ham(charge, m));
      // A field pixel in the shield's top-left, clear of the charge and the rim.
      const field = g.getImageData(Math.round(cx - MAP.w / 2 + 5), Math.round(cy - MAP.h / 2 + 5), 1, 1).data;
      const swords = g.getImageData(Math.round(cx + MAP.w / 2 + 5), Math.round(cy - MAP.h / 2 - 8), 14, 14);
      let white = 0;
      for (let i = 0; i < swords.data.length; i += 4) {
        if (swords.data[i] > 220 && swords.data[i + 1] > 220 && swords.data[i + 2] > 220) white++;
      }
      return { name: kk.site.name, owner: kk.owner, scores, field: [field[0], field[1], field[2]], white, dark: charge.filter((v) => v).length };
    });
    return { perKeep };
  }, { MAP, masks: creator.masks });

  // Each realm's keeps carry that realm's device, nearer to its badge than to the others.
  for (const keep of map.perKeep) {
    expect(keep.dark, keep.name).toBeGreaterThan(8);
    if (keep.owner === -1) {
      expect(keep.scores[0]).toBeGreaterThan(0.15);
      expect(keep.scores[1]).toBeGreaterThan(0.15);
      expect(keep.scores[2]).toBeGreaterThan(0.15);
    } else {
      const best = keep.scores.indexOf(Math.min(...keep.scores));
      expect(best, `${keep.name} looked like realm ${best}, scores ${keep.scores.join(',')}`).toBe(keep.owner);
      expect(keep.scores[keep.owner]).toBeLessThan(0.34);
    }
  }
  const attacked = map.perKeep.find((k: { name: string; white: number }) => k.name === 'Dun Harrow')!;
  expect(attacked.white).toBeGreaterThan(4);
  await expect(page.locator('.keeplist')).toContainText('Dun Harrow');
  await expect(page.locator('.keeplist')).toContainText('under attack');
  await expect(page.locator('.keeplist')).toContainText('Highcrown');

  // Hand Dun Harrow to Eldwyn. The map's next refresh and the banners' next frame follow.
  await page.evaluate(() => {
    const game = (window as any).game;
    game.world.keeps[0].owner = 1;
    game.panels.refresh('map');
  });
  await page.waitForFunction(() => {
    const owners: number[] = [];
    (window as any).game.renderer.scene.traverse((o: { userData?: { cloth?: string; keep?: number; owner?: number } }) => {
      if (o.userData?.cloth && o.userData.keep === 0) owners.push(o.userData.owner ?? -2);
    });
    return owners.length >= 4 && owners.every((o) => o === 1);
  });
  const after = await page.evaluate(({ MAP }) => {
    const canvas = document.querySelector('.panel[data-id="map"] canvas') as HTMLCanvasElement;
    const g = canvas.getContext('2d')!;
    const S = canvas.width;
    const k = S / 2400;
    const site = (window as any).game.world.keeps[0].site;
    const cx = (site.x + 1200) * k, cy = (site.z + 1200) * k;
    const px = g.getImageData(Math.round(cx - MAP.w / 2 + 5), Math.round(cy - MAP.h / 2 + 5), 1, 1).data;
    const mats = new Map<string, number>();
    (window as any).game.renderer.scene.traverse((o: { userData?: { cloth?: string }; material?: { uuid: string } }) => {
      if (!o.userData?.cloth || !o.material) return;
      mats.set(o.material.uuid, (mats.get(o.material.uuid) ?? 0) + 1);
    });
    return { field: [px[0], px[1], px[2]], shared: [...mats.values()] };
  }, { MAP });
  // Eldwyn green, not Valmora red, in the shield's field.
  expect(after.field[1]).toBeGreaterThan(after.field[0]);
  expect(after.field[1]).toBeGreaterThan(after.field[2]);
  // Banners share materials: far fewer materials than cloth meshes.
  expect(Math.max(...after.shared)).toBeGreaterThan(1);
  expect(errors).toEqual([]);
});
