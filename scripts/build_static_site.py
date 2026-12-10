#!/usr/bin/env python3
"""Build a self-contained static search site for the dream journal.

Outputs ``docs/index.html``, ``docs/app.js``, ``docs/style.css``,
``docs/data/<digest>/entries.js`` and one real page per dream under
``docs/dreams/<record_id>/``. The
``entries.js`` payload is a JSONP script (not JSON) so the site also works
straight from a ``file://`` URL, where browsers block ``fetch`` of local
files. No Python (or anything else) is needed to view the result: open
``docs/index.html`` in a browser, or serve the ``docs`` folder with any
static host (GitHub Pages uses it as-is).

The per-dream pages are plain server-rendered HTML carrying the same readable
text the viewer shows, with canonical/OG tags, a sitemap and a 404 page. They
exist so each dream has a stable URL a crawler, link preview or reader without
JavaScript can reach; the interactive viewer keeps its ``#dream=…`` hashes.

Usage::

    python3 scripts/build_static_site.py            # rebuild docs/
    python3 scripts/build_static_site.py --check    # fail if docs/ is stale
    python3 scripts/build_static_site.py --output /tmp/dream-site
"""
from __future__ import annotations

import argparse
from datetime import date as _date
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / 'data' / '9spaceking-dreams-indexed.json'
READABLE = ROOT / 'data' / '9spaceking-dreams-readable.json'
RESOLUTIONS = ROOT / 'data' / '9spaceking-dreams-readable-resolutions.json'
TIMELINE = ROOT / 'data' / 'dream-timeline.json'
LORE = ROOT / 'data' / 'jimdo-lore.json'
TEMPLATE = ROOT / 'web' / 'index.html'
ASSETS = ROOT / 'web' / 'assets'
# `docs/` so GitHub Pages' "Deploy from a branch → /docs" works with no extra config.
STATIC_DIR = ROOT / 'docs'

# Absolute origin for canonical/OG/sitemap URLs. Override with --site-url when
# the journal moves to a custom domain, or when previewing a local build.
SITE_URL = 'https://mister-g-lu.github.io/Dream-Journal'
SITE_NAME = "9spaceking's Dream Journal"

_DESCRIPTION_MARKERS = re.compile(r'<(?:unknown|unknown number|my full name|my first name)>', re.I)


def page_description(entry: dict, limit: int = 155) -> str:
    """A truthful one-line description for meta tags.

    Never quotes a privacy placeholder (``<my full name>``) into a description,
    and never claims text exists for an entry that has none.
    """
    text = _DESCRIPTION_MARKERS.sub('', entry.get('content') or '')
    text = re.sub(r'\s+', ' ', text).strip()
    if text:
        if len(text) > limit:
            cut = text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:.')
            text = f'{cut}…'
        return text
    title = entry.get('title') or 'This dream'
    return f'{title}: an entry in the public backup of 9spaceking\'s dream journal. No dream text was recovered.'

# Reuse the readable edition's replay so the site never shows unrepaired text.
sys.path.insert(0, str(ROOT / 'scripts'))
import readable_edition  # noqa: E402

GLOBAL_NAME = 'window.DREAM_DATA'

# Reader-facing fields only; full provenance stays in the dataset and README.
KEEP = (
    'record_id',
    'title',
    'also_known_as',
    'author',
    'date',
    'date_text',
    'date_confidence',
    'source_url',
    'source_type',
    'content_status',
    'content',
    'additional_author_text',
    'original_excerpt',
    'original_content_status',
    'excerpt_truncated',
    'notes',
    'dreamjournal_metadata',
    'rating',
    'inferred_rating',
    'rating_provenance',
    'five_star_spreadsheet',
    'content_provenance',
    'title_provenance',
    'views',
    'lore_tags',
)

JIMDO_KEEP = (
    'title',
    'note',
    'match_confidence',
    'upstream_dream_id',
    'upstream_url',
    'image_url',
    'date_listed',
    'date_discrepancy_note',
    'milestone_number',
    'milestone_label',
    'milestone_date',
    'format_break',
    'title_applied',
    'date_applied',
    'previous_date',
)

TIMELINE_KEEP = (
    'event_ids',
    'title',
    'official_title',
    'date',
    'date_precision',
    'group',
    'tone',
    'tone_source',
    'period_note',
    'date_discrepancy_note',
    'match_confidence',
    'title_applied',
    'date_applied',
    'previous_date',
)


def _intern_notes(entries: list[dict]) -> list[str]:
    """Move repeated entry notes into one shared table.

    Most entries repeat a handful of scraper sentences verbatim, which cost
    hundreds of kilobytes in the payload.  Each entry keeps ``note_index``;
    ``payload['notes']`` holds the distinct strings.
    """
    table: list[str] = []
    seen: dict[str, int] = {}
    for entry in entries:
        note = entry.pop('notes', None)
        if not note:
            continue
        if note not in seen:
            seen[note] = len(table)
            table.append(note)
        entry['note_index'] = seen[note]
    return table


