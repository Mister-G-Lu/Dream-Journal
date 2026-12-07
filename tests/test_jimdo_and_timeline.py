"""Tests for the Jimdo website lore, Time.Graphics timeline backup, and enrichment script."""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

import build_static_site as site  # noqa: E402
import import_jimdo_and_timeline as imp  # noqa: E402


class JimdoAndTimelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = json.loads((ROOT / 'data' / '9spaceking-dreams-indexed.json').read_text(encoding='utf-8'))
        cls.timeline = json.loads((ROOT / 'data' / 'dream-timeline.json').read_text(encoding='utf-8'))
        cls.lore = json.loads((ROOT / 'data' / 'jimdo-lore.json').read_text(encoding='utf-8'))
        cls.by_id = {e.get('record_id'): e for e in cls.dataset['entries'] if e.get('record_id')}

    def test_timeline_counts_and_group_totals(self):
        self.assertEqual(self.timeline['source']['timeline_id'], 135467)
        self.assertEqual(self.timeline['source']['updated_at'], '2021-06-02')
        self.assertEqual(len(self.timeline['periods']), 15)
        self.assertEqual(len(self.timeline['events']), 68)
        self.assertEqual(len(self.timeline['groups']), 7)
        self.assertEqual(sum(g['count'] for g in self.timeline['groups']), 68)
        self.assertEqual(len(self.timeline['milestones']), 19)
        self.assertEqual(len(self.timeline['jimdo_landmarks']), 23)

        valid_tones = {'groundbreaking', 'very_good', 'neutral', 'nightmare'}
        valid_groups = {g['slug'] for g in self.timeline['groups']}
        for ev in self.timeline['events']:
            self.assertIn(ev['tone'], valid_tones)
            self.assertIn(ev['group'], valid_groups)
        for p in self.timeline['periods']:
            self.assertIn(p['tone'], valid_tones)

    def test_lore_structure_and_monthly_sums(self):
        arcs = self.lore['arcs']
        self.assertEqual(sum(1 for a in arcs if a['kind'] == 'main'), 11)
        self.assertEqual(sum(1 for a in arcs if a['kind'] == 'subseries'), 5)
        self.assertEqual(len(self.lore['theories']), 4)
        self.assertEqual(len(self.lore['unanswered_problems']), 3)
        self.assertEqual(len(self.lore['top_ten']), 10)
        self.assertTrue(all(item.get('record_id') in self.by_id for item in self.lore['top_ten']))
        self.assertEqual(len(self.lore['five_star_similarities']), 11)
        self.assertEqual(len(self.lore['format_breaks']), 4)
        self.assertEqual(len(self.lore['weaknesses']), 9)
        self.assertEqual(len(self.lore['characters']['defeat_scoreboard']), 6)
        self.assertEqual(len(self.lore['discrepancies']), 6)

        implied = [p for p in self.lore['powers'] if p['category'] == 'implied']
        self.assertEqual(len(implied), 13)
        self.assertTrue(all(p.get('exception') for p in implied))

        ma = self.lore['characters']['monthly_appearances']
        totals = {s['slug']: s['total_logged'] for s in ma['series']}
        self.assertEqual(totals, {'mastermind': 23, 'jamie': 72, 'abby': 49})
        for s in ma['series']:
            self.assertEqual(len(s['counts']), len(ma['months']))
            self.assertEqual(sum(s['counts']) + s.get('pre_2015', 0), s['total_logged'])

    def test_privacy_scrubbed(self):
        imp.validate_sources(self.dataset, self.timeline, self.lore)
        lore_text = (ROOT / 'data' / 'jimdo-lore.json').read_text(encoding='utf-8')
        timeline_text = (ROOT / 'data' / 'dream-timeline.json').read_text(encoding='utf-8')
        self.assertIsNone(imp.EMAIL_RE.search(lore_text))
        self.assertIsNone(imp.EMAIL_RE.search(timeline_text))
        # Confirm validate_sources actively rejects email addresses.
        tainted_lore = json.loads(lore_text)
        tainted_lore['source']['note'] = 'contact user@example.test'
        with self.assertRaisesRegex(ValueError, 'Email address'):
            imp.validate_sources(self.dataset, self.timeline, tainted_lore)

    def test_enrichment_check_and_idempotence(self):
        self.assertEqual(imp.main(['--check']), 0, 'run python3 scripts/import_jimdo_and_timeline.py')
        once, _ = imp.apply_enrichment(self.dataset, self.timeline, self.lore)
        twice, _ = imp.apply_enrichment(once, self.timeline, self.lore)
        self.assertEqual(
            json.dumps(once, ensure_ascii=False, sort_keys=True),
            json.dumps(twice, ensure_ascii=False, sort_keys=True),
        )

    def test_guessed_wrong_and_conflicting_dates_preserved(self):
        # Guessed or explicitly wrong early timeline dates must never overwrite entry.date.
        for rid in ('dream_id_197621', 'dream_id_197656', 'dream_id_197686'):
            self.assertIsNone(self.by_id[rid].get('date'), f'{rid} should keep date=None')
        # Cross-source date conflicts preserved transparently.
        self.assertEqual(self.by_id['dream_id_217674']['date'], '2025-05-27')
        self.assertIn('date_discrepancy_note', self.by_id['dream_id_217674']['jimdo_source'])
        self.assertEqual(self.by_id['dream_id_228521']['date'], '2021-02-18')
        self.assertEqual(self.by_id['dream_id_228521']['title'], 'AQUARIUS')
        aq_sha = hashlib.sha256(self.by_id['dream_id_228521']['content'].encode('utf-8')).hexdigest()
        self.assertEqual(aq_sha, '9e2e4f198061d9bcecbc3784d18360c4711bd15a4400bcfc9863b2f603a5a8f9')
        self.assertIsNone(self.by_id['dream_id_197694'].get('date'))
        self.assertIsNone(self.by_id['dream_id_202465'].get('date'))
        # Verified month-only spreadsheet draft upgrade preserves previous_date.
        ar = self.by_id['spreadsheet_5star_2017_action_romance']
        self.assertEqual(ar['date'], '2017-08-01')
        self.assertEqual(ar['timeline_source']['previous_date'], '2017-08')

    def test_static_payload_includes_lore_and_timeline(self):
        script, info = site.build_payload()
        self.assertLess(info['bytes'], 2_000_000)
        prefix = f'{site.GLOBAL_NAME}='
        raw = script.split(prefix, 1)[1].rstrip(';\n')
        payload = json.loads(raw.replace('<\\/', '</'))
        self.assertEqual(len(payload['entries']), 1028)
        self.assertEqual(len(payload['timeline']['periods']), 15)
        self.assertEqual(len(payload['timeline']['events']), 68)
        self.assertEqual(len(payload['lore']['top_ten']), 10)
        self.assertEqual(payload['meta']['counts']['lucid'], 138)
        self.assertEqual(payload['meta']['counts']['format_breaks'], 3)


if __name__ == '__main__':
    unittest.main()
