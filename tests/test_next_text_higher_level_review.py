"""Continuation L2–L4 review: reproducible scope and non-destructive repairs."""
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


class NextTextReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.readable = edition.load_readable()
        cls.items = {(e['record_id'], e['field']): e for e in cls.readable['entries']}
        cls.by_id = {e['record_id']: e for e in cls.archive['entries'] if e.get('record_id')}
        ordered = [e for _, e in sorted(enumerate(cls.archive['entries']),
                                         key=functools.cmp_to_key(newest_compare))]
        cls.previous = ordered[:100]
        cls.selected = [e for e in ordered[100:]
                        if (e.get('content') or e.get('additional_author_text'))
                        and e.get('rating') != '5/5'][:100]

    def test_inventory_and_scope(self):
        report = read_review_history('next-100-text-l2-l4-review.md')
        inventory = report.split('## Per-record inventory', 1)[1]
        rows = re.findall(r'^\| (\d+) \| ([^|]+) \| `([^`]+)` \|', inventory, re.M)
        self.assertEqual([int(n) for n, _, _ in rows], list(range(1, 101)))
        self.assertEqual([rid for _, _, rid in rows], [site_id(e) for e in self.selected])
        self.assertEqual([date.strip() for _, date, _ in rows],
                         [e.get('date') or 'Undated' for e in self.selected])
        self.assertTrue(set(site_id(e) for e in self.selected).isdisjoint(
            site_id(e) for e in self.previous))
        self.assertTrue(all(e.get('rating') != '5/5' for e in self.selected))
        self.assertTrue(all(e.get('content') or e.get('additional_author_text') for e in self.selected))
        self.assertEqual(sum(bool(e.get('date')) for e in self.selected), 71)
        self.assertEqual(sum(bool(e.get('additional_author_text')) for e in self.selected), 28)
        self.assertEqual(Counter(e['content_status'] for e in self.selected), {
            'machulsky61_full_text_normalized': 80,
            'archive_profile_excerpt_as_shown': 11,
            'archive_profile_excerpt_truncated': 6,
            'indexed_full_text': 2,
            'indexed_full_text_with_additional_comment': 1,
        })
        self.assertEqual(site_id(self.selected[0]), 'dream_id_214090')
        self.assertEqual(site_id(self.selected[-1]), 'dream_id_212831')

    def test_twelve_edits_are_declared_and_archive_is_preserved(self):
        cases = [
            ('211369', 'Then I tell him to help me sister.', 'Then I tell him to help my sister.'),
            ('211197', 'my sister laughs at how silly at the idea is', 'my sister laughs at how silly the idea is'),
            ('209944', 'going through a you turn,', 'going through a U-turn,'),
            ('209884', 'let the pedestrians to walk to the right', 'let the pedestrians walk to the right'),
            ('209782', 'because we are all shrank', 'because we are all shrunk'),
            ('209782', 'one of the passengers catch me', 'one of the passengers catches me'),
            ('209701', 'One of the ponies state that', 'One of the ponies states that'),
            ('209701', 'a closer look at the flurries reveal them', 'a closer look at the flurries reveals them'),
            ('197626', 'then I was waked up by my alarm clock', 'then I was woken up by my alarm clock'),
            ('212929', 'who got mate or find the bomb first', 'who got mate or found the bomb first'),
            ('211037', 'one with great steep slope', 'one with a great steep slope'),
            ('209796', 'I expect her to make myself prove my power', 'I expect her to make me prove my power'),
        ]
        for number, before, after in cases:
            rid = 'dream_id_' + number
            with self.subTest(rid=rid, after=after):
                item = self.items[(rid, 'content')]
                self.assertIn(before, self.by_id[rid]['content'])
                self.assertIn(after, item['text'])
                self.assertNotIn(before, item['text'])
                self.assertTrue(any(f['after'] == after and 'L2 text-bearing continuation' in f['reason']
                                    for f in item['fixes']))
                self.assertEqual(edition.verify_item(item, self.by_id), [])

    def test_clipped_excerpts_and_queued_questions_stay_open(self):
        proposals = edition.load_json(edition.PROPOSALS)
        truncated = {(e['record_id'], e['field']) for e in proposals['deferred_truncated_fields']}
        for e in self.selected:
            if e['content_status'] == 'archive_profile_excerpt_truncated':
                rid = e['record_id']
                self.assertIn((rid, 'content'), truncated)
                self.assertNotIn((rid, 'content'), self.items)
        pending = {(e['record_id'], e['field']) for e in proposals['entries']}
        self.assertNotIn(('dream_id_209700', 'content'), pending)
        stepping = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                        if e['record_id'] == 'dream_id_209700'
                        and e.get('batch') == 'author-review-final-queue')
        self.assertIn('a step to go up', stepping['resolution'])
        for rid in ('197627', '197625'):
            self.assertNotIn(('dream_id_' + rid, 'additional_author_text'), pending)
            resolution = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                              if e['record_id'] == 'dream_id_' + rid
                              and e.get('batch') == 'author-review-current-low-confidence-10-followup')
            self.assertIn('<unknown>' if rid == '197627' else 'something amazing',
                          resolution['resolution'])
        for rid in ('211306', '209699', '213362'):
            self.assertNotIn(('dream_id_' + rid, 'content'), pending)
        self.assertIn('I just put a random date that looked right', self.by_id['dream_id_197625']['additional_author_text'])

        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        self.assertIn('starting from (<unknown>, <unknown>) as I venture', items[('dream_id_213362', 'content')]['text'])
        self.assertIn('guessing random numbers such as <unknown>, probably meant to say <unknown>',
                      items[('dream_id_211306', 'content')]['text'])
        self.assertIn('thousands of light, the energy in the game', items[('dream_id_209699', 'content')]['text'])
        self.assertIn('a Marco fucking star girl', items[('dream_id_210955', 'content')]['text'])
        for rid in ('211306', '209699', '213362', '210955'):
            self.assertTrue(any(e['record_id'] == 'dream_id_' + rid
                                and e.get('batch') == 'author-review-unknown-values-and-readings'
                                for e in edition.load_json(edition.RESOLUTIONS)['items']))


if __name__ == '__main__':
    unittest.main()
