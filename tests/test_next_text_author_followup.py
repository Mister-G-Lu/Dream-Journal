"""Author-reviewed clarifications to the 100 additional text-bearing dreams."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import readable_edition as edition
from review_history_helper import read_review_history


class AuthorFollowupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = edition.load_json(edition.ARCHIVE)
        cls.by_id = {e['record_id']: e for e in cls.archive['entries'] if e.get('record_id')}
        cls.items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}

    def test_six_author_reviewed_changes_preserve_archive(self):
        cases = [
            ('211436', 'As I close her eyes', 'As I close my eyes'),
            ('211369', 'with the other two looking watch to ensure nobody is seeing this',
             'with the other two keeping watch to ensure nobody is seeing this'),
            ('203993', 'to which he confirms he guides me, through, and we gradually make some progress through the man',
             'to which he confirms he guides me, and we gradually make some progress by talking with the man'),
            ('213251', 'Finally, I use the suspense while playing it has almost no difference to the real playing because the song is too easy to play.',
             'Finally, I use the suspense while playing it; it has no real difference to the real melody because the song is too easy to play.'),
            ('212838', "although I shrug and state it's better to be undressed than overdressed.",
             'although I shrug and state, "It\'s better to be undressed than overdressed."'),
            ('212839', "she isn't there IRL. Where Mr. Rieter looks surprised to see me",
             "she isn't there IRL. Mr. Rieter looks surprised to see me"),
        ]
        for number, before, after in cases:
            rid = 'dream_id_' + number
            with self.subTest(rid=rid):
                item = self.items[(rid, 'content')]
                self.assertIn(before, self.by_id[rid]['content'])
                self.assertIn(after, item['text'])
                self.assertTrue(any(f['after'] == after and 'Author-reviewed L3 clarification' in f['reason']
                                    for f in item['fixes']))
                self.assertEqual(edition.verify_item(item, self.by_id), [])
        melody = self.items[('dream_id_213251', 'content')]
        self.assertTrue(any('tentative' in f['reason'] for f in melody['fixes']))

    def test_email_author_replacement_and_remaining_uncertainty(self):
        report = read_review_history('next-100-text-l2-l4-review.md')
        self.assertIn('**Remaining uncertainty:** `dream_id_211337.content`', report)
        item = self.items[('dream_id_211337', 'content')]
        before = ('After reading this even I want Jack McGonnell, my old youtube name in real life, '
                  'and Jamie Clark, her full name, to get married, a fake screenshot I created to show '
                  'what it approximately looked like in my dream, the x represents what I was unable to read.')
        after = ('After reading this, I want Jack McGonnell and Jamie Clark to get married. '
                 'The former is my old YouTube name, the latter is her full name.')
        self.assertIn(before, self.by_id['dream_id_211337']['content'])
        self.assertIn(after, item['text'])
        self.assertNotIn('a fake screenshot I created', item['text'])
        self.assertTrue(any(f['after'] == after and 'Author-supplied L3 recast' in f['reason']
                            for f in item['fixes']))
        self.assertEqual(edition.verify_item(item, self.by_id), [])


if __name__ == '__main__':
    unittest.main()
