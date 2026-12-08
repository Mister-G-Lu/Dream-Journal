#!/usr/bin/env python3
"""Build or check the DreamJournal.net sync manifest.

If dreamjournal.net comes back online, the journal needs a stable bridge from
each record to the page it came from.  This manifest lists every entry with its
``record_id``, numeric DreamJournal ID (when one was captured), captured URL,
canonical lookup URL, title, and where that title came from.  Agent-chosen
titles are flagged so they can be replaced by a real source title during a sync.

    python3 scripts/build_sync_manifest.py            # write the manifest
    python3 scripts/build_sync_manifest.py --report   # summarize without writing
    python3 scripts/build_sync_manifest.py --check    # exit 1 if out of date
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / 'data' / '9spaceking-dreams-indexed.json'
MANIFEST = ROOT / 'data' / '9spaceking-dreams-sync-manifest.json'
SCHEMA_VERSION = 'dreamjournal-sync-manifest-1'
PROFILE_URL = 'http://www.dreamjournal.net/journal/user/9spaceking'
DREAM_ID_RE = re.compile(r'^dream_id_(\d+)$')

# Provenance labels are kept close to the dataset's own vocabulary so a later
# sync can tell an invented name from a recovered one without reading prose.
TITLE_ORIGINS = {
    'agent_chosen_title_at_user_request': 'agent_chosen',
    'renamed_at_user_request': 'renamed_by_owner',
    'user_supplied_link': 'user_supplied',
    'user_confirmed_match_from_supplied_url': 'user_confirmed',
}

SYNC_PROTOCOL = [
    'Fetch each syncable entry from canonical_url (or source_url) when DreamJournal.net is reachable.',
    'If the page exposes a title, compare it with the title recorded here.',
    'Replace an agent_chosen title only with a title actually observed on the source page; preserve the old name in title_provenance.previous_title and record method "recovered_from_source".',
    'Update a date or prose field only from the same observed page, and keep cross-source conflicts documented instead of overwriting them silently.',
    'Regenerate this manifest after any sync so pending_title_checks reflects the new state.',
]


def _dream_id(record_id) -> int | None:
    match = DREAM_ID_RE.match(str(record_id or ''))
    return int(match.group(1)) if match else None


def _canonical_url(dream_id: int | None) -> str | None:
    if dream_id is None:
        return None
    return f'http://www.dreamjournal.net/journal/dream/username/9spaceking/dream_id/{dream_id}'


def _source_kind(entry: dict) -> str:
    record_id = str(entry.get('record_id') or '')
    if _dream_id(record_id) is not None:
        return 'dreamjournal_record'
    if record_id.startswith('local_'):
        return 'direct_entry'
    if record_id.startswith('spreadsheet_'):
        return 'five_star_spreadsheet_draft'
    return 'homepage_snippet'


def _title_origin(entry: dict) -> str:
    method = (entry.get('title_provenance') or {}).get('method')
    if method in TITLE_ORIGINS:
        return TITLE_ORIGINS[method]
    if (entry.get('jimdo_source') or {}).get('title_applied'):
        return 'jimdo_website'
    if (entry.get('timeline_source') or {}).get('title_applied'):
        return 'time_graphics_timeline'
    if entry.get('title') and entry.get('five_star_spreadsheet'):
        return 'five_star_tracker'
    if (entry.get('title') or '').strip():
        return 'captured_source'
    return 'untitled'


def _note(entry: dict, kind: str) -> str | None:
    if kind == 'homepage_snippet':
        return ('No record_id was captured: this entry comes from a homepage snippet. '
                'Match it by date/title if the site returns, or leave it out of the sync.')
    if kind == 'direct_entry':
        return ('Submitted directly by the journal owner; it has a local ID, not a '
                'DreamJournal.net ID, so there is nothing to sync remotely.')
    if kind == 'five_star_spreadsheet_draft':
        return ('Rebuilt from the author\'s five-star spreadsheet; no DreamJournal.net ID was '
                'captured. Re-match by date/title if the site returns.')
    return None


def build_manifest(dataset: dict) -> dict:
    entries: list[dict] = []
    counts: Counter[str] = Counter()
    for entry in dataset.get('entries', []):
        record_id = entry.get('record_id')
        dream_id = _dream_id(record_id)
        kind = _source_kind(entry)
        origin = _title_origin(entry)
        syncable = dream_id is not None
        needs_title_check = syncable and origin == 'agent_chosen'
        row = {
            'record_id': record_id,
            'dreamjournal_id': dream_id,
            'source_kind': kind,
            'source_url': entry.get('source_url'),
            'canonical_url': _canonical_url(dream_id),
            'title': (entry.get('title') or '').strip() or None,
            'title_origin': origin,
            'title_provenance_method': (entry.get('title_provenance') or {}).get('method'),
            'date': entry.get('date'),
            'content_status': entry.get('content_status'),
            'syncable': syncable,
            'needs_source_title_check': needs_title_check,
        }
        note = _note(entry, kind)
        if note:
            row['note'] = note
        entries.append(row)
        counts['entries'] += 1
        counts[f'source_kind:{kind}'] += 1
        counts[f'title_origin:{origin}'] += 1
        counts['with_dreamjournal_id'] += int(syncable)
        counts['without_dreamjournal_id'] += int(not syncable)
        counts['agent_chosen_titles'] += int(origin == 'agent_chosen')
        counts['pending_title_checks'] += int(needs_title_check)

    entries.sort(key=lambda row: (row['dreamjournal_id'] is None,
                                  row['dreamjournal_id'] or 0,
                                  row['record_id'] or ''))

    observed = [str(entry.get('source_observed_at') or '') for entry in dataset.get('entries', [])]
    observed += [str((entry.get('title_provenance') or {}).get('observed_at') or '')
                 for entry in dataset.get('entries', [])]
    snapshot = max((value for value in observed if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)),
                   default='')

    summary = {
        key: counts[key] for key in (
            'entries', 'with_dreamjournal_id', 'without_dreamjournal_id',
            'agent_chosen_titles', 'pending_title_checks',
        )
    }
    summary['source_kinds'] = {key.split(':', 1)[1]: value for key, value in sorted(counts.items())
                               if key.startswith('source_kind:')}
    summary['title_origins'] = {key.split(':', 1)[1]: value for key, value in sorted(counts.items())
                                if key.startswith('title_origin:')}
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_from': 'data/9spaceking-dreams-indexed.json',
        'snapshot': snapshot,
        'profile_url': PROFILE_URL,
        'purpose': ('Durable record_id bridge for a future DreamJournal.net sync. Agent-chosen '
                    'titles are marked so a recovered source title can replace them honestly.'),
        'sync_protocol': SYNC_PROTOCOL,
        'counts': summary,
        'entries': entries,
    }


def serialize(manifest: dict) -> str:
    return json.dumps(manifest, ensure_ascii=False, indent=2) + '\n'


def write_manifest(manifest: dict, path: Path = MANIFEST) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staged = Path(temp.name)
    try:
        staged.write_text(serialize(manifest), encoding='utf-8')
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
        staged.chmod(mode)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=DATASET)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--report', action='store_true', help='summarize without writing')
    parser.add_argument('--check', action='store_true', help='exit 1 if the manifest is out of date')
    args = parser.parse_args(argv)
    if args.report and args.check:
        parser.error('choose either --report or --check')

    try:
        dataset = json.loads(args.dataset.read_text(encoding='utf-8'))
        manifest = build_manifest(dataset)
        rendered = serialize(manifest)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1

    counts = manifest['counts']
    print(f"{counts['entries']} entries: {counts['with_dreamjournal_id']} with a DreamJournal ID, "
          f"{counts['agent_chosen_titles']} agent-chosen titles, "
          f"{counts['pending_title_checks']} pending title checks, "
          f"{counts['without_dreamjournal_id']} without an ID.")

    if args.report:
        for key, value in counts['source_kinds'].items():
            print(f'  source kind {key}: {value}')
        for key, value in counts['title_origins'].items():
            print(f'  title origin {key}: {value}')
        return 0
    if args.check:
        current = args.manifest.read_text(encoding='utf-8') if args.manifest.exists() else ''
        if current != rendered:
            print('Sync manifest is out of date; run scripts/build_sync_manifest.py.', file=sys.stderr)
            return 1
        print('Sync manifest is up to date.')
        return 0

    write_manifest(manifest, args.manifest)
    print(f'Wrote {args.manifest.relative_to(ROOT) if args.manifest.is_relative_to(ROOT) else args.manifest}.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
