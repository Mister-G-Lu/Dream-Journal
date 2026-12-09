"""The L2–L4 follow-up covers each spreadsheet draft without claiming recovery."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import readable_edition as edition
from review_history_helper import read_review_history


class DraftReconstructionReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.drafts = [e for e in cls.archive['entries']
                      if e.get('content_status') == 'spreadsheet_events_draft']
        cls.report = read_review_history('draft-reconstructions-l2-l4-review.md')

    def test_inventory_covers_every_full_draft_text(self):
        inventory = self.report.split('## Per-record inventory', 1)[1]
        rows = re.findall(r'^\| (\d+) \| `([^`]+)` \| ([^|]+) \| (\d+) \|$', inventory, re.M)
        self.assertEqual(len(self.drafts), 52)
        self.assertEqual([int(n) for n, *_ in rows], list(range(1, 53)))
        self.assertEqual([rid for _, rid, _, _ in rows], [e['record_id'] for e in self.drafts])
        self.assertEqual([title for _, _, title, _ in rows], [e['title'] for e in self.drafts])
        self.assertEqual([int(length) for *_, length in rows], [len(e['content']) for e in self.drafts])
        self.assertTrue(all(e.get('rating') == '5/5' and e.get('content') for e in self.drafts))
        self.assertEqual(sum(len(e['content']) for e in self.drafts), 45_232)

    def test_review_does_not_promote_drafts_to_recovered_source(self):
        self.assertIn('No high-confidence L2 grammar repair was justified.', self.report)
        self.assertIn('intentional compressed, fragment-style synopsis phrasing', self.report)
        self.assertIn('No L3 recast was applied or queued.', self.report)
        self.assertIn('No factual restoration was made.', self.report)
        self.assertIn('does **not** verify every detail against a live spreadsheet', self.report)
        self.assertIn('not missing original dream prose', self.report)


if __name__ == '__main__':
    unittest.main()