def _intern_lookup(entries: list[dict], field: str, table_name: str, root_obj: dict,
                   keep: tuple[str, ...] = ()) -> None:
    """Move a repeated scalar field into a shared table.

    ``author`` is the same string on every entry, ``source_type`` and
    ``content_status`` have a dozen values between them, and ``date_confidence``
    runs to a few dozen sentences.  Inlining them costs ~200 KB of the payload's
    budget for no reader benefit, so each entry keeps ``<field>_id`` and the
    distinct values live once in ``payload[table_name]``.
    """
    values: list[str] = []
    seen: dict[str, int] = {}
    for entry in entries:
        value = entry.pop(field, None)
        if value is None:
            continue
        if not isinstance(value, str):
            entry[field] = value
            continue
        if value not in seen:
            seen[value] = len(values)
            values.append(value)
        entry[f'{field}_id'] = seen[value]
    if values:
        root_obj[table_name] = values


def _compact_dict(d: dict | None, keys: tuple[str, ...]) -> dict | None:
    if not d:
        return None
    out = {k: d[k] for k in keys if d.get(k) is not None}
    return out or None


def _is_lucid(entry: dict) -> bool:
    sheet = entry.get('five_star_spreadsheet') or {}
    if sheet.get('lucid_in_sheet') is True:
        return True
    dj = entry.get('dreamjournal_metadata') or {}
    luc = dj.get('lucidity')
    return isinstance(luc, (int, float)) and luc > 0


def _rewrite_record_refs(obj):
    """Rename nested ``record_id`` keys inside embedded lore/timeline to ``ref``.

    Keeps ``"record_id":"..."`` unique to the archive entries inside entries.js
    while standalone files in data/ keep explicit ``record_id`` keys.
    """
    if isinstance(obj, list):
        return [_rewrite_record_refs(item) for item in obj]
    if isinstance(obj, dict):
        return {('ref' if k == 'record_id' else k): _rewrite_record_refs(v) for k, v in obj.items() if v is not None}
    return obj


