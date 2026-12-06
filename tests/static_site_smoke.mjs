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

assert(window.DREAM_DATA.entries.length === 1028, 'payload has 1028 entries');

// initial render
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('1,028'), 'summary shows 1,028 dreams');
assert($('#results').children.length === 20, 'first page has 20 cards');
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
assert($('#summary').textContent.includes('1,028'), 'clear restores full list');

// sort newest
$('#sort').value = 'newest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
const meta = [...window.document.querySelectorAll('.card-meta')].slice(0, 3).map((m) => m.textContent);
console.log('newest cards:', meta);
assert(meta[0].includes('2026'), 'newest sort puts a 2026 entry first');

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
assert($('#stats').textContent.includes('881 with dream text'), 'text count includes recovered snippet');

console.log('\nAll static-site smoke tests passed.');
