// Smoke-test the Timeline, Story Arcs, Codex, Insights, new filter chips,
// detail lore strips, AQUARIUS Web Audio motif, and Konami Code easter egg.
// Usage: NODE_PATH=/tmp/dj-test/node_modules node tests/static_site_lore_smoke.mjs
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { JSDOM } = require(process.env.JSDOM_PATH || 'jsdom');

const root = new URL('..', import.meta.url).pathname;
const html = readFileSync(`${root}docs/index.html`, 'utf8');
const match = html.match(/src="(data\/[a-f0-9]+\/entries\.js)"/);
if (!match) throw new Error('docs/index.html has no data script; run scripts/build_static_site.py');

const appSrc = readFileSync(`${root}web/app.js`, 'utf8');
if (/\.\s*innerHTML\s*=/.test(appSrc) || /\.\s*outerHTML\s*=/.test(appSrc) || /insertAdjacentHTML/.test(appSrc)) {
  throw new Error('FAIL: web/app.js must never assign innerHTML/outerHTML/insertAdjacentHTML');
}
console.log('ok - web/app.js has zero innerHTML/outerHTML/insertAdjacentHTML usage');

const dom = new JSDOM(html.replace(/<script[^>]*><\/script>/g, ''), { url: 'https://example.test/' });
const { window } = dom;
globalThis.window = window;
globalThis.document = window.document;
globalThis.Node = window.Node;
globalThis.location = window.location;
globalThis.history = window.history;
window.scrollTo = () => {};

// Mock minimal Web Audio API to exercise the AQUARIUS motif button.
const playedFreqs = [];
let ctxClosed = false;
window.AudioContext = class MockAudioContext {
  constructor() { this.currentTime = 0; this.destination = {}; }
  createOscillator() {
    const osc = {
      type: 'sine',
      frequency: { setValueAtTime: (f) => { if (osc.type === 'sine') playedFreqs.push(f); } },
      connect() {},
      start() {},
      stop() {},
    };
    return osc;
  }
  createGain() {
    return {
      gain: { setValueAtTime() {}, linearRampToValueAtTime() {}, exponentialRampToValueAtTime() {} },
      connect() {},
    };
  }
  close() { ctxClosed = true; }
};

window.eval(readFileSync(`${root}docs/${match[1]}`, 'utf8'));
window.eval(appSrc);

const $ = (sel) => window.document.querySelector(sel);
const $$ = (sel) => [...window.document.querySelectorAll(sel)];
const assert = (cond, msg) => { if (!cond) throw new Error('FAIL: ' + msg); else console.log('ok -', msg); };
const go = (hash) => {
  window.location.hash = hash;
  window.dispatchEvent(new window.HashChangeEvent('hashchange'));
};

await new Promise((r) => setTimeout(r, 30));

// 1. Search filter chips
for (const [name, expectedMin] of [
  ['lucid', 138],
  ['landmark', 30],
  ['milestone', 7],
  ['in_arc', 15],
  ['format_break', 3],
]) {
  go(`#only=${name}`);
  const m = $('#summary').textContent.match(/^([\d,]+) dream/);
  const n = m ? Number(m[1].replace(/,/g, '')) : 0;
  assert(n >= expectedMin, `chip ${name} matches ${n} (>= ${expectedMin})`);
}
assert($('#summary').textContent.startsWith('3 dreams'), 'format_break matches exactly 3 recovered entries');

// Also test era filter in Search
go('#era=renaissance');
assert(!$('#active-scope').hidden, 'era filter banner shown in search');
assert($('#active-scope').textContent.includes('Renaissance'), 'era banner names Renaissance');
$('#clear').click();
assert($('#active-scope').hidden, 'clear removes era filter');

// 2. Timeline view — vendored vis-timeline shell, inspector, 68 events, 15 eras & 19 milestones
let visMockCreated = 0;
let visMockDestroyed = 0;
let visLastItems = [];
let visLastGroups = [];
window.vis = {
  DataSet: class MockDataSet {
    constructor(arr = []) { this._rows = [...arr]; }
    add(row) { this._rows.push(row); }
    get(id) { return this._rows.find((r) => r.id === id) || null; }
  },
  Timeline: class MockTimeline {
    constructor(host, ds, groups, opts) {
      visMockCreated += 1;
      visLastItems = ds._rows;
      visLastGroups = groups._rows;
      this._handlers = {};
      const marker = document.createElement('div');
      marker.className = 'vis-timeline';
      // Exercise the DOM-node template & groupTemplate callbacks to confirm zero HTML strings
      for (const g of visLastGroups) {
        const node = opts.groupTemplate(g);
        if (!(node instanceof window.Node)) throw new Error('groupTemplate must return a DOM Node');
      }
      for (const it of visLastItems) {
        const node = opts.template(it);
        if (!(node instanceof window.Node)) throw new Error('template must return a DOM Node');
      }
      host.appendChild(marker);
    }
    on(name, fn) { this._handlers[name] = fn; }
    setSelection() {}
    setWindow() {}
    getWindow() { return { start: new Date(2014, 0, 1), end: new Date(2021, 7, 1) }; }
    zoomIn() {}
    zoomOut() {}
    focus() {}
    redraw() {}
    destroy() { visMockDestroyed += 1; }
  },
};

