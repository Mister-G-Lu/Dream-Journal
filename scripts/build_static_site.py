#!/usr/bin/env python3
"""Build a self-contained static search site for the dream journal.

Outputs ``docs/index.html``, ``docs/app.js``, ``docs/style.css`` and
``docs/data/<digest>/entries.js``. The
``entries.js`` payload is a JSONP script (not JSON) so the site also works
straight from a ``file://`` URL, where browsers block ``fetch`` of local
files. No Python (or anything else) is needed to view the result: open
``docs/index.html`` in a browser, or serve the ``docs`` folder with any
static host (GitHub Pages uses it as-is).

Usage::

    python3 scripts/build_static_site.py            # rebuild docs/
    python3 scripts/build_static_site.py --check    # fail if docs/ is stale
    python3 scripts/build_static_site.py --output /tmp/dream-site
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / 'data' / '9spaceking-dreams-indexed.json'
READABLE = ROOT / 'data' / '9spaceking-dreams-readable.json'
RESOLUTIONS = ROOT / 'data' / '9spaceking-dreams-readable-resolutions.json'
TIMELINE = ROOT / 'data' / 'dream-timeline.json'
LORE = ROOT / 'data' / 'jimdo-lore.json'
TEMPLATE = ROOT / 'web' / 'index.html'
# `docs/` so GitHub Pages' "Deploy from a branch → /docs" works with no extra config.
STATIC_DIR = ROOT / 'docs'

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
            'limitations',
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


def build(output: Path = STATIC_DIR, dataset_path: Path = DATASET, template: Path = TEMPLATE) -> dict:
    script, info = build_payload(dataset_path)
    html = template.read_text(encoding='utf-8')
    if not re.search(r'<!--\s*DATA_SCRIPT\s*-->', html):
        raise SystemExit(f'{template} is missing the <!-- DATA_SCRIPT --> placeholder')
    html = re.sub(
        r'<!--\s*DATA_SCRIPT\s*-->',
        f'<script src="data/{info["digest"]}/entries.js" defer></script>',
        html,
    )
    data_dir = output / 'data'
    if data_dir.exists():
        shutil.rmtree(data_dir)  # drop previous digests so the folder never accumulates
    (data_dir / info['digest']).mkdir(parents=True)
    output.mkdir(parents=True, exist_ok=True)
    (data_dir / info['digest'] / 'entries.js').write_text(script, encoding='utf-8')
    # The template is shared with the future dynamic server, so its asset links are
    # page-relative and work for both site roots.
    for asset in ('app.js', 'style.css'):
        (output / asset).write_text((template.parent / asset).read_text(encoding='utf-8'), encoding='utf-8')
    vendor_src = template.parent / 'vendor'
    vendor_dst = output / 'vendor'
    if vendor_dst.exists():
        shutil.rmtree(vendor_dst)
    if vendor_src.is_dir():
        shutil.copytree(vendor_src, vendor_dst)
    # Keep the cache-busting query in sync with the asset contents.
    digest = hashlib.sha256((template.parent / 'app.js').read_bytes() + (template.parent / 'style.css').read_bytes()).hexdigest()[:8]
    html = re.sub(r'((?:app\.js|style\.css))\?v=[^"]+', lambda m: f'{m.group(1)}?v={digest}', html)
    (output / 'index.html').write_text(html, encoding='utf-8')
    (output / '.nojekyll').write_text('', encoding='utf-8')  # for GitHub Pages
    return info


def is_stale(output: Path = STATIC_DIR, dataset_path: Path = DATASET, template: Path = TEMPLATE) -> bool:
    import tempfile

    # Use the same deterministic build path so HTML, scripts, styles and payload
    # are all checked, including missing or manually edited output files.
    with tempfile.TemporaryDirectory() as tmp:
        expected = Path(tmp) / 'site'
        build(expected, dataset_path, template)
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
    parser.add_argument('--also', type=Path, action='append', default=[],
                        help='extra output directory to build in the same run (e.g. --also /tmp/dream-site)')
    args = parser.parse_args(argv)
    if args.check:
        if is_stale(args.output, args.dataset, args.template):
            print('docs/ is out of date: run python3 scripts/build_static_site.py', file=sys.stderr)
            return 1
        print('docs/ is up to date')
        return 0
    info = build(args.output, args.dataset, args.template)
    for extra in args.also:
        build(extra, args.dataset, args.template)
    stats = info['stats']
    # Mark every build directory so leftovers cannot appear in --check output.
    for target in [args.output, *args.also]:
        (target / '.nojekyll').write_text('', encoding='utf-8')
    outputs = ', '.join(str(path) for path in [args.output, *args.also])
    print(
        f'Wrote {outputs} (data/{info["digest"]}/entries.js, '
        f'{info["bytes"]:,} bytes, {stats["entries"]} entries, {stats["with_text"]} with text)'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
