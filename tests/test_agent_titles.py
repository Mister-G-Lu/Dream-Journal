"""Tests for the agent-chosen titles of previously untitled dreams."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import name_untitled_dreams as naming  # noqa: E402

DATASET = json.loads((ROOT / 'data' / '9spaceking-dreams-indexed.json').read_text(encoding='utf-8'))
TITLES = json.loads((ROOT / 'data' / '9spaceking-dreams-agent-titles.json').read_text(encoding='utf-8'))
BY_ID = {entry['record_id']: entry for entry in DATASET['entries']}


class AgentTitlesTest(unittest.TestCase):
    def test_every_entry_has_a_title(self):
        missing = [entry.get('record_id') for entry in DATASET['entries']
                   if not (entry.get('title') or '').strip()]
        self.assertEqual(missing, [])

    def test_title_file_matches_the_dataset(self):
        titles = TITLES['titles']
        self.assertEqual(TITLES['schema_version'], 'agent-chosen-titles-1')
        self.assertEqual(TITLES['title_count'], len(titles))
        self.assertEqual(len(titles), 763)
        for record_id, title in titles.items():
            entry = BY_ID[record_id]
            self.assertEqual(entry['title'], title)
            provenance = entry['title_provenance']
            self.assertEqual(provenance['method'], naming.METHOD)
            self.assertEqual(provenance['chosen_by'], 'review agent (LLM)')
            self.assertIn('2026-12-08', provenance['observed_at'])
            self.assertIn('not a recovered Dream Journal title', provenance['note'])

    def test_titles_are_unique_and_style_checked(self):
        folded = [(entry.get('title') or '').strip().casefold()
                  for entry in DATASET['entries'] if (entry.get('title') or '').strip()]
        self.assertEqual(len(folded), len(set(folded)))
        self.assertEqual(len(folded), 1037)
        for title in TITLES['titles'].values():
            self.assertNotEqual(title.casefold(), 'untitled')
            self.assertLessEqual(len(title), 200)
            self.assertFalse(title.endswith('.'))
            self.assertEqual(title, ' '.join(title.split()))

    def test_check_mode_is_clean(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'scripts' / 'name_untitled_dreams.py'), '--check'],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Dataset is in sync', result.stdout)

    def test_conflicting_titles_are_never_overwritten(self):
        dataset = {
            'entries': [
                {'record_id': 'dream_id_1', 'title': 'A Recovered Title'},
                {'record_id': 'dream_id_2', 'title': None},
            ]
        }
        with self.assertRaises(ValueError):
            naming.plan(dataset, {'dream_id_1': 'An Agent Title'}, '2026-12-08')
        updates, _ = naming.plan(dataset, {'dream_id_2': 'A Fresh Title'}, '2026-12-08')
        self.assertEqual(updates, [{'record_id': 'dream_id_2', 'title': 'A Fresh Title'}])

    def test_title_file_rejects_duplicate_names(self):
        dataset = {
            'entries': [
                {'record_id': 'dream_id_1', 'title': None},
                {'record_id': 'dream_id_2', 'title': None},
            ]
        }
        with self.assertRaises(ValueError):
            naming.plan(dataset, {'dream_id_1': 'Same Name', 'dream_id_2': 'same name'},
                        '2026-12-08')


if __name__ == '__main__':
    unittest.main()
