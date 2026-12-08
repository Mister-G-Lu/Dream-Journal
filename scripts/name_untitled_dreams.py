#!/usr/bin/env python3
"""Apply the agent-chosen titles for entries whose source had no title.

The journal owner asked the reviewing agent to name every untitled dream on
2026-12-08, preferring cool, stylish titles.  The titles live in
``data/9spaceking-dreams-agent-titles.json``; they are deliberately *not*
presented as recovered Dream Journal titles.  Each entry that gains a title
also gains a ``title_provenance`` record saying who chose it and why.

The script is idempotent and refuses to overwrite a title that came from a
different source.

    python3 scripts/name_untitled_dreams.py            # preview
    python3 scripts/name_untitled_dreams.py --apply    # write the dataset
    python3 scripts/name_untitled_dreams.py --check    # exit 1 if out of sync
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / 'data' / '9spaceking-dreams-indexed.json'
TITLES = ROOT / 'data' / '9spaceking-dreams-agent-titles.json'
METHOD = 'agent_chosen_title_at_user_request'
NOTE = (
    'The journal owner asked the reviewing agent to name every untitled dream, '
    'preferring cool and stylish titles, in conversation on 2026-12-08. This is '
    'an agent-chosen title based on the dream text, not a recovered Dream '
    'Journal title; the source record had no title.'
)


def _provenance(generated_at: str) -> dict:
    return {
        'method': METHOD,
        'observed_at': generated_at,
        'chosen_by': 'review agent (LLM)',
        'note': NOTE,
    }


def load_titles(path: Path = TITLES) -> tuple[dict[str, str], str]:
    payload = json.loads(path.read_text(encoding='utf-8'))
    if payload.get('schema_version') != 'agent-chosen-titles-1':
        raise ValueError(f'{path} has an unexpected schema_version')
    titles = payload.get('titles')
    if not isinstance(titles, dict):
        raise ValueError(f'{path} has no titles object')
    generated_at = payload.get('generated_at')
    if not isinstance(generated_at, str) or not generated_at:
        raise ValueError(f'{path} has no generated_at date')
    return titles, generated_at


def plan(dataset: dict, titles: dict[str, str], generated_at: str) -> tuple[list[dict], list[str]]:
    """Return (entries to update, current titles) or raise on unsafe input."""
    entries = dataset.get('entries') or []
    by_id = {entry.get('record_id'): entry for entry in entries}
    problems: list[str] = []
    updates: list[dict] = []
    seen: Counter[str] = Counter()

    for record_id, title in titles.items():
        if record_id not in by_id:
            problems.append(f'{record_id}: not in the dataset')
            continue
        if not isinstance(title, str) or not title.strip():
            problems.append(f'{record_id}: title is empty')
            continue
        title = ' '.join(title.split())
        if len(title) > 200:
            problems.append(f'{record_id}: title is too long ({len(title)} characters)')
            continue
        seen[title.casefold()] += 1
        entry = by_id[record_id]
        current = (entry.get('title') or '').strip()
        if current and current != title:
            problems.append(f'{record_id}: already titled {current!r}; refusing to overwrite')
            continue
        if current == title:
            provenance = entry.get('title_provenance') or {}
            if provenance.get('method') != METHOD:
                problems.append(f'{record_id}: title matches but provenance is missing')
            continue
        updates.append({'record_id': record_id, 'title': title})

    for title, count in seen.items():
        if count > 1:
            problems.append(f'{title!r}: used by {count} entries in the title file')

    # Every final title must be unique across the whole journal, including the
    # titles that were already recovered from another source.
    final: Counter[str] = Counter()
    for entry in entries:
        title = (entry.get('title') or '').strip()
        if title:
            final[title.casefold()] += 1
    for update in updates:
        final[update['title'].casefold()] += 1
    for title, count in final.items():
        if count > 1:
            problems.append(f'{title!r}: duplicate title across the journal ({count} entries)')

    if problems:
        raise ValueError('\n'.join(problems))
    return updates, sorted(final)


def apply(dataset: dict, updates: list[dict], generated_at: str) -> None:
    by_id = {entry.get('record_id'): entry for entry in dataset['entries']}
    provenance = _provenance(generated_at)
    for update in updates:
        entry = by_id[update['record_id']]
        entry['title'] = update['title']
        entry['title_provenance'] = dict(provenance)


def write_dataset(dataset: dict, path: Path) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staged = Path(temp.name)
    try:
        staged.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        staged.chmod(path.stat().st_mode & 0o777)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=Path, default=DATASET)
    parser.add_argument('--titles', type=Path, default=TITLES)
    parser.add_argument('--apply', action='store_true', help='write the dataset in place')
    parser.add_argument('--check', action='store_true', help='exit 1 if the dataset is out of sync')
    args = parser.parse_args()
    if args.apply and args.check:
        parser.error('choose either --apply or --check')

    try:
        dataset = json.loads(args.dataset.read_text(encoding='utf-8'))
        titles, generated_at = load_titles(args.titles)
        updates, final_titles = plan(dataset, titles, generated_at)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1

    untitled = sum(1 for entry in dataset['entries'] if not (entry.get('title') or '').strip())
    print(f'{len(titles)} agent-chosen titles; {len(updates)} to apply; '
          f'{untitled} untitled entries remain; {len(final_titles)} distinct titles in total.')

    if args.check:
        if updates:
            print('Dataset is out of sync with the title file.', file=sys.stderr)
            return 1
        print('Dataset is in sync.')
        return 0
    if not args.apply:
        for update in updates[:25]:
            print(f"  {update['record_id']}  {update['title']}")
        if len(updates) > 25:
            print(f'  … {len(updates) - 25} more; use --apply to write them')
        return 0

    if not updates:
        print('Nothing to do; already applied.')
        return 0
    apply(dataset, updates, generated_at)
    write_dataset(dataset, args.dataset)
    print(f'Named {len(updates)} entries. Rebuild docs/ with scripts/build_static_site.py.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