go('#view=timeline');
await new Promise((r) => setTimeout(r, 20));
assert(!$('#panel-view').hidden && $('#search').hidden, 'timeline switches out search form');
assert($('#vis-timeline-host .vis-timeline') !== null, 'vis-timeline mounts inside #vis-timeline-host');
assert(visLastGroups.length === 9, `swimlanes creates 9 tracks (eras + 7 groups + milestones, got ${visLastGroups.length})`);
assert(visLastItems.filter((i) => i.type === 'background').length === 15, '15 era background bands passed to vis-timeline');
assert(visLastItems.filter((i) => i._kind === 'era').length === 15, '15 clickable era range bars passed to vis-timeline');
assert(visLastItems.filter((i) => i._kind === 'event').length === 68, '68 event box items passed to vis-timeline');
assert(visLastItems.filter((i) => i._kind === 'milestone').length === 18, '18 dated milestone pins passed to vis-timeline');
assert($$('.era-card').length === 15, 'chronological index lists all 15 named eras');
assert($$('.event-item').length === 68, `timeline renders all 68 events (got ${$$('.event-item').length})`);
assert($('#panel-view').textContent.includes('Showing 68 of 68 timeline events across 15 named eras'), 'timeline status counts 68/68');
assert($$('.data-table tbody tr').length === 19, 'milestones ladder has 19 rows');

// Clicking "Locate on timeline" updates the selection inspector
const locateBtn = $('.event-item .tl-locate-btn');
locateBtn.click();
assert($('#tl-inspector h3') !== null && $('#tl-inspector').textContent.length > 20, 'inspector populates when locating an event');

// Toggle Compact layout & verify prior instance destroyed cleanly
const compactBtn = $$('.tl-toolbar button').find((b) => b.textContent === 'Compact');
compactBtn.click();
await new Promise((r) => setTimeout(r, 20));
assert(visLastGroups.length === 3, `compact layout collapses to 3 tracks (eras + events + milestones, got ${visLastGroups.length})`);
assert(visMockDestroyed >= 1, 'previous vis-timeline instance destroyed on re-render');

// Filter timeline by group & tone
go('#view=timeline&group=masterminds-arc');
assert($$('.event-item').length === 11, `masterminds-arc group shows 11 events (got ${$$('.event-item').length})`);
go('#view=timeline&tone=nightmare');
assert($$('.event-item').length > 0 && $$('.event-item').length < 68, `nightmare tone filter works (${$$('.event-item').length})`);
go('#view=timeline&era=great-period');
assert($$('.era-card').length === 1 && $('.era-card h3').textContent === 'Great Period', 'single era filter works');
go('#view=timeline&group=invalid-slug');
await new Promise((r) => setTimeout(r, 20));
assert($$('.event-item').length === 68, 'bogus group hash clamps back to all');
assert(visMockCreated === 3 && visMockDestroyed === 2, `stale async mounts skipped and active instances cleaned up (created=${visMockCreated}, destroyed=${visMockDestroyed})`);

// 3. Story Arc Reader
go('#view=arcs');
assert($$('.arc-card').length === 16, 'arcs view renders 11 main arcs + 5 sub-series = 16');
assert($('.streak-highlight') !== null, 'first 3-dream streak card is highlighted');
assert($$('.mystery-list li').length === 3, '3 unanswered plot mysteries rendered');
go('#view=arcs&arc_filter=main');
assert($$('.arc-card').length === 11, 'main arcs filter shows 11');
go('#view=arcs&arc_filter=ongoing');
assert($$('.arc-card').length === 8, 'ongoing arcs filter shows 8 (7 main + Future Self)');

// 4. Lore Codex (all 4 tabs)
go('#view=codex');
assert($$('.spark-svg').length === 3, '3 inline SVG monthly appearance sparklines rendered');
assert($('#panel-view').textContent.includes('23 logged') && $('#panel-view').textContent.includes('72 logged') && $('#panel-view').textContent.includes('49 logged'), 'sparkline totals exact (23/72/49)');
assert($$('.data-table')[0].querySelectorAll('tbody tr').length === 6, 'defeat scoreboard has 6 rows');

