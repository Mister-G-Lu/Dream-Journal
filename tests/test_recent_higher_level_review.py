"""Newest-first L2–L4 batch: selection, repairs, and source limitations."""
import functools
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import readable_edition as edition
from review_history_helper import read_review_history


def newest_compare(left, right):
    """Mirror web/app.js's newest order over dataset-indexed entries."""
    ia, a = left
    ib, b = right
    da, db = a.get('date') or '', b.get('date') or ''
    if da != db:
        return -1 if da > db else 1
    ma = re.fullmatch(r'dream_id_(\d+)', a.get('record_id') or '')
    mb = re.fullmatch(r'dream_id_(\d+)', b.get('record_id') or '')
    if ma and mb and int(ma.group(1)) != int(mb.group(1)):
        return -1 if int(ma.group(1)) > int(mb.group(1)) else 1
    return ia - ib


def site_id(entry):
    if entry.get('record_id'):
        return entry['record_id']
    return 'homepage_' + re.sub(r'[^a-z0-9]+', '-',
                                (entry.get('title') or 'homepage').casefold()).strip('-')


class RecentReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.readable = edition.load_readable()
        cls.items = {(e['record_id'], e['field']): e for e in cls.readable['entries']}
        cls.by_id = {e['record_id']: e for e in cls.archive['entries'] if e.get('record_id')}
        cls.selected = [e for _, e in sorted(enumerate(cls.archive['entries']),
                                             key=functools.cmp_to_key(newest_compare))[:100]]

    def test_report_inventory_matches_site_newest_order(self):
        report = read_review_history('recent-100-l2-l4-review.md')
        inventory = report.split('## Per-record inventory', 1)[1]
        rows = re.findall(r'^\| (\d+) \| ([^|]+) \| `([^`]+)` \|', inventory, re.M)
        self.assertEqual(len(rows), 100)
        self.assertEqual([int(n) for n, _, _ in rows], list(range(1, 101)))
        self.assertEqual([rid for _, _, rid in rows], [site_id(e) for e in self.selected])
        self.assertEqual([date.strip() for _, date, _ in rows], [e['date'] for e in self.selected])
        self.assertEqual(self.selected[-1]['record_id'], 'dream_id_230104')
        self.assertTrue(all(e.get('date') for e in self.selected))
        self.assertEqual(Counter(e['content_status'] for e in self.selected), {
            'metadata_only': 82, 'title_only': 1, 'journal_full_text': 3,
            'archive_profile_excerpt_truncated': 8, 'archive_profile_excerpt_as_shown': 2,
            'excerpt': 1, 'indexed_full_text': 1, 'machulsky61_full_text_normalized': 1,
            'spreadsheet_events_draft': 1,
        })

    def test_three_l2_repairs_keep_archive_and_reasons(self):
        cases = [
            ('local_eb33187db5ac427682a4e70bcd27ed9e',
             'bare hands, one swords and two swords', 'bare hands, one sword and two swords'),
            ('local_27ca3393e35046a5921794ec26d390d1',
             'snuffing out them in an aoe', 'snuffing them out in an aoe'),
            ('dream_id_236177', 'Weird machine that looks like a fleshlight spins',
             'A weird machine that looks like a fleshlight spins'),
        ]
        for rid, before, after in cases:
            with self.subTest(record_id=rid):
                item = self.items[(rid, 'content')]
                self.assertIn(before, self.by_id[rid]['content'])
                self.assertNotIn(before, item['text'])
                self.assertIn(after, item['text'])
                self.assertTrue(any(f['after'] == after and 'L2 recent-dream grammar repair' in f['reason']
                                    for f in item.get('fixes', [])))
                self.assertEqual(edition.verify_item(item, self.by_id), [])
        self.assertEqual(self.by_id['dream_id_236177']['content_status'], 'archive_profile_excerpt_as_shown')

    def test_truncated_excerpts_and_missing_bodies_are_not_invented(self):
        proposals = edition.load_json(edition.PROPOSALS)
        truncated = {(e['record_id'], e['field']) for e in proposals['deferred_truncated_fields']}
        for entry in self.selected:
            rid, status = entry.get('record_id'), entry['content_status']
            if status == 'archive_profile_excerpt_truncated':
                self.assertIn((rid, 'content'), truncated)
                self.assertNotIn((rid, 'content'), self.items)
            if status in ('metadata_only', 'title_only'):
                self.assertFalse(entry.get('content'))
                if rid:
                    self.assertNotIn((rid, 'content'), self.items)
        self.assertIsNone(next(e for e in self.selected if e.get('title') == 'More Kissy')['record_id'])
        self.assertEqual(self.by_id['dream_id_217674']['date'], '2025-05-27')


if __name__ == '__main__':
    unittest.main()
