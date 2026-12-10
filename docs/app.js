/* Dream Journal search app.
 * Reads window.DREAM_DATA, written by scripts/build_static_site.py.
 * Works from GitHub Pages, any static host, or a plain file:// open.
 */
(() => {
  'use strict';

  const PAGE_SIZE = 20;
  const STATUS = {
    journal_full_text: {
      label: 'Journal entry',
      tone: 'normalized',
      note: 'Added directly to this journal, not recovered from an archive.',
    },
    machulsky61_full_text_normalized: {
      label: 'Complete text',
      tone: 'normalized',
      note: 'Complete-length text from the machulsky61 scrape. Upstream preprocessing lowercased it, stripped punctuation and apostrophes, and removed digits, so years, quantities and scores can be missing.',
    },
    metadata_only: {
      label: 'Metadata only',
      tone: 'missing',
      note: 'Only this dream’s title, date and listing data survive in the backup. The dream text was not recovered.',
    },
    user_supplied_metadata_only: {
      label: 'Owner-supplied metadata',
      tone: 'missing',
      note: 'The user supplied this title, Dream Journal link, and 4/5 rating. No dream text or date was recovered.',
    },
    spreadsheet_events_draft: {
      label: 'Spreadsheet draft',
      tone: 'draft',
      note: 'Not the author’s prose. This entry is a reconstruction built only from the “Five star dream’s” spreadsheet: event beats, colour/feel notes and comments.',
    },
    archive_profile_excerpt_truncated: {
      label: 'Truncated excerpt',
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
      label: 'Indexed text + comment',
      tone: 'good',
      note: 'Transcribed from a search-engine result snippet that showed the body plus the author’s comment.',
    },
    title_only: {
      label: 'Title only',
      tone: 'missing',
      note: 'Only the title survives in the backup.',
    },
    user_supplied_restored_text: {
      label: 'Owner-supplied text',
      tone: 'good',
      note: 'Restored text supplied by the user, preserved verbatim. The original dream page was not independently retrieved.',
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
  const SORTS = new Set(['source', 'newest', 'oldest', 'dream_id', 'review', 'longest', 'shortest']);
  // Default reading order: by dream date, most recent first. Lower dream IDs
  // were written earlier, so they sort below higher IDs ("Earlier").
  const DEFAULT_SORT = 'newest';
  const DATE_SORTS = new Set(['newest', 'oldest']);
  const WORD_SORTS = new Set(['longest', 'shortest']);
  const ONLY = new Set([
    'five_star', 'has_text', 'drafts', 'inferred_one_star',
    'lucid_mentioned', 'lucidity_score', 'tracker_lucid', 'non_draft_text',
    'lucid', 'landmark', 'milestone', 'in_arc', 'format_break',
  ]);
  const VIEWS = new Set(['search', 'timeline', 'arcs', 'codex', 'insights']);
  const CODEX_TABS = new Set(['characters', 'powers', 'skills', 'profile']);
  const TONE_META = {
    groundbreaking: { label: 'Groundbreaking', cls: 'pill-groundbreaking' },
    very_good: { label: 'Very good', cls: 'pill-very-good' },
    neutral: { label: 'Neutral', cls: 'pill-neutral' },
    nightmare: { label: 'Bad / nightmare', cls: 'pill-bad' },
  };
  const POWER_CATS = [
    ['all', 'All powers'],
    ['trump_card', 'Trump cards'],
    ['reliable_passive', '100% passive'],
    ['reliable_top', '100% top'],
    ['reliable_other', '100% other'],
    ['unreliable', 'Unreliable'],
    ['implied', 'Implied (w/ exceptions)'],
  ];
  const POWER_TRIGGERS = [
    ['all', 'All triggers'],
    ['left_hand', 'Left hand'],
    ['right_hand', 'Right hand'],
    ['verbal', 'Verbal'],
    ['snap', 'Finger snap'],
    ['lucid', 'Lucid'],
    ['passive', 'Passive'],
    ['mental', 'Mental'],
    ['gesture', 'Gesture'],
    ['emergency', 'Emergency'],
  ];
  const TRIGGER_LABELS = Object.fromEntries(POWER_TRIGGERS);
  const POWER_CAT_LABELS = Object.fromEntries(POWER_CATS);

  const data = window.DREAM_DATA;
  const entries = (data && Array.isArray(data.entries)) ? data.entries : [];
  // Repeated strings are stored once and referenced by index; restore the
  // per-entry values so every reader below keeps working with plain fields.
  if (data) {
    const tables = [
      ['notes', 'note_index', 'notes'],
      ['authors', 'author_id', 'author'],
      ['source_types', 'source_type_id', 'source_type'],
      ['content_statuses', 'content_status_id', 'content_status'],
      ['date_confidences', 'date_confidence_id', 'date_confidence'],
    ];
    tables.forEach(([table, key, field]) => {
      if (!Array.isArray(data[table])) return;
      entries.forEach((e) => {
        if (e[key] !== undefined) e[field] = data[table][e[key]];
      });
    });
  }
  const meta = (data && data.meta) || {};
  const timeline = (data && data.timeline) || null;
  const lore = (data && data.lore) || null;
  const fmt = new Intl.NumberFormat();

  /* --------------------------- word counting ---------------------------
   * Counts are derived on every page load from the reader-facing text, never
   * stored in the dataset, so a repaired, edited or freshly imported entry can
   * never show a stale number. A word is a run of letters or digits; internal
   * apostrophes and hyphens stay inside one word ("don’t", "half-remembered"),
   * while standalone punctuation such as "—" is not a word. */
  const WORD_PATTERN = /[\p{L}\p{N}]+(?:['’\-][\p{L}\p{N}]+)*/gu;

  function countWords(text) {
    if (!text) return 0;
    const matches = String(text).match(WORD_PATTERN);
    return matches ? matches.length : 0;
  }

  function dreamWords(e) {
    if (e._words === undefined) e._words = countWords(e.content);
    return e._words;
  }

  function commentWords(e) {
    if (e._commentWords === undefined) e._commentWords = countWords(e.additional_author_text);
    return e._commentWords;
  }

  function wordCountText(words) {
    return `${fmt.format(words)} ${words === 1 ? 'word' : 'words'}`;
  }

  const entryById = new Map(entries.map((e) => [e.record_id, e]));
  const periodBySlug = new Map(((timeline && timeline.periods) || []).map((p) => [p.slug, p]));
  const eventById = new Map(((timeline && timeline.events) || []).map((ev) => [ev.event_id, ev]));
  const groupNameBySlug = new Map(((timeline && timeline.groups) || []).map((g) => [g.slug, g.name]));
  const arcBySlug = new Map(((lore && lore.arcs) || []).map((a) => [a.slug, a]));

  function isLucid(e) {
    const fs = e.five_star_spreadsheet;
    if (fs && fs.lucid_in_sheet === true) return true;
    const m = e.dreamjournal_metadata;
    return Boolean(m && typeof m.lucidity === 'number' && m.lucidity > 0);
  }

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
    // Inferred ratings are reader-facing, but they are not dream text: index only
    // a tight flag phrase so the word "Dream Journal" in a note can't leak into
    // text filters such as "non-draft text".
    if (e.inferred_rating && e.dreamjournal_metadata?.rating == null) parts.push(`inferred ${e.inferred_rating.value}/5 to rate`);
    const fs = e.five_star_spreadsheet;
    if (fs) {
      parts.push('5/5 five star');
      for (const value of Object.values(fs)) {
        if (value === null || value === '' || value === undefined) continue;
        if (Array.isArray(value)) parts.push(value.join(' '));
        else if (typeof value !== 'object') parts.push(String(value));
      }
      if (fs.lucid_in_sheet === true) parts.push('lucid');
    }
    const jm = e.jimdo_source;
    if (jm) {
      parts.push(jm.title, jm.note, jm.milestone_label, jm.format_break, jm.date_listed);
    }
    const tl = e.timeline_source;
    if (tl) {
      parts.push(tl.title, tl.official_title, tl.group, tl.period_note, tl.date);
      if (Array.isArray(tl.event_ids)) {
        for (const eid of tl.event_ids) {
          const ev = eventById.get(eid);
          if (ev && ev.description) parts.push(ev.description);
        }
      }
    }
    const lt = e.lore_tags;
    if (lt) {
      if (Array.isArray(lt.eras)) {
        for (const slug of lt.eras) {
          const p = periodBySlug.get(slug);
          if (p) parts.push(p.name);
        }
      }
      if (Array.isArray(lt.arcs)) {
        for (const slug of lt.arcs) {
          const a = arcBySlug.get(slug);
          if (a) parts.push(a.name);
        }
      }
      if (lt.format_break) parts.push('format break');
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
    const only = filters.only;
    if (only.has('five_star') && e.rating !== '5/5') return false;
    if (only.has('inferred_one_star') && !e.inferred_one_star) return false;
    if (only.has('has_text') && !e.content) return false;
    if (only.has('drafts') && e.content_status !== 'spreadsheet_events_draft') return false;
    if (only.has('lucid_mentioned') && !e.lucid_keyword_mentioned) return false;
    if (only.has('lucidity_score') && (e.dreamjournal_metadata?.lucidity == null)) return false;
    if (only.has('tracker_lucid') && e.five_star_spreadsheet?.lucid_in_sheet !== true) return false;
    if (only.has('non_draft_text') && (!e.content || e.content_status === 'spreadsheet_events_draft')) return false;
    if (only.has('lucid') && !isLucid(e)) return false;
    if (filters.status && e.content_status !== filters.status) return false;
    if (filters.source && e.source_type !== filters.source) return false;
    if (filters.rating) {
      if (filters.rating === 'tracker5' && e.rating !== '5/5') return false;
      if (filters.rating === 'inferred:1' && !e.inferred_one_star) return false;
      if (filters.rating.startsWith('score:') && Number(e.dreamjournal_metadata?.rating) !== Number(filters.rating.slice(6))) return false;
    }
    if (filters.yearFrom || filters.yearTo) {
      const year = Number(String(e.date || '').slice(0, 4));
      if (!year || (filters.yearFrom && year < Number(filters.yearFrom)) || (filters.yearTo && year > Number(filters.yearTo))) return false;
    }
    const lt = e.lore_tags || {};
    if (only.has('landmark') && !lt.landmark) return false;
    if (only.has('milestone') && lt.milestone == null) return false;
    if (only.has('in_arc') && !(lt.arcs && lt.arcs.length)) return false;
    if (only.has('format_break') && !lt.format_break) return false;
    if (filters.era && !(lt.eras && lt.eras.includes(filters.era))) return false;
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
    if (WORD_SORTS.has(sort)) {
      const sign = sort === 'longest' ? -1 : 1;
      // Entries with no recovered dream text have no meaningful length, so they
      // follow the counted entries in both directions instead of leading the
      // "shortest first" list with 150 empty records.
      copy.sort((a, b) => {
        const wa = dreamWords(a);
        const wb = dreamWords(b);
        if ((wa === 0) !== (wb === 0)) return wa === 0 ? 1 : -1;
        return sign * (wa - wb) || (a._order - b._order);
      });
      return copy;
    }
    if (sort === 'review') {
      // Review queue: inferred 1/5 dreams first (high confidence first), then everything else.
      const rank = (e) => {
        const inf = e.inferred_rating;
        if (!inf) return 9;
        return { high: 0, medium: 1, low: 2 }[inf.confidence] ?? 3;
      };
      copy.sort((a, b) => (rank(a) - rank(b)) || (a._order - b._order));
      return copy;
    }
    if (sort === 'newest' || sort === 'oldest') {
      const sign = sort === 'newest' ? -1 : 1;
      // Lower dream IDs are earlier, so they sort below higher IDs in the
      // default newest-first order; the oldest-first sort mirrors it.
      const idThenOrder = (a, b) => {
        const ia = numericId(a);
        const ib = numericId(b);
        if (ia !== null && ib !== null && ia !== ib) return sign * (ia - ib);
        return a._order - b._order;
      };
      copy.sort((a, b) => {
        const da = dateKey(a);
        const db = dateKey(b);
        if (da && db) return sign * da.localeCompare(db) || idThenOrder(a, b);
        if (da) return -1; // dated before undated
        if (db) return 1;
        return idThenOrder(a, b);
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

  function setChildren(node, ...children) {
    const out = [];
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      out.push(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    node.replaceChildren(...out);
  }

  function svgEl(tag, props, ...children) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    if (props) {
      for (const [key, value] of Object.entries(props)) {
        if (value === null || value === undefined || value === false) continue;
        node.setAttribute(key, String(value));
      }
    }
    for (const child of children.flat()) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function safeUrl(url) {
    return typeof url === 'string' && /^https?:\/\//i.test(url) ? url : null;
  }

  function tonePill(tone) {
    const info = TONE_META[tone] || TONE_META.neutral;
    return el('span', { class: `pill ${info.cls}` },
      el('span', { class: 'tone-dot', 'aria-hidden': 'true' }),
      info.label);
  }

  function searchHash(query, extras = {}) {
    const p = new URLSearchParams();
    if (query) p.set('q', query);
    for (const [k, v] of Object.entries(extras)) {
      if (v) p.set(k, v);
    }
    const s = p.toString();
    return s ? `#${s}` : '#';
  }

  const refId = (obj) => (obj && (obj.ref || obj.record_id)) || null;

  function milestoneOrdinal(n) {
    if (n === 1) return '1st dream';
    return `${fmt.format(n)}th dream`;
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

  /* Metadata on this site is a glance, not a paragraph: one short chip with
   * the full explanation on hover (and repeated in the collapsed Backup notes,
   * so a keyboard or screen-reader user never depends on a tooltip). */
  function metaChip(label, note, className = '') {
    const detail = note ? `${label} — ${note}` : label;
    // No tabindex: a results page would otherwise add dozens of tab stops. Every
    // chip's note is also spelled out in the entry's collapsed Backup notes.
    return el('span', { class: `badge ${className}`.trim(), text: label, title: detail });
  }

  function statusBadge(e) {
    const info = statusInfo(e);
    return metaChip(info.label, info.note, `badge-${info.tone}`);
  }

  function ratingBadge(e) {
    if (e.rating === '5/5') return metaChip('★ 5/5', 'Labelled 5/5 in the author’s own spreadsheet tracker.', 'badge-star');
    // Scraped scores stay in the metadata panel and score filters; only a score
    // the author confirmed directly gets a badge, so it can replace a retired
    // inference without changing how the rest of the archive reads.
    const prov = e.rating_provenance;
    const score = e.dreamjournal_metadata?.rating;
    if (!prov || score == null) return null;
    return metaChip(
      `${score}/5`,
      `${prov.method === 'author_confirmed_in_conversation' ? 'Score confirmed by the author in conversation' : 'Score confirmed by the author'}, recorded in dreamjournal_metadata.rating. Separate from the 5/5 spreadsheet tracker.`,
      'badge-scored',
    );
  }

  function inferredRatingBadge(e) {
    // A retired inference is provenance, not a current guess: it must never
    // badge an entry that now carries the author's own score.
    const inf = e.inferred_rating;
    if (!inf || e.dreamjournal_metadata?.rating != null) return null;
    const confidence = inf.confidence ? ` (${inf.confidence} confidence)` : '';
    return metaChip(
      `Inferred ${inf.value}/5`,
      `The review agent's guess, NOT a Dream Journal score${confidence}. ${inf.basis || ''}`.trim(),
      'badge-inferred',
    );
  }

  /* One lucid marker, never two. The tracker/metadata evidence outranks the
   * keyword marker, so an entry that is both shows just "Lucid"; the hover
   * text still mentions the literal word. */
  function lucidBadge(e) {
    if (isLucid(e)) {
      const mention = e.lucid_keyword_mentioned ? ' The word “lucid” also appears in the text.' : '';
      return metaChip('Lucid', `Marked lucid in the author’s 5/5 tracker or Dream Journal metadata (lucidity score).${mention}`, 'badge-lucid');
    }
    return e.lucid_keyword_mentioned
      ? metaChip('Lucid mentioned', 'The exact word “lucid” appears in the title, text, or author comment. This keyword marker does not verify that the dream itself was lucid; spreadsheet drafts are reconstructions, not original prose.', 'badge-lucid')
      : null;
  }

  function wordCountBadge(e) {
    const words = dreamWords(e);
    if (!words) return null;
    return el('span', {
      class: 'badge badge-words',
      text: wordCountText(words),
      title: 'Dream text length, counted live from the text shown. Author comments are counted separately on the entry page.',
    });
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

  const TITLE_METHOD_LABELS = {
    agent_chosen_title_at_user_request: 'AI named',
    renamed_at_user_request: 'Renamed',
    user_supplied_link: 'Owner title',
    user_confirmed_match_from_supplied_url: 'Owner title',
  };

  /* Titles can be user-supplied, renamed or chosen by the reviewing agent, so
   * the detail line says where the name came from in at most two words. The
   * full explanation lives in the hover text and in Backup notes. */
  function titleChip(e) {
    const tp = e.title_provenance || {};
    const label = TITLE_METHOD_LABELS[tp.method] || (titleSource(e) ? 'Tracker title' : null);
    if (!label) return null;
    const bits = [];
    if (tp.previous_title) bits.push(`Earlier title: “${tp.previous_title}”.`);
    if (tp.note) bits.push(tp.note);
    if (!bits.length) bits.push(titleSource(e) || label);
    return metaChip(label, bits.join(' '), 'badge-title');
  }

  /* Same facts as titleChip, spelled out once for the collapsed notes block. */
  function titleProvenanceNote(entry) {
    const tp = entry.title_provenance;
    if (!tp) return null;
    const bits = [];
    if (tp.previous_title) bits.push(`Earlier title: “${tp.previous_title}”.`);
    if (tp.note) bits.push(tp.note);
    if (!bits.length) bits.push(titleSource(entry) || '');
    if (!bits.join('').trim()) return null;
    return el('p', { class: 'fineprint title-note' }, el('strong', { text: 'Title: ' }), bits.join(' '));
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

  const state = {
    view: 'search',
    q: '',
    page: 1,
    sort: DEFAULT_SORT,
    only: new Set(),
    status: '',
    source: '',
    rating: '',
    yearFrom: '',
    yearTo: '',
    era: null,
    dream: null,
    tab: 'characters',
    group: 'all',
    tone: 'all',
    arcFilter: 'all',
    charGroup: 'all',
    cat: 'all',
    trig: 'all',
  };
  let lastWritten = null;
  let lastPanelHash = null;

  function appendSearchParams(p) {
    if (state.q) p.set('q', state.q);
    if (state.page > 1) p.set('page', String(state.page));
    if (state.sort !== DEFAULT_SORT) p.set('sort', state.sort);
    if (state.only.size) p.set('only', [...state.only].join(','));
    if (state.status) p.set('status', state.status);
    if (state.source) p.set('source', state.source);
    if (state.rating) p.set('rating', state.rating);
    if (state.yearFrom) p.set('from', state.yearFrom);
    if (state.yearTo) p.set('to', state.yearTo);
    if (state.era) p.set('era', state.era);
  }

  function stateToParams() {
    const p = new URLSearchParams();
    if (state.dream) {
      appendSearchParams(p);
      p.set('dream', state.dream);
      return p;
    }
    if (state.view !== 'search') {
      p.set('view', state.view);
      if (state.view === 'timeline') {
        if (state.era) p.set('era', state.era);
        if (state.group !== 'all') p.set('group', state.group);
        if (state.tone !== 'all') p.set('tone', state.tone);
      } else if (state.view === 'arcs') {
        if (state.arcFilter !== 'all') p.set('arc_filter', state.arcFilter);
      } else if (state.view === 'codex') {
        if (state.tab !== 'characters') p.set('tab', state.tab);
        if (state.tab === 'characters' && state.charGroup !== 'all') p.set('char_group', state.charGroup);
        if (state.tab === 'powers') {
          if (state.cat !== 'all') p.set('cat', state.cat);
          if (state.trig !== 'all') p.set('trig', state.trig);
        }
      }
      return p;
    }
    appendSearchParams(p);
    return p;
  }

  function readParams() {
    const p = new URLSearchParams(location.hash.replace(/^#/, ''));
    const rawView = p.get('view');
    state.dream = p.get('dream') || null;
    state.view = (!state.dream && VIEWS.has(rawView)) ? rawView : 'search';
    state.q = (p.get('q') || '').slice(0, 200);
    const page = Number.parseInt(p.get('page') || '1', 10);
    state.page = Number.isFinite(page) && page > 0 ? page : 1;
    const sort = p.get('sort');
    state.sort = SORTS.has(sort) ? sort : DEFAULT_SORT;
    state.only = new Set((p.get('only') || '').split(',').filter((x) => ONLY.has(x)));
    state.status = STATUS[p.get('status')] ? p.get('status') : '';
    state.source = entries.some((e) => e.source_type === p.get('source')) ? p.get('source') : '';
    const rating = p.get('rating') || '';
    state.rating = ['tracker5', 'score:1', 'score:2', 'score:3', 'score:4', 'score:5', 'inferred:1'].includes(rating) ? rating : '';
    const years = new Set(entries.map((e) => String(e.date || '').slice(0, 4)).filter((year) => /^[0-9]{4}$/.test(year)));
    state.yearFrom = years.has(p.get('from')) ? p.get('from') : '';
    state.yearTo = years.has(p.get('to')) ? p.get('to') : '';
    const rawEra = p.get('era');
    state.era = (rawEra && periodBySlug.has(rawEra)) ? rawEra : null;
    const rawTab = p.get('tab');
    state.tab = CODEX_TABS.has(rawTab) ? rawTab : 'characters';
    const rawGroup = p.get('group');
    state.group = (rawGroup && groupNameBySlug.has(rawGroup)) ? rawGroup : 'all';
    state.tone = TONE_META[p.get('tone')] ? p.get('tone') : 'all';
    const af = p.get('arc_filter');
    state.arcFilter = new Set(['all', 'ongoing', 'concluded', 'main', 'subseries']).has(af) ? af : 'all';
    const cg = p.get('char_group');
    state.charGroup = new Set(['all', 'antagonists', 'smartest', 'romance', 'other']).has(cg) ? cg : 'all';
    const rawCat = p.get('cat');
    state.cat = POWER_CAT_LABELS[rawCat] ? rawCat : 'all';
    const rawTrig = p.get('trig');
    state.trig = TRIGGER_LABELS[rawTrig] ? rawTrig : 'all';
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
      if (!select) return;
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
    const statusSel = $('#status-filter');
    if (statusSel) {
      for (const option of statusSel.options) {
        if (option.value) option.textContent = STATUS[option.value]?.label || option.value;
      }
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

  /* One pass over the archive for the word-count summaries shared by the
   * header stats, the length chart and the Insights top ten. */
  const LENGTH_BUCKETS = [
    ['No recovered text', 0, 0],
    ['1–99 words', 1, 99],
    ['100–249 words', 100, 249],
    ['250–499 words', 250, 499],
    ['500–749 words', 500, 749],
    ['750+ words', 750, Infinity],
  ];
  let wordStatsCache = null;

  function wordStats() {
    if (wordStatsCache) return wordStatsCache;
    let totalWords = 0;
    let withText = 0;
    let longest = 0;
    const buckets = new Map(LENGTH_BUCKETS.map(([label]) => [label, 0]));
    for (const e of entries) {
      const words = dreamWords(e);
      totalWords += words;
      if (words > 0) withText += 1;
      if (words > longest) longest = words;
      for (const [label, min, max] of LENGTH_BUCKETS) {
        if (words >= min && words <= max) {
          buckets.set(label, buckets.get(label) + 1);
          break;
        }
      }
    }
    wordStatsCache = {
      totalWords,
      withText,
      longest,
      average: withText ? Math.round(totalWords / withText) : 0,
      rows: LENGTH_BUCKETS.map(([label]) => [label, buckets.get(label)]),
    };
    return wordStatsCache;
  }

  function renderCharts() {
    const target = $('#charts');
    if (!target) return;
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
    const lengths = wordStats();
    target.replaceChildren(
      chartGroup('Known dream years', `Only ${entries.length - unknownDate} of ${entries.length} entries have a year recorded; unknown dates are not inferred.`, yearRows),
      chartGroup('Dream length (words)', `Counted live from the text shown on the page: ${fmt.format(lengths.totalWords)} words across ${fmt.format(lengths.withText)} entries with recovered text (average ${fmt.format(lengths.average)}; longest ${fmt.format(lengths.longest)}).`, lengths.rows),
      chartGroup('Text completeness / source status', 'Categories describe what survives in this backup, not the original site.', statusRows),
      chartGroup('Rating evidence', 'Dream Journal scores and the author’s separate 5/5 tracker are shown independently.', ratingRows),
      chartGroup('Lucid-related evidence', 'These measures are not interchangeable and do not alone prove a dream was lucid.', evidenceRows));
  }

  function renderStats() {
    const counts = meta.counts || {};
    const words = wordStats();
    const items = [
      counts.entries ? `${fmt.format(counts.entries)} entries` : null,
      counts.with_text ? `${fmt.format(counts.with_text)} with dream text` : null,
      words.totalWords ? `${fmt.format(words.totalWords)} words of dreams` : null,
      counts.five_star ? `${fmt.format(counts.five_star)} five-star` : null,
      counts.drafts ? `${fmt.format(counts.drafts)} spreadsheet drafts` : null,
    ].filter(Boolean);
    $('#stats').replaceChildren(...items.map((text) => el('li', { text })));

    // The editorial caveats stay in the repository (README, plus the dataset's
    // `limitations` field) where a maintainer reads them. The page itself keeps
    // only the one-line provenance the footer needs.
    const bits = [];
    if (meta.retrieved_at) bits.push(`compiled ${meta.retrieved_at}`);
    if (meta.account_username) bits.push(`journal of ${meta.account_username}`);
    $('#provenance').textContent = bits.join(' · ');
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

    // Cards carry the date, the length and the one or two markers that change
    // how the entry reads. The dream ID stays in the detail view and the URL.
    const metaLine = el('p', { class: 'card-meta' },
      el('span', { text: shortDate(e) }),
      wordCountBadge(e),
      ratingBadge(e),
      inferredRatingBadge(e),
      lucidBadge(e),
      statusBadge(e));

    const lorePills = [];
    const lt = e.lore_tags || {};
    if (lt.top_ten_rank != null) lorePills.push(el('span', { class: 'pill pill-milestone', text: `Top #${lt.top_ten_rank}` }));
    if (lt.milestone != null) lorePills.push(el('span', { class: 'pill pill-milestone', text: milestoneOrdinal(lt.milestone) }));
    if (lt.format_break) lorePills.push(el('span', { class: 'pill pill-format', text: 'Format break' }));
    if (Array.isArray(lt.arcs) && lt.arcs.length) {
      const firstArc = arcBySlug.get(lt.arcs[0]);
      if (firstArc) {
        lorePills.push(el('span', {
          class: 'pill pill-arc',
          text: lt.arcs.length > 1 ? `${firstArc.name} +${lt.arcs.length - 1}` : firstArc.name,
        }));
      }
    }
    if (lt.landmark && !lt.milestone && !lt.top_ten_rank) {
      lorePills.push(el('span', { class: 'pill pill-landmark', text: 'Landmark' }));
    }

    const excerpt = excerptAround(e, terms);
    return el('li', null,
      el('article', { class: 'card' },
        el('h3', { class: 'card-heading' }, open),
        metaLine,
        lorePills.length ? el('div', { class: 'lore-pills' }, lorePills) : null,
        excerpt ? el('p', { class: 'excerpt' }, highlight(excerpt, terms)) : el('p', { class: 'excerpt muted', text: 'No dream text recovered for this entry.' })));
  }

  function safeExportEntry(e) {
    const copy = { ...e };
    delete copy._hay;
    delete copy._order;
    delete copy._words;
    delete copy._commentWords;
    // Derived at export time, so exports never disagree with the page.
    copy.word_count = dreamWords(e);
    if (commentWords(e)) copy.comment_word_count = commentWords(e);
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
      era: state.era || null,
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
    const columns = ['record_id', 'title', 'date', 'word_count', 'comment_word_count', 'rating', 'content_status', 'source_type', 'lucid_keyword_mentioned', 'content', 'additional_author_text', 'original_excerpt', 'original_content_status', 'notes', 'dreamjournal_metadata', 'five_star_spreadsheet', 'content_provenance', 'title_provenance', 'source_url'];
    const cell = (e, key) => {
      if (key === 'word_count') return dreamWords(e);
      if (key === 'comment_word_count') return commentWords(e) || '';
      return e[key];
    };
    const lines = [columns.join(','), ...list.map((e) => columns.map((key) => csvValue(cell(e, key))).join(','))];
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
      `- Word count: ${dreamWords(e)} in the dream text${commentWords(e) ? `, ${commentWords(e)} in author comments` : ''} (counted from the text shown here)`,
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
    if (e.rating_provenance && e.rating_provenance.previous_inferred_rating) {
      const retired = e.rating_provenance.previous_inferred_rating;
      lines.push('', '## Rating provenance',
        '', `- ${e.rating_provenance.method === 'author_confirmed_in_conversation' ? 'Confirmed by the author in conversation' : e.rating_provenance.method} on ${e.rating_provenance.supplied_at || 'n/a'}`,
        `- Retired inference: ${retired.value}/5 (${retired.confidence} confidence, ${retired.date}, by ${retired.by})`,
        `- Retired basis: ${retired.basis || 'n/a'}`,
        `- Note: ${e.rating_provenance.note || 'n/a'}`);
    }
    if (e.inferred_rating) {
      const inf = e.inferred_rating;
      lines.push('', '## Agent-inferred rating (not a Dream Journal score)',
        '', `- Inferred: ${inf.value}/5`,
        `- Confidence: ${inf.confidence || 'n/a'}`,
        `- Assessed: ${inf.date || 'n/a'} by ${inf.by || 'n/a'}`,
        `- Why: ${inf.basis || 'n/a'}`);
    }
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

  /* Year grouping for date-sorted listings: dated entries group by year and
   * the undated tail gets its own group. Markers and the year jump bar are
   * only shown where they make sense (date sorts with no relevance query). */
  function yearGroupOf(e) {
    const year = String(e.date || '').slice(0, 4);
    return /^[0-9]{4}$/.test(year) ? year : 'undated';
  }

  function yearGroupLabel(group) {
    return group === 'undated' ? 'Undated' : group;
  }

  function jumpToYear(group, index) {
    state.page = Math.floor(index / PAGE_SIZE) + 1;
    state.dream = null;
    syncHash('push');
    render();
    const marker = document.getElementById(`year-${group}`);
    if (!marker) return;
    if (marker.scrollIntoView) marker.scrollIntoView({ block: 'start' });
    marker.focus();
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
    if ($('#status-filter')) $('#status-filter').value = state.status;
    if ($('#source-filter')) $('#source-filter').value = state.source;
    if ($('#rating-filter')) $('#rating-filter').value = state.rating;
    if ($('#year-from')) $('#year-from').value = state.yearFrom;
    if ($('#year-to')) $('#year-to').value = state.yearTo;

    const scopeBox = $('#active-scope');
    if (scopeBox) {
      const activePeriod = state.era ? periodBySlug.get(state.era) : null;
      if (activePeriod) {
        scopeBox.hidden = false;
        scopeBox.replaceChildren(
          el('span', null, 'Era filter: ', el('strong', { text: activePeriod.name }),
            ` (${formatDate(activePeriod.start)} – ${activePeriod.end ? formatDate(activePeriod.end) : 'ongoing'})`),
          el('button', {
            type: 'button',
            text: 'Remove era filter',
            onclick: () => {
              state.era = null;
              state.page = 1;
              syncHash('replace');
              render();
            },
          }));
      } else {
        scopeBox.hidden = true;
        scopeBox.replaceChildren();
      }
    }

    const summary = $('#summary');
    const hasFacets = Boolean(state.status || state.source || state.rating || state.yearFrom || state.yearTo);
    const hasFilter = state.only.size > 0 || Boolean(state.era) || hasFacets;
    if (list.length === 0) {
      summary.replaceChildren(document.createTextNode('No dreams match '));
      summary.append(el('strong', { text: queryLabel(state.q) }));
      summary.append(document.createTextNode(state.q && hasFilter ? ' with these filters. ' : '. '));
      summary.append(document.createTextNode('Try fewer words or clear the search and filters.'));
    } else if (state.q) {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} match “${state.q}”.`;
    } else if (hasFilter) {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} match the current filters.`;
    } else {
      summary.textContent = `${fmt.format(list.length)} ${list.length === 1 ? 'dream' : 'dreams'} in this journal.`;
    }

    $('#clear').hidden = !state.q && !hasFilter && state.sort === DEFAULT_SORT;
    if (list.length) {
      summary.append(document.createTextNode(` Showing ${(state.page - 1) * PAGE_SIZE + 1}–${Math.min(state.page * PAGE_SIZE, list.length)}.`));
      // A filtered set has its own length: sum the live counts so "how much
      // reading is this?" is answerable without exporting the results.
      if (state.q || hasFilter) {
        const words = list.reduce((total, e) => total + dreamWords(e), 0);
        summary.append(document.createTextNode(` ${fmt.format(words)} words across these results.`));
      }
    }

    // Year markers and the year jump bar only make sense when the listing is
    // in date order (relevance, dataset, ID and review sorts stay marker-free).
    const showYears = !terms.length && DATE_SORTS.has(state.sort);
    const yearStops = [];
    if (showYears) {
      list.forEach((e, i) => {
        const group = yearGroupOf(e);
        const last = yearStops[yearStops.length - 1];
        if (last && last.group === group) last.count += 1;
        else yearStops.push({ group, index: i, count: 1 });
      });
    }

    const items = [];
    slice.forEach((e, i) => {
      if (showYears) {
        const group = yearGroupOf(e);
        if (i === 0 || group !== yearGroupOf(slice[i - 1])) {
          const stop = yearStops.find((s) => s.group === group);
          const firstIndex = (state.page - 1) * PAGE_SIZE + i;
          const continued = stop && stop.index !== firstIndex;
          items.push(el('li', { class: 'year-marker', id: `year-${group}`, tabindex: '-1' },
            el('span', {
              class: 'year-marker-label',
              text: `${yearGroupLabel(group)}${continued ? ' (continued)' : ''}`,
            })));
        }
      }
      items.push(renderCard(e, terms));
    });
    $('#results').replaceChildren(...items);

    const jump = $('#year-jump');
    if (jump) {
      if (showYears && yearStops.length > 1) {
        jump.hidden = false;
        jump.replaceChildren(...yearStops.map((stop) => el('button', {
          type: 'button',
          class: 'year-jump-btn',
          text: yearGroupLabel(stop.group),
          title: `${fmt.format(stop.count)} ${stop.count === 1 ? 'dream' : 'dreams'} in ${yearGroupLabel(stop.group)}`,
          onclick: () => jumpToYear(stop.group, stop.index),
        })));
      } else {
        jump.hidden = true;
        jump.replaceChildren();
      }
    }

    const pageInfo = $('#page');
    pageInfo.textContent = `Page ${fmt.format(state.page)} of ${fmt.format(pages)}`;
    $('#prev').disabled = state.page <= 1;
    $('#next').disabled = state.page >= pages;
    alignHash();
  }

  function openDream(id, mode = 'push') {
    if (state.view !== 'search' && !state.dream) {
      lastPanelHash = location.hash || `#view=${state.view}`;
    } else if (!state.dream) {
      lastPanelHash = null;
    }
    returnToRecord = state.dream || id;
    state.dream = id;
    state.view = 'search';
    syncHash(mode);
    render();
  }

  function dreamAnchor(id, label, cls = 'tag-link') {
    const a = el('a', { href: `#dream=${encodeURIComponent(id)}`, class: cls, text: label });
    a.addEventListener('click', (event) => {
      if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      openDream(id);
    });
    return a;
  }

  /* ------------------ Web Audio motif (AQUARIUS) --------------------- */

  let activeAudio = null;

  function stopMotif() {
    if (!activeAudio) return;
    if (activeAudio.timer) clearTimeout(activeAudio.timer);
    if (activeAudio.ctx && activeAudio.ctx.close) {
      try { activeAudio.ctx.close(); } catch (_) {}
    }
    if (activeAudio.onStop) activeAudio.onStop();
    activeAudio = null;
  }

  function aquariusMotifBox() {
    // Verified verbatim from dream_id_228521: "three light notes on piano (F# E D)".
    const NOTES = [
      { name: 'F♯4', freq: 369.99, offset: 0.0 },
      { name: 'E4', freq: 329.63, offset: 0.52 },
      { name: 'D4', freq: 293.66, offset: 1.04 },
    ];
    let looping = false;
    const status = el('span', { class: 'fineprint', role: 'status', 'aria-live': 'polite', text: '' });
    const btn = el('button', { type: 'button', class: 'motif-btn', 'aria-pressed': 'false', text: '♪ Play AQUARIUS motif (F♯4 → E4 → D4)' });
    const loopInput = el('input', { type: 'checkbox' });
    loopInput.addEventListener('change', () => { looping = loopInput.checked; });

    function schedulePhrase(ctx) {
      const now = ctx.currentTime + 0.04;
      for (const note of NOTES) {
        const t = now + note.offset;
        const fund = ctx.createOscillator();
        const over = ctx.createOscillator();
        const gain = ctx.createGain();
        const overGain = ctx.createGain();
        fund.type = 'sine';
        fund.frequency.setValueAtTime(note.freq, t);
        over.type = 'triangle';
        over.frequency.setValueAtTime(note.freq * 2, t);
        overGain.gain.setValueAtTime(0.08, t);
        gain.gain.setValueAtTime(0.0001, t);
        gain.gain.linearRampToValueAtTime(0.18, t + 0.018);
        gain.gain.exponentialRampToValueAtTime(0.0008, t + 1.15);
        fund.connect(gain);
        over.connect(overGain);
        overGain.connect(gain);
        gain.connect(ctx.destination);
        fund.start(t);
        over.start(t);
        fund.stop(t + 1.2);
        over.stop(t + 1.2);
      }
      const phraseMs = 2350;
      activeAudio.timer = setTimeout(() => {
        if (!activeAudio || activeAudio.ctx !== ctx) return;
        if (looping) schedulePhrase(ctx);
        else stopMotif();
      }, phraseMs);
    }

    btn.addEventListener('click', () => {
      if (activeAudio) {
        stopMotif();
        status.textContent = 'Stopped.';
        return;
      }
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) {
        status.textContent = 'Web Audio is not available in this browser.';
        return;
      }
      try {
        const ctx = new AudioCtx();
        btn.setAttribute('aria-pressed', 'true');
        btn.textContent = '■ Stop motif';
        status.textContent = 'Playing F♯4 → E4 → D4 (soft synthesised piano tone).';
        activeAudio = {
          ctx,
          timer: null,
          onStop: () => {
            btn.setAttribute('aria-pressed', 'false');
            btn.textContent = '♪ Play AQUARIUS motif (F♯4 → E4 → D4)';
            status.textContent = '';
          },
        };
        schedulePhrase(ctx);
      } catch (_) {
        status.textContent = 'Could not start audio playback.';
      }
    });

    return el('aside', { class: 'motif-box', 'aria-label': 'AQUARIUS piano motif preview' },
      el('div', { class: 'motif-meta' },
        el('strong', { text: 'Verified motif from entry text: ' }),
        '“three light notes on piano (F# E D) that drop down and mirror the rise of music.” Synthesised locally via Web Audio API.'),
      el('div', { class: 'motif-controls' },
        btn,
        el('label', { class: 'motif-loop' }, loopInput, 'Loop'),
        status));
  }

  function detailLoreStrip(entry) {
    const lt = entry.lore_tags || {};
    const jm = entry.jimdo_source || null;
    const tl = entry.timeline_source || null;
    const hasStrip = jm || tl || lt.eras || lt.arcs || lt.milestone != null || lt.top_ten_rank != null || lt.format_break;
    if (!hasStrip) return null;

    const pills = [];
    if (lt.top_ten_rank != null) pills.push(el('span', { class: 'pill pill-milestone', text: `#${lt.top_ten_rank} Personal Favorite` }));
    if (lt.milestone != null) pills.push(el('span', { class: 'pill pill-milestone', text: (jm && jm.milestone_label) || milestoneOrdinal(lt.milestone) }));
    if (lt.format_break) pills.push(el('span', { class: 'pill pill-format', text: (jm && jm.format_break) || 'Format break' }));
    if (tl && tl.tone) pills.push(tonePill(tl.tone));
    if (tl && tl.date_precision && tl.date_precision !== 'exact') {
      pills.push(el('span', { class: 'pill pill-warn', text: tl.date_precision === 'guessed' ? 'Timeline date guessed' : 'Timeline date noted wrong' }));
    }

    const links = [];
    if (Array.isArray(lt.eras)) {
      for (const slug of lt.eras) {
        const p = periodBySlug.get(slug);
        if (p) links.push(el('a', { href: `#view=timeline&era=${encodeURIComponent(slug)}`, class: 'tag-link', text: `Era: ${p.name}` }));
      }
    }
    if (Array.isArray(lt.arcs)) {
      for (const slug of lt.arcs) {
        const a = arcBySlug.get(slug);
        if (a) links.push(el('a', { href: '#view=arcs', class: 'tag-link', text: `Arc: ${a.name}` }));
      }
    }
    if (jm && safeUrl(jm.upstream_url) && jm.upstream_url !== entry.source_url) {
      links.push(el('a', { href: jm.upstream_url, rel: 'noopener noreferrer', class: 'tag-link', text: `Upstream dream_id #${jm.upstream_dream_id || ''} ↗` }));
    }
    if (jm && safeUrl(jm.image_url)) {
      links.push(el('a', { href: jm.image_url, rel: 'noopener noreferrer', class: 'tag-link', text: 'Archival screenshot ref ↗' }));
    }

    const notes = [];
    if (tl && Array.isArray(tl.event_ids)) {
      for (const eid of tl.event_ids) {
        const ev = eventById.get(eid);
        if (ev) {
          notes.push(el('p', null,
            el('strong', { text: `Timeline (${formatDate(ev.date)}${ev.group && ev.group !== 'standalone' ? ` · ${groupNameBySlug.get(ev.group) || ev.group}` : ''}): ` }),
            ev.description));
        }
      }
    } else if (tl && tl.period_note) {
      notes.push(el('p', null, el('strong', { text: 'Timeline note: ' }), tl.period_note));
    }
    if (jm && jm.note) {
      notes.push(el('p', null, el('strong', { text: 'Jimdo website note: ' }), jm.note));
    }
    if (jm && jm.title_applied) {
      notes.push(el('p', { class: 'fineprint', text: 'Title supplied from 9skdream.jimdofree.com (original scrape was untitled).' }));
    } else if (tl && tl.title_applied) {
      notes.push(el('p', { class: 'fineprint', text: 'Title supplied from Time.Graphics timeline #135467 (original scrape was untitled).' }));
    }
    if (jm && jm.date_applied && jm.previous_date) {
      notes.push(el('p', { class: 'fineprint', text: `Exact day upgraded from spreadsheet month ${jm.previous_date} using 9skdream.jimdofree.com.` }));
    } else if (tl && tl.date_applied && tl.previous_date) {
      notes.push(el('p', { class: 'fineprint', text: `Exact day upgraded from spreadsheet month ${tl.previous_date} using Time.Graphics #135467.` }));
    }

    return el('section', { class: 'lore-strip', 'aria-label': 'Timeline and lore context' },
      pills.length ? el('div', { class: 'lore-pills' }, pills) : null,
      notes.length ? el('details', { class: 'meta-details lore-notes' },
        el('summary', { class: 'meta-summary', text: 'Context notes' }), notes) : null,
      links.length ? el('div', { class: 'lore-strip-links' }, links) : null);
  }

  function detailDiscrepancies(entry) {
    const msgs = [];
    if (entry.jimdo_source && entry.jimdo_source.date_discrepancy_note) {
      msgs.push(entry.jimdo_source.date_discrepancy_note);
    }
    if (entry.timeline_source && entry.timeline_source.date_discrepancy_note
        && !msgs.includes(entry.timeline_source.date_discrepancy_note)) {
      msgs.push(entry.timeline_source.date_discrepancy_note);
    }
    if (!msgs.length) return null;
    return el('details', { class: 'discrepancy-box', 'aria-label': 'Date discrepancy note' },
      el('summary', { class: 'meta-summary', text: 'Date note' }),
      el('p', { class: 'fineprint', text: 'The original dataset date is preserved; sources disagree.' }),
      msgs.map((m) => el('div', { text: m })));
  }

  function detailArcNav(entry) {
    const slugs = (entry.lore_tags && entry.lore_tags.arcs) || [];
    if (!slugs.length) return null;
    const rows = [];
    for (const slug of slugs) {
      const arc = arcBySlug.get(slug);
      if (!arc || !Array.isArray(arc.steps)) continue;
      const idx = arc.steps.findIndex((s) => refId(s) === entry.record_id);
      if (idx < 0) continue;
      let prev = null;
      for (let i = idx - 1; i >= 0; i -= 1) {
        if (refId(arc.steps[i])) { prev = arc.steps[i]; break; }
      }
      let next = null;
      for (let i = idx + 1; i < arc.steps.length; i += 1) {
        if (refId(arc.steps[i])) { next = arc.steps[i]; break; }
      }
      rows.push(el('div', { class: 'arc-nav-row' },
        el('p', { class: 'arc-nav-title', text: `${arc.name} · step ${idx + 1} of ${arc.steps.length}` }),
        el('div', { class: 'arc-nav-links' },
          prev ? dreamAnchor(refId(prev), `← Prev: ${prev.title}`) : el('span', { class: 'fineprint', text: 'Start of recovered steps' }),
          el('a', { href: '#view=arcs', class: 'tag-link', text: 'All steps' }),
          next ? dreamAnchor(refId(next), `Next: ${next.title} →`) : el('span', { class: 'fineprint', text: 'End of recovered steps' }))));
    }
    return rows.length ? el('nav', { class: 'arc-nav', 'aria-label': 'Story arc reading order' }, rows) : null;
  }

  function section(title, ...children) {
    return el('section', { class: 'dream-section' }, el('h3', { text: title }), ...children);
  }

  /* Secondary metadata is hidden by default: one short summary line, the full
   * record on demand. Names are capped at five words so the page reads as the
   * dream first and the bookkeeping second. */
  function metaSection(name, ...children) {
    return el('details', { class: 'dream-section meta-details' },
      el('summary', { class: 'meta-summary', text: name }),
      ...children);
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
    for (const [label, value, hint] of rows) {
      if (value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length)) continue;
      let content;
      if (chips.includes(label) && Array.isArray(value)) content = colorChips(value);
      else content = document.createTextNode(Array.isArray(value) ? value.join(', ') : String(value));
      dl.append(el('dt', { text: label }), el('dd', hint ? { title: hint } : null, content));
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
    return el('details', { class: 'dream-section starred meta-details' },
      el('summary', { class: 'meta-summary' }, el('span', { class: 'star', text: '★' }), document.createTextNode(' Five-star tracker')),
      fieldList(rows, { chips: ['Colours'] }));
  }

  function ratingProvenancePanel(e) {
    const prov = e.rating_provenance;
    if (!prov) return null;
    const retired = prov.previous_inferred_rating;
    const rows = [
      ['Method', prov.method === 'author_confirmed_in_conversation' ? 'Confirmed by the author in conversation' : prov.method],
      ['Recorded', prov.supplied_at],
      ['Previous inference', retired ? `${retired.value}/5 · ${retired.confidence} confidence · ${retired.date} by ${retired.by}` : null],
      ['Previous basis', retired ? retired.basis : null],
      ['Note', prov.note],
    ];
    return el('details', { class: 'dream-section inferred meta-details' },
      el('summary', { class: 'meta-summary', text: 'Rating history' }),
      el('p', { class: 'inferred-note', text: 'This score replaces an earlier agent-inferred rating. The retired guess is kept for audit; it is not a Dream Journal score and no longer marks the entry as unreviewed.' }),
      fieldList(rows.filter(([, v]) => v !== null && v !== undefined && v !== '')));
  }

  function inferredRatingPanel(e) {
    const inf = e.inferred_rating;
    if (!inf || e.dreamjournal_metadata?.rating != null) return null;
    const rows = [
      ['Rating', `${inf.value}/5`],
      ['Confidence', inf.confidence],
      ['Assessed by', inf.by],
      ['Assessed on', inf.date],
      ['Why', inf.basis],
      ['Re-check with', inf.evidence],
    ];
    return el('details', { class: 'dream-section inferred meta-details' },
      el('summary', { class: 'meta-summary', text: 'Inferred rating' }),
      el('p', { class: 'inferred-note', text: 'This is the review agent\u2019s guess, not a Dream Journal score. It is deliberately kept out of the Dream Journal metadata block so the two can never be confused.' }),
      fieldList(rows.filter(([, v]) => v !== null && v !== undefined && v !== '')));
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
      ['Cohesion', m.cohesion == null ? null : String(m.cohesion),
        'Upstream value: 1 on most scraped rows, so treat it as unreliable.'],
    ];
    const hasAnything = rows.some(([, v]) => v !== null && v !== undefined && v !== '');
    if (!hasAnything) return null;
    return metaSection('Dream Journal metadata',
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
    return metaSection('Related dreams',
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
    const back = el('button', { type: 'button', class: 'link-button', text: lastPanelHash ? '← Back' : '← Back to results', onclick: goBack });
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
    const titleMarker = titleChip(entry);
    article.replaceChildren(titleMarker
      ? el('div', { class: 'dream-heading' }, heading, titleMarker)
      : heading);

    // A readable field is either a compact code (a changed field with nothing
    // outstanding) or the full record that carries review details.
    const readableFields = Object.entries(entry.readable_fields || {}).map(([field, details]) => {
      const full = typeof details === 'string'
        ? { status: details === 'v' ? 'verified' : details, changed: true, review_required: false, flags: [], unresolved_count: 0 }
        : details;
      return [field, full];
    });
    const changedReadableFields = readableFields.filter(([, details]) => details.changed);
    const pendingReadableFields = readableFields.filter(([, details]) => details.review_required || ['draft', 'unresolved', 'needs_punctuation_review'].includes(details.status));

    // The whole meta surface is one line: date, ID and a short chip per fact.
    // Longer explanations live in each chip's hover text and in Backup notes.
    article.append(el('p', { class: 'detail-meta' },
      el('span', { text: shortDate(entry) }),
      el('span', { class: 'dot', 'aria-hidden': 'true' }),
      el('span', { text: entry.record_id ? entry.record_id.replace(/^dream_id_/, '#') : 'No dream ID' }),
      statusBadge(entry),
      // Says the prose on screen is the readable edition, not the raw capture.
      changedReadableFields.length
        ? metaChip('Readable', 'Readable edition: the archive text with casing and punctuation restored.', 'badge-title')
        : null,
      ratingBadge(entry),
      inferredRatingBadge(entry),
      lucidBadge(entry)));

    // Lore, date notes and the audio motif come after the dream text itself.
    const loreStrip = detailLoreStrip(entry);
    const discBox = detailDiscrepancies(entry);

    // Everything needed to audit the entry, collected in one collapsed block
    // instead of a stack of paragraphs above the dream text.
    const notes = [];
    if (info.note) {
      const tone = entry.content_status === 'spreadsheet_events_draft' ? 'notice-draft'
        : (entry.content_status === 'metadata_only' || entry.content_status === 'title_only' || entry.content_status === 'user_supplied_metadata_only') ? 'notice-missing' : 'notice';
      notes.push(el('p', { class: tone === 'notice' ? 'notice' : `notice ${tone}` },
        el('strong', { text: 'What this entry is: ' }), info.note));
    }
    const titleNote = titleProvenanceNote(entry);
    if (titleNote) notes.push(titleNote);
    if (!entry.title_provenance && titleSource(entry)) {
      notes.push(el('p', { class: 'fineprint', text: titleSource(entry) + '.' }));
    }
    if (entry.also_known_as) {
      notes.push(el('p', { class: 'fineprint', text: `Also known as: ${entry.also_known_as}` }));
    }
    if (entry.date_text && entry.date && !entry.date_text.startsWith(entry.date)) {
      notes.push(el('p', { class: 'fineprint', text: entry.date_text }));
    }

    if (pendingReadableFields.length) {
      const states = [...new Set(pendingReadableFields.map(([, details]) => details.status))];
      const note = states.includes('draft') || states.includes('needs_punctuation_review')
        ? 'This readable candidate is a draft and still needs maintainer review.'
        : 'An uncertain span is retained from the archive text; no guess was applied.';
      notes.push(el('p', { class: 'notice notice-draft readable-review-note' }, el('strong', { text: 'Readable-edition review: ' }), note));
    }

    let showArchiveText = false;
    const contentBody = entry.content
      ? el('div', { class: 'body' }, entry.content)
      : el('p', { class: 'body muted', text: 'No dream text was recovered for this entry.' });
    const additionalBody = entry.additional_author_text
      ? el('div', { class: 'body' }, entry.additional_author_text)
      : null;
    // The count follows the text actually on screen, so switching between the
    // readable edition and the archive wording updates it instead of drifting.
    // Only the number is shown; how it was counted is the hover text.
    const wordLine = el('p', { class: 'word-count-line' });
    const refreshWordCount = () => {
      const shownWords = countWords(entry.content ? contentBody.textContent : '');
      const shownComments = countWords(entry.additional_author_text && additionalBody ? additionalBody.textContent : '');
      wordLine.replaceChildren(
        el('strong', null, 'Word count: '),
        document.createTextNode(fmt.format(shownWords)));
      wordLine.title = shownComments
        ? `Dream text: ${wordCountText(shownWords)}. Author comments: ${wordCountText(shownComments)}. Counted live from the text shown.`
        : 'Counted live from the text shown. Sort results by length from the Search view.';
    };
    refreshWordCount();
    // "Show archive text" only appears when this entry actually carries the raw
    // capture for a field it can swap back in. Carrying the archive wording for
    // all 622 repaired entries would add ~0.5 MB to the page payload, so the
    // button is hidden rather than shown dead (it used to flip its label while
    // leaving the text unchanged).
    const archiveContent = entry.archive_content;
    const archiveComments = entry.archive_additional_author_text;
    const hasArchiveVariant = archiveContent != null || archiveComments != null;
    if (changedReadableFields.length && hasArchiveVariant) {
      const toggle = el('button', {
        type: 'button',
        class: 'edition-toggle',
        text: 'Show archive text',
        'aria-pressed': 'false',
        title: 'Compare the readable edition with the raw archive wording this entry carries.',
      });
      toggle.addEventListener('click', () => {
        showArchiveText = !showArchiveText;
        toggle.textContent = showArchiveText ? 'Show readable edition' : 'Show archive text';
        toggle.setAttribute('aria-pressed', String(showArchiveText));
        if (entry.content && archiveContent != null) {
          contentBody.textContent = showArchiveText ? archiveContent : entry.content;
        }
        if (additionalBody && archiveComments != null) {
          additionalBody.textContent = showArchiveText ? archiveComments : entry.additional_author_text;
        }
        refreshWordCount();
      });
      article.append(el('div', { class: 'edition-toolbar' }, toggle));
    }
    article.append(contentBody);

    if (entry.additional_author_text && additionalBody) {
      article.append(section(entry.content_status === 'journal_full_text' ? 'Author comments' : 'Additional author text', additionalBody));
    }

    // A comments-only entry has no dream word count to report; the comment body
    // is already on the page, so the line is simply omitted.
    if (dreamWords(entry)) article.append(wordLine);

    if (loreStrip) article.append(loreStrip);
    if (discBox) article.append(discBox);
    if (entry.record_id === 'dream_id_228521') {
      article.append(aquariusMotifBox());
    }

    const starred = fiveStarPanel(entry.five_star_spreadsheet);
    if (starred) article.append(starred);

    const inferredPanel = inferredRatingPanel(entry);
    if (inferredPanel) article.append(inferredPanel);

    const ratingProvPanel = ratingProvenancePanel(entry);
    if (ratingProvPanel) article.append(ratingProvPanel);

    const metaPanel = metadataPanel(entry.dreamjournal_metadata);
    if (metaPanel) article.append(metaPanel);
    const related = relatedSection(entry);
    if (related) article.append(related);

    if (entry.notes) {
      notes.push(el('p', { class: 'fineprint', text: entry.notes }));
    }
    const provenanceBits = [];
    if (entry.source_type) provenanceBits.push(entry.source_type);
    if (entry.views != null) provenanceBits.push(`${fmt.format(entry.views)} views`);
    if (provenanceBits.length) {
      notes.push(el('p', { class: 'fineprint', text: provenanceBits.join(' · ') }));
    }
    if (notes.length) article.append(metaSection('Backup notes', notes));

    if (entry.original_excerpt) {
      article.append(el('details', { class: 'dream-section meta-details' },
        el('summary', { class: 'meta-summary', text: 'Earlier capture' }),
        el('p', { class: 'fineprint', text: `Original pre-replacement text (${entry.original_content_status || 'earlier capture'}).` }),
        el('div', { class: 'body' }, entry.original_excerpt),
        entry.original_excerpt_truncated ? el('p', { class: 'fineprint', text: 'This earlier capture was itself truncated.' }) : null));
    }

    if (entry.source_url && /^https?:\/\//i.test(entry.source_url)) {
      article.append(el('p', { class: 'fineprint' }, el('a', { href: entry.source_url, rel: 'noopener noreferrer', text: 'Original source ↗' })));
    }

    const arcNav = detailArcNav(entry);
    if (arcNav) article.append(arcNav);

    // The hash state is the app's URL API; the Permalink action is the visible
    // share affordance, so no long URL is printed in the page body.
    alignHash();

    article.append(el('p', { class: 'detail-actions' },
      el('button', { type: 'button', class: 'primary', text: lastPanelHash ? '← Back' : '← Back to results', onclick: goBack }),
      // Every dream also has a real page (/dreams/<id>/) for sharing and search.
      entry.record_id ? el('a', { class: 'link-button', href: `dreams/${encodeURIComponent(entry.record_id)}/index.html`, text: 'Permalink' }) : null,
      el('button', { type: 'button', text: '🎲 Another dream', onclick: () => randomDream() }),
      el('button', { type: 'button', text: 'Download Markdown', onclick: () => exportEntryMarkdown(entry) }),
      el('button', { type: 'button', text: 'Download JSON', onclick: () => downloadFile(`${(entry.record_id || 'dream').replace(/[^a-z0-9_-]/gi, '-')}.json`, 'application/json;charset=utf-8', JSON.stringify(safeExportEntry(entry), null, 2)) })));

    document.title = `${recordLabel(entry)} – 9spaceking's Dream Journal`;
    heading.focus({ preventScroll: true });
    // On phones the header and search form can fill the entire viewport.
    // Scroll to the entry, not the document top, so opening it is apparent.
    if (heading.scrollIntoView) heading.scrollIntoView({ block: 'start' });
  }

  /* ------------------ Archive Explorer Panels ------------------------ */

  function setPanelState(patch, mode = 'replace') {
    Object.assign(state, patch);
    syncHash(mode);
    render();
  }

  let visLoaderPromise = null;
  let activeVisTimeline = null;
  let timelineRenderToken = 0;
  const tlUi = {
    layout: 'swimlanes',      // 'swimlanes' | 'compact'
    showMilestones: true,
    selectedId: null,         // 'ev-123' | 'era-slug' | 'ms-100'
  };

  function destroyVisTimeline() {
    timelineRenderToken += 1;
    if (activeVisTimeline) {
      try { activeVisTimeline.destroy(); } catch { /* ignore teardown errors */ }
      activeVisTimeline = null;
    }
  }

  function loadVisTimeline() {
    if (window.vis && typeof window.vis.Timeline === 'function' && typeof window.vis.DataSet === 'function') {
      return Promise.resolve(window.vis);
    }
    if (visLoaderPromise) return visLoaderPromise;
    visLoaderPromise = new Promise((resolve, reject) => {
      if (!document.querySelector('link[data-vis-timeline]')) {
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = 'vendor/vis-timeline-graph2d.min.css';
        link.dataset.visTimeline = '1';
        link.addEventListener('load', () => {
          if (activeVisTimeline && typeof activeVisTimeline.redraw === 'function') {
            activeVisTimeline.redraw();
          }
        }, { once: true });
        const firstSheet = document.querySelector('link[rel="stylesheet"]');
        if (firstSheet && firstSheet.parentNode) {
          // Insert BEFORE style.css so our named-token overrides win cleanly.
          firstSheet.parentNode.insertBefore(link, firstSheet);
        } else {
          document.head.appendChild(link);
        }
      }
      const existing = document.querySelector('script[data-vis-timeline]');
      if (existing) {
        existing.addEventListener('load', () => resolve(window.vis), { once: true });
        existing.addEventListener('error', () => {
          visLoaderPromise = null;
          reject(new Error('Could not load vendored vis-timeline script.'));
        }, { once: true });
        return;
      }
      const script = document.createElement('script');
      script.src = 'vendor/vis-timeline-graph2d.min.js';
      script.defer = true;
      script.dataset.visTimeline = '1';
      script.onload = () => {
        if (window.vis && typeof window.vis.Timeline === 'function') {
          resolve(window.vis);
        } else {
          visLoaderPromise = null;
          reject(new Error('vis-timeline loaded without exporting window.vis.Timeline.'));
        }
      };
      script.onerror = () => {
        visLoaderPromise = null;
        reject(new Error('Could not load vendor/vis-timeline-graph2d.min.js.'));
      };
      document.head.appendChild(script);
    });
    return visLoaderPromise;
  }

  function parseIsoDate(iso) {
    if (!iso) return new Date(2021, 5, 2);
    const parts = String(iso).split('-').map(Number);
    if (parts.length >= 3 && parts.every(Number.isFinite)) {
      return new Date(parts[0], parts[1] - 1, parts[2]);
    }
    const ms = Date.parse(iso);
    return Number.isFinite(ms) ? new Date(ms) : new Date(2021, 5, 2);
  }

  function addDays(dateObj, days) {
    const d = new Date(dateObj.getTime());
    d.setDate(d.getDate() + days);
    return d;
  }

  function renderTimeline(panel) {
    destroyVisTimeline();
    const myToken = timelineRenderToken;
    if (!timeline) {
      panel.replaceChildren(el('p', { text: 'Timeline data is not loaded in this build.' }));
      return;
    }
    const periods = timeline.periods || [];
    const events = timeline.events || [];
    const groups = timeline.groups || [];
    const milestones = timeline.milestones || [];
    const sortedPeriods = periods.slice().sort((a, b) => a.start.localeCompare(b.start));

    const datedCountByEra = new Map();
    for (const p of periods) {
      datedCountByEra.set(
        p.slug,
        entries.filter((e) => e.lore_tags && Array.isArray(e.lore_tags.eras) && e.lore_tags.eras.includes(p.slug)).length,
      );
    }

    const intro = el('div', { class: 'panel-intro' },
      el('h2', { text: 'Timeline & Eras (1999–2021)' }),
      el('p', null,
        'Interactive offline backup of ',
        el('a', { href: timeline.source.url, rel: 'noopener noreferrer', text: 'Time.Graphics #135467' }),
        ` (last updated ${formatDate(timeline.source.updated_at)}): `,
        `${periods.length} named eras, ${events.length} timeline events, and ${milestones.length} milestone dreams from 9skdream.jimdofree.com.`),
      timeline.source.description ? el('p', { class: 'fineprint', text: timeline.source.description }) : null);

    // Filter controls
    const eraSelect = el('select', {
      id: 'tl-era',
      onchange: (e) => {
        tlUi.selectedId = e.target.value ? `era-${e.target.value}` : null;
        setPanelState({ era: e.target.value || null });
      },
    },
      el('option', { value: '', text: `All ${periods.length} eras + inter-era events` }),
      sortedPeriods.map((p) => el('option', {
        value: p.slug,
        selected: state.era === p.slug ? 'selected' : null,
        text: `${p.name} (${p.start.slice(0, 4)}${p.end ? '–' + p.end.slice(0, 4) : '–present'})`,
      })));

    const groupOpts = [{ slug: 'all', name: 'All groups' }, ...groups.map((g) => ({ slug: g.slug, name: `${g.name} (${g.count})` }))];
    const toneOpts = [
      ['all', 'All tones'],
      ['groundbreaking', 'Groundbreaking'],
      ['very_good', 'Very good'],
      ['neutral', 'Neutral'],
      ['nightmare', 'Bad / nightmare'],
    ];

    const controls = el('div', { class: 'panel-controls' },
      el('div', { class: 'control-row' },
        el('label', { class: 'control-label', for: 'tl-era', text: 'Era' }),
        eraSelect,
        (state.era || state.group !== 'all' || state.tone !== 'all')
          ? el('button', {
            type: 'button',
            class: 'filter-btn',
            text: 'Reset filters',
            onclick: () => {
              tlUi.selectedId = null;
              setPanelState({ era: null, group: 'all', tone: 'all' });
            },
          })
          : null),
      el('div', { class: 'control-row', role: 'group', 'aria-label': 'Filter by timeline group' },
        el('span', { class: 'control-label', text: 'Group' }),
        groupOpts.map((g) => el('button', {
          type: 'button',
          class: 'filter-btn',
          'aria-pressed': state.group === g.slug ? 'true' : 'false',
          text: g.name,
          onclick: () => setPanelState({ group: g.slug }),
        }))),
      el('div', { class: 'control-row', role: 'group', 'aria-label': 'Filter by tone' },
        el('span', { class: 'control-label', text: 'Tone' }),
        toneOpts.map(([slug, label]) => el('button', {
          type: 'button',
          class: 'filter-btn',
          'aria-pressed': state.tone === slug ? 'true' : 'false',
          text: label,
          onclick: () => setPanelState({ tone: slug }),
        }))));

    const filteredEvents = events
      .filter((ev) => {
        if (state.group !== 'all' && ev.group !== state.group) return false;
        if (state.tone !== 'all' && ev.tone !== state.tone) return false;
        return true;
      })
      .slice()
      .sort((a, b) => a.date.localeCompare(b.date) || (a.event_id - b.event_id));

    const activeEra = state.era ? periodBySlug.get(state.era) : null;
    const canvasEvents = activeEra
      ? filteredEvents.filter((ev) => ev.date >= activeEra.start && ev.date <= (activeEra.end || activeEra.ongoing_as_of || '2021-06-02'))
      : filteredEvents;

    // Selection Inspector panel (populated when clicking any vis-timeline item or era)
    const inspector = el('section', {
      id: 'tl-inspector',
      class: 'tl-inspector',
      'aria-live': 'polite',
      'aria-label': 'Selected timeline item details',
    });

    const metaLookup = new Map();
    for (const p of sortedPeriods) metaLookup.set(`era-${p.slug}`, { kind: 'era', data: p });
    for (const ev of events) metaLookup.set(`ev-${ev.event_id}`, { kind: 'event', data: ev });
    for (const ms of milestones) {
      if (ms.date) metaLookup.set(`ms-${ms.number}`, { kind: 'milestone', data: ms });
    }

    function computeDefaultWindow() {
      if (activeEra) {
        const s = parseIsoDate(activeEra.start);
        const e = parseIsoDate(activeEra.end || activeEra.ongoing_as_of || '2021-06-02');
        const spanDays = Math.max(30, Math.round((e - s) / 86400000));
        const pad = Math.max(18, Math.round(spanDays * 0.14));
        return [addDays(s, -pad), addDays(e, pad)];
      }
      if (canvasEvents.length && (state.group !== 'all' || state.tone !== 'all')) {
        const s = parseIsoDate(canvasEvents[0].date);
        const e = parseIsoDate(canvasEvents[canvasEvents.length - 1].date);
        const spanDays = Math.max(45, Math.round((e - s) / 86400000));
        const pad = Math.max(30, Math.round(spanDays * 0.12));
        return [addDays(s, -pad), addDays(e, pad)];
      }
      // Default view opens on the dense active archive years so labels read cleanly right away.
      return [new Date(2014, 0, 1), new Date(2021, 7, 15)];
    }

    function renderInspector(itemId) {
      tlUi.selectedId = itemId || null;
      const rec = itemId ? metaLookup.get(itemId) : null;
      if (!rec) {
        setChildren(inspector,
          el('div', { class: 'tl-inspector-empty' },
            el('strong', { text: 'Click any era bar, event card, or milestone pin above to inspect it.' }),
            el('span', { class: 'fineprint', text: 'Tip: drag sideways to pan · Ctrl + scroll (or use + / −) to zoom · double-click an era bar to zoom into its span.' })));
        return;
      }

      if (rec.kind === 'era') {
        const p = rec.data;
        const pEnd = p.end || p.ongoing_as_of || '2021-06-02';
        const inEraCount = filteredEvents.filter((ev) => ev.date >= p.start && ev.date <= pEnd).length;
        const datedCount = datedCountByEra.get(p.slug) || 0;
        const isFilteredToEra = state.era === p.slug;
        setChildren(inspector,
          el('div', { class: 'tl-inspector-head' },
            el('div', { class: 'tl-inspector-title-row' },
              el('span', { class: 'pill pill-arc', text: 'Named era' }),
              el('h3', { text: p.name }),
              tonePill(p.tone || 'neutral'),
              el('span', { class: 'pill', text: `${inEraCount} shown ${inEraCount === 1 ? 'event' : 'events'}` })),
            el('span', { class: 'era-dates', text: `${formatDate(p.start)} – ${p.end ? formatDate(p.end) : `ongoing (${formatDate(p.ongoing_as_of)})`}` })),
          p.description ? el('p', { class: 'tl-inspector-body', text: p.description }) : null,
          el('div', { class: 'tl-inspector-actions' },
            el('button', {
              type: 'button',
              class: 'filter-btn',
              text: isFilteredToEra ? 'Show all eras' : 'Filter list to this era',
              onclick: () => setPanelState({ era: isFilteredToEra ? null : p.slug }),
            }),
            activeVisTimeline ? el('button', {
              type: 'button',
              class: 'filter-btn',
              text: 'Zoom canvas to era',
              onclick: () => {
                const s = parseIsoDate(p.start);
                const e = parseIsoDate(pEnd);
                const pad = Math.max(18, Math.round(((e - s) / 86400000) * 0.12));
                activeVisTimeline.setWindow(addDays(s, -pad), addDays(e, pad), { animation: true });
              },
            }) : null,
            datedCount > 0 ? el('a', { href: `#era=${encodeURIComponent(p.slug)}`, class: 'tag-link', text: `Browse ${datedCount} dated ${datedCount === 1 ? 'entry' : 'entries'} in Search →` }) : null,
            p.opener_record_id ? dreamAnchor(p.opener_record_id, `Opener: ${recordLabel(entryById.get(p.opener_record_id) || { record_id: p.opener_record_id })}`) : null,
            p.closer_record_id ? dreamAnchor(p.closer_record_id, `Closer: ${recordLabel(entryById.get(p.closer_record_id) || { record_id: p.closer_record_id })}`) : null,
            safeUrl(p.url) ? el('a', { href: p.url, rel: 'noopener noreferrer', class: 'fineprint', text: `Time.Graphics period #${p.period_id} ↗` }) : null));
        return;
      }

      if (rec.kind === 'milestone') {
        const ms = rec.data;
        const rid = refId(ms);
        setChildren(inspector,
          el('div', { class: 'tl-inspector-head' },
            el('div', { class: 'tl-inspector-title-row' },
              el('span', { class: 'pill pill-milestone', text: `Milestone · ${ms.label}` }),
              el('h3', { text: ms.title })),
            el('span', { class: 'era-dates', text: ms.date ? formatDate(ms.date) : 'Date unknown' })),
          ms.note ? el('p', { class: 'tl-inspector-body', text: ms.note }) : null,
          el('div', { class: 'tl-inspector-actions' },
            rid ? dreamAnchor(rid, 'Open dream in archive →') : el('span', { class: 'fineprint', text: 'Original dream not recovered in backup' }),
            ms.secondary_record_id ? dreamAnchor(ms.secondary_record_id, recordLabel(entryById.get(ms.secondary_record_id) || { record_id: ms.secondary_record_id })) : null));
        return;
      }

      const ev = rec.data;
      const matched = refId(ev) ? entryById.get(refId(ev)) : null;
      const gLabel = ev.group && ev.group !== 'standalone' ? (groupNameBySlug.get(ev.group) || ev.group) : 'Standalone landmark';
      setChildren(inspector,
        el('div', { class: 'tl-inspector-head' },
          el('div', { class: 'tl-inspector-title-row' },
            el('h3', { text: ev.title }),
            tonePill(ev.tone),
            el('span', { class: 'pill pill-arc', text: gLabel }),
            ev.date_precision === 'guessed' ? el('span', { class: 'pill pill-warn', text: 'Date guessed' }) : null,
            ev.date_precision === 'wrong_date' ? el('span', { class: 'pill pill-warn', text: 'Wrong date noted' }) : null),
          el('span', { class: 'era-dates', text: formatDate(ev.date) })),
        ev.description ? el('p', { class: 'tl-inspector-body', text: ev.description }) : null,
        ev.date_discrepancy_note ? el('p', { class: 'fineprint', text: `Date note: ${ev.date_discrepancy_note}` }) : null,
        el('div', { class: 'tl-inspector-actions' },
          matched ? dreamAnchor(matched.record_id, 'Open dream in archive →') : el('span', { class: 'fineprint', text: 'Original dream not recovered in backup' }),
          safeUrl(ev.url) ? el('a', { href: ev.url, rel: 'noopener noreferrer', class: 'fineprint', text: `Time.Graphics #${ev.event_id} ↗` }) : null));
    }

    function focusTimelineItem(itemId, isoDate) {
      renderInspector(itemId);
      const shell = document.getElementById('tl-shell');
      if (shell && typeof shell.scrollIntoView === 'function') {
        shell.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
      if (activeVisTimeline) {
        try {
          activeVisTimeline.setSelection(itemId, { focus: false });
          if (itemId.startsWith('era-')) {
            const p = periodBySlug.get(itemId.slice(4));
            if (p) {
              const s = parseIsoDate(p.start);
              const e = parseIsoDate(p.end || p.ongoing_as_of || '2021-06-02');
              const pad = Math.max(18, Math.round(((e - s) / 86400000) * 0.14));
              activeVisTimeline.setWindow(addDays(s, -pad), addDays(e, pad), { animation: true });
              return;
            }
          }
          if (isoDate) {
            const d = parseIsoDate(isoDate);
            activeVisTimeline.setWindow(addDays(d, -160), addDays(d, 160), { animation: true });
          } else {
            activeVisTimeline.focus(itemId, { animation: true });
          }
        } catch { /* ignore if item filtered out */ }
      }
    }

    function panCanvas(fraction) {
      if (!activeVisTimeline) return;
      const win = activeVisTimeline.getWindow();
      const delta = (win.end.getTime() - win.start.getTime()) * fraction;
      activeVisTimeline.setWindow(new Date(win.start.getTime() + delta), new Date(win.end.getTime() + delta), { animation: true });
    }

    function zoomCanvas(percentage) {
      if (!activeVisTimeline) return;
      if (percentage < 0) activeVisTimeline.zoomIn(Math.abs(percentage));
      else activeVisTimeline.zoomOut(percentage);
    }

    const canvasHost = el('div', {
      id: 'vis-timeline-host',
      class: 'tl-canvas',
      role: 'region',
      'aria-label': 'Interactive horizontal dream timeline powered by vis-timeline',
    }, el('div', { class: 'tl-loading', text: 'Loading interactive timeline…' }));

    const toolbar = el('div', { class: 'tl-toolbar', role: 'toolbar', 'aria-label': 'Timeline navigation and layout' },
      el('div', { class: 'tl-toolbar-group' },
        el('button', { type: 'button', class: 'filter-btn tl-btn', 'aria-label': 'Pan earlier', text: '◀ Earlier', onclick: () => panCanvas(-0.35) }),
        el('button', { type: 'button', class: 'filter-btn tl-btn', 'aria-label': 'Pan later', text: 'Later ▶', onclick: () => panCanvas(0.35) }),
        el('button', { type: 'button', class: 'filter-btn tl-btn', 'aria-label': 'Zoom in', text: '+ Zoom in', onclick: () => zoomCanvas(-0.42) }),
        el('button', { type: 'button', class: 'filter-btn tl-btn', 'aria-label': 'Zoom out', text: '− Zoom out', onclick: () => zoomCanvas(0.6) })),
      el('div', { class: 'tl-toolbar-group' },
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          text: '2014–2021',
          title: 'Focus on the peak journal years (2014–2021)',
          onclick: () => activeVisTimeline && activeVisTimeline.setWindow(new Date(2014, 0, 1), new Date(2021, 7, 15), { animation: true }),
        }),
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          text: '2007–2021 eras',
          title: 'Fit all 15 named eras (2007–2021)',
          onclick: () => activeVisTimeline && activeVisTimeline.setWindow(new Date(2006, 9, 1), new Date(2021, 8, 1), { animation: true }),
        }),
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          text: 'All (1999–2021)',
          title: 'Zoom all the way out including 1999 birth event',
          onclick: () => activeVisTimeline && activeVisTimeline.setWindow(new Date(1998, 9, 1), new Date(2021, 10, 1), { animation: true }),
        })),
      el('div', { class: 'tl-toolbar-group' },
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          'aria-pressed': tlUi.layout === 'swimlanes' ? 'true' : 'false',
          text: 'Swimlanes',
          onclick: () => { if (tlUi.layout !== 'swimlanes') { tlUi.layout = 'swimlanes'; renderTimeline(panel); } },
        }),
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          'aria-pressed': tlUi.layout === 'compact' ? 'true' : 'false',
          text: 'Compact',
          onclick: () => { if (tlUi.layout !== 'compact') { tlUi.layout = 'compact'; renderTimeline(panel); } },
        }),
        el('button', {
          type: 'button',
          class: 'filter-btn tl-btn',
          'aria-pressed': tlUi.showMilestones ? 'true' : 'false',
          text: 'Milestones track',
          onclick: () => { tlUi.showMilestones = !tlUi.showMilestones; renderTimeline(panel); },
        })));

    const tlShell = el('div', { id: 'tl-shell', class: 'tl-shell' },
      toolbar,
      canvasHost,
      el('div', { class: 'tl-footer-bar' },
        el('span', { class: 'fineprint', text: 'Drag to pan · Ctrl + scroll or +/− to zoom · Powered offline by vis-timeline (MIT)' }),
        el('div', { class: 'legend-items' },
          tonePill('groundbreaking'),
          tonePill('very_good'),
          tonePill('neutral'),
          tonePill('nightmare'))),
      inspector);

    const legend = el('p', {
      class: 'fineprint tl-caveat',
      text: timeline.source.tone_caveat || 'Original Time.Graphics legend: solid green = ground-breaking, lime = very good, yellow = neutral, red = bad/nightmare.',
    });

    function renderEventList(evItems) {
      return el('ol', { class: 'event-list' }, evItems.map((ev) => {
        const matched = refId(ev) ? entryById.get(refId(ev)) : null;
        const gLabel = ev.group && ev.group !== 'standalone' ? (groupNameBySlug.get(ev.group) || ev.group) : null;
        return el('li', { class: 'event-item' },
          el('div', { class: 'event-top' },
            el('span', { class: 'event-title', text: ev.title }),
            el('span', { class: 'event-date', text: formatDate(ev.date) }),
            tonePill(ev.tone),
            gLabel ? el('span', { class: 'pill pill-arc', text: gLabel }) : null,
            ev.date_precision === 'guessed' ? el('span', { class: 'pill pill-warn', text: 'Date guessed' }) : null,
            ev.date_precision === 'wrong_date' ? el('span', { class: 'pill pill-warn', text: 'Wrong date noted' }) : null),
          ev.description ? el('p', { class: 'event-desc', text: ev.description }) : null,
          ev.date_discrepancy_note ? el('p', { class: 'fineprint', text: `Note: ${ev.date_discrepancy_note}` }) : null,
          el('div', { class: 'event-link-row' },
            matched ? dreamAnchor(matched.record_id, 'Open in archive →') : el('span', { class: 'fineprint', text: 'Original dream not recovered in backup' }),
            el('button', {
              type: 'button',
              class: 'tl-locate-btn',
              text: 'Locate on timeline ↑',
              onclick: () => focusTimelineItem(`ev-${ev.event_id}`, ev.date),
            }),
            safeUrl(ev.url) ? el('a', { href: ev.url, rel: 'noopener noreferrer', class: 'fineprint', text: `Time.Graphics #${ev.event_id} ↗` }) : null));
      }));
    }

    const hasSubFilter = state.group !== 'all' || state.tone !== 'all';
    const eraNodes = [];
    let shownEvents = 0;
    let shownEras = 0;

    function buildEraCard(p, pEvents) {
      const datedCount = datedCountByEra.get(p.slug) || 0;
      const actions = [
        el('button', {
          type: 'button',
          class: 'tl-locate-btn',
          text: 'Zoom on timeline ↑',
          onclick: () => focusTimelineItem(`era-${p.slug}`, p.start),
        }),
        datedCount > 0 ? el('a', { href: `#era=${encodeURIComponent(p.slug)}`, class: 'tag-link', text: `Browse ${datedCount} dated ${datedCount === 1 ? 'entry' : 'entries'} in Search →` }) : null,
        p.opener_record_id ? dreamAnchor(p.opener_record_id, `Opener: ${recordLabel(entryById.get(p.opener_record_id) || { record_id: p.opener_record_id })}`) : null,
        p.closer_record_id ? dreamAnchor(p.closer_record_id, `Closer: ${recordLabel(entryById.get(p.closer_record_id) || { record_id: p.closer_record_id })}`) : null,
      ].filter(Boolean);
      return el('article', { class: `era-card tone-accent-${p.tone || 'neutral'}` },
        el('div', { class: 'era-header' },
          el('h3', { text: p.name }),
          el('span', { class: 'era-dates', text: `${formatDate(p.start)} – ${p.end ? formatDate(p.end) : `ongoing (as of ${formatDate(p.ongoing_as_of)})`}` })),
        el('div', { class: 'lore-pills' },
          tonePill(p.tone || 'neutral'),
          el('span', { class: 'pill', text: `${pEvents.length} shown ${pEvents.length === 1 ? 'event' : 'events'}` })),
        el('p', { class: 'era-desc', text: p.description }),
        actions.length ? el('div', { class: 'era-actions' }, actions) : null,
        pEvents.length ? renderEventList(pEvents) : el('p', { class: 'fineprint', text: 'No events match the active filters in this era.' }));
    }

    if (activeEra) {
      shownEvents += canvasEvents.length;
      shownEras = 1;
      eraNodes.push(buildEraCard(activeEra, canvasEvents));
    } else {
      const assigned = new Set();
      let prevEnd = '';
      let prevName = null;
      for (const p of sortedPeriods) {
        const gapEvents = filteredEvents.filter((ev) => !assigned.has(ev.event_id) && ev.date < p.start && (!prevEnd || ev.date > prevEnd));
        if (gapEvents.length) {
          for (const ev of gapEvents) assigned.add(ev.event_id);
          shownEvents += gapEvents.length;
          const gapTitle = prevName ? `Inter-era · ${prevName} → ${p.name}` : `Before ${p.name}`;
          const gapSpan = gapEvents.length > 1
            ? `${formatDate(gapEvents[0].date)} – ${formatDate(gapEvents[gapEvents.length - 1].date)}`
            : formatDate(gapEvents[0].date);
          eraNodes.push(el('section', { class: 'era-interlude' },
            el('div', { class: 'era-interlude-head' },
              el('h3', { text: gapTitle }),
              el('span', { class: 'era-dates', text: gapSpan })),
            renderEventList(gapEvents)));
        }
        const pEnd = p.end || p.ongoing_as_of || '2021-06-02';
        const pEvents = filteredEvents.filter((ev) => !assigned.has(ev.event_id) && ev.date >= p.start && ev.date <= pEnd);
        for (const ev of pEvents) assigned.add(ev.event_id);
        prevEnd = pEnd;
        prevName = p.name;
        if (hasSubFilter && !pEvents.length) continue;
        shownEvents += pEvents.length;
        shownEras += 1;
        eraNodes.push(buildEraCard(p, pEvents));
      }
      const trailing = filteredEvents.filter((ev) => !assigned.has(ev.event_id));
      if (trailing.length) {
        shownEvents += trailing.length;
        eraNodes.push(el('section', { class: 'era-interlude' },
          el('div', { class: 'era-interlude-head' }, el('h3', { text: 'Later timeline events' })),
          renderEventList(trailing)));
      }
    }

    // Milestones Ladder (1st, 100th–1800th)
    const msRows = milestones.map((ms) => {
      const linkCell = [];
      const rid = refId(ms);
      if (rid) linkCell.push(dreamAnchor(rid, recordLabel(entryById.get(rid) || { record_id: rid })));
      if (ms.secondary_record_id) linkCell.push(dreamAnchor(ms.secondary_record_id, recordLabel(entryById.get(ms.secondary_record_id) || { record_id: ms.secondary_record_id })));
      if (ms.date && tlUi.showMilestones) {
        linkCell.push(el('button', {
          type: 'button',
          class: 'tl-locate-btn',
          text: 'Locate ↑',
          onclick: () => focusTimelineItem(`ms-${ms.number}`, ms.date),
        }));
      }
      return el('tr', null,
        el('th', { scope: 'row', text: ms.label }),
        el('td', { text: ms.date ? formatDate(ms.date) : 'Date unknown' }),
        el('td', null,
          el('strong', { text: ms.title }),
          ms.note ? el('div', { class: 'fineprint', text: ms.note }) : null),
        el('td', null, linkCell.length ? el('div', { class: 'lore-strip-links' }, linkCell) : el('span', { class: 'fineprint', text: 'Not in backup' })));
    });

    const summaryLine = el('p', {
      class: 'section-sub',
      role: 'status',
      text: `Showing ${shownEvents} of ${events.length} timeline ${shownEvents === 1 ? 'event' : 'events'} across ${shownEras} named ${shownEras === 1 ? 'era' : 'eras'}${eraNodes.length > shownEras ? ` (+ ${eraNodes.length - shownEras} inter-era intervals)` : ''}.`,
    });

    const initialSelection = tlUi.selectedId && metaLookup.has(tlUi.selectedId)
      ? tlUi.selectedId
      : (activeEra ? `era-${activeEra.slug}` : null);
    renderInspector(initialSelection);

    const indexSection = el('details', { class: 'tl-index-details', open: 'open' },
      el('summary', { class: 'tl-index-summary' },
        el('span', { text: 'Chronological Era & Event Index' }),
        el('span', { class: 'fineprint', text: `${shownEvents} ${shownEvents === 1 ? 'event' : 'events'} · accessible keyboard & print list` })),
      eraNodes.length ? el('div', { class: 'tl-index-body' }, eraNodes) : el('div', { class: 'panel-card' }, el('p', { text: 'No timeline events match that combination of era, group, and tone.' })));

    setChildren(panel,
      intro,
      controls,
      tlShell,
      legend,
      summaryLine,
      indexSection,
      el('h2', { class: 'section-heading', text: 'Milestone Dreams Ladder (1st – 1,800th)' }),
      el('p', { class: 'section-sub', text: 'Every 100th recorded dream tracked on 9skdream.jimdofree.com/important-and-favorite-dreams/.' }),
      el('div', { class: 'table-wrap' },
        el('table', { class: 'data-table' },
          el('thead', null, el('tr', null,
            el('th', { scope: 'col', text: 'Milestone' }),
            el('th', { scope: 'col', text: 'Date' }),
            el('th', { scope: 'col', text: 'Title & note' }),
            el('th', { scope: 'col', text: 'Archive record' }))),
          el('tbody', null, msRows))));
    document.title = "Timeline & Eras – 9spaceking's Dream Journal";

    // Mount official vis-timeline instance lazily (offline vendored script in docs/vendor/).
    loadVisTimeline().then((vis) => {
      if (myToken !== timelineRenderToken || !document.body.contains(canvasHost)) return;
      canvasHost.replaceChildren();

      const visGroups = new vis.DataSet();
      visGroups.add({ id: 'eras', content: 'Named eras', order: 0, className: 'vis-grp-eras' });

      if (tlUi.layout === 'swimlanes') {
        const presentGroups = new Set(canvasEvents.map((ev) => ev.group || 'standalone'));
        let order = 1;
        for (const g of groups) {
          if (!presentGroups.has(g.slug)) continue;
          const cnt = canvasEvents.filter((ev) => (ev.group || 'standalone') === g.slug).length;
          visGroups.add({
            id: `grp-${g.slug}`,
            content: `${g.name} (${cnt})`,
            order: order++,
            className: `vis-grp-track vis-grp-${g.slug}`,
          });
        }
      } else {
        visGroups.add({
          id: 'grp-all',
          content: `Events (${canvasEvents.length})`,
          order: 1,
          className: 'vis-grp-track',
        });
      }

      if (tlUi.showMilestones) {
        const datedMsCount = milestones.filter((m) => m.date).length;
        visGroups.add({
          id: 'milestones',
          content: `Milestones (${datedMsCount})`,
          order: 99,
          className: 'vis-grp-milestones',
        });
      }

      const visItems = [];
      // 1. Subtle full-height background era bands
      for (const p of sortedPeriods) {
        if (activeEra && activeEra.slug !== p.slug) continue;
        const tone = p.tone || 'neutral';
        visItems.push({
          id: `bg-${p.slug}`,
          type: 'background',
          start: parseIsoDate(p.start),
          end: parseIsoDate(p.end || p.ongoing_as_of || '2021-06-02'),
          className: `vis-bg-tone-${tone}`,
          content: '',
        });
        // 2. Clickable range bar inside the top "Named eras" track
        visItems.push({
          id: `era-${p.slug}`,
          group: 'eras',
          type: 'range',
          start: parseIsoDate(p.start),
          end: parseIsoDate(p.end || p.ongoing_as_of || '2021-06-02'),
          className: `vis-era-bar vis-tone-${tone}`,
          title: `${p.name} (${formatDate(p.start)} – ${p.end ? formatDate(p.end) : 'ongoing'})`,
          _label: p.name,
          _kind: 'era',
          _tone: tone,
        });
      }

      // 3. Filtered Time.Graphics events
      for (const ev of canvasEvents) {
        const tone = ev.tone || 'neutral';
        const uncertain = ev.date_precision === 'guessed' || ev.date_precision === 'wrong_date';
        visItems.push({
          id: `ev-${ev.event_id}`,
          group: tlUi.layout === 'swimlanes' ? `grp-${ev.group || 'standalone'}` : 'grp-all',
          type: 'box',
          start: parseIsoDate(ev.date),
          className: `vis-ev-item vis-tone-${tone}${uncertain ? ' vis-ev-uncertain' : ''}`,
          title: `${ev.title} · ${formatDate(ev.date)}${uncertain ? ` (${ev.date_precision.replace('_', ' ')})` : ''}`,
          _label: ev.title,
          _kind: 'event',
          _tone: tone,
        });
      }

      // 4. Optional milestone dream pins (100th – 1800th)
      if (tlUi.showMilestones) {
        for (const ms of milestones) {
          if (!ms.date) continue;
          if (activeEra) {
            const pEnd = activeEra.end || activeEra.ongoing_as_of || '2021-06-02';
            if (ms.date < activeEra.start || ms.date > pEnd) continue;
          }
          visItems.push({
            id: `ms-${ms.number}`,
            group: 'milestones',
            type: 'point',
            start: parseIsoDate(ms.date),
            className: 'vis-ms-item',
            title: `${ms.label}: ${ms.title} (${formatDate(ms.date)})`,
            _label: `${ms.label} · ${ms.title}`,
            _kind: 'milestone',
          });
        }
      }

      const [winStart, winEnd] = computeDefaultWindow();
      const options = {
        start: winStart,
        end: winEnd,
        min: new Date(1998, 0, 1),
        max: new Date(2022, 6, 1),
        zoomMin: 1000 * 60 * 60 * 24 * 21,           // ~3 weeks max zoom-in
        zoomMax: 1000 * 60 * 60 * 24 * 365 * 26,     // full 26-year span
        zoomKey: 'ctrlKey',                           // never hijack normal vertical page scroll
        stack: true,
        stackSubgroups: true,
        selectable: true,
        multiselect: false,
        showCurrentTime: false,
        showTooltips: true,
        tooltip: { followMouse: false, overflowMethod: 'cap' },
        orientation: { axis: 'both' },
        verticalScroll: true,
        minHeight: '300px',
        maxHeight: tlUi.layout === 'swimlanes' ? '560px' : '440px',
        margin: { item: { horizontal: 8, vertical: 6 }, axis: 12 },
        groupOrder: 'order',
        // Return real DOM nodes so vis-timeline renders safely with zero HTML strings.
        template: (item) => {
          if (!item || item.type === 'background') return document.createTextNode('');
          if (item._kind === 'era') {
            return el('span', { class: 'vis-chip-era', text: item._label });
          }
          if (item._kind === 'milestone') {
            return el('span', { class: 'vis-chip-ms', text: item._label });
          }
          return el('span', { class: 'vis-chip-ev' },
            el('span', { class: `tone-dot tone-dot-${item._tone || 'neutral'}`, 'aria-hidden': 'true' }),
            el('span', { class: 'vis-chip-label', text: item._label }));
        },
        groupTemplate: (group) => el('span', { class: 'vis-grp-label', text: group ? group.content : '' }),
      };

      const ds = new vis.DataSet(visItems);
      const tlInstance = new vis.Timeline(canvasHost, ds, visGroups, options);
      activeVisTimeline = tlInstance;

      if (initialSelection && ds.get(initialSelection)) {
        tlInstance.setSelection(initialSelection);
      }

      tlInstance.on('select', (props) => {
        const picked = props && Array.isArray(props.items) && props.items.length ? props.items[0] : null;
        if (picked) renderInspector(picked);
      });

      tlInstance.on('doubleClick', (props) => {
        if (props && typeof props.item === 'string' && props.item.startsWith('era-')) {
          const slug = props.item.slice(4);
          const p = periodBySlug.get(slug);
          if (p) {
            const s = parseIsoDate(p.start);
            const e = parseIsoDate(p.end || p.ongoing_as_of || '2021-06-02');
            const pad = Math.max(18, Math.round(((e - s) / 86400000) * 0.12));
            tlInstance.setWindow(addDays(s, -pad), addDays(e, pad), { animation: true });
          }
        }
      });
    }).catch(() => {
      if (myToken !== timelineRenderToken || !document.body.contains(canvasHost)) return;
      setChildren(canvasHost,
        el('div', { class: 'tl-fallback-note' },
          el('strong', { text: 'Interactive timeline canvas unavailable in this environment.' }),
          el('span', { class: 'fineprint', text: 'Browse every era, event, and milestone in the synchronized chronological index below.' })));
    });
  }

  function renderArcs(panel) {
    if (!lore) {
      panel.replaceChildren(el('p', { text: 'Lore data is not loaded in this build.' }));
      return;
    }
    const allArcs = lore.arcs || [];
    const filterOpts = [
      ['all', `All (${allArcs.length})`],
      ['main', `Main arcs (${allArcs.filter((a) => a.kind === 'main').length})`],
      ['subseries', `Sub-series & streaks (${allArcs.filter((a) => a.kind === 'subseries').length})`],
      ['ongoing', `Ongoing (${allArcs.filter((a) => a.status === 'ongoing').length})`],
      ['concluded', `Concluded (${allArcs.filter((a) => a.status === 'concluded').length})`],
    ];
    const shown = allArcs.filter((a) => {
      if (state.arcFilter === 'main') return a.kind === 'main';
      if (state.arcFilter === 'subseries') return a.kind === 'subseries';
      if (state.arcFilter === 'ongoing') return a.status === 'ongoing';
      if (state.arcFilter === 'concluded') return a.status === 'concluded';
      return true;
    });

    const controls = el('div', { class: 'subnav', role: 'group', 'aria-label': 'Filter story arcs' },
      filterOpts.map(([slug, label]) => el('button', {
        type: 'button',
        class: 'filter-btn',
        'aria-pressed': state.arcFilter === slug ? 'true' : 'false',
        text: label,
        onclick: () => setPanelState({ arcFilter: slug }),
      })));

    const cards = shown.map((arc) => {
      const isStreak = arc.slug === 'three-dream-streak';
      const linkedCount = (arc.steps || []).filter((s) => refId(s)).length;
      const stepsEl = arc.steps && arc.steps.length
        ? el('ol', { class: 'arc-steps' }, arc.steps.map((s) => el('li', { class: 'arc-step' },
          refId(s)
            ? dreamAnchor(refId(s), s.title, '')
            : el('strong', { text: s.title }),
          s.date ? el('span', { class: 'arc-step-meta', text: ` (${formatDate(s.date)})` }) : null,
          !refId(s) ? el('span', { class: 'arc-step-meta', text: ' · not in backup yet' }) : null,
          s.note ? el('div', { class: 'arc-step-meta', text: s.note }) : null)))
        : el('p', { class: 'fineprint', text: 'Individual dreams in this arc are scattered across the journal rather than pinned to a fixed playlist.' });

      const links = [
        arc.search_query ? el('a', { href: searchHash(arc.search_query), class: 'tag-link', text: `Search “${arc.search_query}” →` }) : null,
        ...((arc.external_links || []).map((ext) => safeUrl(ext.url)
          ? el('a', { href: ext.url, rel: 'noopener noreferrer', class: 'tag-link', text: `${ext.label} ↗` })
          : null)),
      ].filter(Boolean);

      return el('article', { class: `arc-card${isStreak ? ' streak-highlight' : ''}` },
        el('div', { class: 'era-header' },
          el('h3', { text: arc.name }),
          el('span', { class: 'era-dates', text: arc.genre })),
        el('div', { class: 'lore-pills' },
          el('span', { class: `pill ${arc.status === 'ongoing' ? 'pill-landmark' : 'pill-neutral'}`, text: arc.status === 'ongoing' ? 'Ongoing' : 'Concluded' }),
          arc.lucid_assisted ? el('span', { class: 'pill pill-lucid', text: '[L-A] Lucid-assisted' }) : null,
          arc.kind === 'subseries' ? el('span', { class: 'pill pill-milestone', text: isStreak ? '3 consecutive dreams' : 'Sub-series' }) : null,
          arc.steps && arc.steps.length ? el('span', { class: 'pill', text: `${linkedCount}/${arc.steps.length} steps in archive` }) : null),
        el('p', { class: 'era-desc', text: arc.summary }),
        stepsEl,
        links.length ? el('div', { class: 'lore-strip-links' }, links) : null);
    });

    const mysteries = lore.unanswered_problems && lore.unanswered_problems.length
      ? el('section', { class: 'panel-intro' },
        el('h2', { text: 'Three Unanswered Plot Mysteries' }),
        el('p', { text: 'Open questions highlighted by the author alongside Theory 1 on the Jimdo homepage:' }),
        el('ol', { class: 'mystery-list' }, lore.unanswered_problems.map((q) => el('li', { text: q }))))
      : null;

    setChildren(panel,
      el('div', { class: 'panel-intro' },
        el('h2', { text: 'Story Arc Reader' }),
        el('p', { text: 'The 11 recurring storylines catalogued on 9skdream.jimdofree.com (7 ongoing, 4 concluded), plus the First 3-Dream Streak and Time.Graphics sub-series. Open any linked step for Prev / Next in Arc navigation.' })),
      controls,
      cards,
      mysteries);
    document.title = "Story Arc Reader – 9spaceking's Dream Journal";
  }

  function renderSparkline(series, months) {
    const max = Math.max(1, ...series.counts);
    const width = 320;
    const height = 68;
    const padX = 6;
    const padTop = 8;
    const padBot = 6;
    const barGap = 2;
    const n = series.counts.length;
    const barW = (width - padX * 2 - barGap * (n - 1)) / n;
    const plotH = height - padTop - padBot;
    const barClass = series.slug === 'jamie' ? 'spark-bar-jamie'
      : series.slug === 'abby' ? 'spark-bar-abby' : 'spark-bar';

    const rects = series.counts.map((count, i) => {
      const h = count ? Math.max(3, (count / max) * plotH) : 1;
      const x = padX + i * (barW + barGap);
      const y = height - padBot - h;
      const r = svgEl('rect', {
        x: x.toFixed(1),
        y: y.toFixed(1),
        width: barW.toFixed(1),
        height: h.toFixed(1),
        rx: 1.5,
        class: barClass,
        opacity: count ? '1' : '0.18',
      });
      r.append(svgEl('title', null, `${months[i]}: ${count} ${count === 1 ? 'appearance' : 'appearances'}`));
      return r;
    });

    const peakVal = Math.max(...series.counts);
    const peakMonth = months[series.counts.indexOf(peakVal)];
    const svg = svgEl('svg', {
      viewBox: `0 0 ${width} ${height}`,
      class: 'spark-svg',
      role: 'img',
      'aria-label': `${series.name} monthly appearances from ${months[0]} to ${months[months.length - 1]}: ${series.total_logged} total, peak ${peakVal} in ${peakMonth}.`,
    }, rects);

    return el('div', { class: 'spark-card' },
      el('div', { class: 'spark-head' },
        el('h4', { text: series.name }),
        el('span', { class: 'spark-total', text: `${series.total_logged} logged${series.pre_2015 ? ` (incl. 1 in 2013)` : ''}` })),
      svg,
      el('div', { class: 'spark-axis' },
        el('span', { text: 'Jan 2015' }),
        el('span', { text: `Peak: ${peakVal} (${peakMonth})` }),
        el('span', { text: 'Aug 2017' })),
      el('div', { class: 'lore-strip-links' },
        el('a', { href: searchHash(series.query), class: 'tag-link', text: `Search “${series.name}” →` })));
  }

  function renderCodex(panel) {
    if (!lore) {
      panel.replaceChildren(el('p', { text: 'Lore data is not loaded in this build.' }));
      return;
    }
    const tabs = [
      ['characters', 'Characters'],
      ['powers', `Powers (${(lore.powers || []).length})`],
      ['skills', 'Skills & Weaknesses'],
      ['profile', 'Dream-Self Sheet'],
    ];
    const subnav = el('nav', { class: 'subnav', 'aria-label': 'Codex sections' },
      tabs.map(([slug, label]) => el('a', {
        href: slug === 'characters' ? '#view=codex' : `#view=codex&tab=${slug}`,
        class: 'subtab',
        'aria-current': state.tab === slug ? 'true' : null,
        text: label,
      })));

    const bodyNodes = [];
    if (state.tab === 'characters') {
      const ch = lore.characters;
      // Defeat scoreboard
      bodyNodes.push(
        el('h3', { class: 'section-heading', text: 'Antagonist Defeat & Rematch Scoreboard' }),
        el('p', { class: 'section-sub', text: 'The six dream defeats catalogued on /dream-characters/antagonists/.' }),
        el('div', { class: 'table-wrap' },
          el('table', { class: 'data-table' },
            el('thead', null, el('tr', null,
              el('th', { scope: 'col', text: 'Opponent' }),
              el('th', { scope: 'col', text: 'Cause' }),
              el('th', { scope: 'col', text: 'Planned?' }),
              el('th', { scope: 'col', text: 'Rematch status' }))),
            el('tbody', null, ch.defeat_scoreboard.map((row) => el('tr', null,
              el('th', { scope: 'row' },
                refId(row) ? dreamAnchor(refId(row), row.opponent, '') : row.opponent),
              el('td', { text: row.cause }),
              el('td', { text: row.planned ? 'Yes' : 'No' }),
              el('td', null, el('span', {
                class: `pill ${row.rematch.startsWith('Defeated') ? 'pill-landmark' : 'pill-bad'}`,
                text: row.rematch,
              }))))))));

      // Monthly sparklines
      const ma = ch.monthly_appearances;
      const numericRows = ma.months.map((m, i) => {
        const vals = ma.series.map((s) => s.counts[i]);
        if (vals.every((v) => v === 0)) return null;
        return el('tr', null,
          el('th', { scope: 'row', text: m }),
          vals.map((v) => el('td', { text: String(v) })));
      }).filter(Boolean);

      bodyNodes.push(
        el('h3', { class: 'section-heading', text: 'Monthly Appearance Sparklines (2015 – Aug 2017)' }),
        el('p', { class: 'section-sub', text: ma.note }),
        el('div', { class: 'grid-3' }, ma.series.map((s) => renderSparkline(s, ma.months))),
        el('details', { class: 'limits' },
          el('summary', { text: 'View exact monthly counts table (screen-reader accessible)' }),
          el('div', { class: 'table-wrap' },
            el('table', { class: 'data-table' },
              el('thead', null, el('tr', null,
                el('th', { scope: 'col', text: 'Month' }),
                ma.series.map((s) => el('th', { scope: 'col', text: s.name })))),
              el('tbody', null, numericRows)))));

      // Dossiers
      const groupButtons = [
        ['all', 'All dossiers'],
        ['antagonists', `Antagonists (${ch.antagonists.length})`],
        ['smartest', `Smartest (${ch.smartest.length})`],
        ['romance', `Romance (${ch.romance.length})`],
        ['other', `Other important (${ch.other_important.length})`],
      ];
      const dossierCard = (item, kindLabel) => el('article', { class: 'panel-card' },
        el('h4', { text: item.name }),
        el('div', { class: 'lore-pills' },
          el('span', { class: 'pill', text: item.role || kindLabel }),
          item.recurring ? el('span', { class: 'pill pill-arc', text: '(R) Recurring' }) : null,
          item.five_star ? el('span', { class: 'pill pill-milestone', text: '(5) 5-star' }) : null),
        el('p', { class: 'card-body-ink', text: item.summary }),
        el('div', { class: 'card-footer' },
          item.query ? el('a', { href: searchHash(item.query), class: 'tag-link', text: `Search journal →` }) : null,
          ...((item.cite_record_ids || []).map((rid) => dreamAnchor(rid, `#${rid.replace(/^dream_id_/, '')}`)))));

      const dossierList = [];
      if (state.charGroup === 'all' || state.charGroup === 'antagonists') {
        for (const x of ch.antagonists) dossierList.push(dossierCard(x, 'Antagonist'));
      }
      if (state.charGroup === 'all' || state.charGroup === 'smartest') {
        for (const x of ch.smartest) dossierList.push(dossierCard(x, 'Smartest'));
      }
      if (state.charGroup === 'all' || state.charGroup === 'romance') {
        for (const x of ch.romance) dossierList.push(dossierCard(x, 'Romance'));
      }
      if (state.charGroup === 'all' || state.charGroup === 'other') {
        for (const x of ch.other_important) dossierList.push(dossierCard(x, 'Notable'));
      }

      bodyNodes.push(
        el('h3', { class: 'section-heading', text: 'Character Dossiers' }),
        el('div', { class: 'subnav', role: 'group', 'aria-label': 'Filter character dossiers' },
          groupButtons.map(([slug, label]) => el('button', {
            type: 'button',
            class: 'filter-btn',
            'aria-pressed': state.charGroup === slug ? 'true' : 'false',
            text: label,
            onclick: () => setPanelState({ charGroup: slug }),
          }))),
        el('div', { class: 'grid-2' }, dossierList));

      // Quick directory index
      const byGroup = new Map();
      for (const item of ch.important_index) {
        if (!byGroup.has(item.group)) byGroup.set(item.group, []);
        byGroup.get(item.group).push(item);
      }
      const dirGroups = [...byGroup.entries()].map(([gName, items]) => el('div', { class: 'directory-group' },
        el('h4', { text: gName }),
        el('div', { class: 'directory-chips' }, items.map((it) => {
          const flags = [it.recurring ? 'R' : '', it.five_star ? '5★' : ''].filter(Boolean).join(' · ');
          return el('a', {
            href: searchHash(it.query),
            class: 'tag-link',
            text: flags ? `${it.name} (${flags})` : it.name,
          });
        }))));

      bodyNodes.push(
        el('h3', { class: 'section-heading', text: 'Quick Character Directory' }),
        el('p', { class: 'section-sub', text: 'R = recurring dream character · 5★ = appears in a 5-star dream. Select any name to search the archive.' }),
        el('div', { class: 'panel-card' }, dirGroups),
        el('p', { class: 'fineprint', text: `Privacy note: ${lore.source.privacy_policy}` }));
    } else if (state.tab === 'powers') {
      const powers = lore.powers || [];
      const filtered = powers.filter((p) => {
        if (state.cat !== 'all' && p.category !== state.cat) return false;
        if (state.trig !== 'all' && !(p.triggers && p.triggers.includes(state.trig))) return false;
        return true;
      });
      bodyNodes.push(
        el('div', { class: 'panel-controls' },
          el('div', { class: 'control-row', role: 'group', 'aria-label': 'Filter by power tier' },
            el('span', { class: 'control-label', text: 'Tier' }),
            POWER_CATS.map(([slug, label]) => el('button', {
              type: 'button',
              class: 'filter-btn',
              'aria-pressed': state.cat === slug ? 'true' : 'false',
              text: label,
              onclick: () => setPanelState({ cat: slug }),
            }))),
          el('div', { class: 'control-row', role: 'group', 'aria-label': 'Filter by activation trigger or hand' },
            el('span', { class: 'control-label', text: 'Trigger' }),
            POWER_TRIGGERS.map(([slug, label]) => el('button', {
              type: 'button',
              class: 'filter-btn',
              'aria-pressed': state.trig === slug ? 'true' : 'false',
              text: label,
              onclick: () => setPanelState({ trig: slug }),
            })))),
        el('p', { class: 'section-sub', role: 'status', text: `Showing ${filtered.length} of ${powers.length} documented dream powers.` }),
        filtered.length
          ? el('div', { class: 'grid-2' }, filtered.map((p) => el('article', { class: 'panel-card' },
            el('h4', { text: p.name }),
            el('div', { class: 'lore-pills' },
              el('span', {
                class: `pill ${p.category === 'trump_card' ? 'pill-milestone' : p.category.startsWith('reliable') ? 'pill-landmark' : p.category === 'unreliable' ? 'pill-warn' : 'pill-arc'}`,
                text: p.reliability,
              }),
              ...((p.triggers || []).map((t) => el('span', { class: 'pill', text: TRIGGER_LABELS[t] || t })))),
            el('p', { class: 'card-body-ink', text: p.summary }),
            p.exception ? el('div', { class: 'exception-note' }, el('strong', { text: 'EXCEPTION: ' }), p.exception) : null,
            el('div', { class: 'card-footer' },
              p.search_query ? el('a', { href: searchHash(p.search_query), class: 'tag-link', text: `Search journal →` }) : null,
              safeUrl(p.external_url) ? el('a', { href: p.external_url, rel: 'noopener noreferrer', class: 'tag-link', text: p.external_label || 'External link ↗' }) : null,
              ...((p.cite_record_ids || []).map((rid) => dreamAnchor(rid, `#${rid.replace(/^dream_id_/, '')}`)))))))
          : el('div', { class: 'panel-card' }, el('p', { text: 'No powers match both that tier and trigger.' })));
    } else if (state.tab === 'skills') {
      bodyNodes.push(
        el('h3', { class: 'section-heading', text: 'Natural Skills' }),
        el('div', { class: 'grid-2' }, (lore.skills.natural || []).map((s) => el('article', { class: 'panel-card' },
          el('h4', { text: s.name }),
          el('p', { class: 'card-body-ink', text: s.summary }),
          s.examples ? el('ul', { class: 'mystery-list' }, s.examples.map((ex) => el('li', { text: ex }))) : null))),
        el('h3', { class: 'section-heading', text: 'Other Skills' }),
        el('div', { class: 'grid-2' }, (lore.skills.other || []).map((s) => el('article', { class: 'panel-card' },
          el('h4', { text: s.name }),
          el('p', { class: 'card-body-ink', text: s.summary })))),
        el('h3', { class: 'section-heading', text: `Weaknesses (${(lore.weaknesses || []).length})` }),
        el('div', { class: 'grid-2' }, (lore.weaknesses || []).map((w) => el('article', { class: 'panel-card' },
          el('h4', { text: w.name }),
          el('p', { class: 'card-body-ink', text: w.summary }),
          w.fears ? el('div', { class: 'lore-pills' }, w.fears.map((f) => el('span', { class: 'pill pill-bad', text: f }))) : null))));
    } else {
      const prof = lore.profile;
      bodyNodes.push(
        el('div', { class: 'grid-2' },
          el('article', { class: 'panel-card' },
            el('h3', { text: 'About Real Self' }),
            el('p', { class: 'card-body-ink', text: prof.about_real_self })),
          el('article', { class: 'panel-card' },
            el('h3', { text: 'About Dream Self' }),
            el('p', { class: 'card-body-ink', text: prof.about_dream_self }))),
        el('h3', { class: 'section-heading', text: 'Short Analysis (6-Stat Dream-Self Sheet)' }),
        el('div', { class: 'grid-2' }, (prof.short_analysis || []).map((st) => el('article', { class: 'panel-card' },
          el('div', { class: 'era-header' },
            el('h4', { text: st.stat }),
            st.hand_note ? el('span', { class: 'pill pill-arc', text: st.hand_note }) : null),
          el('p', { class: 'card-body-ink', text: st.summary })))));
    }

    setChildren(panel,
      el('div', { class: 'panel-intro' },
        el('h2', { text: 'Dream Lore Codex' }),
        el('p', { text: 'Characters, antagonist scoreboard, monthly appearance trends, 3-tier power codex, skills (including the 5 recorded lies), weaknesses, and dream-self profile — archived from 9skdream.jimdofree.com.' })),
      subnav,
      bodyNodes);
    document.title = "Lore Codex – 9spaceking's Dream Journal";
  }

  function computeLiveAnalytics() {
    const fiveStars = entries.filter((e) => e.rating === '5/5');
    let sheetLucid = 0;
    let sheetNonLucid = 0;
    let sheetUnknown = 0;
    const colorCounts = new Map();
    const eventCounts = new Map();
    const groupingCounts = new Map();
    let genreFantasy = 0;
    let genreRealistic = 0;
    let genreMixed = 0;

    for (const e of fiveStars) {
      const fs = e.five_star_spreadsheet || {};
      if (fs.lucid_in_sheet === true) sheetLucid += 1;
      else if (fs.lucid_in_sheet === false) sheetNonLucid += 1;
      else sheetUnknown += 1;

      if (Array.isArray(fs.colors)) {
        for (const raw of fs.colors) {
          const k = String(raw).trim().toLowerCase();
          if (k) colorCounts.set(k, (colorCounts.get(k) || 0) + 1);
        }
      }
      if (Array.isArray(fs.events_listed)) {
        for (const raw of fs.events_listed) {
          const clean = String(raw).trim();
          if (!clean) continue;
          const key = clean.toLowerCase().replace(/^powers$/, 'power');
          const cur = eventCounts.get(key) || { label: clean, count: 0 };
          cur.count += 1;
          eventCounts.set(key, cur);
        }
      }
      if (fs.genre) {
        const g = String(fs.genre).toLowerCase();
        if (g.includes('mix')) genreMixed += 1;
        else if (g.includes('fantasy')) genreFantasy += 1;
        else if (g.includes('realistic')) genreRealistic += 1;
      }
      if (fs.grouping_of_5_of_5_dreams) {
        const grp = String(fs.grouping_of_5_of_5_dreams).trim();
        groupingCounts.set(grp, (groupingCounts.get(grp) || 0) + 1);
      }
    }

    const djScale = new Map([[1.25, 0], [2.5, 0], [3.75, 0], [5, 0]]);
    let djTotal = 0;
    for (const e of entries) {
      const luc = e.dreamjournal_metadata && e.dreamjournal_metadata.lucidity;
      if (typeof luc === 'number' && luc > 0) {
        djTotal += 1;
        djScale.set(luc, (djScale.get(luc) || 0) + 1);
      }
    }

    const topColors = [...colorCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10);
    const topEvents = [...eventCounts.values()].sort((a, b) => b.count - a.count).slice(0, 12);
    const groupings = [...groupingCounts.entries()].sort((a, b) => b[1] - a[1]);

    return {
      fiveStarTotal: fiveStars.length,
      sheetLucid,
      sheetNonLucid,
      sheetUnknown,
      djScale: [...djScale.entries()],
      djTotal,
      topColors,
      topEvents,
      genreFantasy,
      genreRealistic,
      genreMixed,
      genreTotal: genreFantasy + genreRealistic + genreMixed,
      groupings,
    };
  }

  function renderInsights(panel) {
    if (!lore) {
      panel.replaceChildren(el('p', { text: 'Lore data is not loaded in this build.' }));
      return;
    }
    const stats = computeLiveAnalytics();
    const labeledLucid = stats.sheetLucid + stats.sheetNonLucid;
    const lucidPct = labeledLucid ? ((stats.sheetLucid / labeledLucid) * 100).toFixed(1) : '0.0';

    // Top 10 Favorites
    const topTenCards = (lore.top_ten || []).map((item) => el('article', { class: 'panel-card' },
      el('div', { class: 'top-card-row' },
        el('span', { class: 'rank-badge', text: `#${item.rank}` }),
        el('div', null,
          el('h4', { text: item.title }),
          el('p', { text: item.note }))),
      refId(item) ? el('div', { class: 'card-footer' }, dreamAnchor(refId(item), 'Open entry →')) : null));

    // Top 10 Longest — computed from the word counts the page shows everywhere.
    const lengths = wordStats();
    const longestDreams = entries
      .filter((e) => dreamWords(e) > 0)
      .map((e) => ({ e, words: dreamWords(e) }))
      .sort((a, b) => b.words - a.words || (a.e._order - b.e._order))
      .slice(0, 10);
    const longestCards = longestDreams.map(({ e, words }, index) => el('article', { class: 'panel-card' },
      el('div', { class: 'top-card-row' },
        el('span', { class: 'rank-badge', text: `#${index + 1}` }),
        el('div', null,
          el('h4', { text: recordLabel(e) }),
          el('p', { text: `${wordCountText(words)} · ${shortDate(e)}${e.rating === '5/5' ? ' · ★ 5/5' : ''}${commentWords(e) ? ` · +${wordCountText(commentWords(e))} in comments` : ''}` }))),
      refId(e) ? el('div', { class: 'card-footer' }, dreamAnchor(refId(e), 'Open entry →')) : null));

    // Format-break showcase
    const fbCards = (lore.format_breaks || []).map((fb) => el('article', { class: 'panel-card' },
      el('div', { class: 'lore-pills' }, el('span', { class: 'pill pill-format', text: fb.kind })),
      el('h4', { text: fb.title }),
      el('p', { class: 'fineprint', text: fb.date }),
      el('p', { class: 'card-body-ink', text: fb.note }),
      el('div', { class: 'card-footer' },
        refId(fb) ? dreamAnchor(refId(fb), 'Open entry →') : el('span', { class: 'fineprint', text: 'Original entry not recovered in backup' }))));

    // Live Analytics Cards
    const maxColor = stats.topColors.length ? stats.topColors[0][1] : 1;
    const maxEvent = stats.topEvents.length ? stats.topEvents[0].count : 1;
    const maxDj = Math.max(1, ...stats.djScale.map(([, c]) => c));
    const maxGrp = stats.groupings.length ? stats.groupings[0][1] : 1;

    const lucidCard = el('article', { class: 'panel-card' },
      el('h4', { text: 'Lucidity in 5-Star Dreams vs. 2019 Essay' }),
      el('p', { text: 'Computed live from five_star_spreadsheet.lucid_in_sheet (excluding 8 unlabeled entries).' }),
      el('div', { class: 'metric-pair' },
        el('div', { class: 'metric-tile' },
          el('span', { class: 'metric-big', text: `${lucidPct}%` }),
          el('span', { class: 'metric-cap', text: `Live archive (${stats.sheetLucid} of ${labeledLucid})` })),
        el('div', { class: 'metric-tile' },
          el('span', { class: 'metric-big', text: '~51%' }),
          el('span', { class: 'metric-cap', text: 'Jimdo essay (Apr 2019)' }))),
      el('ul', { class: 'bar-list' },
        el('li', { class: 'bar-row' },
          el('div', { class: 'bar-label-row' }, el('span', { text: 'Lucid 5/5' }), el('strong', { text: String(stats.sheetLucid) })),
          el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-blue', style: `width:${(stats.sheetLucid / stats.fiveStarTotal) * 100}%` }))),
        el('li', { class: 'bar-row' },
          el('div', { class: 'bar-label-row' }, el('span', { text: 'Non-lucid 5/5' }), el('strong', { text: String(stats.sheetNonLucid) })),
          el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-gold', style: `width:${(stats.sheetNonLucid / stats.fiveStarTotal) * 100}%` }))),
        el('li', { class: 'bar-row' },
          el('div', { class: 'bar-label-row' }, el('span', { text: 'Not marked in sheet' }), el('strong', { text: String(stats.sheetUnknown) })),
          el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill', style: `width:${(stats.sheetUnknown / stats.fiveStarTotal) * 100}%` })))),
      el('div', { class: 'card-footer' },
        el('a', { href: '#only=five_star,lucid', class: 'tag-link', text: 'Filter lucid 5/5 in Search →' })));

    const djCard = el('article', { class: 'panel-card' },
      el('h4', { text: `DreamJournal.net Lucidity Scale (${stats.djTotal} entries)` }),
      el('p', { text: 'In the archive, available upstream metadata marks lucid dreams on a 4-step scale (1.25 to 5).' }),
      el('ul', { class: 'bar-list' }, stats.djScale.map(([val, count]) => el('li', { class: 'bar-row' },
        el('div', { class: 'bar-label-row' },
          el('span', { text: `Level ${val} / 5` }),
          el('strong', { text: String(count) })),
        el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-blue', style: `width:${(count / maxDj) * 100}%` }))))),
      el('div', { class: 'card-footer' },
        el('a', { href: '#only=lucid', class: 'tag-link', text: `Browse all ${fmt.format((meta.counts && meta.counts.lucid) || 0)} lucid entries →` })));

    const genreCard = el('article', { class: 'panel-card' },
      el('h4', { text: `5/5 Genre Breakdown (${stats.genreTotal} tagged)` }),
      el('p', { text: 'Confirms the author’s note that 5-star dreams lean heavily fantastical (grouped case-insensitively).' }),
      el('div', { class: 'stacked-bar', role: 'img', 'aria-label': `Fantasy ${stats.genreFantasy}, Realistic ${stats.genreRealistic}, Mixed ${stats.genreMixed}` },
        el('div', { class: 'bar-fill', style: `width:${(stats.genreFantasy / Math.max(1, stats.genreTotal)) * 100}%`, title: `Fantasy: ${stats.genreFantasy}` }),
        el('div', { class: 'bar-fill bar-fill-green', style: `width:${(stats.genreRealistic / Math.max(1, stats.genreTotal)) * 100}%`, title: `Realistic: ${stats.genreRealistic}` }),
        el('div', { class: 'bar-fill bar-fill-gold', style: `width:${(stats.genreMixed / Math.max(1, stats.genreTotal)) * 100}%`, title: `Mixed: ${stats.genreMixed}` })),
      el('ul', { class: 'bar-list' },
        el('li', { class: 'bar-row' }, el('div', { class: 'bar-label-row' }, el('span', { text: 'Fantasy / Fantasy (ish)' }), el('strong', { text: `${stats.genreFantasy} (${Math.round((stats.genreFantasy / Math.max(1, stats.genreTotal)) * 100)}%)` }))),
        el('li', { class: 'bar-row' }, el('div', { class: 'bar-label-row' }, el('span', { text: 'Realistic / Realistic (ish)' }), el('strong', { text: `${stats.genreRealistic} (${Math.round((stats.genreRealistic / Math.max(1, stats.genreTotal)) * 100)}%)` }))),
        el('li', { class: 'bar-row' }, el('div', { class: 'bar-label-row' }, el('span', { text: 'Mixed' }), el('strong', { text: `${stats.genreMixed} (${Math.round((stats.genreMixed / Math.max(1, stats.genreTotal)) * 100)}%)` })))));

    const colorsCard = el('article', { class: 'panel-card' },
      el('h4', { text: 'Top Colours in 5/5 Dreams' }),
      el('p', { text: 'Click any colour to search matching dreams (from 36 colour-tagged 5-star entries).' }),
      el('ul', { class: 'bar-list' }, stats.topColors.map(([name, count]) => {
        const sw = swatchColor(name);
        return el('li', { class: 'bar-row' },
          el('div', { class: 'bar-label-row' },
            el('a', { href: searchHash(name, { only: 'five_star' }) },
              sw ? el('span', { class: 'tone-dot', style: `background:${sw};border:1px solid currentColor;margin-right:.35rem`, 'aria-hidden': 'true' }) : null,
              name),
            el('strong', { text: String(count) })),
          el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-gold', style: `width:${(count / maxColor) * 100}%` })));
      })));

    const eventsCard = el('article', { class: 'panel-card' },
      el('h4', { text: 'Top Structural Event Beats (5/5)' }),
      el('p', { text: 'Aggregated case-insensitively across 104 spreadsheet-tracked 5/5 entries.' }),
      el('ul', { class: 'bar-list' }, stats.topEvents.map((ev) => el('li', { class: 'bar-row' },
        el('div', { class: 'bar-label-row' },
          el('a', { href: searchHash(`"${ev.label}"`, { only: 'five_star' }), text: ev.label }),
          el('strong', { text: String(ev.count) })),
        el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-green', style: `width:${(ev.count / maxEvent) * 100}%` }))))));

    const groupsCard = el('article', { class: 'panel-card' },
      el('h4', { text: 'Curated 5/5 Groupings' }),
      el('p', { text: 'Author’s thematic clusters in the 5-star tracker spreadsheet.' }),
      el('ul', { class: 'bar-list' }, stats.groupings.map(([grp, count]) => el('li', { class: 'bar-row' },
        el('div', { class: 'bar-label-row' },
          el('a', { href: searchHash(`"${grp}"`, { only: 'five_star' }), text: grp }),
          el('strong', { text: String(count) })),
        el('div', { class: 'bar-track' }, el('div', { class: 'bar-fill bar-fill-plum', style: `width:${(count / maxGrp) * 100}%` }))))));

    // Discrepancies & archived media refs
    const discCards = (lore.discrepancies || []).map((d) => el('article', { class: 'panel-card' },
      el('h4', { text: d.title }),
      el('p', { class: 'card-body-ink', text: d.summary }),
      refId(d) ? el('div', { class: 'card-footer' }, dreamAnchor(refId(d), 'Inspect record →')) : null));

    const mediaItems = ((lore.source && lore.source.archived_media_refs) || []).map((m) => el('li', null,
      safeUrl(m.url) ? el('a', { href: m.url, rel: 'noopener noreferrer', text: `${m.label} ↗` }) : el('strong', { text: m.label }),
      el('span', { class: 'fineprint', text: ` — ${m.note}` })));

    setChildren(panel,
      el('div', { class: 'panel-intro' },
        el('h2', { text: 'Theories, Top 10 & Live 5-Star Insights' }),
        el('p', { text: 'Comparing the author’s qualitative essays from 9skdream.jimdofree.com against live distributions computed directly from the journal archive.' })),
      el('h3', { class: 'section-heading', text: 'Personal Top 10 Favorite Dreams' }),
      el('div', { class: 'grid-2' }, topTenCards),
      el('h3', { class: 'section-heading', text: 'Top 10 Longest Dreams' }),
      el('p', { class: 'section-sub', text: `Measured live in words of dream text (author comments excluded): ${fmt.format(lengths.totalWords)} words across the ${fmt.format(lengths.withText)} entries that have recovered text, averaging ${fmt.format(lengths.average)} words each.` }),
      el('div', { class: 'grid-2' }, longestCards),
      el('p', null, el('a', { href: searchHash('', { sort: 'longest' }), class: 'tag-link', text: 'Sort the whole journal by length (longest first) →' })),
      el('h3', { class: 'section-heading', text: 'Format-Break Showcase' }),
      el('p', { class: 'section-sub', text: 'Entries where 9spaceking broke standard dream-journal prose (pseudo-code, SCP log, lipogram).' }),
      el('div', { class: 'grid-2' }, fbCards),
      el('h3', { class: 'section-heading', text: 'Four Big Dream Theories' }),
      el('div', { class: 'grid-2' }, (lore.theories || []).map((th) => el('article', { class: 'panel-card' },
        el('span', { class: 'pill pill-arc', text: `Theory ${th.number}` }),
        el('h4', { text: th.title }),
        el('p', { class: 'card-body-ink', text: th.summary }),
        el('div', { class: 'card-footer' },
          th.related_query ? el('a', { href: searchHash(th.related_query), class: 'tag-link', text: 'Search clues →' }) : null,
          ...((th.related_record_ids || []).map((rid) => dreamAnchor(rid, `#${rid.replace(/^dream_id_/, '')}`))))))),
      el('h3', { class: 'section-heading', text: 'Live 5-Star Analytics' }),
      el('div', { class: 'grid-2' }, lucidCard, djCard, genreCard, colorsCard, eventsCard, groupsCard),
      el('h3', { class: 'section-heading', text: '11 Five-Star Dream Similarities (Author’s Essay)' }),
      el('div', { class: 'grid-2' }, (lore.five_star_similarities || []).map((s, i) => el('article', { class: 'panel-card' },
        el('h4', { text: `${i + 1}. ${s.factor}` }),
        el('p', { class: 'card-body-ink', text: s.author_note })))),
      el('h3', { class: 'section-heading', text: 'Documented Cross-Source Discrepancies' }),
      el('p', { class: 'section-sub', text: 'Where Jimdo, Time.Graphics, or the spreadsheet disagree with an indexed record, the original date is preserved rather than overwritten silently.' }),
      el('div', { class: 'grid-2' }, discCards),
      mediaItems.length ? el('details', { class: 'limits' },
        el('summary', { text: `External archival media references (${mediaItems.length}, not hotlinked offline)` }),
        el('ul', null, mediaItems)) : null);
    document.title = "Insights & Top 10 – 9spaceking's Dream Journal";
  }

  function updateNav() {
    const active = state.dream ? 'search' : state.view;
    for (const tab of document.querySelectorAll('#view-nav .view-tab')) {
      if (tab.dataset.view === active) tab.setAttribute('aria-current', 'page');
      else tab.removeAttribute('aria-current');
    }
  }

  function render() {
    clearTimeout(debounce);
    stopMotif();
    updateNav();
    const panel = $('#panel-view');
    const main = $('#main');
    const inPanel = !state.dream && state.view !== 'search';

    if (main) {
      main.classList.toggle('wide-panel', inPanel);
      main.classList.toggle('timeline-panel', inPanel && state.view === 'timeline');
    }

    const insightsEl = $('#insights');
    const addEntryEl = $('#add-entry-panel');
    if (insightsEl) insightsEl.hidden = inPanel;
    if (addEntryEl) addEntryEl.hidden = inPanel;

    if (inPanel && panel) {
      $('#search').hidden = true;
      $('#listing').hidden = true;
      $('#detail').hidden = true;
      panel.hidden = false;
      if (state.view === 'timeline') renderTimeline(panel);
      else {
        destroyVisTimeline();
        if (state.view === 'arcs') renderArcs(panel);
        else if (state.view === 'codex') renderCodex(panel);
        else if (state.view === 'insights') renderInsights(panel);
      }
      alignHash();
      return;
    }

    destroyVisTimeline();
    if (panel) panel.hidden = true;
    $('#search').hidden = false;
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
    if (lastPanelHash) {
      const target = lastPanelHash;
      lastPanelHash = null;
      state.dream = null;
      lastWritten = null;
      location.hash = target;
      return;
    }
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
    state.view = 'search';
    state.era = null;
    state.page = 1;
    state.only = new Set();
    state.status = '';
    state.source = '';
    state.rating = '';
    state.yearFrom = '';
    state.yearTo = '';
    state.sort = DEFAULT_SORT;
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
    if (previousDream && !state.dream && state.view === 'search') {
      returnToRecord = previousDream;
      focusResults();
    }
    // A history traversal can emit both popstate and hashchange. Render once
    // so the second event cannot replace the link we just focused.
    lastWritten = location.hash;
  }

  const KONAMI = ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'];
  let konamiPos = 0;

  function showKonami(show) {
    const banner = $('#konami-banner');
    if (!banner) return;
    banner.hidden = !show;
    if (show) {
      const closeBtn = $('#konami-close');
      if (closeBtn) closeBtn.focus();
    }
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
    const addEntry = $('#add-entry');
    if (addEntry) {
      let draftId;
      // Live counters while composing, using the same counting rule as the
      // archive so an entry's count does not change once it is imported.
      const counters = [...addEntry.querySelectorAll('[data-word-count-for]')];
      const refreshWordCounters = () => {
        for (const out of counters) {
          const field = addEntry.elements.namedItem(out.dataset.wordCountFor);
          out.textContent = wordCountText(countWords(field ? field.value : ''));
        }
      };
      for (const out of counters) {
        const field = addEntry.elements.namedItem(out.dataset.wordCountFor);
        if (field) field.addEventListener('input', refreshWordCounters);
      }
      refreshWordCounters();
      addEntry.addEventListener('reset', () => {
        draftId = undefined;
        const status = $('#add-entry-status');
        if (status) status.textContent = '';
        setTimeout(refreshWordCounters, 0); // values reset after this event
      });
      addEntry.addEventListener('submit', (event) => {
        event.preventDefault();
        const fields = new FormData(addEntry);
        const title = String(fields.get('title') || '').trim();
        const content = String(fields.get('content') || '').trim();
        const status = $('#add-entry-status');
        if (!title || !content) {
          if (status) status.textContent = 'Enter a title and dream text before downloading.';
          addEntry.elements.namedItem(title ? 'content' : 'title').focus();
          return;
        }
        if (!draftId) {
          const bytes = crypto.getRandomValues(new Uint8Array(16));
          draftId = 'local_' + Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
        }
        const entry = {
          record_id: draftId,
          title,
          date: fields.get('date') || null,
          content,
          additional_author_text: String(fields.get('additional_author_text') || '').trim(),
        };
        downloadFile('dream-entry.json', 'application/json', JSON.stringify(entry, null, 2) + '\n');
        if (status) status.textContent = 'Download requested. Import the file using the command below. Clear the form to start a separate entry.';
      });
    }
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
      state.sort = SORTS.has(event.target.value) ? event.target.value : DEFAULT_SORT;
      state.dream = null;
      state.page = 1;
      syncHash('replace');
      render();
    });
    for (const [selector, key] of [['#status-filter', 'status'], ['#source-filter', 'source'], ['#rating-filter', 'rating'], ['#year-from', 'yearFrom'], ['#year-to', 'yearTo']]) {
      const ctrl = $(selector);
      if (!ctrl) continue;
      ctrl.addEventListener('change', (event) => {
        state.q = $('#query').value.trim().slice(0, 200);
        state[key] = event.target.value;
        state.dream = null;
        state.page = 1;
        syncHash('replace');
        render();
      });
    }
    if ($('#export-json')) $('#export-json').addEventListener('click', () => exportResults('json'));
    if ($('#export-csv')) $('#export-csv').addEventListener('click', () => exportResults('csv'));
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
    const nav = $('#view-nav');
    if (nav) {
      nav.addEventListener('click', (event) => {
        const tab = event.target && event.target.closest && event.target.closest('.view-tab');
        if (!tab) return;
        lastPanelHash = null;
      });
    }
    const konamiClose = $('#konami-close');
    if (konamiClose) konamiClose.addEventListener('click', () => showKonami(false));
    document.addEventListener('keydown', (event) => {
      const inField = event.target && event.target.closest && event.target.closest('input, textarea, select, [contenteditable]');
      if (event.key === 'Escape') {
        const banner = $('#konami-banner');
        if (banner && !banner.hidden) {
          showKonami(false);
          return;
        }
      }
      if (inField) {
        konamiPos = 0;
        return;
      }
      if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey) {
        event.preventDefault();
        if (state.view !== 'search' || state.dream) {
          state.view = 'search';
          state.dream = null;
          syncHash('push');
          render();
        }
        $('#query').focus();
        return;
      }
      if (!event.ctrlKey && !event.metaKey && !event.altKey && event.key) {
        const k = event.key.toLowerCase();
        if (k === KONAMI[konamiPos]) {
          konamiPos += 1;
          if (konamiPos === KONAMI.length) {
            konamiPos = 0;
            showKonami(true);
          }
        } else {
          konamiPos = k === KONAMI[0] ? 1 : 0;
        }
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
