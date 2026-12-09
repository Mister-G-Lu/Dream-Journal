"""The next undated L2–L4 batch: selection, repairs, and retained questions."""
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


class UndatedReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.by_id = {e['record_id']: e for e in cls.archive['entries'] if e.get('record_id')}
        cls.items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        ordered = [e for _, e in sorted(enumerate(cls.archive['entries']),
                                         key=functools.cmp_to_key(newest_compare))]
        eligible = [e for e in ordered[100:]
                    if (e.get('content') or e.get('additional_author_text'))
                    and e.get('rating') != '5/5']
        cls.prior = ordered[:100] + eligible[:100]
        cls.selected = eligible[100:256]
        cls.report = read_review_history('undated-156-l2-l4-review.md')

    def test_inventory_matches_selection_and_excludes_previous_reviews(self):
        inventory = self.report.split('## Per-record inventory', 1)[1]
        rows = re.findall(r'^\| (\d+) \| Undated \| `([^`]+)` \| ([^|]+) \|', inventory, re.M)
        self.assertEqual([int(n) for n, _, _ in rows], list(range(1, 157)))
        self.assertEqual([rid for _, rid, _ in rows], [site_id(e) for e in self.selected])
        self.assertEqual([fields.strip() for _, _, fields in rows],
                         ['body + comment' if e.get('additional_author_text') else 'body'
                          for e in self.selected])
        self.assertTrue(set(site_id(e) for e in self.selected).isdisjoint(site_id(e) for e in self.prior))
        self.assertTrue(all(not e.get('date') and e.get('content') and e.get('rating') != '5/5'
                            for e in self.selected))
        self.assertEqual(sum(bool(e.get('additional_author_text')) for e in self.selected), 30)
        self.assertEqual(Counter(e['content_status'] for e in self.selected),
                         {'machulsky61_full_text_normalized': 156})
        self.assertEqual((self.selected[0]['record_id'], self.selected[-1]['record_id']),
                         ('dream_id_212818', 'dream_id_208014'))

    def test_reported_l2_repairs_preserve_source_and_verify(self):
        section = self.report.split('## Applied L2 grammar repairs', 1)[1].split('## L3:', 1)[0]
        rows = re.findall(r'^\| `(dream_id_\d+)\.(content|additional_author_text)` \| `([^`]+)` \| `([^`]+)` \| ([\d.]+) \|', section, re.M)
        self.assertEqual(len(rows), 17)
        self.assertEqual(len({rid for rid, _, _, _, _ in rows}), 14)
        for rid, field, before, after, confidence in rows:
            with self.subTest(rid=rid, before=before):
                item = self.items[(rid, field)]
                self.assertGreaterEqual(float(confidence), .80)
                self.assertIn(before, self.by_id[rid][field])
                self.assertIn(after, item['text'])
                self.assertNotIn(before, item['text'])
                self.assertTrue(any(f['after'] == after and 'L2 undated continuation' in f['reason']
                                    for f in item['fixes']))
                self.assertEqual(edition.verify_item(item, self.by_id), [])

    def test_queue_survives_and_date_uncertainty_is_preserved(self):
        proposals = edition.load_json(edition.PROPOSALS)
        selected_ids = {e['record_id'] for e in self.selected}
        queued = [e for e in proposals['entries'] if e['record_id'] in selected_ids]
        self.assertEqual(len(queued), 0)
        self.assertEqual(sum(len(e['unresolved']) for e in queued), 0)
        self.assertFalse(any(e['record_id'] == 'dream_id_212525' for e in proposals['entries']))
        self.assertIn('The aforementioned daughter also gave off the illusion',
                      self.items[('dream_id_212525', 'content')]['text'])
        final_resolution = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                                if e['record_id'] == 'dream_id_212525'
                                and e.get('batch') == 'author-review-final-referent')
        self.assertIn('aforementioned daughter', final_resolution['resolution'])
        self.assertFalse(any(e['record_id'] == 'dream_id_209472' for e in proposals['entries']))
        resolution = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                          if e['record_id'] == 'dream_id_209472'
                          and e.get('batch') == 'author-review-current-low-confidence-10')
        self.assertIn('work all of the time', resolution['resolution'])
        self.assertIn('Date is incorrect', self.by_id['dream_id_208052']['additional_author_text'])
        self.assertIn('real memory, a false memory or a dream',
                      self.by_id['dream_id_208049']['additional_author_text'])


if __name__ == '__main__':
    unittest.main()
