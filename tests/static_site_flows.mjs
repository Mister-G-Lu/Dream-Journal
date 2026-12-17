// Extra user-journey regressions. Uses the same setup/env as static_site_browser.mjs.
import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const base = process.env.SITE_URL || 'http://127.0.0.1:8000/';
let browser;
before(async () => {
  browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined,
    args: process.env.CHROMIUM_PATH ? ['--no-sandbox'] : [],
  });
});
after(async () => { await browser?.close(); });

function journey(name, run) {
  test(name, async () => {
    const context = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    try {
      await page.goto(base);
      await page.locator('.dream-link').first().waitFor();
      await run(page, context);
      assert.deepEqual(errors, [], 'no uncaught JavaScript errors');
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no page-wide overflow');
    } finally {
      await context.close();
    }
  });
}
const params = (page) => new URLSearchParams(new URL(page.url()).hash.slice(1));
const submit = async (page, text) => {
  await page.locator('#query').fill(text);
  await page.locator('#search').evaluate((form) => form.requestSubmit());
};

journey('typing then immediately changing a filter keeps both query and filter', async (page) => {
  await page.evaluate(() => {
    const input = document.querySelector('#query');
    input.value = 'lucid';
    input.dispatchEvent(new InputEvent('input', { bubbles: true }));
    document.querySelector('[name="five_star"]').click();
  });
  await page.waitForTimeout(400); // Past the debounce: no stale callback may undo the action.
  assert.equal(params(page).get('q'), 'lucid');
  assert.equal(params(page).get('only'), 'five_star');
  assert(await page.locator('#listing').isVisible());
  assert.equal(await page.locator('#results .badge-star').count(), await page.locator('.dream-link').count());
});

journey('typing then immediately sorting keeps the pending query', async (page) => {
  await page.evaluate(() => {
    const input = document.querySelector('#query');
    input.value = 'Abby';
    input.dispatchEvent(new InputEvent('input', { bubbles: true }));
    const sort = document.querySelector('#sort');
    sort.value = 'oldest';
    sort.dispatchEvent(new Event('change'));
  });
  await page.waitForTimeout(400);
  assert.equal(params(page).get('q'), 'Abby');
  assert.equal(params(page).get('sort'), 'oldest');
});

journey('opening an entry brings its heading into the mobile viewport', async (page) => {
  await page.locator('.dream-link').first().click();
  const heading = await page.locator('#dream h2').boundingBox();
  assert(heading.y >= 0 && heading.y + heading.height <= 812, 'entry heading should be on screen, not below the search form');
  await page.locator('#back').click();
  const link = await page.locator('.dream-link').first().boundingBox();
  assert(link.y >= 0 && link.y + link.height <= 812, 'returning should bring the result back on screen');
});

journey('changing filters while reading returns to the updated list', async (page) => {
  await page.locator('.dream-link').first().click();
  await page.locator('[name="five_star"]').check({ force: true });
  assert(await page.locator('#listing').isVisible(), 'filtered results should be visible');
  assert.equal(params(page).has('dream'), false);
  assert.match(await page.locator('#summary').textContent(), /113/);
});

journey('changing sort while reading returns to the updated list', async (page) => {
  await page.locator('.dream-link').first().click();
  await page.locator('#sort').selectOption('oldest');
  assert(await page.locator('#listing').isVisible(), 'sorted results should be visible');
  assert.equal(params(page).has('dream'), false);
  assert.match(await page.locator('.card-meta').first().textContent(), /2012/);
});

journey('browser back and forward restore paginated search and entry state', async (page) => {
  await submit(page, 'lucid');
  await page.locator('#next').click();
  const listURL = page.url();
  const title = await page.locator('.dream-link').first().textContent();
  await page.locator('.dream-link').first().click();
  const entryURL = page.url();
  await page.goBack();
  await page.locator('#listing').waitFor();
  assert.equal(page.url(), listURL);
  assert.equal(await page.locator('#query').inputValue(), 'lucid');
  assert(await page.locator('.dream-link').first().evaluate((node) => node === document.activeElement));
  await page.goForward();
  await page.locator('#detail').waitFor();
  assert.equal(page.url(), entryURL);
  assert.equal(await page.locator('#dream h2').textContent(), title);
  await page.reload();
  await page.locator('#dream h2').waitFor();
  assert.equal(await page.locator('#dream h2').textContent(), title);
});

journey('history navigation synchronizes the query even when the input is focused', async (page) => {
  await submit(page, 'lucid');
  await page.locator('#next').click();
  await submit(page, 'Abby');
  await page.locator('#query').focus();
  await page.goBack();
  await page.waitForFunction(() => document.querySelector('#summary').textContent.includes('lucid'));
  assert.equal(await page.locator('#query').inputValue(), 'lucid', 'input must describe the displayed results');
});

journey('entry URLs open independently in a new tab and preserve search context', async (page, context) => {
  await submit(page, '"jimmy neutron"');
  const link = page.locator('.dream-link').first();
  const title = await link.textContent();
  const other = await context.newPage();
  await other.goto(new URL(await link.getAttribute('href'), page.url()).href);
  await other.locator('#dream h2').waitFor();
  assert.equal(await other.locator('#dream h2').textContent(), title);
  await other.locator('#back').click();
  assert.equal(await other.locator('#query').inputValue(), '"jimmy neutron"');
  assert.equal(await other.locator('.dream-link').count(), 1);
});