go('#view=codex&tab=powers');
assert($$('.panel-card').length === 68 && window.DREAM_DATA.lore.powers.length === 68, `all 68 powers rendered (got ${$$('.panel-card').length})`);
assert(!$('#panel-view').textContent.includes('[object '), 'no stringified DOM nodes in powers view');
assert($('#panel-view a[href="https://onlinesequencer.net/1736967"]') !== null, 'OnlineSequencer link present for "22" power');
go('#view=codex&tab=powers&cat=implied');
assert($$('.panel-card').length === 13 && $$('.exception-note').length === 13, '13 implied powers each display EXCEPTION note');
go('#view=codex&tab=powers&trig=left_hand');
assert($$('.panel-card').length >= 6, `left_hand trigger filter matches ${$$('.panel-card').length}`);

go('#view=codex&tab=skills');
assert($('#panel-view').textContent.includes('Antagonistic Alter-dimension') && $('#panel-view').textContent.includes('Arachnophobia'), 'skills (lies) and weaknesses (phobias) rendered');

go('#view=codex&tab=profile');
assert($('#panel-view').textContent.includes('Short Analysis') && $$('.panel-card').length === 8, 'profile shows real/dream bios + 6 stat cards');

// 5. Insights & Live 5-Star Analytics
go('#view=insights');
assert($$('.rank-badge').length === 20, 'favorites and longest-dream shelves each render 10 ranks');
assert($('#panel-view').textContent.includes('Top 10 Longest Dreams'), 'longest-dream shelf rendered');
assert($('#panel-view').textContent.includes('54.3%'), 'live lucidity computes 54.3% (57 of 105)');
assert($('#panel-view').textContent.includes('~51%'), 'compares against 2019 essay ~51%');
assert($('#panel-view').textContent.includes('Lipogram Story') && $('#panel-view').textContent.includes('The Program'), 'format-break showcase rendered');
assert($('#panel-view').textContent.includes('Theory 4'), 'all 4 theories rendered');
assert($('#panel-view').textContent.includes('Final SCP-682 Termination Log'), 'discrepancies listed');

// 6. Detail view: lore strip, discrepancy callout, Prev/Next in Arc, AQUARIUS Web Audio motif
go('#dream=dream_id_217674');
assert($('.discrepancy-box') !== null, 'dream_id_217674 displays date discrepancy notice');
assert($('.lore-strip') !== null, 'dream_id_217674 displays lore strip');

go('#dream=dream_id_211272');
assert($('.arc-nav') !== null, 'dream_id_211272 (Dedication) displays Prev/Next in Arc');
assert($('.arc-nav').textContent.includes('Building a City') && $('.arc-nav').textContent.includes('Hypnotism by Flame'), '3-dream streak prev/next links work');

go('#dream=dream_id_228521');
const motifBtn = $('.motif-btn');
assert(motifBtn !== null, 'AQUARIUS shows Web Audio motif preview button');
motifBtn.click();
assert(motifBtn.getAttribute('aria-pressed') === 'true', 'motif button toggles to playing state');
assert(playedFreqs.length === 3 && Math.round(playedFreqs[0]) === 370 && Math.round(playedFreqs[1]) === 330 && Math.round(playedFreqs[2]) === 294, `plays exact F#4/E4/D4 motif (${playedFreqs.join(', ')})`);
motifBtn.click();
assert(ctxClosed && motifBtn.getAttribute('aria-pressed') === 'false', 'stop button closes AudioContext cleanly');

// Verify navigation stops playback if started again
ctxClosed = false;
motifBtn.click();
go('#');
assert(ctxClosed, 'navigating away stops motif playback');

// 7. Konami Code easter egg (ignored inside search input, triggered outside, dismissed via Escape)
const seq = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight', 'b', 'a'];
for (const key of seq) {
  $('#query').dispatchEvent(new window.KeyboardEvent('keydown', { key, bubbles: true }));
}
assert($('#konami-banner').hidden, 'Konami code ignored while typing in search input');

for (const key of seq) {
  window.document.body.dispatchEvent(new window.KeyboardEvent('keydown', { key, bubbles: true }));
}
assert(!$('#konami-banner').hidden, 'Konami code reveals defense banner');
window.document.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
assert($('#konami-banner').hidden, 'Escape dismisses Konami banner');

// 8. Title alias search (PERFECTION / Sportsfection / SPORTSFECT)
go('#q=sportsfect');
assert($('#summary').textContent.includes('1 dream match'), 'alias search finds PERFECTION via SPORTSFECT');

// 9. Ensure zero stringified DOM nodes ([object ...]) across every panel view
for (const h of ['#view=timeline', '#view=arcs', '#view=codex', '#view=codex&tab=skills', '#view=codex&tab=profile', '#view=insights', '#dream=dream_id_228521', '#dream=spreadsheet_5star_2017_action_romance']) {
  go(h);
  assert(!window.document.body.textContent.includes('[object '), `no stray [object ...] in ${h}`);
}

console.log('\nAll lore, timeline, codex, insights, audio, and Konami smoke tests passed.');
