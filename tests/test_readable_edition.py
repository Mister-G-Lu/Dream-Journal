"""L0/L1 review coverage and selective proposal retirement regressions."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import readable_edition as edition


class ReviewRulesTests(unittest.TestCase):
    def test_l0_preserves_letters_and_digits(self):
        archive = {'dream_id_1': {'content': 'i fall asleep'}}
        item = {'record_id': 'dream_id_1', 'field': 'content', 'text': 'I fall asleep.'}
        self.assertEqual(edition.verify_item(item, archive), [])
        item['class'] = 'L0'
        item['text'] = 'I go to sleep.'
        self.assertTrue(any('L0 text changes' in p for p in edition.verify_item(item, archive)))

    def test_l1_requires_a_declaration_for_every_wording_change(self):
        source = 'I see a cat and teh dog.'
        item = {'record_id': 'dream_id_1', 'field': 'content', 'text': 'I see a cat and the dog.',
                'fixes': [{'after': 'the dog', 'reason': 'Correct teh to the.'}]}
        archive = {'dream_id_1': {'content': source}}
        self.assertEqual(edition.verify_item(item, archive), [])
        item['text'] = 'I see a dragon and the dog.'
        self.assertTrue(any('undeclared wording change' in p for p in edition.verify_item(item, archive)))

    def test_l1_rejects_stale_replacement_spans(self):
        source = 'I see teh cat.'
        item = {'record_id': 'dream_id_1', 'field': 'content', 'text': 'I see the cat.',
                'fixes': [{'after': 'the dog', 'reason': 'This declaration no longer describes the prose.'}]}
        self.assertTrue(any('no longer in the text' in p for p in
                            edition.verify_item(item, {'dream_id_1': {'content': source}})))

    def test_deletion_can_be_declared_with_surrounding_context(self):
        self.assertEqual(edition.wording_problems('I I see stars.', 'I see stars.',
                         [{'after': 'I see', 'reason': 'Remove the duplicated pronoun.'}]), [])

    def test_review_batch_checks_the_per_field_source_hash(self):
        source = 'i walk home'
        batch = {'fields': [{'record_id': 'dream_id_1', 'field': 'content',
                             'source_sha256': edition.sha('stale text'), 'text': 'I walk home.'}]}
        with self.assertRaisesRegex(ValueError, 'source_sha256'):
            edition._merge_batch_items({'entries': []}, batch, {'dream_id_1': {'content': source}})

    def test_a_clean_batch_review_uses_the_archive_fallback(self):
        source = 'I walk home.'
        readable = {'entries': []}
        batch = {'fields': [{'record_id': 'dream_id_1', 'field': 'content',
                             'source_sha256': edition.sha(source), 'text': source}]}
        self.assertEqual(edition._merge_batch_items(readable, batch, {'dream_id_1': {'content': source}}), 0)
        self.assertEqual(readable['entries'], [])

    def test_single_spacing_defects_are_not_silently_normalized_during_verification(self):
        for text in ('I  walk home.', 'I walk home .'):
            item = {'record_id': 'dream_id_1', 'field': 'content', 'text': text}
            with self.subTest(text=text):
                self.assertTrue(any('spacing defect' in p for p in edition.verify_item(
                    item, {'dream_id_1': {'content': 'i walk home'}})))

    def test_valid_abbreviations_outlines_and_ellipses_are_not_defects(self):
        for text in (
            'This is i.e. an example.',
            'This is the Super Mario Bros. movie.',
            'Event outline (2 beats): 1) Opening; 2) Ending.',
            'Which is correct: a) A, b) B, c) C, d) None.',
            'Then... in the end, I wake up.',
            'He pulls me in.', 'I am impressed by this.', 'She said yes.',
            "I really wasn't.", 'It ends before I am able to.',
        ):
            with self.subTest(text=text):
                self.assertEqual(edition.detect(text), [])

    def test_deleted_ordinals_and_real_parenthesis_errors_are_detected(self):
        for text in ('I am in my th grade class.', 'Also th dream landmark.', 'I see my _th-grade_ teacher.'):
            self.assertIn('deleted_ordinal_digit', {f['rule'] for f in edition.detect(text)})
        self.assertNotIn('deleted_ordinal_digit', {f['rule'] for f in edition.detect('It is the <unknown number>th dream.')})
        self.assertIn('unbalanced_parentheses', {f['rule'] for f in edition.detect('I walk (slowly.')})

    def test_long_unpunctuated_prose_is_a_review_candidate(self):
        text = 'I walk and I talk ' * 30 + 'and I wake up.'
        self.assertIn('long_unpunctuated_run', {f['rule'] for f in edition.candidates(text)})


class FullCorpusAuditTests(unittest.TestCase):
    def setUp(self):
        self.archive = {'entries': [
            {'record_id': 'dream_id_2', 'content': 'I walk home.', 'additional_author_text': 'It was fun.'},
            {'record_id': 'dream_id_1', 'content': 'I watch stars.'},
            {'record_id': 'dream_id_0', 'content': None},
        ]}
        self.readable = {'entries': []}
        self.proposals = {'entries': [], 'deferred_truncated_fields': []}

    def checkpoint(self):
        self.proposals['review_checkpoint'] = {
            'prose_sha256': edition.prose_digest(self.archive, self.readable),
            'proposals_sha256': edition.proposals_digest(self.proposals),
        }

    def test_reports_every_field_even_if_unchanged_or_already_repaired(self):
        self.readable['entries'] = [{'record_id': 'dream_id_2', 'field': 'content', 'text': 'I  walk home!'}]
        self.archive['entries'][1]['content'] = 'I  watch stars.'
        result = edition.report(self.archive, self.readable, self.proposals, None)
        self.assertEqual(result['reviewed_fields'], 3)
        self.assertEqual(result['records_with_prose'], 2)
        self.assertEqual(result['passing_fields'], 1)
        self.assertEqual({i['record_id'] for i in result['unnoted_findings']}, {'dream_id_1', 'dream_id_2'})

    def test_a_proposal_cannot_hide_an_unrelated_defect_on_the_same_field(self):
        text = self.archive['entries'][1]['content'] = 'I  use and wait.'
        self.proposals['entries'] = [{'record_id': 'dream_id_1', 'field': 'content',
                                     'unresolved': [{'span': 'use and', 'reason': 'Missing object.'}]}]
        result = edition.audit_all(self.archive, self.readable, self.proposals)
        self.assertEqual(len(result['unnoted_findings']), 1)
        self.assertEqual(result['unnoted_findings'][0]['rule'], 'double_space')
        self.proposals['entries'][0]['unresolved'].append({'span': 'I  use', 'reason': 'Spacing question.'})
        self.assertEqual(edition.audit_all(self.archive, self.readable, self.proposals)['unnoted_findings'], [])

    def test_truncated_excerpt_is_not_invented_or_forced_to_pass(self):
        self.archive['entries'][1]['content'] = 'I jump ou'
        self.proposals['deferred_truncated_fields'] = [
            {'record_id': 'dream_id_1', 'field': 'content', 'reason': 'Source explicitly truncated.'}]
        result = edition.audit_all(self.archive, self.readable, self.proposals)
        self.assertEqual(result['unnoted_findings'], [])
        self.assertEqual((result['passing_fields'], result['truncated_fields_noted']), (2, 1))

    def test_current_checkpoint_includes_clean_archive_fallbacks(self):
        self.assertEqual(len(edition.pending_rows(self.archive, self.readable, self.proposals, None)), 3)
        self.checkpoint()
        self.assertTrue(edition.review_is_current(self.archive, self.readable, self.proposals))
        self.assertEqual(edition.pending_rows(self.archive, self.readable, self.proposals, None), [])

    def test_new_prose_changed_repairs_and_changed_questions_invalidate_checkpoint(self):
        for change in ('new', 'source', 'readable', 'proposal'):
            with self.subTest(change=change):
                archive, readable, proposals = copy.deepcopy((self.archive, self.readable, self.proposals))
                self.checkpoint()
                if change == 'new':
                    self.archive['entries'].append({'record_id': 'dream_id_3', 'content': 'A new dream.'})
                elif change == 'source':
                    self.archive['entries'][0]['content'] = 'I walk away.'
                elif change == 'readable':
                    self.readable['entries'].append({'record_id': 'dream_id_1', 'field': 'content', 'text': 'I watch stars!'})
                else:
                    self.proposals['entries'].append({'record_id': 'dream_id_1', 'field': 'content',
                                                     'unresolved': [{'span': 'stars', 'reason': 'A new question.'}]})
                self.assertFalse(edition.review_is_current(self.archive, self.readable, self.proposals))
                self.archive, self.readable, self.proposals = archive, readable, proposals

    def test_resolve_queue_never_discards_an_unanswered_partial_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive, readable, proposals, resolutions = [root / n for n in ('archive.json', 'readable.json', 'proposals.json', 'resolutions.json')]
            archive.write_text(json.dumps(self.archive))
            edition.save_readable({'entries': [{'record_id': 'dream_id_1', 'field': 'content', 'text': 'I watch stars!'}]}, readable)
            pending = {'record_id': 'dream_id_1', 'field': 'content', 'status': 'review_partial',
                       'decision': 'pending', 'source_sha256': edition.sha('I watch stars.'),
                       'unresolved': [{'span': 'stars', 'reason': 'An unanswered question.', 'confidence': 0.4}]}
            proposals.write_text(json.dumps({'entries': [pending], 'entry_count': 1}))
            resolutions.write_text(json.dumps({'items': [], 'item_count': 0}))
            with patch.multiple(edition, ARCHIVE=archive, READABLE=readable, PROPOSALS=proposals, RESOLUTIONS=resolutions):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(edition.resolve_queue(), 0)
            self.assertEqual(json.loads(proposals.read_text())['entries'], [pending])
            self.assertEqual(json.loads(resolutions.read_text())['items'], [])


class DatasetReviewTests(unittest.TestCase):
    def test_entire_corpus_passes_or_is_noted_and_the_checkpoint_is_current(self):
        archive, readable, proposals = edition.load_json(edition.ARCHIVE), edition.load_readable(), edition.load_json(edition.PROPOSALS)
        result = edition.audit_all(archive, readable, proposals)
        self.assertEqual(result['archive_entries'], 1037)
        self.assertEqual(result['reviewed_fields'], 1071)
        self.assertEqual(result['records_with_prose'], 884)
        self.assertEqual(result['unnoted_findings'], [])
        self.assertEqual(result['passing_fields'] + result['fields_with_proposals'] + result['truncated_fields_noted'], 1071)
        self.assertTrue(edition.review_is_current(archive, readable, proposals))
        self.assertEqual(edition.stats(archive, readable, proposals)['pending_fields'], 0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(edition.verify_all(), 0)

    def test_author_confirmations_render_and_only_unanswered_spans_remain(self):
        readable = edition.load_readable()
        texts = {(e['record_id'], e['field']): e['text'] for e in readable['entries']}
        proposals = edition.load_json(edition.PROPOSALS)
        open_keys = {(e['record_id'], e['field']) for e in proposals['entries']}
        self.assertIn('and I fall asleep.', texts[('dream_id_203060', 'content')])
        self.assertNotIn('if all asleep', texts[('dream_id_203060', 'content')])
        self.assertIn('ability The Suspense, named', texts[('dream_id_203261', 'content')])
        self.assertIn('forget about The Suspense, though', texts[('dream_id_203261', 'content')])
        self.assertIn('I thought it was The Suspense,', texts[('dream_id_209292', 'content')])
        self.assertIn('looking right when using The Suspense', texts[('dream_id_207431', 'additional_author_text')])
        self.assertIn('r p, using my right hand', texts[('dream_id_207431', 'additional_author_text')])
        for key in (('dream_id_203060', 'content'), ('dream_id_203261', 'content'),
                    ('dream_id_209292', 'content'), ('dream_id_207431', 'additional_author_text')):
            self.assertNotIn(key, open_keys)
        # An ability gap can be answered while the damaged tribe/war clause
        # stays queued. Partial publication must never retire that question.
        partial = next(e for e in proposals['entries'] if e['record_id'] == 'dream_id_203633')
        self.assertIn('with the help of The Suspense ability', partial['text'])
        self.assertTrue(partial['unresolved'])
        for proposal in proposals['entries']:
            self.assertFalse(proposal.get('edits'), 'Accepted changes are not pending proposals.')
            for question in proposal['unresolved']:
                self.assertLess(question['confidence'], 0.8)
                self.assertNotIn('name of the ability may be missing', question['reason'])

    def test_author_confirmed_music_notes_are_restored_and_retired(self):
        rid, field = 'dream_id_203279', 'content'
        item = next(e for e in edition.load_readable()['entries']
                    if (e['record_id'], e['field']) == (rid, field))
        self.assertTrue(item['text'].endswith(
            'Thus it begins with octaves below C, and then moves to B and finally C.'))
        self.assertNotIn('cathen moves to band finallyc', item['text'])
        self.assertTrue(any(fix['after'] == 'C, and then moves to B and finally C.'
                            and 'Author confirmed' in fix['reason']
                            for fix in item['fixes']))
        proposals = edition.load_json(edition.PROPOSALS)
        self.assertFalse(any((e['record_id'], e['field']) == (rid, field)
                             for e in proposals['entries']))
        resolutions = edition.load_json(edition.RESOLUTIONS)
        resolution = next(e for e in resolutions['items']
                          if (e['record_id'], e['field']) == (rid, field))
        self.assertEqual(resolution['fill_spans'], [{
            'before': 'cathen moves to band finallyc.',
            'after': 'C, and then moves to B and finally C.',
        }])
        self.assertEqual(resolution['unresolved'][0]['confidence'], 0.3)
        self.assertIn('Author clarified', resolution['resolution'])

    def test_serendipity_has_no_remaining_unpunctuated_prose_run(self):
        item = next(e for e in edition.load_readable()['entries']
                    if e['record_id'] == 'dream_id_200771' and e['field'] == 'content')
        self.assertNotIn('long_unpunctuated_run', {f['rule'] for f in edition.candidates(item['text'])})
        self.assertIn('“Wow, what are you doing here?”', item['text'])
        self.assertIn('This scene [repeats]', item['text'])
        self.assertGreaterEqual(item['text'].count('\n\n'), 4)

    def test_archive_is_unchanged_and_aquarius_stays_verbatim(self):
        # Pinned to the archive after the journal owner's title rename of
        # dream_id_209200 ("Haunting x Moonlight"). That change touched titles and
        # provenance only — no prose field — so the review checkpoint still holds.
        self.assertEqual(edition.archive_sha(), '475a3522cae482f97e9f2fda1c48d5391128b7e54fccda998cb1b040e8e1d288')
        self.assertFalse(any(e['record_id'] == 'dream_id_228521' for e in edition.load_readable()['entries']))


if __name__ == '__main__':
    unittest.main()
