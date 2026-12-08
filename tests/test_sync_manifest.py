"""Tests for the DreamJournal.net sync manifest."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import build_sync_manifest as sync  # noqa: E402

DATASET = json.loads((ROOT / 'data' / '9spaceking-dreams-indexed.json').read_text(encoding='utf-8'))
MANIFEST = json.loads((ROOT / 'data' / '9spaceking-dreams-sync-manifest.json').read_text(encoding='utf-8'))
ENTRIES = {row['record_id']: row for row in MANIFEST['entries'] if row['record_id']}


class SyncManifestTest(unittest.TestCase):
    def test_manifest_is_a_complete_bridge(self):
        self.assertEqual(MANIFEST['schema_version'], 'dreamjournal-sync-manifest-1')
        self.assertEqual(MANIFEST['snapshot'], '2026-12-08')
        self.assertEqual(len(MANIFEST['entries']), len(DATASET['entries']))
        self.assertEqual(MANIFEST['counts']['entries'], 1037)
        self.assertEqual(MANIFEST['counts']['with_dreamjournal_id'], 977)
        self.assertEqual(MANIFEST['counts']['without_dreamjournal_id'], 60)
        self.assertEqual(MANIFEST['counts']['agent_chosen_titles'], 764)
        self.assertEqual(MANIFEST['counts']['pending_title_checks'], 764)
        self.assertEqual(len(ENTRIES), 1034)  # 1,037 minus the 3 null record IDs

    def test_every_dreamjournal_id_has_a_canonical_lookup_url(self):
        for row in MANIFEST['entries']:
            if row['dreamjournal_id'] is None:
                self.assertFalse(row['syncable'])
                self.assertIsNone(row['canonical_url'])
                continue
            self.assertTrue(row['syncable'])
            self.assertRegex(
                row['canonical_url'],
                rf'^http://www\.dreamjournal\.net/journal/dream/username/9spaceking/dream_id/{row["dreamjournal_id"]}$',
            )
            self.assertEqual(row['record_id'], f'dream_id_{row["dreamjournal_id"]}')
            self.assertIn(str(row['dreamjournal_id']), row['source_url'])

    def test_agent_chosen_titles_are_flagged_for_source_check(self):
        agent_rows = [row for row in MANIFEST['entries'] if row['title_origin'] == 'agent_chosen']
        self.assertEqual(len(agent_rows), 764)
        self.assertTrue(all(row['needs_source_title_check'] for row in agent_rows))
        self.assertTrue(all(row['title_provenance_method'] == 'agent_chosen_title_at_user_request'
                            for row in agent_rows))
        titles = json.loads((ROOT / 'data' / '9spaceking-dreams-agent-titles.json').read_text())['titles']
        self.assertEqual(len(titles), 763)
        for record_id, title in titles.items():
            row = ENTRIES[record_id]
            self.assertEqual(row['title'], title)
            self.assertTrue(row['needs_source_title_check'])

    def test_unsyncable_rows_say_why(self):
        for row in MANIFEST['entries']:
            if not row['syncable']:
                self.assertTrue(row.get('note'))
                self.assertFalse(row['needs_source_title_check'])
                self.assertIn(row['source_kind'], {
                    'homepage_snippet', 'direct_entry', 'five_star_spreadsheet_draft',
                })

    def test_manifest_check_is_clean_and_generation_is_stable(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'scripts' / 'build_sync_manifest.py'), '--check'],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('up to date', result.stdout)
        self.assertEqual(sync.serialize(sync.build_manifest(DATASET)),
                         (ROOT / 'data' / '9spaceking-dreams-sync-manifest.json').read_text())


if __name__ == '__main__':
    unittest.main()
