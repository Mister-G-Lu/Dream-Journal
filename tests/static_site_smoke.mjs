// Smoke-test web/app.js against the built site with jsdom.
// Usage: node tests/static_site_smoke.mjs
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

// jsdom is optional tooling for this smoke test; point NODE_PATH at a folder
// with it installed (e.g. `npm install jsdom` in a scratch dir).
const require = createRequire(import.meta.url);
const { JSDOM } = require(process.env.JSDOM_PATH || 'jsdom');

const root = new URL('..', import.meta.url).pathname;
const html = readFileSync(`${root}docs/index.html`, 'utf8');
const match = html.match(/src="(data\/[a-f0-9]+\/entries\.js)"/);
if (!match) throw new Error('docs/index.html has no data script; run scripts/build_static_site.py');

const dom = new JSDOM(html.replace(/<script[^>]*><\/script>/g, ''), { url: 'https://example.test/' });
const { window } = dom;
globalThis.window = window;
globalThis.document = window.document;
globalThis.Node = window.Node;
globalThis.location = window.location;
globalThis.history = window.history;
window.scrollTo = () => {};

window.eval(readFileSync(`${root}docs/${match[1]}`, 'utf8'));
window.eval(readFileSync(`${root}web/app.js`, 'utf8'));

const $ = (sel) => window.document.querySelector(sel);
const assert = (cond, msg) => { if (!cond) throw new Error('FAIL: ' + msg); else console.log('ok -', msg); };

assert(window.DREAM_DATA.entries.length === 1031, 'payload has 1031 entries');

// initial render
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('1,031'), 'summary shows 1,031 dreams');
assert($('#results').querySelectorAll('article.card').length === 20, 'first page has 20 cards');
assert(window.document.querySelector('.card-meta').textContent.includes('2026'), 'default sort is date, newest first');
assert($('#results .year-marker-label'), 'date-sorted listing shows year markers');
assert(!$('#year-jump').hidden, 'year jump bar shows in date order');
assert($('#year-jump').textContent.includes('2012') && $('#year-jump').textContent.includes('Undated'), 'year jump covers every year group');
assert($('#page').textContent === 'Page 1 of 52', 'page counter says 52 pages: ' + $('#page').textContent);
assert($('#prev').disabled && !$('#next').disabled, 'prev disabled on page 1');
assert($('#listing').getAttribute('aria-live') === null, 'only the summary is a live region');
assert($('#results .dream-link').tagName === 'A', 'entries use native shareable links');
assert($('#clear').hidden, 'clear action starts hidden');

// search via form
$('#query').value = 'jimmy neutron';
$('#search').dispatchEvent(new window.Event('submit', { cancelable: true }));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('match'), 'search updates summary: ' + $('#summary').textContent);
assert(window.location.hash.includes('q=jimmy+neutron'), 'hash tracks query: ' + window.location.hash);
const firstCard = $('#results').querySelector('.dream-link');
assert(/jimmy/i.test(firstCard.textContent), 'Jimmy Neutron result on top: ' + firstCard.textContent);
assert($('#results').querySelectorAll('mark').length > 0, 'search terms are highlighted');

// open detail
firstCard.click();
await new Promise((r) => setTimeout(r, 50));
assert(!$('#detail').hidden && $('#listing').hidden, 'detail view shown');
assert(/Jimmy Neutron/.test($('#dream').textContent), 'detail includes dream text');
assert($('#dream').querySelector('.badge-normalized, .badge-good'), 'detail shows a content-status badge');
assert(window.location.hash.includes('dream=dream_id_'), 'hash tracks open dream');

// back
$('#back').click();
await new Promise((r) => setTimeout(r, 50));
assert($('#detail').hidden && !$('#listing').hidden, 'back returns to results');
assert(window.document.activeElement.dataset.recordId === firstCard.dataset.recordId, 'back restores entry focus');

// reset search, then filters: five star
$('#query').value = '';
$('#search').dispatchEvent(new window.Event('submit', { cancelable: true }));
await new Promise((r) => setTimeout(r, 50));
const star = $('#filters input[name="five_star"]');
star.checked = true;
star.dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('113'), '5/5 filter shows 113: ' + $('#summary').textContent);

// clear
assert(!$('#clear').hidden, 'active filters expose the clear action');
$('#clear').click();
await new Promise((r) => setTimeout(r, 50));
assert(!window.location.hash || window.location.hash === '#', 'clear resets hash: ' + window.location.hash);
assert($('#summary').textContent.includes('1,031'), 'clear restores full list');

