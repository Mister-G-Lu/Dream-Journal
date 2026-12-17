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

assert(window.DREAM_DATA.entries.length === 1037, 'payload has 1037 entries');

// initial render
await new Promise((r) => setTimeout(r, 50));
assert($('#summary').textContent.includes('1,037'), 'summary shows 1,037 dreams');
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
assert(/\d[\d,]* words across these results/.test($('#summary').textContent), 'filtered summary totals the matching word count');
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
assert(/Word count: \d/.test($('#dream .word-count-line')?.textContent || ''), 'detail states the dream’s word count');
assert(/^Word count: \d[\d,]*$/.test(($('#dream .word-count-line')?.textContent || '').trim()),
  'detail word count is the number alone, with no explanation: ' + $('#dream .word-count-line')?.textContent);
assert(!$('#dream .detail-meta .badge-words'), 'the detail meta line does not repeat the word count');
assert($('#dream .backup-notes, #dream details') !== null, 'secondary metadata is collapsed by default');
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
assert($('#summary').textContent.includes('1,037'), 'clear restores full list');

// New faceted controls and accessible overview charts.
assert($('#charts').querySelectorAll('.chart-group').length === 5, 'overview renders five chart groups');
assert($('#charts').textContent.includes('Known dream years'), 'overview documents partial date coverage');
assert($('#charts').textContent.includes('Dream length (words)'), 'overview charts the live word-count distribution');
assert(/words of dreams/.test($('#stats').textContent), 'header stats total the archive word count');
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
assert($('#summary').textContent.includes('87 dreams match'), 'rating facet uses Dream Journal score, separate from tracker rating');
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

// Word-count badges and the longest/shortest sorts.
const countsOnPage = () => [...window.document.querySelectorAll('#results .badge-words')]
  .map((badge) => Number(badge.textContent.replace(/[^0-9]/g, '')));
assert(countsOnPage().length > 0, 'cards show a live word count badge');
$('#sort').value = 'longest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
const longestCounts = countsOnPage();
assert(longestCounts.length === 20, 'every card on a longest-first page has a word count: ' + longestCounts.length);
assert(longestCounts.every((n, i) => i === 0 || longestCounts[i - 1] >= n), 'longest first is non-increasing: ' + longestCounts.join(','));
assert($('#results .dream-link').textContent === 'SERENDIPITY', 'longest dream leads the longest-first sort');
assert($('#year-jump').hidden && !$('#results .year-marker'), 'word-count sorts omit date-only year markers');

$('#sort').value = 'shortest';
$('#sort').dispatchEvent(new window.Event('change'));
await new Promise((r) => setTimeout(r, 50));
const shortestCounts = countsOnPage();
assert(shortestCounts.length === 20, 'shortest-first page is filled with text-bearing entries');
assert(shortestCounts.every((n, i) => i === 0 || shortestCounts[i - 1] <= n), 'shortest first is non-decreasing: ' + shortestCounts.join(','));
window.location.hash = '#sort=shortest&page=52';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#results .card') && !$('#results .badge-words'), 'entries without recovered text trail the shortest-first list');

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
// Cards no longer print the dream ID (it lives in the URL and the detail view),
// so the order is read from each card's own record link.
const firstUndatedCard = $('#year-undated').nextElementSibling.querySelector('.dream-link');
assert(firstUndatedCard.dataset.recordId === 'dream_id_218712',
  'undated group leads with the highest dream ID: ' + firstUndatedCard.dataset.recordId);

// deep link
window.location.hash = '#dream=dream_id_215117';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert(/Doki Doki Jimmy Neutron Club/.test($('#dream').textContent), 'deep link opens the dream');

// A user-requested rename is shown and explained, with the old name searchable.
window.location.hash = '#dream=dream_id_209200';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#dream h2').textContent === 'Haunting x Moonlight', 'renamed dream uses its new title');
assert($('#dream .title-note'), 'detail explains where the title came from');
assert(/Earlier title: “Haunting Moonlight Music and Troupe Fight”/.test($('#dream .title-note').textContent), 'title note records the previous name');
assert(!/Title supplied from Time.Graphics/.test($('#dream .lore-strip').textContent), 'timeline no longer claims the revised title was supplied by it');
window.location.hash = '#q=%22Haunting+Moonlight+Music+and+Troupe+Fight%22';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#results .dream-link')?.textContent === 'Haunting x Moonlight', 'the old title still finds the renamed dream');