def build_payload(
    dataset_path: Path = DATASET,
    timeline_path: Path = TIMELINE,
    lore_path: Path = LORE,
    readable_path: Path = READABLE,
) -> tuple[str, dict]:
    """Return (jsonp_script_source, stats) for the archive, readable edition, timeline, and lore."""
    dataset = json.loads(dataset_path.read_text(encoding='utf-8'))
    readable = readable_edition.load_readable(readable_path) if readable_path.exists() else None
    readable_by_field = {
        (item.get('record_id'), item.get('field')): item
        for item in (readable or {}).get('entries', [])
    }
    # `--verify` checks every stored repair against the archive, so a stored
    # entry is a verified candidate; only flags/unresolved mark it otherwise.
    readable_status = {
        key: item.get('status') or 'verified' for key, item in readable_by_field.items()
    }
    archive_by_id = {raw.get('record_id'): raw for raw in dataset['entries']}
    timeline = json.loads(timeline_path.read_text(encoding='utf-8')) if timeline_path.exists() else None
    lore = json.loads(lore_path.read_text(encoding='utf-8')) if lore_path.exists() else None
    entries = []
    readable_changed_count = 0
    for index, raw in enumerate(dataset['entries']):
        # Three homepage records have no dream id; give them a stable slug.
        rid = raw.get('record_id')
        if not rid:
            slug = re.sub(r'[^a-z0-9]+', '-', (raw.get('title') or 'homepage').casefold()).strip('-')
            rid = f'homepage_{slug}'
        entry = {key: raw[key] for key in KEEP if raw.get(key) is not None}
        entry['record_id'] = rid
        readable_fields = {}
        for field in ('content', 'additional_author_text'):
            item = readable_by_field.get((raw.get('record_id'), field))
            if not item:
                continue
            archive_text = raw.get(field)
            # The edition stores the finished readable text per field, so this is
            # a lookup, not a replay. It must never fall back to archive text.
            candidate = readable_edition.readable_text(item, archive_by_id)
            if candidate is None:
                continue
            changed = candidate != archive_text
            readable_changed_count += int(changed)
            status = readable_status.get((item.get('record_id'), field), 'verified')
            review_required = bool(item.get('review_required'))
            flags = item.get('flags') or []
            unresolved_count = len(item.get('unresolved') or [])
            if changed or review_required or flags or status in ('draft', 'unresolved', 'verified'):
                # The payload has a hard size budget, so record only the fields the
                # reader actually needs: a one-letter status (changed plus its
                # status code) when the text is clean and different, and the full
                # record only when something is flagged or disputed. app.js fills
                # defaults for the compact form.
                if changed and not review_required and not flags and status != 'draft' \
                        and unresolved_count == 0:
                    readable_fields[field] = 'v' if status == 'verified' else status[:1]
                else:
                    readable_fields[field] = {
                        'status': status,
                        'review_required': review_required,
                        'flags': flags,
                        'unresolved_count': unresolved_count,
                        'changed': changed,
                    }
            # The archive text is only worth carrying when it is short enough to
            # compare by eye. The readable candidate stays verifiable against the
            # dataset (its ledger row keeps the source hash and the edit list), so a
            # full second copy of every repaired field is payload the reader never
            # needs.
            if changed and len(archive_text) <= 240:
                entry[f'archive_{field}'] = archive_text
            if candidate is not None:
                # The readable candidate is the default reader-facing text. Keep
                # the original field alongside it only when a candidate differs.
                entry[field] = candidate
        if readable_fields:
            # The edition version is already announced once in meta.readable_edition.
            entry['readable_fields'] = readable_fields
        lucid_text = ' '.join(str(raw.get(key) or '') for key in ('title', 'content', 'additional_author_text'))
        # Separate literal keyword marker from lucidity score and spreadsheet flags.
        entry['lucid_keyword_mentioned'] = bool(re.search(r'\blucid\b', lucid_text, re.IGNORECASE))
        jm = _compact_dict(raw.get('jimdo_source'), JIMDO_KEEP)
        if jm:
            entry['jimdo_source'] = jm
        tl = _compact_dict(raw.get('timeline_source'), TIMELINE_KEEP)
        if tl:
            entry['timeline_source'] = tl
        # Inferred ratings are the review agent's reading, never a site score.
        # Only emit the convenience flag where it is true: the payload has a
        # hard 2 MB budget in tests, and a false on 1,023 entries costs ~2.5 KB.
        inf = raw.get('inferred_rating') or None
        if inf and (raw.get('dreamjournal_metadata') or {}).get('rating') is None:
            entry['inferred_rating'] = inf
            if inf.get('value') == 1:
                entry['inferred_one_star'] = True
        entry['_order'] = index  # source order from the dataset
        entries.append(entry)
    meta = {
        key: dataset.get(key)
        for key in (
            'dataset_version',
            'title',
            'account_username',
            'profile_url',
            'retrieved_at',
            'scope',
        )
        if key in dataset
    }
    if readable is not None:
        # Only what the page can truthfully say: the edition stores repaired
        # prose, so the count is real; version/status are omitted when absent.
        meta['readable_edition'] = {
            key: value for key, value in (
                ('edition_version', readable.get('edition_version')),
                ('status', readable.get('status')),
            ) if value is not None
        }
        meta['readable_edition']['changed_fields'] = readable_changed_count
        resolutions = (
            json.loads(RESOLUTIONS.read_text(encoding='utf-8')) if RESOLUTIONS.exists() else None
        )
        if resolutions:
            # A count only: the resolution log itself stays out of the payload.
            meta['readable_edition']['resolved_queue_items'] = len(resolutions.get('items') or [])
    meta['counts'] = {
        'entries': len(entries),
        'with_text': sum(1 for e in entries if e.get('content')),
        'five_star': sum(1 for e in entries if e.get('rating') == '5/5'),
        'inferred_one_star': sum(1 for e in entries if e.get('inferred_one_star')),
        'inferred_total': sum(1 for e in entries if e.get('inferred_rating')),
        'drafts': sum(1 for e in entries if e.get('content_status') == 'spreadsheet_events_draft'),
        'lucid_keyword_mentions': sum(1 for e in entries if e.get('lucid_keyword_mentioned')),
        'undated': sum(1 for e in entries if not e.get('date')),
        'lucid': sum(1 for e in entries if _is_lucid(e)),
        'landmarks': sum(1 for e in entries if (e.get('lore_tags') or {}).get('landmark')),
        'milestones': sum(1 for e in entries if (e.get('lore_tags') or {}).get('milestone') is not None),
        'in_arc': sum(1 for e in entries if (e.get('lore_tags') or {}).get('arcs')),
        'format_breaks': sum(1 for e in entries if (e.get('lore_tags') or {}).get('format_break')),
    }
    root_obj: dict = {'meta': meta, 'entries': entries}
    if timeline is not None:
        root_obj['timeline'] = _rewrite_record_refs(timeline)
    if lore is not None:
        root_obj['lore'] = _rewrite_record_refs(lore)
    for field, table_name in (
        ('author', 'authors'),
        ('source_type', 'source_types'),
        ('content_status', 'content_statuses'),
        ('date_confidence', 'date_confidences'),
    ):
        _intern_lookup(root_obj['entries'], field, table_name, root_obj)
    notes_table = _intern_notes(root_obj['entries'])
    if notes_table:
        root_obj['notes'] = notes_table
    payload = json.dumps(root_obj, ensure_ascii=False, separators=(',', ':'), sort_keys=False)
    # Keep the script inert if a dream ever contains "</script".
    payload = payload.replace('</', '<\\/')
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()[:12]
    script = f'/* generated by scripts/build_static_site.py - do not edit */\n{GLOBAL_NAME}={payload};\n'
    return script, {'digest': digest, 'stats': meta['counts'], 'bytes': len(script.encode('utf-8'))}



