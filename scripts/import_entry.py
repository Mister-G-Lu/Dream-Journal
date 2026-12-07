#!/usr/bin/env python3
"""Import one Add Entry download and rebuild the static site."""
import argparse
import json
import re
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

from build_static_site import DATASET, STATIC_DIR, build


def import_entry(path, dataset_path=DATASET, output=STATIC_DIR):
    raw = json.loads(path.read_text(encoding='utf-8'))
    fields = {'record_id', 'title', 'date', 'content', 'additional_author_text'}
    if not isinstance(raw, dict) or raw.keys() != fields:
        raise ValueError('Expected one JSON object downloaded from Add Entry.')
    for field in fields - {'date'}:
        if not isinstance(raw[field], str):
            raise ValueError(f'{field} must be text.')
        raw[field] = raw[field].strip()
    if not re.fullmatch(r'local_[0-9a-f]{32}', raw['record_id']):
        raise ValueError('Invalid local entry ID.')
    if not 1 <= len(raw['title']) <= 200 or not raw['content']:
        raise ValueError('A title (up to 200 characters) and dream text are required.')
    day = raw['date']
    if day is not None:
        if not isinstance(day, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', day):
            raise ValueError('Date must be YYYY-MM-DD or null.')
        date.fromisoformat(day)
    dataset = json.loads(dataset_path.read_text(encoding='utf-8'))
    if any(entry.get('record_id') == raw['record_id'] for entry in dataset['entries']):
        raise ValueError(f"Entry {raw['record_id']} already exists; nothing was changed.")
    dataset['entries'].append(dict(raw, author=dataset['account_username'],
                                   source_type='Direct journal entry', content_status='journal_full_text'))
    with NamedTemporaryFile(dir=dataset_path.parent, delete=False) as temp:
        staged = Path(temp.name)
    try:
        staged.write_text(json.dumps(dataset, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        staged.chmod(dataset_path.stat().st_mode & 0o777)
        staged.replace(dataset_path)
    finally:
        staged.unlink(missing_ok=True)
    try:
        build(output=output, dataset_path=dataset_path)
    except (OSError, ValueError) as exc:
        raise ValueError(f'Entry saved to data, but rebuild failed: {exc}. Run scripts/build_static_site.py after fixing the error.') from exc
    return raw['record_id']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entry', type=Path, help='JSON downloaded from Add Entry')
    args = parser.parse_args()
    try:
        record_id = import_entry(args.entry)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')
    print(f'Imported {record_id} and rebuilt docs/. Review and commit data/ and docs/.')


if __name__ == '__main__':
    main()
