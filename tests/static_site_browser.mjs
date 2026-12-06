// Optional real-browser checks. Serve docs/ first; see README for setup.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const { default: AxeBuilder } = require(process.env.AXE_PATH || '@axe-core/playwright');
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
  args: process.env.CHROMIUM_PATH ? ['--no-sandbox'] : [],
});
const base = process.env.SITE_URL || 'http://127.0.0.1:8000/';
const context = await browser.newContext();
const page = await context.newPage();
const errors = [];
page.on('pageerror', (error) => errors.push(error.message));
const noOverflow = async (label) => {
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), label);
};
const accessible = async (label) => {
  const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']).analyze();
  assert.deepEqual(result.violations.map(({ id, nodes }) => ({ id, elements: nodes.map((n) => n.target) })), [], label);
};
try {
  for (const colorScheme of ['light', 'dark']) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
    for (const width of [320, 375, 768, 1280]) {
      await page.setViewportSize({ width, height: 800 });
      await page.goto(base);
      await page.locator('.dream-link').first().waitFor();
      await noOverflow(`${colorScheme} results fit ${width}px`);
      if (width === 320) {
        await accessible(`${colorScheme} results accessibility`);
        for (const selector of ['#query', '.searchbox button', '.chip span', '#sort', '#next', '.dream-link']) {
          const boxes = await page.locator(selector).evaluateAll((nodes) => nodes.map((n) => n.getBoundingClientRect().height));
          assert(boxes.every((height) => height >= 44), `${selector} has 44px touch height`);
        }
      }
      await page.locator('.dream-link').first().click();
      await page.locator('#dream h2').waitFor();
      await noOverflow(`${colorScheme} detail fits ${width}px`);
      if (width === 320) await accessible(`${colorScheme} detail accessibility`);
      await page.locator('#back').click();
      assert(await page.locator('.dream-link').first().evaluate((node) => node === document.activeElement), 'back restores entry focus');
    }
  }
  await page.setViewportSize({ width: 320, height: 800 });
  await page.goto(base);
  await page.locator('.dream-link').first().waitFor();
  await page.keyboard.press('Tab');
  assert.equal(await page.locator('.skip-link').evaluate((node) => node === document.activeElement), true);
  await page.keyboard.press('Enter');
  assert.equal(await page.locator('#main').evaluate((node) => node === document.activeElement), true);
  await page.locator('#next').click();
  assert.match(await page.locator('#page').textContent(), /Page 2/);
  await page.locator('.dream-link').first().click();
  await page.goBack();
  await page.locator('#listing').waitFor();
  assert.match(await page.locator('#page').textContent(), /Page 2/);
  assert(await page.locator('.dream-link').first().evaluate((node) => node === document.activeElement), 'browser back restores focus');
  await page.locator('#query').fill('z'.repeat(200));
  await page.locator('#search').evaluate((form) => form.requestSubmit());
  await page.waitForFunction(() => document.querySelector('#summary').textContent.includes('No dreams match'));
  await noOverflow('long empty search fits mobile');
  await page.locator('#clear').click();
  assert.equal(await page.locator('#query').inputValue(), '');
  assert(await page.locator('#query').evaluate((node) => node === document.activeElement));
  await page.goto(base + '#dream=spreadsheet_5star_2017_action_romance');
  await page.locator('#dream h2').waitFor();
  await page.evaluate(() => { document.documentElement.style.fontSize = '200%'; });
  await noOverflow('draft metadata fits mobile with 200% text');
  await page.evaluate(() => { document.documentElement.style.fontSize = ''; });
  await accessible('dark draft metadata accessibility');
  await page.emulateMedia({ colorScheme: 'light' });
  await accessible('light draft metadata accessibility');
  await page.goto(base + '#dream=missing-record');
  await page.getByRole('heading', { name: 'Dream not found' }).waitFor();
  assert(await page.locator('#dream h2').evaluate((node) => node === document.activeElement));
  await page.goto(new URL('../docs/index.html', import.meta.url).href);
  await page.locator('.dream-link').first().waitFor();
  assert.equal(await page.locator('.dream-link').count(), 20, 'file:// still works');
  assert.deepEqual(errors, [], 'no browser JavaScript errors');
  console.log('Browser checks passed: mobile/tablet/desktop, light/dark, axe, keyboard, history, long search, enlarged text, missing entry and file://.');
} finally {
  await browser.close();
}