# ---------------------------------------------------------------------------
# Per-entry pages
# ---------------------------------------------------------------------------
#
# The viewer is a hash router over one document, so every dream shares one URL.
# These pages give each dream a real one: static HTML, readable-edition text,
# a canonical address, and a route back into the interactive archive.

PAGE_CSS = """
.dream-page { max-width: 44rem; margin: 0 auto; }
.dream-page .site-line { display: flex; flex-wrap: wrap; gap: .5rem 1rem; align-items: baseline;
  margin: .2rem 0 1.4rem; font-size: .86rem; }
.dream-page .site-line a { font-weight: 650; }
.dream-page .title-line { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem .6rem; }
.dream-page h1 { margin: 0 0 .5rem; font-size: clamp(1.5rem, 3.4vw, 2rem); line-height: 1.2; }
.dream-page .title-line h1 { margin: 0; }
.dream-page .entry-meta { display: flex; flex-wrap: wrap; gap: .35rem .6rem; align-items: center;
  margin: .4rem 0 1rem; color: var(--secondary-text); font-size: .86rem; }
.dream-page .entry-meta .dot { opacity: .5; }
.dream-page .badge { display: inline-block; cursor: help; }
.dream-page .badge-title { color: var(--secondary-text); background: var(--surface-subtle);
  border-color: var(--border-line); }
.dream-page .badge-title::after { content: "ⓘ"; margin-left: .3em; font-weight: 400; opacity: .75; }
.dream-page .body p { margin: 0 0 .95rem; }
.dream-page .body { white-space: normal; }
/* Provenance is one collapsed line by default: the dream is the page. */
.dream-page .provenance { margin: 1.6rem 0 0; padding: .35rem 1rem .8rem; border: 1px solid var(--border-line);
  border-radius: 10px; background: var(--card-background); font-size: .86rem; }
.dream-page .provenance > summary { min-height: 44px;
  font-size: .9rem; font-weight: 700; color: var(--secondary-text); cursor: pointer; }
.dream-page .provenance[open] > summary { color: var(--body-text); }
.dream-page .provenance p { margin: .3rem 0; }
.dream-page .cta { margin: 1.6rem 0 .4rem; }
.dream-page .cta a { display: inline-block; padding: .6rem .9rem; border-radius: 10px;
  background: var(--link-and-button-purple); color: #fff; font-weight: 700; }
.dream-years { list-style: none; padding: 0; columns: 2 16rem; column-gap: 2rem; }
.dream-years li { break-inside: avoid; margin: .2rem 0; }
.dream-years .count { color: var(--secondary-text); font-size: .85rem; }
.dreams-index h2 { margin: 1.6rem 0 .5rem; font-size: 1.1rem; }
"""


def _para(text: str) -> str:
    """Escape one dream body and split it into paragraphs.

    Escaping is mandatory: the prose contains literal ``<unknown>`` and
    ``<my full name>`` markers that would otherwise be parsed as tags. Blank
    lines are the only paragraph separator, which is what the readable edition
    stores and what ``.body { white-space: pre-wrap }`` renders in the viewer.
    """
    escaped = html.escape(text, quote=False)
    parts = [p.strip() for p in escaped.split('\n\n')]
    return ''.join(f'<p>{p}</p>\n' for p in parts if p)


# One short label (five words at most) plus the full explanation as hover text.
STATUS_LABELS = {
    'machulsky61_full_text_normalized': ('Complete text', 'missing',
        'Complete length as captured, but upstream preprocessing lowercased the text, '
        'stripped punctuation and removed digits.'),
    'metadata_only': ('Metadata only', 'missing',
        'The archive preserved this entry\'s listing but no dream text.'),
    'spreadsheet_events_draft': ('Spreadsheet draft', 'missing',
        'A draft rebuilt from the author\'s 5/5 tracker outline, not the original dream text.'),
    'archive_profile_excerpt_truncated': ('Truncated excerpt', 'missing',
        'An archive excerpt that stops mid-entry; the tail was not recovered.'),
    'archive_profile_excerpt_as_shown': ('Archive excerpt', 'missing',
        'An excerpt as an archive capture showed it.'),
    'user_supplied_metadata_only': ('Owner-supplied metadata', 'missing',
        'The journal owner supplied the title, link and rating; no dream text was recovered.'),
    'indexed_full_text': ('Indexed full text', 'missing',
        'Text preserved from a search-engine snippet of the public page.'),
    'journal_full_text': ('Full text', 'missing', 'Full dream text preserved in this backup.'),
    'title_only': ('Title only', 'missing',
        'Only the title survived; no dream text was recovered.'),
    'user_supplied_excerpt': ('Recovered excerpt', 'missing',
        'An excerpt supplied by the journal owner and kept verbatim.'),
    'user_supplied_restored_text': ('Owner-supplied text', 'missing',
        'Text supplied by the journal owner; the source page was not independently retrieved.'),
    'excerpt': ('Excerpt', 'missing',
        'Only an excerpt of this dream survived in this backup.'),
    'indexed_full_text_with_additional_comment': ('Indexed text + comment', 'missing',
        'Full text and the author\'s comment as preserved from a search-engine snippet.'),
}