// XSS: no innerHTML path, content rendered as text
assert(!$('#dream').querySelector('script'), 'no script injected');

// The readable edition is labelled, and the archive toggle only appears when
// the payload actually carries raw wording for this entry.
window.location.hash = '#dream=dream_id_202834';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert(/Readable/.test($('#dream .detail-meta').textContent), 'repaired text is marked with a one-word chip');
assert(!$('#dream .edition-toggle'), 'no dead "Show archive text" button when only the readable text is carried');

window.location.hash = '#dream=dream_id_197645';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
const editionToggle = $('#dream .edition-toggle');
assert(editionToggle, 'the archive toggle appears when the entry carries archive text');
const readableBody = $('#dream > .body').textContent;
assert(!readableBody.includes('out by flying'), 'readable edition shown first');
editionToggle.click();
await new Promise((r) => setTimeout(r, 20));
assert($('#dream > .body').textContent.includes('out by flying'), 'toggle swaps in the archive wording');
assert(editionToggle.textContent === 'Show readable edition', 'toggle offers the way back');
editionToggle.click();
await new Promise((r) => setTimeout(r, 20));
assert($('#dream > .body').textContent === readableBody, 'toggle restores the readable text');

// Lucidity appears once: the stronger tracker/metadata chip replaces the
// keyword badge, and the lore strip no longer repeats it as a second pill.
window.location.hash = '#dream=dream_id_211436';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#dream .detail-meta .badge-lucid')?.textContent === 'Lucid', 'tracker-lucid entry shows one Lucid chip');
assert(!$('#dream .pill-lucid'), 'the lore strip does not repeat the lucid marker');
assert(!/Lucid mentioned/.test($('#dream .detail-meta').textContent), 'the keyword badge is not shown as well');
window.location.hash = '#q=Iulia';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
const lucidCard = [...window.document.querySelectorAll('#results .card')]
  .find((card) => /A Hug, With Regret/.test(card.textContent));
assert(lucidCard, 'search finds the lucid entry card');
assert(lucidCard.querySelectorAll('.badge-lucid').length === 1, 'cards show exactly one lucid marker');
assert(!lucidCard.querySelector('.pill-lucid'), 'cards do not repeat lucidity as a pill');
window.location.hash = '#dream=dream_id_218712';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert($('#dream .detail-meta .badge-lucid')?.textContent === 'Lucid mentioned',
  'a keyword-only entry still says Lucid mentioned');

// drafts detail
window.location.hash = '#dream=spreadsheet_5star_2017_action_romance';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
assert(/draft/i.test($('#dream').textContent), 'draft entry shows draft notice');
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

// Insights: Top 10 Longest Dreams.
window.location.hash = '#view=insights';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 50));
const longestHeading = [...window.document.querySelectorAll('#panel-view .section-heading')]
  .find((heading) => heading.textContent === 'Top 10 Longest Dreams');
assert(longestHeading, 'Insights has a Top 10 Longest Dreams shelf');
const longestGrid = longestHeading.nextElementSibling.nextElementSibling;
assert(longestGrid.classList.contains('grid-2'), 'longest shelf uses the Top 10 grid');
const longestCards = [...longestGrid.querySelectorAll('.panel-card')];
assert(longestCards.length === 10, 'longest shelf lists exactly ten dreams: ' + longestCards.length);
const longestWords = longestCards.map((card) => Number(card.querySelector('p').textContent.match(/([\d,]+) words/)[1].replace(/,/g, '')));
assert(longestWords.every((n, i) => i === 0 || longestWords[i - 1] >= n), 'Top 10 lengths descend: ' + longestWords.join(','));
assert(longestCards[0].textContent.includes('SERENDIPITY'), 'SERENDIPITY is the longest dream');
assert([...window.document.querySelectorAll('#panel-view a')]
  .some((a) => a.getAttribute('href') === '#sort=longest' && /Sort the whole journal by length/.test(a.textContent)),
  'Insights links to the longest-first sort');

// Add Entry counts words while composing, with the same rule as the archive.
const addEntryForm = $('#add-entry');
const contentField = addEntryForm.querySelector('textarea[name="content"]');
contentField.value = "one two three don't half-remembered — five";
contentField.dispatchEvent(new window.Event('input'));
assert($('#content-word-count').textContent === '6 words', 'Add Entry counts dream words live: ' + $('#content-word-count').textContent);
const commentsField = addEntryForm.querySelector('textarea[name="additional_author_text"]');
commentsField.value = 'a b';
commentsField.dispatchEvent(new window.Event('input'));
assert($('#comments-word-count').textContent === '2 words', 'Add Entry counts author comments live');
addEntryForm.reset();
await new Promise((r) => setTimeout(r, 20));
assert($('#content-word-count').textContent === '0 words', 'Add Entry counters reset with the form');

