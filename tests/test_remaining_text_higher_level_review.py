"""Final undated text batch: coverage, declared edits, and open questions."""
import functools
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import readable_edition as edition
from review_history_helper import read_review_history
from test_recent_higher_level_review import newest_compare, site_id


class RemainingTextReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.by_id = {e['record_id']: e for e in cls.archive['entries'] if e.get('record_id')}
        cls.items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        ordered = [e for _, e in sorted(enumerate(cls.archive['entries']),
                                         key=functools.cmp_to_key(newest_compare))]
        has_text = lambda e: bool(e.get('content') or e.get('additional_author_text'))
        eligible = [e for e in ordered[100:] if has_text(e) and e.get('rating') != '5/5']
        cls.first = [e for e in ordered[:100] if has_text(e)]
        cls.five_star = [e for e in ordered[100:] if has_text(e) and e.get('rating') == '5/5']
        cls.prior = ordered[:100] + eligible[:456]
        cls.selected = eligible[456:]
        cls.report = read_review_history('remaining-310-text-l2-l4-review.md')

    def test_inventory_and_corpus_coverage(self):
        inventory = self.report.split('## Per-record inventory', 1)[1]
        rows = re.findall(r'^\| (\d+) \| Undated \| `([^`]+)` \| ([^|]+) \|', inventory, re.M)
        self.assertEqual([int(n) for n, _, _ in rows], list(range(1, 311)))
        self.assertEqual([rid for _, rid, _ in rows], [site_id(e) for e in self.selected])
        self.assertEqual([fields.strip() for _, _, fields in rows],
                         ['body + comment' if e.get('additional_author_text') else 'body'
                          for e in self.selected])
        self.assertTrue(set(site_id(e) for e in self.selected).isdisjoint(site_id(e) for e in self.prior))
        self.assertTrue(all(not e.get('date') and e.get('content') and e.get('rating') != '5/5'
                            for e in self.selected))
        self.assertEqual(sum(bool(e.get('additional_author_text')) for e in self.selected), 66)
        self.assertEqual(Counter(e['content_status'] for e in self.selected),
                         {'machulsky61_full_text_normalized': 310})
        self.assertEqual((self.selected[0]['record_id'], self.selected[-1]['record_id']),
                         ('dream_id_203977', 'dream_id_197621'))
        self.assertEqual(len(self.first), 17)
        self.assertEqual(len(self.five_star), 101)
        self.assertEqual(sum(bool(e.get('content') or e.get('additional_author_text'))
                             for e in self.archive['entries']), 884)
        self.assertEqual(len(self.first) + len(self.five_star) + 456 + len(self.selected), 884)

    def test_reported_edits_are_declared_and_source_preserved(self):
        section = self.report.split('## Applied L2 repairs', 1)[1].split('## L3:', 1)[0]
        rows = re.findall(r'^\| `(dream_id_\d+)\.(content|additional_author_text)` \| `([^`]+)` \| `([^`]+)` \| ([\d.]+) \|', section, re.M)
        self.assertEqual(len(rows), 15)
        for rid, field, before, after, confidence in rows:
            with self.subTest(rid=rid, before=before):
                item = self.items[(rid, field)]
                self.assertGreaterEqual(float(confidence), .80)
                if rid == 'dream_id_199589':
                    # The pre-existing subject repair changed this phrase before the L2 edit.
                    self.assertIn('I he drinks the position which tastes very rich', self.by_id[rid][field])
                else:
                    self.assertIn(before, self.by_id[rid][field])
                self.assertIn(after, item['text'])
                # A replacement such as do -> does contains the old span as a prefix.
                boundary = r'(?!\w)' if before[-1].isalnum() else ''
                self.assertNotRegex(item['text'], re.escape(before) + boundary)
                self.assertTrue(any(f['after'] == after and 'L2 remaining text records' in f['reason']
                                    for f in item['fixes']))
                self.assertEqual(edition.verify_item(item, self.by_id), [])
        fixes = self.items[('dream_id_199589', 'content')]['fixes']
        self.assertTrue(any(f['after'] == 'I drink the potion' and 'doubled subject pronoun' in f['reason']
                            for f in fixes))

    def test_existing_questions_and_date_uncertainty_preserved(self):
        proposals = edition.load_json(edition.PROPOSALS)
        ids = {e['record_id'] for e in self.selected}
        queued = [e for e in proposals['entries'] if e['record_id'] in ids]
        self.assertEqual(len(queued), 0)
        self.assertEqual(sum(len(e['unresolved']) for e in queued), 0)
        self.assertNotIn('dream_id_203260', {e['record_id'] for e in queued})
        self.assertFalse(any(e['record_id'] == 'dream_id_203436' for e in queued))
        resolved = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                        if e['record_id'] == 'dream_id_203436'
                        and e.get('batch') == 'author-review-final-queue')
        self.assertIn('I doubted whoever the partner would choose', resolved['resolution'])
        self.assertIn('Dream date is incorrect.', self.by_id['dream_id_197656']['additional_author_text'])
        self.assertIn('the date may not be correct', self.by_id['dream_id_197621']['additional_author_text'])


if __name__ == '__main__':
    unittest.main()