// New faceted controls and accessible overview charts.
assert($('#charts').querySelectorAll('.chart-group').length === 4, 'overview renders four chart groups');
assert($('#charts').textContent.includes('Known dream years'), 'overview documents partial date coverage');
$('#status-filter').value = 'metadata_only';
$('#status-filter').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('145 dreams match'), 'text-status facet filters metadata-only entries');
assert(window.location.hash.includes('status=metadata_only'), 'status facet is shareable in the URL');
$('#clear').click();
await new Promise((r) => setTimeout(r, 50));
const sourceFilter = $('#source-filter');
const sourceChoice = [...sourceFilter.options].find((option) => option.value);
const sourceMatches = window.DREAM_DATA.entries.filter((entry) => entry.source_type === sourceChoice.value).length;
sourceFilter.value = sourceChoice.value;
sourceFilter.dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes(`${sourceMatches} dreams match`), 'source facet filters provenance source');
assert(window.location.hash.includes('source='), 'source facet is shareable in the URL');
$('#clear').click();
await new Promise((r) => setTimeout(r, 50));
$('#rating-filter').value = 'score:4';
$('#rating-filter').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('81 dreams match'), 'rating facet uses Dream Journal score, separate from tracker rating');
$('#clear').click();
await new Promise((r) => setTimeout(r, 50));
$('#year-from').value = '2021';
$('#year-from').dispatchEvent(new window.Event('change'));
$('#year-to').value = '2021';
$('#year-to').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('97 dreams match'), 'known-year range filters dated entries');
$('#clear').click();
await new Promise((r) => setTimeout(r, 50));
for (const [name, expected, label] of [['lucid_mentioned', '169', 'literal lucid mentions'], ['lucidity_score', '101', 'recorded lucidity scores'], ['tracker_lucid', '57', 'tracker lucid flags'], ['non_draft_text', '832', 'non-draft text']]) {
  const box = $(`#search input[name="${name}"]`);
  box.checked = true;
  box.dispatchEvent(new window.Event('change'));
  await new Promise((r) => setTimeout(r, 50));
  assert($('#summary').textContent.includes(`${expected} dreams match`), `${label} filter has separate evidence count`);
  $('#clear').click();
  await new Promise((r) => setTimeout(r, 50));
}
assert($('#export-json') && $('#export-csv'), 'results JSON and CSV exports are available');

// sort newest
$('#sort').value = 'newest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
const meta = [...window.document.querySelectorAll('.card-meta')].slice(0, 3).map((m) => m.textContent);
console.log('newest cards:', meta);
assert(meta[0].includes('2026'), 'newest sort puts a 2026 entry first');
assert($('#results .year-marker-label').textContent === '2026', 'newest sort leads with the newest year marker');

// oldest first keeps the year markers, earliest year leading
$('#sort').value = 'oldest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
assert(window.document.querySelector('.card-meta').textContent.includes('2012'), 'oldest sort starts at the earliest dreams');
assert($('#results .year-marker-label').textContent === '2012', 'oldest sort leads with the earliest year marker');

// year jump lands on the first entry of that year
$('#sort').value = 'newest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
const jumpBtn = [...window.document.querySelectorAll('#year-jump .year-jump-btn')].find((b) => b.textContent === '2021');
assert(jumpBtn, 'year jump offers 2021');
jumpBtn.click();
await new Promise((r) => setTimeout(r, 50));
assert($('#year-2021'), 'year jump lands on the page with the 2021 marker');
assert($('#year-2021 .year-marker-label').textContent === '2021', 'jumped year starts fresh, not as a continuation');
assert($('#summary').textContent.includes('Showing'), 'year jump keeps the pagination summary');

// lower dream IDs ("Earlier") sort below higher IDs inside an undated group
const undatedJump = [...window.document.querySelectorAll('#year-jump .year-jump-btn')].find((b) => b.textContent === 'Undated');
assert(undatedJump, 'year jump offers the undated group');
undatedJump.click();
await new Promise((r) => setTimeout(r, 50));
assert($('#year-undated'), 'year jump lands on the page with the undated marker');
const firstUndatedMeta = $('#year-undated').nextElementSibling.querySelector('.card-meta');
assert(firstUndatedMeta.textContent.includes('#218712'), 'undated group leads with the highest dream ID: ' + firstUndatedMeta.textContent);

// deep link
window.location.hash = '#dream=dream_id_215117';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert(/Doki Doki Jimmy Neutron Club/.test($('#dream').textContent), 'deep link opens the dream');

// XSS: no innerHTML path, content rendered as text
assert(!$('#dream').querySelector('script'), 'no script injected');

// drafts detail
window.location.hash = '#dream=spreadsheet_5star_2017_action_romance';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert(/Draft/.test($('#dream').textContent), 'draft entry shows draft notice');
assert(/Five-star tracker/.test($('#dream').textContent), 'draft entry shows the five-star panel');

// Recovered prose is searchable and never presented as a full-text recovery.
window.location.hash = '#q=%22F%23+E+D%22&only=has_text,five_star';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
const aquarius = [...document.querySelectorAll('.dream-link')].find((a) => a.textContent === 'AQUARIUS');
assert(aquarius, 'recovered piano notes find AQUARIUS with text and five-star filters');
assert(aquarius.closest('.card').querySelector('.badge-partial').textContent === 'Recovered excerpt', 'card identifies partial recovered text');
aquarius.click();
assert($('#dream .body').textContent.startsWith('...As I clasp his hands together,'), 'leading ellipsis and recovered wording preserved');
assert($('#dream .body').textContent.includes('piano (F# E D)'), 'piano notes retain punctuation');
assert($('#dream .notice').textContent.includes('not the complete entry'), 'detail clearly states that recovery is incomplete');
assert($('#dream .badge-star'), 'AQUARIUS retains its 5/5 rating');
assert($('#stats').textContent.includes('884 with dream text'), 'text count includes recovered snippet');

// Related entries and single-entry exports.
window.location.hash = '#dream=dream_id_197633';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#dream .related-list')?.children.length > 0, 'related dreams use shared metadata and tracker tags');
assert([...$('#dream .detail-actions').querySelectorAll('button')].some((b) => b.textContent === 'Download Markdown'), 'single-entry Markdown export is available');
assert([...$('#dream .detail-actions').querySelectorAll('button')].some((b) => b.textContent === 'Download JSON'), 'single-entry JSON export is available');

console.log('\nAll static-site smoke tests passed.');