TITLE_METHOD_LABELS = {
    'agent_chosen_title_at_user_request': 'AI named',
    'renamed_at_user_request': 'Renamed',
    'user_supplied_link': 'Owner title',
    'user_confirmed_match_from_supplied_url': 'Owner title',
}


def _badge(label: str, tone: str, note: str = '', extra: str = '') -> str:
    """A short meta chip; the full note is the hover text and is repeated in the
    collapsed provenance block, so nothing depends on a mouse."""
    detail = f'{label} — {note}' if note else label
    return (f'<span class="badge badge-{tone}{extra}" title="{html.escape(detail)}">'
            f'{html.escape(label)}</span>')

PROVENANCE_LINE = (
    'Part of a public, partial backup of 9spaceking\'s dream journal. Some entries are '
    'incomplete or normalized; nothing missing has been invented. Dream text belongs to its author.'
)


def render_entry_page(entry: dict, site_url: str = SITE_URL) -> str:
    """One self-contained page for one dream, at /dreams/<record_id>/."""
    rid = entry['record_id']
    title = entry.get('title') or 'Untitled dream'
    canonical = f'{site_url}/dreams/{quote(rid)}/'
    status = entry.get('content_status') or ''
    label, tone, status_note = STATUS_LABELS.get(
        status, (status.replace('_', ' ') or 'Status unknown', 'missing', ''))

    meta_bits = []
    # Meta is a single line of short chips; the explanations are hover text and
    # the collapsed provenance block, never paragraphs above the dream.
    date_text = entry.get('date') or entry.get('date_text')
    meta_bits.append(f'<span>{html.escape(str(date_text))}</span>' if date_text else '<span>Undated</span>')
    meta_bits.append(f'<span>{html.escape(rid.replace("dream_id_", "#"))}</span>' if rid.startswith('dream_id_') else '')
    if entry.get('rating') == '5/5':
        meta_bits.append(_badge('★ 5/5', 'star', 'Labelled 5/5 in the author\'s own spreadsheet tracker.'))
    score = (entry.get('dreamjournal_metadata') or {}).get('rating')
    if score is not None:
        meta_bits.append(_badge(f'{score}/5', 'scored',
                                'Dream Journal score scraped from the public entry page; separate '
                                'from the author\'s 5/5 spreadsheet tracker.'))
    inf = entry.get('inferred_rating')
    if inf and score is None:
        meta_bits.append(_badge(f'Inferred {inf.get("value")}/5', 'inferred',
                                'The review agent\'s guess, not a Dream Journal score.'))
    meta_bits.append(_badge(label, tone, status_note))

    tp = entry.get('title_provenance') or {}
    title_label = TITLE_METHOD_LABELS.get(tp.get('method'))
    title_detail = ''
    if title_label:
        bits = []
        if tp.get('previous_title'):
            bits.append(f'Earlier title: “{tp["previous_title"]}”.')
        if tp.get('note'):
            bits.append(tp['note'])
        title_detail = ' '.join(bits) or title_label
        title_chip = _badge(title_label, 'title', title_detail)
    else:
        title_chip = ''

    body = _para(entry.get('content') or '')
    if not body:
        body = ('<p class="muted">No dream text was recovered for this entry. '
                'The listing, title and metadata survive; the dream itself does not.</p>')
    comments = _para(entry.get('additional_author_text') or '')

    provenance = [f'<p>{html.escape(PROVENANCE_LINE)}</p>']
    if status_note:
        provenance.append(f'<p><strong>What this entry is:</strong> {html.escape(status_note)}</p>')
    if title_label and title_detail:
        provenance.append(f'<p><strong>Title:</strong> {html.escape(title_detail)}</p>')
    source_url = entry.get('source_url')
    if source_url and source_url.startswith('http'):
        provenance.append(f'<p><strong>Source:</strong> <a href="{html.escape(source_url)}" '
                          f'rel="noopener noreferrer">public Dream Journal page</a></p>')

    description = page_description(entry)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} – {SITE_NAME}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{html.escape(canonical)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{html.escape(SITE_NAME)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{html.escape(canonical)}">
<meta property="og:image" content="{site_url}/assets/og-default.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../../assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../../assets/apple-touch-icon.png">
<link rel="stylesheet" href="../../style.css">
<style>{PAGE_CSS}</style>
</head>
<body>
<main class="dream-page">
<p class="site-line"><a href="../../index.html">← {html.escape(SITE_NAME)}</a>
<a href="../index.html">All dreams</a></p>
<article>
<div class="title-line"><h1>{html.escape(title)}</h1>{title_chip}</div>
<p class="entry-meta">{' <span class="dot" aria-hidden="true">·</span> '.join(b for b in meta_bits if b)}</p>
<div class="body">
{body}</div>
{f'<h2>Author comments</h2>{chr(10)}<div class="body">{comments}</div>' if comments else ''}
</article>
<details class="provenance" aria-label="Provenance">
<summary>Source &amp; notes</summary>
{chr(10).join(provenance)}
</details>
<p class="cta"><a href="../../index.html#dream={quote(rid)}">Open in the interactive archive →</a></p>
</main>
</body>
</html>
'''


def render_dreams_index(entries: list[dict], site_url: str = SITE_URL) -> str:
    """A plain browse page: every dream, grouped by year, linking to its page."""
    by_year: dict[str, list[dict]] = {}
    for entry in entries:
        year = str(entry.get('date') or '')[:4]
        key = year if re.fullmatch(r'[0-9]{4}', year) else 'Undated'
        by_year.setdefault(key, []).append(entry)
    ordered = sorted((k for k in by_year if k != 'Undated'), reverse=True)
    if 'Undated' in by_year:
        ordered.append('Undated')
    sections = []
    for year in ordered:
        rows = ''.join(
            f'<li><a href="{quote(e["record_id"])}/index.html">{html.escape(e.get("title") or "Untitled dream")}</a></li>\n'
            for e in by_year[year])
        sections.append(f'<h2 id="y{year}">{html.escape(year)} '
                        f'<span class="count">({len(by_year[year])})</span></h2>\n<ul class="dream-years">\n{rows}</ul>')
    nav = ' · '.join(f'<a href="#y{y}">{html.escape(y)}</a>' for y in ordered)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All {len(entries):,} dreams – {SITE_NAME}</title>
<meta name="description" content="Every recovered dream in the public backup of 9spaceking's dream journal, grouped by year.">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{site_url}/dreams/">
<meta property="og:type" content="website">
<meta property="og:title" content="All {len(entries):,} dreams – {SITE_NAME}">
<meta property="og:image" content="{site_url}/assets/og-default.png">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../assets/apple-touch-icon.png">
<link rel="stylesheet" href="../style.css">
<style>{PAGE_CSS}</style>
</head>
<body>
<main class="dream-page dreams-index">
<p class="site-line"><a href="../index.html">← {html.escape(SITE_NAME)}</a></p>
<h1>All {len(entries):,} dreams</h1>
<p class="section-sub">Grouped by recovered date. {len(by_year.get("Undated", [])):,} entries have no
recovered date and are listed last; they are not placed by guesswork.</p>
<p class="fineprint">{nav}</p>
{chr(10).join(sections)}
</main>
</body>
</html>
'''


def render_404(site_url: str = SITE_URL) -> str:
    """GitHub Pages serves this for unknown paths, including bad dream IDs."""
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not found – {SITE_NAME}</title>
<meta name="description" content="That page is not part of 9spaceking's Dream Journal backup.">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/Dream-Journal/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/Dream-Journal/style.css">
<style>{PAGE_CSS}</style>
</head>
<body>
<main class="dream-page">
<p class="site-line"><a href="/Dream-Journal/">← {html.escape(SITE_NAME)}</a></p>
<h1>This page is not in the backup</h1>
<p>Either the address is mistyped, or the dream it points at was never recovered. Nothing was deleted:
the backup only ever adds entries.</p>
<form id="nf-search" role="search">
<label for="nf-query">Search the journal instead</label>
<div class="searchbox">
<input id="nf-query" type="search" name="q" placeholder="Try: lucid, Abby, Jimmy Neutron" autocomplete="off">
<button type="submit">Search</button>
</div>
</form>
<p class="cta"><a href="/Dream-Journal/dreams/">Browse all dreams →</a></p>
<script>
document.getElementById('nf-search').addEventListener('submit', function (event) {{
  event.preventDefault();
  var q = document.getElementById('nf-query').value.trim();
  location.href = '/Dream-Journal/' + (q ? '#q=' + encodeURIComponent(q) : '');
}});
</script>
</main>
</body>
</html>
'''


def render_sitemap(entries: list[dict], site_url: str = SITE_URL, lastmod: str | None = None) -> str:
    """Every real URL the site serves. Hash-routed viewer states are not pages.

    ``lastmod`` is deliberately omitted unless the caller supplies a real date:
    stamping every URL with the build date would claim all 1,039 pages changed
    on every build, which is both false and noisy in review diffs.
    """
    stamp = f'<lastmod>{lastmod}</lastmod>' if lastmod else ''
    urls = [f'<url><loc>{site_url}/</loc>{stamp}<priority>1.0</priority></url>',
            f'<url><loc>{site_url}/dreams/</loc>{stamp}<priority>0.9</priority></url>']
    urls += [f'<url><loc>{site_url}/dreams/{quote(e["record_id"])}/</loc>{stamp}</url>' for e in entries]
    body = '\n'.join(urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f'{body}\n</urlset>\n')


def render_robots(site_url: str = SITE_URL) -> str:
    return ('User-agent: *\n'
            'Allow: /\n'
            'Disallow: /Dream-Journal/404.html\n'
            f'\nSitemap: {site_url}/sitemap.xml\n')


def _write_if_changed(path: Path, text: str) -> bool:
    """Write only when the bytes differ.

    A rebuild after editing one dream should touch that dream's page, the
    browse index and the sitemap -- not all 1,037 pages.  Skipping identical
    writes keeps diffs reviewable and makes incremental rebuilds cheap.
    """
    if path.exists():
        try:
            if path.read_text(encoding='utf-8') == text:
                return False
        except UnicodeDecodeError:
            pass
    path.write_text(text, encoding='utf-8')
    return True


def write_pages(output: Path, payload: dict, site_url: str = SITE_URL) -> dict:
    """Write every per-dream page, the browse index, sitemap, robots and 404."""
    entries = payload['entries']
    # The payload interns repeated scalars into lookup tables to stay small.
    # Pages need the real strings back.
    statuses = payload.get('content_statuses') or []
    for entry in entries:
        if isinstance(entry.get('content_status_id'), int) and statuses:
            entry['content_status'] = statuses[entry['content_status_id']]
    dreams_dir = output / 'dreams'
    dreams_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for entry in entries:
        page_dir = dreams_dir / entry['record_id']
        page_dir.mkdir(exist_ok=True)  # keep unchanged pages, so rebuilds stay quiet
        written += _write_if_changed(page_dir / 'index.html', render_entry_page(entry, site_url))
    # A dream that left the archive must not keep a live page. Prune only after
    # writing, and only directories, so a stale URL 404s instead of lingering.
    keep = {entry['record_id'] for entry in entries}
    for stale in dreams_dir.iterdir():
        if stale.is_dir() and stale.name not in keep:
            shutil.rmtree(stale)
    dreams_dir.mkdir(parents=True, exist_ok=True)
    written += _write_if_changed(dreams_dir / 'index.html', render_dreams_index(entries, site_url))
    written += _write_if_changed(output / 'sitemap.xml', render_sitemap(entries, site_url))
    written += _write_if_changed(output / 'robots.txt', render_robots(site_url))
    written += _write_if_changed(output / '404.html', render_404(site_url))
    assets_dst = output / 'assets'
    if assets_dst.exists():
        shutil.rmtree(assets_dst)
    if ASSETS.is_dir():
        shutil.copytree(ASSETS, assets_dst)
    return {'pages': len(entries), 'sitemap_urls': len(entries) + 2, 'pages_written': written}


def build(output: Path = STATIC_DIR, dataset_path: Path = DATASET, template: Path = TEMPLATE,
          site_url: str = SITE_URL) -> dict:
    script, info = build_payload(dataset_path)
    page = template.read_text(encoding='utf-8')
    if not re.search(r'<!--\s*DATA_SCRIPT\s*-->', page):
        raise SystemExit(f'{template} is missing the <!-- DATA_SCRIPT --> placeholder')
    page = re.sub(
        r'<!--\s*DATA_SCRIPT\s*-->',
        f'<script src="data/{info["digest"]}/entries.js" defer></script>',
        page,
    )
    data_dir = output / 'data'
    output.mkdir(parents=True, exist_ok=True)
    (data_dir / info['digest']).mkdir(parents=True, exist_ok=True)
    _write_if_changed(data_dir / info['digest'] / 'entries.js', script)
    # Drop superseded digests only after the current one is in place, so an
    # unchanged rebuild leaves the existing payload (and its mtime) alone.
    for stale in data_dir.iterdir():
        if stale.is_dir() and stale.name != info['digest']:
            shutil.rmtree(stale)
    # The template is shared with the future dynamic server, so its asset links are
    # page-relative and work for both site roots.
    for asset in ('app.js', 'style.css'):
        _write_if_changed(output / asset, (template.parent / asset).read_text(encoding='utf-8'))
    vendor_src = template.parent / 'vendor'
    vendor_dst = output / 'vendor'
    if vendor_dst.exists():
        shutil.rmtree(vendor_dst)
    if vendor_src.is_dir():
        shutil.copytree(vendor_src, vendor_dst)
    # Keep the cache-busting query in sync with the asset contents.
    digest = hashlib.sha256((template.parent / 'app.js').read_bytes() + (template.parent / 'style.css').read_bytes()).hexdigest()[:8]
    page = re.sub(r'((?:app\.js|style\.css))\?v=[^"]+', lambda m: f'{m.group(1)}?v={digest}', page)
    # Social, canonical and icon tags are generated from one place so a moved
    # site or a changed title cannot drift between the home page and the
    # per-entry pages.
    page = _inject_home_head(page, site_url)
    _write_if_changed(output / 'index.html', page)
    _write_if_changed(output / '.nojekyll', '')  # for GitHub Pages
    info.update(write_pages(output, _payload_object(script), site_url))
    return info



HOME_HEAD = (
    '<link rel="canonical" href="{site}/">\n'
    '<meta name="theme-color" content="#181626" media="(prefers-color-scheme: dark)">\n'
    '<meta name="theme-color" content="#f7f3e8" media="(prefers-color-scheme: light)">\n'
    '<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">\n'
    '<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">\n'
    '<meta property="og:type" content="website">\n'
    '<meta property="og:site_name" content="{name}">\n'
    '<meta property="og:title" content="{name}">\n'
    '<meta property="og:description" content="A public, searchable backup of 9spaceking\'s dream journal: '
    '1,037 dreams, the author\'s 5/5 tracker, timelines, story arcs and lore.">\n'
    '<meta property="og:url" content="{site}/">\n'
    '<meta property="og:image" content="{site}/assets/og-default.png">\n'
    '<meta name="twitter:card" content="summary_large_image">\n'
)


def _inject_home_head(page: str, site_url: str = SITE_URL) -> str:
    """Add canonical, icon, theme-color and social tags to the viewer template."""
    block = HOME_HEAD.format(site=site_url, name=html.escape(SITE_NAME, quote=True))
    return page.replace('</head>', block + '</head>', 1)


def _payload_object(script: str) -> dict:
    """Parse the JSONP payload back into the dict the pages are built from."""
    prefix = GLOBAL_NAME + '='
    body = script.split(prefix, 1)[1].strip().rstrip(';')
    return json.loads(body.replace('<\\/', '</'))


def is_stale(output: Path = STATIC_DIR, dataset_path: Path = DATASET, template: Path = TEMPLATE,
             site_url: str = SITE_URL) -> bool:

    import tempfile

    # Use the same deterministic build path so HTML, scripts, styles and payload
    # are all checked, including missing or manually edited output files.
    with tempfile.TemporaryDirectory() as tmp:
        expected = Path(tmp) / 'site'
        build(expected, dataset_path, template, site_url)
        expected_files = {p.relative_to(expected) for p in expected.rglob('*') if p.is_file()}
        actual_files = {p.relative_to(output) for p in output.rglob('*') if p.is_file()}
        if expected_files != actual_files:
            return True
        return any((expected / p).read_bytes() != (output / p).read_bytes() for p in expected_files)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=DATASET)
    parser.add_argument('--template', type=Path, default=TEMPLATE)
    parser.add_argument('--output', type=Path, default=STATIC_DIR)
    parser.add_argument('--check', action='store_true', help='exit 1 when the built site is out of date')
    parser.add_argument('--site-url', default=SITE_URL, help='absolute origin for canonical/OG/sitemap URLs')
    parser.add_argument('--also', type=Path, action='append', default=[],
                        help='extra output directory to build in the same run (e.g. --also /tmp/dream-site)')
    args = parser.parse_args(argv)
    if args.check:
        if is_stale(args.output, args.dataset, args.template, args.site_url):
            print('docs/ is out of date: run python3 scripts/build_static_site.py', file=sys.stderr)
            return 1
        print('docs/ is up to date')
        return 0
    info = build(args.output, args.dataset, args.template, args.site_url)
    for extra in args.also:
        build(extra, args.dataset, args.template, args.site_url)
    stats = info['stats']
    # Mark every build directory so leftovers cannot appear in --check output.
    for target in [args.output, *args.also]:
        _write_if_changed(target / '.nojekyll', '')
    outputs = ', '.join(str(path) for path in [args.output, *args.also])
    print(
        f'Wrote {outputs} (data/{info["digest"]}/entries.js, '
        f'{info["bytes"]:,} bytes, {stats["entries"]} entries, {stats["with_text"]} with text)'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