journey('zero results can be cleared without losing subsequent typing', async (page) => {
  await submit(page, 'no-match-abcdef0123456789');
  assert.equal(await page.locator('.dream-link').count(), 0);
  assert(await page.locator('#prev').isDisabled());
  assert(await page.locator('#next').isDisabled());
  await page.locator('#clear').click();
  await page.keyboard.type('Abby');
  await page.waitForFunction(() => document.querySelector('#summary').textContent.includes('Abby'));
  assert.equal(params(page).get('q'), 'Abby');
  assert((await page.locator('.dream-link').count()) > 0);
});

journey('malformed bookmarks normalize safely and the last page remains navigable', async (page) => {
  await page.goto(base + '#page=999999&sort=invalid&only=unknown,has_text');
  await page.locator('.dream-link').first().waitFor();
  assert.equal(params(page).get('sort'), null);
  assert.equal(params(page).get('only'), 'has_text');
  assert(await page.locator('#next').isDisabled());
  assert(!(await page.locator('#prev').isDisabled()));
  await page.locator('#prev').click();
  assert(!(await page.locator('#next').isDisabled()));
});

journey('typing with an IME does not search until composition finishes', async (page) => {
  await page.locator('#query').focus();
  await page.locator('#query').evaluate((input) => {
    input.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true }));
    input.value = 'lucid';
    input.dispatchEvent(new InputEvent('input', { bubbles: true, isComposing: true }));
  });
  await page.waitForTimeout(400);
  assert.equal(params(page).has('q'), false, 'do not search a partially composed word');
  await page.locator('#query').evaluate((input) => input.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true })));
  await page.waitForFunction(() => document.querySelector('#summary').textContent.includes('lucid'));
  assert.equal(params(page).get('q'), 'lucid');
});

journey('missing dataset gives an understandable error instead of a broken search', async (page) => {
  await page.route('**/entries.js', (route) => route.abort());
  await page.reload();
  await page.waitForFunction(() => document.querySelector('#summary').textContent.includes('could not load'));
  assert.match(await page.locator('#summary').textContent(), /reload/i);
  assert(await page.locator('#query').isDisabled(), 'nonfunctional search should be disabled');
});

journey('word-count sort ranks cards by the length each card shows', async (page) => {
  await page.locator('#sort').selectOption('longest');
  assert.equal(params(page).get('sort'), 'longest');
  const counts = await page.locator('#results .badge-words')
    .evaluateAll((badges) => badges.map((badge) => Number(badge.textContent.replace(/[^0-9]/g, ''))));
  assert.equal(counts.length, 20, 'a longest-first page is full of counted entries');
  assert(counts.every((n, i) => i === 0 || counts.at(i - 1) >= n), 'counts never increase: ' + counts.join(','));
  assert.equal(await page.locator('.dream-link').first().textContent(), 'SERENDIPITY');
  assert(await page.locator('#year-jump').isHidden(), 'word-count sorts omit the year jump bar');
});

journey('an entry states its word count next to the text', async (page) => {
  await page.goto(base + '#dream=dream_id_200771');
  await page.locator('#dream h2').waitFor();
  assert.equal(await page.locator('#dream h2').textContent(), 'SERENDIPITY');
  // Minimal by design: the number, and nothing else. How it was counted is
  // available as the line's hover text.
  assert.equal((await page.locator('#dream .word-count-line').textContent()).trim(), 'Word count: 921');
  assert.equal(await page.locator('#dream .detail-meta .badge-words').count(), 0);
  assert.match(await page.locator('#dream .word-count-line').getAttribute('title'), /counted live/i);
});

journey('Insights top ten longest dreams open entries and feed the length sort', async (page) => {
  await page.goto(base + '#view=insights');
  await page.locator('#panel-view .rank-badge').first().waitFor();
  const grid = page.locator('#panel-view > h3', { hasText: 'Top 10 Longest Dreams' })
    .locator('xpath=following-sibling::div[contains(@class,"grid-2")][1]');
  assert.equal(await grid.locator('.panel-card').count(), 10);
  await grid.locator('.panel-card a').first().click();
  await page.locator('#dream h2').waitFor();
  assert.equal(params(page).get('dream'), 'dream_id_200771');
  assert.equal(await page.locator('#dream h2').textContent(), 'SERENDIPITY');

  await page.goto(base + '#view=insights');
  await page.locator('#panel-view .rank-badge').first().waitFor();
  await page.getByRole('link', { name: /Sort the whole journal by length/ }).click();
  await page.locator('#listing').waitFor();
  assert.equal(params(page).get('sort'), 'longest');
  assert(await page.locator('#listing').isVisible());
});

journey('random dream respects active filters and returns to results', async (page) => {
  await page.locator('[name="drafts"]').check({ force: true });
  await page.locator('.dream-link').first().click();
  const first = params(page).get('dream');
  await page.evaluate(() => { Math.random = () => 0; });
  await page.getByRole('button', { name: 'Another dream' }).click();
  assert.notEqual(params(page).get('dream'), first, 'another dream should be different');
  assert.match(await page.locator('#dream').textContent(), /Five-star tracker/);
  assert.match(await page.locator('#dream .badge-draft').textContent(), /draft/i);
  await page.locator('#back').click();
  assert(await page.locator('#listing').isVisible());
  assert.equal(params(page).get('only'), 'drafts');
});