// --- Per-entry static pages, browse index, sitemap, 404 -------------------
const readPage = (rel) => readFileSync(`${root}docs/${rel}`, 'utf8');

const entryHtml = readPage('dreams/dream_id_215117/index.html');
const entryDom = new JSDOM(entryHtml, { url: 'https://mister-g-lu.github.io/Dream-Journal/dreams/dream_id_215117/' });
const entryDoc = entryDom.window.document;
assert(entryDoc.querySelector('h1').textContent === 'Doki Doki Jimmy Neutron Club', 'entry page has the dream title as h1');
assert(entryDoc.querySelectorAll('.body p').length >= 2, 'entry page splits the dream into paragraphs');
assert(entryDoc.querySelector('link[rel="canonical"]').getAttribute('href').endsWith('/dreams/dream_id_215117/'),
  'entry page canonical is the page URL');
assert(entryDoc.querySelector('meta[property="og:image"]').getAttribute('content').endsWith('/assets/og-default.png'),
  'entry page has an OG image');
assert(entryDoc.querySelector('.provenance'), 'entry page states its provenance');
assert([...entryDoc.querySelectorAll('a')].some((a) => a.getAttribute('href') === '../../index.html#dream=dream_id_215117'),
  'entry page links back into the interactive viewer');

// A format-break entry keeps its line structure as separate paragraphs.
const programDoc = new JSDOM(readPage('dreams/dream_id_203219/index.html')).window.document;
const programLines = [...programDoc.querySelectorAll('.body p')].map((p) => p.textContent);
assert(programLines.length === 9, 'pseudo-code entry renders 9 separate lines: ' + programLines.length);
assert(programLines.includes('Dream begin.') && programLines.includes('End program.'),
  'pseudo-code entry keeps its begin/end lines');

// A textless record says so instead of inventing text.
const stubDoc = new JSDOM(readPage('dreams/dream_id_224116/index.html')).window.document;
assert(/No dream text was recovered/.test(stubDoc.querySelector('.body').textContent),
  'textless entry states that no text was recovered');
assert(/Owner-supplied metadata/.test(stubDoc.querySelector('.entry-meta').textContent),
  'textless entry carries its content status');
const stubStatus = stubDoc.querySelector('.entry-meta .badge-missing');
assert(/no dream text was recovered/i.test(stubStatus.getAttribute('title') || ''),
  'the status chip keeps the full explanation on hover');

// The browse index lists every dream and links to the pages.
const browseDoc = new JSDOM(readPage('dreams/index.html')).window.document;
const browseLinks = browseDoc.querySelectorAll('.dream-years a');
assert(browseLinks.length === 1037, 'browse index lists every dream: ' + browseLinks.length);
assert([...browseLinks].every((a) => a.getAttribute('href').endsWith('/index.html')), 'browse links open the static pages');

// Discovery surfaces exist and agree with the page count.
const sitemap = readPage('sitemap.xml');
assert((sitemap.match(/<loc>/g) || []).length === 1039, 'sitemap lists home, browse index and every dream');
assert(readPage('robots.txt').includes('Sitemap: https://mister-g-lu.github.io/Dream-Journal/sitemap.xml'),
  'robots.txt points at the sitemap');
const missing = new JSDOM(readPage('404.html')).window.document;
assert(missing.querySelector('#nf-search'), '404 page offers a search box');
assert(missing.querySelector('meta[name="robots"]').getAttribute('content') === 'noindex', '404 page is noindex');

// The detail view offers a permalink to the dream's own static page.
window.location.hash = '#dream=dream_id_215117';
window.dispatchEvent(new window.Event('hashchange'));
await new Promise((r) => setTimeout(r, 60));
const permalink = [...window.document.querySelectorAll('#dream a')].find((a) => a.textContent === 'Permalink');
assert(permalink && permalink.getAttribute('href') === 'dreams/dream_id_215117/index.html',
  'detail view links to the dream page: ' + (permalink && permalink.getAttribute('href')));

console.log('\nAll static-site smoke tests passed.');
