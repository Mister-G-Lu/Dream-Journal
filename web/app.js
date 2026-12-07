/* Dream Journal search app.
 * Reads window.DREAM_DATA, written by scripts/build_static_site.py.
 * Works from GitHub Pages, any static host, or a plain file:// open.
 */
(() => {
  'use strict';

  const addEntry = document.getElementById('add-entry');
  let draftId;
  addEntry.addEventListener("reset", () => {
    draftId = undefined;
    document.getElementById("add-entry-status").textContent = "";
  });
  addEntry.addEventListener('submit', (event) => {
    event.preventDefault();
    const fields = new FormData(addEntry);
    const title = fields.get('title').trim();
    const content = fields.get('content').trim();
    const status = document.getElementById('add-entry-status');
    if (!title || !content) {
      status.textContent = 'Enter a title and dream text before downloading.';
      addEntry.elements.namedItem(title ? 'content' : 'title').focus();
      return;
    }
    if (!draftId) {
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      draftId = 'local_' + Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('');
    }
    const entry = {
      record_id: draftId,
      title,
      date: fields.get('date') || null,
      content,
      additional_author_text: fields.get('additional_author_text').trim(),
    };
    downloadFile('dream-entry.json', 'application/json', JSON.stringify(entry, null, 2) + '\n');
    status.textContent = 'Download requested. Import the file using the command below. Clear the form to start a separate entry.';
  });

  const PAGE_SIZE = 20;
  const STATUS = {
    journal_full_text: { label: "Journal entry", tone: "normalized", note: "Added directly to this journal, not recovered from an archive." },
    machulsky61_full_text_normalized: {
      label: 'Full text (normalized)',
      tone: 'normalized',
      note: 'Complete-length text from the machulsky61 scrape. Upstream preprocessing lowercased it, stripped punctuation and apostrophes, and removed digits, so years, quantities and scores can be missing.',
    },
    metadata_only: {
      label: 'Metadata only',
      tone: 'missing',
      note: 'Only this dream’s title, date and listing data survive in the backup. The dream text was not recovered.',
    },
    spreadsheet_events_draft: {
      label: 'Draft · spreadsheet only',
      tone: 'draft',
      note: 'Not the author’s prose. This entry is a reconstruction built only from the “Five star dream’s” spreadsheet: event beats, colour/feel notes and comments.',
    },
    archive_profile_excerpt_truncated: {
      label: 'Archive excerpt · cut off',
      tone: 'partial',
      note: 'Text recovered from an Internet Archive capture of a profile or list page, where it was cut off mid-sentence.',
    },
    archive_profile_excerpt_as_shown: {
      label: 'Archive excerpt',
      tone: 'partial',
      note: 'Text recovered from an Internet Archive capture of a profile or list page; it may be only the visible excerpt.',
    },
    indexed_full_text: {
      label: 'Indexed full text',
      tone: 'good',
      note: 'Transcribed from a search-engine result snippet that showed the full body.',
    },
    indexed_full_text_with_additional_comment: {
      label: 'Indexed full text + comment',
      tone: 'good',
      note: 'Transcribed from a search-engine result snippet that showed the body plus the author’s comment.',
    },
    title_only: {
      label: 'Title only',
      tone: 'missing',
      note: 'Only the title survives in the backup.',
    },
    user_supplied_excerpt: {
      label: 'Recovered excerpt',
      tone: 'partial',
      note: 'A recovered snippet supplied by the user, preserved verbatim. It begins partway through the dream and is not the complete entry; the original page was not independently retrieved.',
    },
    excerpt: {
      label: 'Excerpt',
      tone: 'partial',
      note: 'An excerpt of the dream, not necessarily its full length.',
    },
  };
  const SORTS = new Set(['source', 'newest', 'oldest', 'dream_id']);
  const ONLY = new Set(['five_star', 'has_text', 'drafts', 'lucid_mentioned', 'lucidity_score', 'tracker_lucid', 'non_draft_text']);

  const data = window.DREAM_DATA;
  const entries = (data && Array.isArray(data.entries)) ? data.entries : [];
  const meta = (data && data.meta) || {};
  const fmt = new Intl.NumberFormat();

  /** Lowercased search text for one entry, cached on first use. */
  function haystack(e) {
    if (e._hay) return e._hay;
    // `notes` and `source_type` are excluded on purpose: the same backup boilerplate
    // ("entity fragments such as 'quot'", "machulsky61") is repeated on ~800 entries
    // and would make those words match almost everything.
    const parts = [e.title, e.also_known_as, e.record_id, e.date, e.date_text, e.rating,
      e.content, e.additional_author_text];
    const m = e.dreamjournal_metadata;
    if (m) {
      for (const [key, value] of Object.entries(m)) {
        if (value === null || value === '' || value === undefined) continue;
        if (key === 'rating' && e.rating === '5/5') continue; // the 5/5 tracker wins
        parts.push(Array.isArray(value) ? value.join(' ') : String(value));
      }
      if (m.lucidity != null) parts.push('lucid');
      if (m.rating != null) parts.push(`${m.rating}/5`);
    }
    const fs = e.five_star_spreadsheet;
    if (fs) {
      parts.push('5/5 five star');
      for (const value of Object.values(fs)) {
        if (value === null || value === '' || value === undefined) continue;
        if (Array.isArray(value)) parts.push(value.join(' '));
        else if (typeof value !== 'object') parts.push(String(value));
      }
    }
    e._hay = parts.filter(Boolean).join('\n').toLowerCase();
    return e._hay;
  }

  function tokenize(query) {
    const terms = [];
    const re = /"([^"]+)"|(\S+)/g;
    let m;
    while ((m = re.exec(query || ''))) terms.push((m[1] || m[2]).toLowerCase());
    return terms.slice(0, 12);
  }

  function matches(e, terms, filters) {
    if (filters.only.has('five_star') && e.rating !== '5/5') return false;
    if (filters.only.has('has_text') && !e.content) return false;
    if (filters.only.has('drafts') && e.content_status !== 'spreadsheet_events_draft') return false;
    if (filters.only.has('lucid_mentioned') && !e.lucid_keyword_mentioned) return false;
    if (filters.only.has('lucidity_score') && (e.dreamjournal_metadata?.lucidity == null)) return false;
    if (filters.only.has('tracker_lucid') && e.five_star_spreadsheet?.lucid_in_sheet !== true) return false;
    if (filters.only.has('non_draft_text') && (!e.content || e.content_status === 'spreadsheet_events_draft')) return false;
    if (filters.status && e.content_status !== filters.status) return false;
    if (filters.source && e.source_type !== filters.source) return false;
    if (filters.rating) {
      if (filters.rating === 'tracker5' && e.rating !== '5/5') return false;
      if (filters.rating.startsWith('score:') && Number(e.dreamjournal_metadata?.rating) !== Number(filters.rating.slice(6))) return false;
    }
    if (filters.yearFrom || filters.yearTo) {
      const year = Number(String(e.date || '').slice(0, 4));
      if (!year || (filters.yearFrom && year < Number(filters.yearFrom)) || (filters.yearTo && year > Number(filters.yearTo))) return false;
    }
    if (!terms.length) return true;
    const hay = haystack(e);
    return terms.every((t) => hay.includes(t));
  }

  function relevance(e, terms) {
    const title = (e.title || '').toLowerCase();
    const extra = [(e.date_text || ''), (e.date || ''), (e.record_id || '')].join(' ').toLowerCase();
    const hay = haystack(e);
    let score = 0;
    for (const t of terms) {
      if (title.includes(t)) score += 12;
      if (extra.includes(t)) score += 5;
      if (terms.length > 1 && (e.title || '').toLowerCase() === t) score += 8;
      let count = 0;
      let i = hay.indexOf(t);
      while (i !== -1 && count < 12) { count += 1; i = hay.indexOf(t, i + t.length); }
      score += Math.min(count, 12);
    }
    if (e.rating === '5/5') score += 2;
    return score;
  }

  const numericId = (e) => {
    const m = /^dream_id_(\d+)$/.exec(e.record_id || '');
    return m ? Number(m[1]) : null;
  };
  const dateKey = (e) => e.date || '';

  function sortEntries(list, sort, terms) {
    const copy = list.slice();
    if (terms.length) {
      const scores = new Map(copy.map((e) => [e, relevance(e, terms)]));
      copy.sort((a, b) => (scores.get(b) - scores.get(a)) || (a._order - b._order));
      return copy;
    }
    if (sort === 'source') return copy; // dataset order is already source order
    if (sort === 'newest' || sort === 'oldest') {
      const sign = sort === 'newest' ? -1 : 1;
      copy.sort((a, b) => {
        const da = dateKey(a);
        const db = dateKey(b);
        if (da && db) return sign * da.localeCompare(db) || (a._order - b._order);
        if (da) return -1; // dated before undated
        if (db) return 1;
        return a._order - b._order;
      });
      return copy;
    }
    // dream_id
    copy.sort((a, b) => {
      const ia = numericId(a);
      const ib = numericId(b);
      if (ia !== null && ib !== null) return ia - ib;
      if (ia !== null) return -1;
      if (ib !== null) return 1;
      const da = dateKey(a) || '9999';
      const db = dateKey(b) || '9999';
      return da.localeCompare(db) || (a.record_id || '').localeCompare(b.record_id || '');
    });
    return copy;
  }

  /* ---------- small DOM helpers (no innerHTML anywhere) ---------- */

  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    if (props) {
      for (const [key, value] of Object.entries(props)) {
        if (value === null || value === undefined || value === false) continue;
        if (key === 'class') node.className = value;
        else if (key === 'text') node.textContent = value;
        else if (key === 'html') throw new Error('innerHTML is not allowed');
        else if (key.startsWith('on') && typeof value === 'function') node.addEventListener(key.slice(2), value);
        else if (key === 'dataset') Object.assign(node.dataset, value);
        else node.setAttribute(key, value);
      }
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  function highlight(text, terms) {
    if (!terms.length) return document.createTextNode(text);
    const frag = document.createDocumentFragment();
    const re = new RegExp(`(${terms.map(escapeRe).join('|')})`, 'gi');
    let last = 0;
    let m;
    let guard = 0;
    while ((m = re.exec(text)) && guard < 200) {
      guard += 1;
      if (!m[0]) { re.lastIndex += 1; continue; }
      if (m.index > last) frag.append(text.slice(last, m.index));
      frag.append(el('mark', { text: m[0] }));
      last = m.index + m[0].length;
    }
    if (last < text.length) frag.append(text.slice(last));
    return frag;
  }

  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  function formatDate(iso) {
    if (!iso) return '';
    let m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
    if (m) return `${Number(m[3])} ${MONTHS[Number(m[2]) - 1].slice(0, 3)} ${m[1]}`;
    m = /^(\d{4})-(\d{2})$/.exec(iso);
    if (m) return `${MONTHS[Number(m[2]) - 1]} ${m[1]}`;
    return iso;
  }

  function shortDate(e) {
    if (e.date) return formatDate(e.date);
    if (e.date_text) return e.date_text.length > 46 ? e.date_text.slice(0, 44).trimEnd() + '…' : e.date_text;
    return 'Date unknown';
  }

  function statusInfo(e) {
    return STATUS[e.content_status] || { label: e.content_status || 'Unknown status', tone: 'missing', note: '' };
  }

  function statusBadge(e) {
    const info = statusInfo(e);
    return el('span', { class: `badge badge-${info.tone}`, text: info.label, title: info.note });
  }

  function ratingBadge(e) {
    return e.rating === '5/5' ? el('span', { class: 'badge badge-star', text: '★ 5/5', title: 'Labelled 5/5 in the author’s own spreadsheet tracker' }) : null;
  }

  function lucidMentionBadge(e) {
    return e.lucid_keyword_mentioned
      ? el('span', { class: 'badge badge-lucid', text: 'Lucid mentioned', title: 'The exact word “lucid” appears in the title, text, or author comment. This keyword marker does not verify that the dream itself was lucid; spreadsheet drafts are reconstructions, not original prose.' })
      : null;
  }

  function trackerTitle(e) {
    const fs = e.five_star_spreadsheet;
    return (fs && (fs.inferred_title || fs.spreadsheet_label)) || null;
  }

  function recordLabel(e) {
    return e.title || trackerTitle(e) || `Untitled · ${(e.record_id || '').replace(/^dream_id_/, '#')}`;
  }

  function titleSource(e) {
    return (!e.title && trackerTitle(e)) ? 'Title from the author’s 5/5 tracker' : null;
  }

  function excerptAround(e, terms) {
    const source = e.content || e.additional_author_text || e.notes
      || (e.five_star_spreadsheet && e.five_star_spreadsheet.plot_summary) || '';
    if (!source) return '';
    const lower = source.toLowerCase();
    let pos = -1;
    for (const t of terms) {
      const i = lower.indexOf(t);
      if (i >= 0 && (pos < 0 || i < pos)) pos = i;
    }
    const width = 240;
    if (pos < 0) return source.length > width ? source.slice(0, width).trimEnd() + '…' : source;
    const start = Math.max(0, pos - 80);
    const end = Math.min(source.length, start + width);
    return (start ? '…' : '') + source.slice(start, end).trim() + (end < source.length ? '…' : '');
  }

  /* ------------------------------ state ------------------------------ */

  const state = { q: '', page: 1, sort: 'source', only: new Set(), status: '', source: '', rating: '', yearFrom: '', yearTo: '', dream: null };
  let lastWritten = null;

  function stateToParams() {
    const p = new URLSearchParams();
    if (state.q) p.set('q', state.q);
    if (state.page > 1) p.set('page', String(state.page));
    if (state.sort !== 'source') p.set('sort', state.sort);
    if (state.only.size) p.set('only', [...state.only].join(','));
    if (state.status) p.set('status', state.status);
    if (state.source) p.set('source', state.source);
    if (state.rating) p.set('rating', state.rating);
    if (state.yearFrom) p.set('from', state.yearFrom);
    if (state.yearTo) p.set('to', state.yearTo);
    if (state.dream) p.set('dream', state.dream);
    return p;
  }

  function readParams() {
    const p = new URLSearchParams(location.hash.replace(/^#/, ''));
    state.q = (p.get('q') || '').slice(0, 200);
    const page = Number.parseInt(p.get('page') || '1', 10);
    state.page = Number.isFinite(page) && page > 0 ? page : 1;
    const sort = p.get('sort');
    state.sort = SORTS.has(sort) ? sort : 'source';
    state.only = new Set((p.get('only') || '').split(',').filter((x) => ONLY.has(x)));
    state.status = STATUS[p.get('status')] ? p.get('status') : '';
    state.source = entries.some((e) => e.source_type === p.get('source')) ? p.get('source') : '';
    const rating = p.get('rating') || '';
    state.rating = ['tracker5', 'score:1', 'score:2', 'score:3', 'score:4', 'score:5'].includes(rating) ? rating : '';
    const years = new Set(entries.map((e) => String(e.date || '').slice(0, 4)).filter((year) => /^[0-9]{4}$/.test(year)));
    state.yearFrom = years.has(p.get('from')) ? p.get('from') : '';
    state.yearTo = years.has(p.get('to')) ? p.get('to') : '';
    state.dream = p.get('dream') || null;
  }

  // After `state` is clamped/resolved during render, make the URL agree with the
  // state (e.g. a pasted #page=9999 becomes the real last page).
  function alignHash() {
    const hash = '#' + stateToParams().toString();
    if (hash === location.hash) return;
    if (hash === '#') {
      if (location.hash) {
        lastWritten = '#';
        try { history.replaceState(null, '', location.pathname + location.search); } catch (_) { location.hash = ''; }
      }
      return;
    }
    syncHash('replace');
  }

  function syncHash(mode) {
    const hash = '#' + stateToParams().toString();
    if (hash === '#' && !location.hash) return;
    if (hash === location.hash) return;
    lastWritten = hash;
    try {
      if (mode === 'push') history.pushState(null, '', hash);
      else history.replaceState(null, '', hash);
    } catch (_) {
      if (mode === 'push') location.hash = hash;
      else location.replace(hash);
    }
  }

  /* ---------------------------- rendering ---------------------------- */

  const $ = (sel) => document.querySelector(sel);

  function queryLabel(q) {
    return q ? `“${q}”` : 'these filters';
  }

  function currentResults() {
    const terms = tokenize(state.q);
    const filtered = entries.filter((e) => matches(e, terms, state));
    return { list: sortEntries(filtered, state.sort, terms), terms };
  }

  function populateFacetControls() {
    const fill = (select, values, emptyLabel) => {
      select.replaceChildren(el('option', { value: '', text: emptyLabel }));
      for (const value of values) select.append(el('option', { value, text: value }));
    };
    const statuses = [...new Set(entries.map((e) => e.content_status).filter(Boolean))]
      .sort((a, b) => (STATUS[a]?.label || a).localeCompare(STATUS[b]?.label || b));
    const sources = [...new Set(entries.map((e) => e.source_type).filter(Boolean))].sort();
    const years = [...new Set(entries.map((e) => String(e.date || '').slice(0, 4)).filter((year) => /^[0-9]{4}$/.test(year)))].sort();
    fill($('#status-filter'), statuses, 'Any status');
    fill($('#source-filter'), sources, 'Any source');
    fill($('#year-from'), years, 'Any');
    fill($('#year-to'), years, 'Any');
    for (const option of $('#status-filter').options) {
      if (option.value) option.textContent = STATUS[option.value]?.label || option.value;
    }
  }

  function chartGroup(title, note, rows) {
    const max = Math.max(1, ...rows.map(([, count]) => count));
    return el('section', { class: 'chart-group' },
      el('h3', { text: title }),
      el('p', { class: 'hint', text: note }),
      el('ol', { class: 'bar-list' }, rows.map(([label, count]) =>
        el('li', null,
          el('span', { class: 'bar-label', text: label }),
          el('progress', { max, value: count, 'aria-label': `${label}: ${count}` }),
          el('span', { class: 'bar-count', text: fmt.format(count) })))));
  }

  function renderCharts() {
    const byStatus = new Map();
    const byYear = new Map();
    const byScore = new Map();
    let trackerFive = 0;
    let lucidMentions = 0;
    let lucidityScores = 0;
    let trackerLucid = 0;
    let unknownDate = 0;
    for (const e of entries) {
      if (e.content_status) byStatus.set(e.content_status, (byStatus.get(e.content_status) || 0) + 1);
      const year = String(e.date || '').slice(0, 4);
      if (/^[0-9]{4}$/.test(year)) byYear.set(year, (byYear.get(year) || 0) + 1);
      else unknownDate += 1;
      const score = e.dreamjournal_metadata?.rating;
      if (score != null) byScore.set(String(score), (byScore.get(String(score)) || 0) + 1);
      if (e.rating === '5/5') trackerFive += 1;
      if (e.lucid_keyword_mentioned) lucidMentions += 1;
      if (e.dreamjournal_metadata?.lucidity != null) lucidityScores += 1;
      if (e.five_star_spreadsheet?.lucid_in_sheet === true) trackerLucid += 1;
    }
    const statusRows = [...byStatus].map(([key, count]) => [STATUS[key]?.label || key, count]).sort((a, b) => b[1] - a[1]);
    const yearRows = [...byYear].sort(([a], [b]) => a.localeCompare(b));
    const ratingRows = [...byScore].sort(([a], [b]) => Number(a) - Number(b)).map(([score, count]) => [`Dream Journal score ${score}/5`, count]);
    ratingRows.push(['Tracker label 5/5', trackerFive]);
    const evidenceRows = [
      ['Exact “lucid” word mention', lucidMentions],
      ['Lucidity score recorded', lucidityScores],
      ['Tracker marked lucid', trackerLucid],
    ];
    const charts = [
      chartGroup('Known dream years', `Only ${entries.length - unknownDate} of ${entries.length} entries have a year recorded; unknown dates are not inferred.`, yearRows),
      chartGroup('Text completeness / source status', 'Categories describe what survives in this backup, not the original site.', statusRows),
      chartGroup('Rating evidence', 'Dream Journal scores and the author’s separate 5/5 tracker are shown independently.', ratingRows),
      chartGroup('Lucid-related evidence', 'These measures are not interchangeable and do not alone prove a dream was lucid.', evidenceRows),
    ];
    $('#charts').replaceChildren(...charts);
  }

  function renderStats() {
    const counts = meta.counts || {};
    const items = [
      counts.entries ? `${fmt.format(counts.entries)} entries` : null,
      counts.with_text ? `${fmt.format(counts.with_text)} with dream text` : null,
      counts.five_star ? `${fmt.format(counts.five_star)} five-star` : null,
      counts.drafts ? `${fmt.format(counts.drafts)} spreadsheet drafts` : null,
      meta.dataset_version ? `dataset v${meta.dataset_version}` : null,
    ].filter(Boolean);
    $('#stats').replaceChildren(...items.map((text) => el('li', { text })));

    const bits = [];
    if (meta.retrieved_at) bits.push(`compiled ${meta.retrieved_at}`);
    if (meta.account_username) bits.push(`journal of ${meta.account_username}`);
    if (meta.limitations && meta.limitations.length) {
      const details = el('details', { class: 'limits' },
        el('summary', { text: `Known gaps and caveats (${meta.limitations.length})` }),
        el('ul', null, meta.limitations.map((text) => el('li', { text }))));
      $('#provenance').replaceChildren(document.createTextNode(bits.join(' · ')), details);
    } else {
      $('#provenance').textContent = bits.join(' · ');
    }
    renderCharts();
  }

  function renderCard(e, terms) {
    const params = stateToParams();
    params.set('dream', e.record_id);
    const open = el('a', { href: '#' + params.toString(), class: 'dream-link', dataset: { recordId: e.record_id } },
      el('span', { class: 'card-title' }, highlight(recordLabel(e), terms)));
    open.addEventListener('click', (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openDream(e.record_id);
    });

    const metaLine = el('p', { class: 'card-meta' },
      el('span', { text: shortDate(e) }),
      el('span', { class: 'dot', 'aria-hidden': 'true' }),
      e.record_id ? el('span', { text: e.record_id.replace(/^dream_id_/, '#') }) : null,
      ratingBadge(e),
      lucidMentionBadge(e),
      statusBadge(e));

    const excerpt = excerptAround(e, terms);
    return el('li', null,
      el('article', { class: 'card' },
        el('h3', { class: 'card-heading' }, open),
        metaLine,
        excerpt ? el('p', { class: 'excerpt' }, highlight(excerpt, terms)) : el('p', { class: 'excerpt muted', text: 'No dream text recovered for this entry.' })));
  }

  function safeExportEntry(e) {
    const copy = { ...e };
    delete copy._hay;
    delete copy._order;
    return copy;
  }

  function downloadFile(filename, type, text) {
    const blob = new Blob([text], { type });
    const url = URL.createObjectURL(blob);
    const link = el('a', { href: url, download: filename, hidden: true });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function exportFilters() {
    return {
      query: state.q,
      status: state.status || null,
      source: state.source || null,
      rating: state.rating || null,
      year_from: state.yearFrom || null,
      year_to: state.yearTo || null,
      only: [...state.only],
    };
  }

  function csvValue(value) {
    if (value === null || value === undefined) return '';
    const text = Array.isArray(value) || typeof value === 'object' ? JSON.stringify(value) : String(value);
    const safe = /^[\s]*[=+@-]/.test(text) ? `'${text}` : text;
    return `"${safe.replace(/"/g, '""')}"`;
  }

  function exportResults(format) {
    const list = currentResults().list;
    const stamp = new Date().toISOString().slice(0, 10);
    if (format === 'json') {
      const payload = { exported_at: new Date().toISOString(), filters: exportFilters(), entries: list.map(safeExportEntry) };
      downloadFile(`dream-journal-results-${stamp}.json`, 'application/json;charset=utf-8', JSON.stringify(payload, null, 2));
      return;
    }
    const columns = ['record_id', 'title', 'date', 'rating', 'content_status', 'source_type', 'lucid_keyword_mentioned', 'content', 'additional_author_text', 'original_excerpt', 'original_content_status', 'original_excerpt_truncated', 'notes', 'dreamjournal_metadata', 'five_star_spreadsheet', 'content_provenance', 'title_provenance', 'source_url'];
    const lines = [columns.join(','), ...list.map((e) => columns.map((key) => csvValue(e[key])).join(','))];
    downloadFile(`dream-journal-results-${stamp}.csv`, 'text/csv;charset=utf-8', `\uFEFF${lines.join('\r\n')}`);
  }

  function exportEntryMarkdown(e) {
    const fs = e.five_star_spreadsheet || {};
    const metadata = e.dreamjournal_metadata || {};
    const lines = [
      `# ${recordLabel(e)}`,
      '',
      `- Record ID: ${e.record_id || 'unknown'}`,
      `- Date: ${e.date_text || e.date || 'unknown'}`,
      `- Content status: ${STATUS[e.content_status]?.label || e.content_status || 'unknown'}`,
      `- Rating: ${e.rating || (metadata.rating == null ? 'not recorded' : `${metadata.rating}/5`)}${e.rating ? ' (tracker)' : ' (Dream Journal metadata)'}`,
      `- Lucid keyword mentioned: ${e.lucid_keyword_mentioned ? 'yes' : 'no'} (not a verified lucid-status label)`,
      `- Source type: ${e.source_type || 'unknown'}`,
      `- Source URL: ${e.source_url || 'not recorded'}`,
      '',
      '## Dream text',
      '',
      e.content || '_No dream text was recovered._',
    ];
    if (e.additional_author_text) lines.push('', '## Additional author text', '', e.additional_author_text);
    if (e.original_excerpt) lines.push('', '## Original pre-replacement text', '', e.original_excerpt);
    if (e.notes) lines.push('', '## Backup notes', '', e.notes);
    if (e.content_provenance) lines.push('', '## Content provenance', '', '```json', JSON.stringify(e.content_provenance, null, 2), '```');
    if (e.title_provenance) lines.push('', '## Title provenance', '', '```json', JSON.stringify(e.title_provenance, null, 2), '```');
    const tracker = [fs.spreadsheet_label && `Tracker label: ${fs.spreadsheet_label}`, fs.why_no_dataset_match && `Tracker note: ${fs.why_no_dataset_match}`].filter(Boolean);
    if (tracker.length) lines.push('', '## Tracker provenance', '', ...tracker);
    if (Object.keys(metadata).length) lines.push('', '## Dream Journal metadata', '', ...Object.entries(metadata).filter(([, value]) => value !== null && value !== undefined && value !== '').map(([key, value]) => `- ${key}: ${Array.isArray(value) ? value.join(', ') : value}`));
    downloadFile(`${(e.record_id || 'dream').replace(/[^a-z0-9_-]/gi, '-')}.md`, 'text/markdown;charset=utf-8', lines.join('\n'));
  }

  function renderList() {
    const { list, terms } = currentResults();
    const pages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
    state.page = Math.min(Math.max(1, state.page), pages);
    const slice = list.slice((state.page - 1) * PAGE_SIZE, state.page * PAGE_SIZE);

    $('#detail').hidden = true;
    $('#listing').hidden = false;
    // Don't clobber a query the user is still typing (input is debounced).
    if (document.activeElement !== $('#query')) $('#query').value = state.q;
    for (const box of document.querySelectorAll('#search input[type="checkbox"]')) {
      box.checked = state.only.has(box.name);
    }
    $('#sort').value = state.sort;
    $('#status-filter').value = state.status;
    $('#source-filter').value = state.source;
    $('#rating-filter').value = state.rating;
    $('#year-from').value = state.yearFrom;
    $('#year-to').value = state.yearTo;

    const hasFacets = Boolean(state.status || state.source || state.rating || state.yearFrom || state.yearTo);
    const hasActiveCriteria = Boolean(state.q || state.only.size || hasFacets);
    const summary = $('#summary');
    if (list.length === 0) {
      summary.replaceChildren(document.createTextNode('No dreams match '));
      summary.append(el('strong', { text: queryLabel(state.q) }));
      summary.append(document.createTextNode(state.q && state.only.size ? ' with these filters. ' : '. '));
      summary.append(document.createTextNode('Try fewer words or clear the search and filters.'));
    } else if (state.q) {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} match “${state.q}”.`;
    } else if (hasActiveCriteria) {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} match the current filters.`;
    } else {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} in this journal.`;
    }

    $('#clear').hidden = !state.q && !state.only.size && !hasFacets && state.sort === 'source';
    if (list.length) {
      summary.append(document.createTextNode(` Showing ${(state.page - 1) * PAGE_SIZE + 1}–${Math.min(state.page * PAGE_SIZE, list.length)}.`));
    }

    $('#results').replaceChildren(...slice.map((e) => renderCard(e, terms)));

    const pageInfo = $('#page');
    pageInfo.textContent = `Page ${fmt.format(state.page)} of ${fmt.format(pages)}`;
    $('#prev').disabled = state.page <= 1;
    $('#next').disabled = state.page >= pages;
    alignHash();
  }

  function openDream(id, mode = 'push') {
    returnToRecord = state.dream || id;
    state.dream = id;
    syncHash(mode);
    render();
  }

  function section(title, ...children) {
    return el('section', { class: 'dream-section' }, el('h3', { text: title }), ...children);
  }

  // CSS named colours the five-star tracker actually uses (plus the transparent
  // trick some sheets play). Unknown names fall back to the dotted-circle swatch.
  const KNOWN_COLORS = new Set(('aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue ' +
    'blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue ' +
    'darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid ' +
    'darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink ' +
    'deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold ' +
    'goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush ' +
    'lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey ' +
    'lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime ' +
    'limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen ' +
    'mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin ' +
    'navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise ' +
    'palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue ' +
    'saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow ' +
    'springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen').split(' '));

  // A first-word match lets real values like "Sky blue", "Dark red", "Gold" or
  // "Red (orange)" show a sensible swatch without maintaining a big mapping.
  function swatchColor(text) {
    if (typeof text !== 'string') return null;
    const words = text.toLowerCase().match(/[a-z]+/g) || [];
    for (const word of words) if (KNOWN_COLORS.has(word)) return word;
    return words[0] === 'transparent' ? 'transparent' : null;
  }

  function colorChips(values) {
    return el('span', { class: 'swatches' }, values.map((raw) => {
      const name = String(raw);
      const color = swatchColor(name);
      return el('span', null,
        el('i', color ? { style: `background:${color}` } : { class: 'swatch-unknown' }, null),
        document.createTextNode(name));
    }));
  }

  function fieldList(rows, { chips = [] } = {}) {
    const dl = el('dl', { class: 'fields' });
    for (const [label, value] of rows) {
      if (value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length)) continue;
      let content;
      if (chips.includes(label) && Array.isArray(value)) content = colorChips(value);
      else content = document.createTextNode(Array.isArray(value) ? value.join(', ') : String(value));
      dl.append(el('dt', { text: label }), el('dd', null, content));
    }
    return dl;
  }

  function fiveStarPanel(fs) {
    if (!fs) return null;
    const trend = Array.isArray(fs.rating_trend) && fs.rating_trend.length
      ? fs.rating_trend.map((n) => (Number.isInteger(n) ? String(n) : Number(n).toFixed(1))).join(' → ')
      : null;
    const rows = [
      ['Spreadsheet label', fs.spreadsheet_label],
      ['Also known as', fs.also_known_as],
      ['Plot summary', fs.plot_summary],
      ['Event beats', fs.events_listed],
      ['Colours', fs.colors],
      ['Genre', fs.genre],
      ['Mood', fs.mood],
      ['Emotions', fs.emotions],
      ['Dream size', fs.size_of_dream],
      ['Notable feature', fs.notable_feature],
      ['Powerful moment', fs.powerful_moment],
      ['Would redo', fs.want_to_redo],
      ['Inspiration', fs.inspiration],
      ['Dream sign', fs.dream_sign],
      ['Grouping', fs.grouping_of_5_of_5_dreams],
      ['Calendar slot', fs.calendar_slot],
      ['Rating trend', trend],
      ['Sheet notes', fs.sheet_notes],
      ['Comments', fs.spreadsheet_comments],
      ['Why there is no original text', fs.why_no_dataset_match],
      ['Match evidence', fs.match_evidence],
    ];
    return el('section', { class: 'dream-section starred' },
      el('h3', null, el('span', { class: 'star', text: '★' }), document.createTextNode(' Five-star tracker')),
      fieldList(rows, { chips: ['Colours'] }));
  }

  function metadataPanel(m) {
    if (!m) return null;
    const rows = [
      ['Lucidity', m.lucidity == null ? null : String(m.lucidity)],
      ['Rating', m.rating == null ? null : `${m.rating}/5`],
      ['Technique', m.technique],
      ['Intent', m.intent],
      ['Themes', m.themes],
      ['Characters', m.characters],
      ['Settings', m.settings],
      ['Emotions', m.emotions],
      ['Activities', m.activities],
      ['Cohesion', m.cohesion == null ? null : `${m.cohesion} (upstream artifact; often 1)`],
    ];
    const hasAnything = rows.some(([, v]) => v !== null && v !== undefined && v !== '');
    if (!hasAnything) return null;
    return el('section', { class: 'dream-section' },
      el('h3', { text: 'Dream Journal metadata' }),
      fieldList(rows.filter(([, v]) => v !== null && v !== undefined && v !== '')));
  }

  const RELATED_STOP = new Set(['the', 'and', 'with', 'from', 'into', 'this', 'that', 'other', 'very', 'some', 'many', 'much', 'more', 'less', 'dream', 'dreamer', 'person', 'people', 'friend', 'friends', 'stranger', 'familiar', 'unfamiliar', 'physical', 'expressive', 'communication', 'movement', 'interaction', 'outdoors', 'indoors', 'nature', 'fun', 'action']);

  function relatedFeatures(e) {
    const features = new Set();
    const add = (group, value) => {
      const values = Array.isArray(value) ? value : [value];
      for (const item of values) {
        for (const token of String(item || '').toLowerCase().match(/[a-z0-9]+/g) || []) {
          if (token.length < 3 || RELATED_STOP.has(token)) continue;
          features.add(`${group}:${token}`);
        }
      }
    };
    const m = e.dreamjournal_metadata || {};
    for (const key of ['themes', 'characters', 'settings', 'emotions', 'activities']) add(key, m[key]);
    const fs = e.five_star_spreadsheet || {};
    add('tracker', fs.events_listed);
    return features;
  }

  function relatedSection(entry) {
    const indexed = entries.map((e) => ({ e, features: relatedFeatures(e) }));
    const docFrequency = new Map();
    for (const item of indexed) for (const feature of item.features) docFrequency.set(feature, (docFrequency.get(feature) || 0) + 1);
    const current = relatedFeatures(entry);
    if (!current.size) return null;
    const candidates = [];
    for (const item of indexed) {
      if (item.e.record_id === entry.record_id) continue;
      const shared = [...current].filter((feature) => item.features.has(feature) && (docFrequency.get(feature) || 0) <= Math.max(12, entries.length * 0.18));
      if (!shared.length) continue;
      const score = shared.reduce((sum, feature) => sum + Math.log((entries.length + 1) / (docFrequency.get(feature) + 1)), 0);
      candidates.push({ ...item, shared, score });
    }
    candidates.sort((a, b) => b.score - a.score || a.e._order - b.e._order);
    if (!candidates.length) return null;
    return el('section', { class: 'dream-section related' },
      el('h3', { text: 'Related dreams' }),
      el('p', { class: 'hint', text: 'Suggestions use uncommon shared metadata and tracker tags; they are a navigation aid, not semantic matches.' }),
      el('ul', { class: 'related-list' }, candidates.slice(0, 5).map(({ e, shared }) => {
        const params = stateToParams();
        params.set('dream', e.record_id);
        const link = el('a', { href: '#' + params.toString(), text: recordLabel(e) });
        link.addEventListener('click', (event) => {
          if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          openDream(e.record_id);
        });
        return el('li', null,
          link,
          el('span', { class: 'fineprint', text: ` · shared: ${shared.slice(0, 3).map((x) => x.replace(':', ' / ')).join(', ')}` }));
      })));
  }

  function renderDetail() {
    const entry = entries.find((e) => e.record_id === state.dream);
    $('#listing').hidden = true;
    $('#detail').hidden = false;
    const article = $('#dream');
    const back = el('button', { type: 'button', class: 'link-button', text: '← Back to results', onclick: goBack });
    $('#back').replaceWith(back);
    back.id = 'back';

    if (!entry) {
      article.replaceChildren(el('h2', { tabindex: '-1', text: 'Dream not found' }), el('p', { text: 'That dream could not be found. It may have been removed from a newer dataset build.' }), el('p', null, el('button', { type: 'button', class: 'primary', text: 'Back to results', onclick: goBack })));
      article.querySelector('h2').focus();
      document.title = "Dream not found – 9spaceking's Dream Journal";
      return;
    }

    const info = statusInfo(entry);
    const heading = el('h2', { text: recordLabel(entry), tabindex: '-1' });
    article.replaceChildren(heading);

    const metaLine = el('p', { class: 'detail-meta' },
      el('span', { text: shortDate(entry) }),
      el('span', { class: 'dot', 'aria-hidden': 'true' }),
      el('span', { text: entry.record_id ? entry.record_id.replace(/^dream_id_/, '#') : 'No dream ID' }),
      ratingBadge(entry),
      lucidMentionBadge(entry),
      statusBadge(entry));
    article.append(metaLine);

    if (titleSource(entry)) {
      article.append(el('p', { class: 'fineprint', text: titleSource(entry) + '.' }));
    }

    if (entry.date_text && entry.date && !entry.date_text.startsWith(entry.date)) {
      article.append(el('p', { class: 'fineprint', text: entry.date_text }));
    }

    if (info.note) {
      const tone = entry.content_status === 'spreadsheet_events_draft' ? 'notice-draft'
        : (entry.content_status === 'metadata_only' || entry.content_status === 'title_only') ? 'notice-missing' : 'notice';
      article.append(el('p', { class: `notice ${tone}` }, el('strong', { text: 'What this entry is: ' }), info.note));
    }

    if (entry.content) {
      article.append(el('div', { class: 'body' }, entry.content));
    } else {
      article.append(el('p', { class: 'body muted', text: 'No dream text was recovered for this entry.' }));
    }

    if (entry.additional_author_text) {
      article.append(section(entry.content_status === 'journal_full_text' ? 'Author comments' : 'Additional author text', el('div', { class: 'body' }, entry.additional_author_text)));
    }

    const starred = fiveStarPanel(entry.five_star_spreadsheet);
    if (starred) article.append(starred);

    const metaPanel = metadataPanel(entry.dreamjournal_metadata);
    if (metaPanel) article.append(metaPanel);
    const related = relatedSection(entry);
    if (related) article.append(related);

    if (entry.notes) {
      article.append(section('Backup notes', el('p', { class: 'fineprint', text: entry.notes })));
    }

    if (entry.original_excerpt) {
      article.append(el('details', { class: 'dream-section' },
        el('summary', { text: `Original pre-replacement text (${entry.original_content_status || 'earlier capture'})` }),
        el('div', { class: 'body' }, entry.original_excerpt),
        entry.original_excerpt_truncated ? el('p', { class: 'fineprint', text: 'This earlier capture was itself truncated.' }) : null));
    }

    const provenanceBits = [];
    if (entry.source_type) provenanceBits.push(entry.source_type);
    if (entry.views != null) provenanceBits.push(`${fmt.format(entry.views)} views`);
    if (provenanceBits.length) {
      article.append(el('p', { class: 'fineprint', text: provenanceBits.join(' · ') }));
    }
    if (entry.source_url && /^https?:\/\//i.test(entry.source_url)) {
      article.append(el('p', null, el('a', { href: entry.source_url, rel: 'noopener noreferrer', text: 'Original source ↗' })));
    }

    // A stable, shareable link to this entry (the hash state is the app's URL API).
    alignHash();
    const share = el('p', { class: 'share' }, el('span', { class: 'fineprint', text: 'Link to this entry: ' }),
      el('a', { href: location.href, class: 'share-link', text: location.href }));
    article.append(share);

    article.append(el('p', { class: 'detail-actions' },
      el('button', { type: 'button', class: 'primary', text: '← Back to results', onclick: goBack }),
      el('button', { type: 'button', text: '🎲 Another dream', onclick: () => randomDream() }),
      el('button', { type: 'button', text: 'Download Markdown', onclick: () => exportEntryMarkdown(entry) }),
      el('button', { type: 'button', text: 'Download JSON', onclick: () => downloadFile(`${(entry.record_id || 'dream').replace(/[^a-z0-9_-]/gi, '-')}.json`, 'application/json;charset=utf-8', JSON.stringify(safeExportEntry(entry), null, 2)) })));

    document.title = `${recordLabel(entry)} – 9spaceking's Dream Journal`;
    heading.focus({ preventScroll: true });
    // On phones the header and search form can fill the entire viewport.
    // Scroll to the entry, not the document top, so opening it is apparent.
    if (heading.scrollIntoView) heading.scrollIntoView({ block: 'start' });
  }

  function render() {
    clearTimeout(debounce);
    renderList();
    if (state.dream) {
      renderDetail();
    } else {
      $('#listing').hidden = false;
      $('#detail').hidden = true;
      document.title = "9spaceking's Dream Journal – Search";
    }
  }

  let returnToRecord = null;

  function focusResults() {
    const link = [...document.querySelectorAll('.dream-link')].find((node) => node.dataset.recordId === returnToRecord);
    (link || $('#summary')).focus();
  }

  function goBack() {
    returnToRecord = returnToRecord || state.dream;
    state.dream = null;
    syncHash('replace');
    render();
    focusResults();
  }

  function randomDream() {
    const { list } = currentResults();
    const pool = (list.length ? list : entries).filter((e) => e.record_id);
    if (!pool.length) return;
    const alternatives = pool.filter((e) => e.record_id !== state.dream);
    const choices = alternatives.length ? alternatives : pool;
    const pick = choices[Math.floor(Math.random() * choices.length)];
    openDream(pick.record_id);
  }

  function clearFilters() {
    state.q = '';
    $('#query').value = '';
    state.dream = null;
    state.page = 1;
    state.only = new Set();
    state.status = '';
    state.source = '';
    state.rating = '';
    state.yearFrom = '';
    state.yearTo = '';
    state.sort = 'source';
    syncHash('replace');
    render();
    $('#query').focus();
  }

  /* ----------------------------- wiring ------------------------------ */

  function applySearch() {
    state.q = $('#query').value.trim().slice(0, 200);
    state.page = 1;
    state.dream = null;
    syncHash('replace');
    render();
  }

  function onHashChange() {
    if (location.hash === lastWritten) return;
    const previousDream = state.dream;
    readParams();
    // History is an explicit navigation, not a debounced typing update.
    // Keep the field consistent even if it still has keyboard focus.
    $('#query').value = state.q;
    render();
    if (previousDream && !state.dream) {
      returnToRecord = previousDream;
      focusResults();
    }
    // A history traversal can emit both popstate and hashchange. Render once
    // so the second event cannot replace the link we just focused.
    lastWritten = location.hash;
  }

  let debounce;
  let composing = false;
  function wire() {
    $('#search').addEventListener('submit', (event) => {
      event.preventDefault();
      if (composing) return;
      clearTimeout(debounce);
      applySearch();
      $('#summary').focus();
    });
    function scheduleSearch() {
      clearTimeout(debounce);
      debounce = setTimeout(applySearch, 300);
    }
    $('#query').addEventListener('compositionstart', () => {
      composing = true;
      clearTimeout(debounce);
    });
    $('#query').addEventListener('compositionend', () => {
      composing = false;
      scheduleSearch();
    });
    $('#query').addEventListener('input', (event) => {
      if (!composing && !event.isComposing) scheduleSearch();
    });
    for (const box of document.querySelectorAll('#search input[type="checkbox"]')) {
      box.addEventListener('change', () => {
        state.q = $('#query').value.trim().slice(0, 200);
        if (box.checked) state.only.add(box.name);
        else state.only.delete(box.name);
        state.dream = null;
        state.page = 1;
        syncHash('replace');
        render();
      });
    }
    $('#sort').addEventListener('change', (event) => {
      state.q = $('#query').value.trim().slice(0, 200);
      state.sort = SORTS.has(event.target.value) ? event.target.value : 'source';
      state.dream = null;
      state.page = 1;
      syncHash('replace');
      render();
    });
    for (const [selector, key] of [['#status-filter', 'status'], ['#source-filter', 'source'], ['#rating-filter', 'rating'], ['#year-from', 'yearFrom'], ['#year-to', 'yearTo']]) {
      $(selector).addEventListener('change', (event) => {
        state.q = $('#query').value.trim().slice(0, 200);
        state[key] = event.target.value;
        state.dream = null;
        state.page = 1;
        syncHash('replace');
        render();
      });
    }
    $('#export-json').addEventListener('click', () => exportResults('json'));
    $('#export-csv').addEventListener('click', () => exportResults('csv'));
    $('#clear').addEventListener('click', clearFilters);
    document.querySelector('.skip-link').addEventListener('click', (event) => {
      event.preventDefault();
      $('#main').focus();
    });
    for (const [selector, delta] of [['#prev', -1], ['#next', 1]]) {
      $(selector).addEventListener('click', () => {
        state.page += delta;
        syncHash('push');
        render();
        $('#summary').focus();
        if ($('#summary').scrollIntoView) $('#summary').scrollIntoView({ block: 'start' });
      });
    }
    window.addEventListener('popstate', onHashChange);
    window.addEventListener('hashchange', onHashChange);
    document.addEventListener('keydown', (event) => {
      if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey
          && !event.target.closest('input, textarea, select, [contenteditable]')) {
        event.preventDefault();
        $('#query').focus();
      }
    });
  }

  function init() {
    if (!entries.length) {
      for (const control of document.querySelectorAll('#search input, #search select, #search button')) {
        control.disabled = true;
      }
      $('#summary').textContent = 'The dream data could not load. Please reload the page. If it still fails, the site owner may need to rebuild the static site.';
      return;
    }
    populateFacetControls();
    renderStats();
    readParams();
    lastWritten = location.hash || null;
    wire();
    render();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
