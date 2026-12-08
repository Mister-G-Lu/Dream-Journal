#!/usr/bin/env python3
"""Enrich data/9spaceking-dreams-indexed.json from the Jimdo site and Time.Graphics timeline.

Reads ``data/dream-timeline.json`` and ``data/jimdo-lore.json`` and applies verified,
provenance-tracked metadata to matched entries in ``data/9spaceking-dreams-indexed.json``
without ever modifying dream prose (``content`` or ``additional_author_text``), ratings,
content statuses, or ``dream_id_228521``'s locked fields.

Idempotent: re-running on an already-enriched dataset produces byte-identical output.

Usage::

    python3 scripts/import_jimdo_and_timeline.py            # apply in place
    python3 scripts/import_jimdo_and_timeline.py --report   # dry-run summary
    python3 scripts/import_jimdo_and_timeline.py --check    # exit 1 if out of sync
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / 'data' / '9spaceking-dreams-indexed.json'
TIMELINE = ROOT / 'data' / 'dream-timeline.json'
LORE = ROOT / 'data' / 'jimdo-lore.json'

ISO_DAY_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
ISO_MONTH_RE = re.compile(r'^\d{4}-\d{2}$')
EMAIL_RE = re.compile(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', re.IGNORECASE)
WORD_TOKEN_RE = re.compile(r'[a-z]+')

# Never alter primary fields (title, date, rating, content, content_status, content_provenance)
# on AQUARIUS — locked by tests/test_build_static_site.py and archive provenance.
LOCKED_PRIMARY_RECORDS = {'dream_id_228521'}

# A title the journal owner chose, supplied or confirmed is a primary field too:
# a later re-enrichment must never restore the archive's old name over it. The
# rename itself stays auditable in each entry's title_provenance.
USER_CHOSEN_TITLE_METHODS = frozenset({
    'renamed_at_user_request',
    'agent_chosen_title_at_user_request',
    'user_supplied_link',
    'user_confirmed_match_from_supplied_url',
})

# SHA-256 digests of lowercase "first last" pairs and "(last)" tokens scrubbed from public
# Jimdo lore/timeline files, stored hashed so personal names stay out of repository code.
PRIVACY_DISALLOWED_SHA256 = frozenset({
    '29bcdb27f50d65cf8d474b8201d578ae5216549ad866a7acf329780990d7fb0e',
    '2adb60c0130476d53a69c1efdaa9dd954f36bd503f255d2cb6e2be8f491b9916',
    '4c4172367b3d0b27fe46c1807b9f28de47991ed4ad2b6ac56150e5566b3cdc50',
    '5e254cb78bfbbc0100cde6509dfd008052632723c01d71c62456bdcc21236312',
    '8273673f07cda9de5e4c9ef30d8162db38fdf5ed24f65642ffdbc764538c93b7',
    'd855bfd6b19c55015b5bd39cc02696e60e3e96340a0f6ded4bbc1f7a7d064515',
    'da4d29177e2de8bbd9de5020dae397ea0274038c9773f49ca2c6c33ccfc7863e',
    'f0f46fd8d6f866bf01db8ab4cd4e477163447fd0ab0378fb941d6d4196f53764',
    'f446047acd9299bdfffc57c5ac6e984996a7f8d5a4db8aedc8ce643bffa25e0d',
    'f8ce0d46d30be75b75a597779ed2724b9846e6249e38e33d29be648ffa960192',
})


def _merge_aka(existing: str | None, additions: list[str], primary_title: str | None) -> str | None:
    parts: list[str] = []
    seen: set[str] = set()
    primary_norm = (primary_title or '').strip().casefold()
    if existing:
        for chunk in re.split(r'\s*/\s*|\s*;\s*', existing):
            c = chunk.strip()
            if c and c.casefold() not in seen and c.casefold() != primary_norm:
                seen.add(c.casefold())
                parts.append(c)
    for item in additions:
        if not item:
            continue
        for chunk in re.split(r'\s*/\s*', item):
            c = chunk.strip()
            if c and c.casefold() not in seen and c.casefold() != primary_norm:
                seen.add(c.casefold())
                parts.append(c)
    return ' / '.join(parts) if parts else None


def _periods_for_date(date_str: str | None, periods: list[dict]) -> list[str]:
    if not date_str:
        return []
    # Match full dates directly; month-only dates match if any day in the month overlaps.
    if ISO_DAY_RE.match(date_str):
        lo = hi = date_str
    elif ISO_MONTH_RE.match(date_str):
        lo = f'{date_str}-01'
        hi = f'{date_str}-31'
    else:
        return []
    matched: list[str] = []
    for period in periods:
        start = period['start']
        # For ongoing open-ended periods (Dry Spell), cap automatic matching at the
        # timeline's updated_at date (2021-06-02) rather than projecting indefinitely.
        end = period['end'] or period.get('ongoing_as_of')
        if end and hi >= start and lo <= end:
            matched.append(period['slug'])
    return matched


def validate_sources(dataset: dict, timeline: dict, lore: dict) -> None:
    record_ids = {e.get('record_id') for e in dataset['entries'] if e.get('record_id')}

    # Verify timeline references.
    for ev in timeline['events']:
        rid = ev.get('record_id')
        if rid and rid not in record_ids:
            raise ValueError(f'Timeline event {ev["event_id"]} references unknown record_id {rid!r}')
        for rel in ev.get('related_record_ids') or []:
            if rel not in record_ids:
                raise ValueError(f'Timeline event {ev["event_id"]} references unknown related_record_id {rel!r}')
    for ms in timeline['milestones']:
        for key in ('record_id', 'secondary_record_id'):
            rid = ms.get(key)
            if rid and rid not in record_ids:
                raise ValueError(f'Milestone {ms["number"]} references unknown {key} {rid!r}')
    for lm in timeline['jimdo_landmarks']:
        rid = lm.get('record_id')
        if rid and rid not in record_ids:
            raise ValueError(f'Jimdo landmark {lm["title"]!r} references unknown record_id {rid!r}')

    # Verify lore references.
    for arc in lore['arcs']:
        for step in arc['steps']:
            rid = step.get('record_id')
            if rid and rid not in record_ids:
                raise ValueError(f'Arc {arc["slug"]!r} step {step["title"]!r} references unknown record_id {rid!r}')
    for item in lore['top_ten']:
        rid = item.get('record_id')
        if rid and rid not in record_ids:
            raise ValueError(f'Top 10 rank {item["rank"]} references unknown record_id {rid!r}')
    for fb in lore['format_breaks']:
        rid = fb.get('record_id')
        if rid and rid not in record_ids:
            raise ValueError(f'Format break {fb["title"]!r} references unknown record_id {rid!r}')
    for disc in lore['discrepancies']:
        rid = disc.get('record_id')
        if rid and rid not in record_ids:
            raise ValueError(f'Discrepancy {disc["title"]!r} references unknown record_id {rid!r}')
    for pwr in lore['powers']:
        for rid in pwr.get('cite_record_ids') or []:
            if rid not in record_ids:
                raise ValueError(f'Power {pwr["name"]!r} cites unknown record_id {rid!r}')

    # Verify monthly appearance sums.
    ma = lore['characters']['monthly_appearances']
    month_count = len(ma['months'])
    for s in ma['series']:
        if len(s['counts']) != month_count:
            raise ValueError(f'Series {s["name"]!r} has {len(s["counts"])} months, expected {month_count}')
        expected = sum(s['counts']) + s.get('pre_2015', 0)
        if s['total_logged'] != expected:
            raise ValueError(f'Series {s["name"]!r} total_logged={s["total_logged"]} != computed {expected}')

    # Verify privacy scrubbing on public lore/timeline files (no emails or scrubbed surnames).
    combined = json.dumps(lore, ensure_ascii=False) + ' ' + json.dumps(timeline, ensure_ascii=False)
    if EMAIL_RE.search(combined):
        raise ValueError('Email address found in public lore/timeline JSON')
    low = combined.casefold()
    words = WORD_TOKEN_RE.findall(low)
    candidates = [f'{a} {b}' for a, b in zip(words, words[1:])]
    candidates.extend(re.findall(r'\([a-z]+\)', low))
    for candidate in candidates:
        digest = hashlib.sha256(candidate.encode('utf-8')).hexdigest()
        if digest in PRIVACY_DISALLOWED_SHA256:
            raise ValueError(f'Privacy-sensitive name found in lore/timeline (sha256={digest[:12]})')


def apply_enrichment(dataset: dict, timeline: dict, lore: dict) -> tuple[dict, dict]:
    """Return (enriched_dataset_copy, stats)."""
    validate_sources(dataset, timeline, lore)
    out = copy.deepcopy(dataset)
    by_id = {e.get('record_id'): e for e in out['entries'] if e.get('record_id')}

    # Indexes from timeline & lore.
    landmarks_by_rid: dict[str, dict] = {}
    for lm in timeline['jimdo_landmarks']:
        if lm.get('record_id'):
            landmarks_by_rid[lm['record_id']] = lm

    events_by_rid: dict[str, list[dict]] = {}
    for ev in timeline['events']:
        if ev.get('record_id'):
            events_by_rid.setdefault(ev['record_id'], []).append(ev)

    milestones_by_rid: dict[str, dict] = {}
    for ms in timeline['milestones']:
        if ms.get('record_id'):
            milestones_by_rid[ms['record_id']] = ms
        if ms.get('secondary_record_id'):
            milestones_by_rid[ms['secondary_record_id']] = dict(ms, _secondary=True)

    arcs_by_rid: dict[str, list[str]] = {}
    for arc in lore['arcs']:
        for step in arc['steps']:
            rid = step.get('record_id')
            if rid:
                lst = arcs_by_rid.setdefault(rid, [])
                if arc['slug'] not in lst:
                    lst.append(arc['slug'])

    top_ten_by_rid = {item['record_id']: item['rank'] for item in lore['top_ten'] if item.get('record_id')}
    format_breaks_by_rid = {fb['record_id']: fb for fb in lore['format_breaks'] if fb.get('record_id')}
    opener_dates_by_rid: dict[str, tuple[str, str]] = {}
    for p in timeline['periods']:
        if p.get('opener_record_id'):
            opener_dates_by_rid[p['opener_record_id']] = (p['start'], f"Opener of {p['name']} period")

    stats = {
        'titles_set': 0,
        'dates_set_from_null': 0,
        'dates_upgraded_month_to_day': 0,
        'source_urls_set': 0,
        'entries_with_jimdo_source': 0,
        'entries_with_timeline_source': 0,
        'entries_with_lore_tags': 0,
        'changes': [],
    }

    for entry in out['entries']:
        rid = entry.get('record_id')
        if not rid:
            continue

        # Capture previous enrichment markers so re-runs stay idempotent.
        prev_jimdo = entry.get('jimdo_source') or {}
        prev_tl = entry.get('timeline_source') or {}
        chosen_title = (entry.get('title_provenance') or {}).get('method') in USER_CHOSEN_TITLE_METHODS
        had_title_originally = chosen_title or (
            entry.get('title') is not None
            and not prev_jimdo.get('title_applied')
            and not prev_tl.get('title_applied')
        )
        orig_date = prev_jimdo.get('previous_date') if 'previous_date' in prev_jimdo else (
            prev_tl.get('previous_date') if 'previous_date' in prev_tl else entry.get('date')
        )
        orig_date_confidence = prev_jimdo.get('previous_date_confidence') if 'previous_date_confidence' in prev_jimdo else (
            prev_tl.get('previous_date_confidence') if 'previous_date_confidence' in prev_tl else entry.get('date_confidence')
        )
        orig_source_url = prev_jimdo.get('previous_source_url') if 'previous_source_url' in prev_jimdo else entry.get('source_url')
        orig_aka = prev_jimdo.get('previous_also_known_as') if 'previous_also_known_as' in prev_jimdo else (
            prev_tl.get('previous_also_known_as') if 'previous_also_known_as' in prev_tl else entry.get('also_known_as')
        )

        # Strip prior generated keys before recomputing deterministically.
        entry.pop('jimdo_source', None)
        entry.pop('timeline_source', None)
        entry.pop('lore_tags', None)

        lm = landmarks_by_rid.get(rid)
        evs = events_by_rid.get(rid, [])
        ms = milestones_by_rid.get(rid)
        fb = format_breaks_by_rid.get(rid)
        arc_slugs = arcs_by_rid.get(rid, [])
        top_rank = top_ten_by_rid.get(rid)
        opener = opener_dates_by_rid.get(rid)

        locked = rid in LOCKED_PRIMARY_RECORDS

        jimdo_block: dict | None = None
        tl_block: dict | None = None
        aka_additions: list[str] = []

        applied_title: str | None = None
        title_source_kind: str | None = None
        applied_date: str | None = None
        applied_date_conf: str | None = None
        date_source_kind: str | None = None

        if lm or ms or fb:
            jimdo_block = {
                'page': 'https://9skdream.jimdofree.com/important-and-favorite-dreams/',
            }
            if lm:
                jimdo_block['title'] = lm['title']
                jimdo_block['note'] = lm['note']
                jimdo_block['match_confidence'] = lm['match_confidence']
                if lm.get('upstream_dream_id') is not None:
                    jimdo_block['upstream_dream_id'] = lm['upstream_dream_id']
                if lm.get('upstream_url'):
                    jimdo_block['upstream_url'] = lm['upstream_url']
                if lm.get('image_url'):
                    jimdo_block['image_url'] = lm['image_url']
                if lm.get('date'):
                    jimdo_block['date_listed'] = lm['date']
                if lm.get('date_discrepancy_note'):
                    jimdo_block['date_discrepancy_note'] = lm['date_discrepancy_note']
                if lm.get('also_known_as'):
                    aka_additions.append(lm['also_known_as'])
                if not locked and not had_title_originally and not lm.get('keep_title_unset'):
                    applied_title = lm['title']
                    title_source_kind = 'jimdo'
                elif lm.get('title') and not lm.get('keep_title_unset'):
                    aka_additions.append(lm['title'])
                if not locked and lm.get('date') and ISO_DAY_RE.match(lm['date']) and not lm.get('date_discrepancy_note'):
                    applied_date = lm['date']
                    applied_date_conf = 'high' if lm['match_confidence'] == 'exact_url' else 'medium'
                    date_source_kind = 'jimdo'

            if ms:
                jimdo_block['milestone_number'] = ms['number']
                jimdo_block['milestone_label'] = ms['label']
                if ms.get('date'):
                    jimdo_block['milestone_date'] = ms['date']
                if ms.get('_secondary'):
                    ms_title = 'The Flower I Saw That Day'
                elif ms['number'] == 400:
                    ms_title = 'Drive for Science'
                else:
                    ms_title = ms['title']
                if not locked and not had_title_originally and not applied_title:
                    applied_title = ms_title
                    title_source_kind = 'jimdo'
                if not locked and ms.get('date') and ISO_DAY_RE.match(ms['date']) and not applied_date:
                    applied_date = ms['date']
                    applied_date_conf = 'high' if ms['match_confidence'] in ('exact_url', 'exact_spreadsheet') else 'medium'
                    date_source_kind = 'jimdo'

            if fb:
                jimdo_block['format_break'] = fb['kind']

        if evs:
            primary_ev = evs[0]
            tl_block = {
                'timeline_url': timeline['source']['url'],
                'event_ids': [ev['event_id'] for ev in evs],
                'title': primary_ev['title'],
                'date': primary_ev['date'],
                'date_precision': primary_ev['date_precision'],
                'group': primary_ev['group'],
                'tone': primary_ev['tone'],
                'tone_source': primary_ev['tone_source'],
                'description': primary_ev['description'],
                'match_confidence': primary_ev['match_confidence'],
            }
            if len(evs) > 1:
                tl_block['additional_events'] = [
                    {'event_id': e['event_id'], 'title': e['title'], 'group': e['group'], 'description': e['description']}
                    for e in evs[1:]
                ]
            if primary_ev.get('official_title'):
                tl_block['official_title'] = primary_ev['official_title']
                aka_additions.append(primary_ev['official_title'])
            if primary_ev.get('date_discrepancy_note'):
                tl_block['date_discrepancy_note'] = primary_ev['date_discrepancy_note']
            aka_additions.append(primary_ev['title'])

            if not locked and not had_title_originally and not applied_title:
                applied_title = primary_ev.get('official_title') or primary_ev['title']
                title_source_kind = 'timeline'

            # Only apply exact, non-guessed, non-conflicting timeline dates.
            if (
                not locked
                and not applied_date
                and primary_ev['date_precision'] == 'exact'
                and ISO_DAY_RE.match(primary_ev['date'])
                and not primary_ev.get('date_discrepancy_note')
            ):
                applied_date = primary_ev['date']
                applied_date_conf = 'high' if primary_ev['match_confidence'] in ('exact_url', 'exact_spreadsheet') else 'medium'
                date_source_kind = 'timeline'

        if opener and not locked and not applied_date and orig_date is None:
            applied_date = opener[0]
            applied_date_conf = 'medium'
            date_source_kind = 'timeline'
            if tl_block is None:
                tl_block = {
                    'timeline_url': timeline['source']['url'],
                    'period_note': opener[1],
                    'date': opener[0],
                    'date_precision': 'exact',
                    'match_confidence': 'exact_spreadsheet',
                }
            else:
                tl_block['period_note'] = opener[1]

        # Apply title if unset originally.
        if not locked and not had_title_originally and applied_title:
            entry['title'] = applied_title
            stats['titles_set'] += 1
            stats['changes'].append(f'{rid}: set title -> {applied_title!r} ({title_source_kind})')
            if title_source_kind == 'jimdo' and jimdo_block is not None:
                jimdo_block['title_applied'] = True
            elif title_source_kind == 'timeline' and tl_block is not None:
                tl_block['title_applied'] = True

        # Apply date only if null originally OR upgrading matching YYYY-MM -> YYYY-MM-DD.
        if not locked and applied_date:
            can_apply = False
            if orig_date is None:
                can_apply = True
                stats['dates_set_from_null'] += 1
                stats['changes'].append(f'{rid}: set date -> {applied_date} ({date_source_kind})')
            elif ISO_MONTH_RE.match(str(orig_date)) and applied_date.startswith(str(orig_date) + '-'):
                can_apply = True
                stats['dates_upgraded_month_to_day'] += 1
                stats['changes'].append(f'{rid}: upgrade date {orig_date} -> {applied_date} ({date_source_kind})')
            if can_apply:
                target_block = jimdo_block if date_source_kind == 'jimdo' else tl_block
                if target_block is not None:
                    target_block['previous_date'] = orig_date
                    target_block['previous_date_confidence'] = orig_date_confidence
                    target_block['date_applied'] = True
                entry['date'] = applied_date
                entry['date_confidence'] = applied_date_conf

        # Apply upstream source_url if originally absent and Jimdo links directly to it.
        if not locked and lm and lm.get('upstream_url') and not orig_source_url and jimdo_block is not None:
            jimdo_block['previous_source_url'] = orig_source_url
            entry['source_url'] = lm['upstream_url']
            stats['source_urls_set'] += 1

        # Merge also_known_as cleanly without duplicating entry.title.
        if not locked and aka_additions:
            merged_aka = _merge_aka(orig_aka, aka_additions, entry.get('title'))
            if merged_aka != orig_aka:
                if jimdo_block is not None:
                    jimdo_block['previous_also_known_as'] = orig_aka
                elif tl_block is not None:
                    tl_block['previous_also_known_as'] = orig_aka
                entry['also_known_as'] = merged_aka

        if jimdo_block is not None:
            entry['jimdo_source'] = jimdo_block
            stats['entries_with_jimdo_source'] += 1
        if tl_block is not None:
            entry['timeline_source'] = tl_block
            stats['entries_with_timeline_source'] += 1

        # Compute compact reader-facing lore_tags.
        eras = _periods_for_date(entry.get('date'), timeline['periods'])
        tags: dict = {}
        if eras:
            tags['eras'] = eras
        if arc_slugs:
            tags['arcs'] = arc_slugs
        if lm or evs:
            tags['landmark'] = True
        if ms:
            tags['milestone'] = ms['number']
        if fb:
            tags['format_break'] = True
        if top_rank is not None:
            tags['top_ten_rank'] = top_rank
        if tags:
            entry['lore_tags'] = tags
            stats['entries_with_lore_tags'] += 1

    out['dataset_version'] = 4
    out.setdefault('sources', {})
    out['sources']['jimdo_website'] = {
        'title': lore['source']['title'],
        'url': lore['source']['base_url'],
        'retrieved_at': lore['source']['retrieved_at'],
        'data_file': 'data/jimdo-lore.json',
        'pages_indexed': len(lore['source']['pages']),
        'matched_entries': stats['entries_with_jimdo_source'],
        'titles_set': stats['titles_set'],
        'dates_set_from_null': stats['dates_set_from_null'],
        'dates_upgraded_month_to_day': stats['dates_upgraded_month_to_day'],
        'source_urls_set': stats['source_urls_set'],
        'privacy_policy': lore['source']['privacy_policy'],
    }
    out['sources']['time_graphics_timeline'] = {
        'title': timeline['source']['title'],
        'timeline_id': timeline['source']['timeline_id'],
        'url': timeline['source']['url'],
        'updated_at': timeline['source']['updated_at'],
        'retrieved_at': timeline['source']['retrieved_at'],
        'data_file': 'data/dream-timeline.json',
        'periods_count': len(timeline['periods']),
        'events_count': len(timeline['events']),
        'milestones_count': len(timeline['milestones']),
        'matched_entries': stats['entries_with_timeline_source'],
        'entries_tagged_with_lore': stats['entries_with_lore_tags'],
    }

    limitation_note = (
        'Dataset version 4 adds verified titles, exact non-conflicting dates, and lore/timeline '
        'provenance from 9skdream.jimdofree.com and the embedded Time.Graphics timeline (#135467, '
        'updated 2021-06-02). Guessed or explicitly wrong early timeline dates are preserved in '
        'timeline_source / data/dream-timeline.json without overwriting entry.date; cross-source '
        'date conflicts (such as dream_id_217674: 2018 vs. indexed 2025-05-27, and dream_id_228521: '
        '2021-02-18 vs. timeline 2021-02-28) are left untouched and documented in data/jimdo-lore.json.'
    )
    limitations = out.setdefault('limitations', [])
    if limitation_note not in limitations:
        limitations.append(limitation_note)

    return out, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=DATASET)
    parser.add_argument('--timeline', type=Path, default=TIMELINE)
    parser.add_argument('--lore', type=Path, default=LORE)
    parser.add_argument('--report', action='store_true', help='dry run: print every metadata change')
    parser.add_argument('--check', action='store_true', help='exit 1 if dataset is out of date')
    args = parser.parse_args(argv)

    raw_text = args.dataset.read_text(encoding='utf-8')
    dataset = json.loads(raw_text)
    timeline = json.loads(args.timeline.read_text(encoding='utf-8'))
    lore = json.loads(args.lore.read_text(encoding='utf-8'))

    enriched, stats = apply_enrichment(dataset, timeline, lore)
    rendered = json.dumps(enriched, ensure_ascii=False, indent=2) + '\n'

    if args.report:
        for line in stats['changes']:
            print(line)
        print(
            f'\nSummary: {stats["titles_set"]} titles set, '
            f'{stats["dates_set_from_null"]} null dates filled, '
            f'{stats["dates_upgraded_month_to_day"]} month-only dates upgraded to day, '
            f'{stats["source_urls_set"]} source URLs added, '
            f'{stats["entries_with_jimdo_source"]} jimdo_source, '
            f'{stats["entries_with_timeline_source"]} timeline_source, '
            f'{stats["entries_with_lore_tags"]} lore_tags.'
        )
        return 0

    if args.check:
        if raw_text != rendered:
            print('Dataset is out of sync with data/dream-timeline.json and data/jimdo-lore.json.', file=sys.stderr)
            return 1
        print('Dataset enrichment is up to date.')
        return 0

    args.dataset.write_text(rendered, encoding='utf-8')
    print(
        f'Updated {args.dataset.relative_to(ROOT) if args.dataset.is_relative_to(ROOT) else args.dataset}: '
        f'{stats["titles_set"]} titles, {stats["dates_set_from_null"]} new dates, '
        f'{stats["dates_upgraded_month_to_day"]} upgraded dates, {stats["source_urls_set"]} source URLs, '
        f'{stats["entries_with_lore_tags"]} entries tagged.'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
