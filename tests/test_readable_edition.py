"""L0/L1 review coverage and selective proposal retirement regressions."""
import contextlib
import copy
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import readable_edition as edition
from review_history_helper import read_review_history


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
        # The author later answered the damaged tribe/war clause; keep their
        # supplied interpretation attributed and retire only that question.
        self.assertFalse(any(e['record_id'] == 'dream_id_203633' for e in proposals['entries']))
        author_reading = texts[('dream_id_203633', 'content')]
        self.assertIn('warring with someone because', author_reading)
        self.assertIn('with the help of The Suspense ability', author_reading)
        resolution = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                          if e['record_id'] == 'dream_id_203633'
                          and e.get('batch') == 'author-review-current-low-confidence-10-followup')
        self.assertIn('Author supplied', resolution['resolution'])
        for proposal in proposals['entries']:
            self.assertFalse(proposal.get('edits'), 'Accepted changes are not pending proposals.')
            for question in proposal['unresolved']:
                self.assertLess(question['confidence'], 0.8)
                self.assertNotIn('name of the ability may be missing', question['reason'])

    def test_higher_level_repair_and_author_unknowns_preserve_open_questions(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        readable = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        potter = readable[('dream_id_200239', 'content')]
        self.assertIn('a mysterious woman who is never seen — only her voice is heard — gives them two things to guess', potter['text'])
        self.assertIn('she was over <unknown> years old', potter['text'])
        self.assertIn('a mysterious woman, she is never seen only her voice is heard', archive['dream_id_200239']['content'])
        self.assertIn('she was over years old', archive['dream_id_200239']['content'])
        self.assertEqual(edition.verify_item(potter, archive), [])

        grade = readable[('dream_id_203260', 'content')]
        self.assertIn('my history class in real life, grade <unknown>', grade['text'])
        self.assertIn('my history class in real life, th grade', archive['dream_id_203260']['content'])
        self.assertEqual(edition.verify_item(grade, archive), [])
        self.assertIn('Teachers begin at <unknown> rank', grade['text'])
        self.assertIn('up <unknown> rank each week, up to <unknown> rank, for <unknown> ranks in total', grade['text'])
        queue = edition.load_json(edition.PROPOSALS)
        self.assertFalse(any(e['record_id'] == 'dream_id_203260' for e in queue['entries']))
        resolution = next(e for e in edition.load_json(edition.RESOLUTIONS)['items']
                          if e['record_id'] == 'dream_id_203260'
                          and e.get('batch') == 'author-review-unknown-values-and-readings')
        self.assertEqual(len(resolution['unresolved']), 1)
        self.assertIn('closed as resolved', resolution['resolution'])
        # The L3 recasts were proposed, not approved, including the conflicting name.
        name = readable[('dream_id_201891', 'content')]['text']
        self.assertIn('First name D, last name J.', name)
        self.assertIn('merely "D.J.". First name D', name)
        self.assertNotIn('J first named last name I', name)
        chance = readable[('dream_id_204135', 'content')]['text']
        # Maintainer decision 2026-12-09: the ordinal is the explicit unknown marker.
        self.assertIn('with the sole exception of the <unknown number> chance', chance)
        self.assertNotIn('with the sole exception of one particular chance', chance)

    def test_author_followup_marks_missing_numbers_and_records_supplied_readings(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        readable = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = [
            ('dream_id_203260', 'content', 'Teachers begin at <unknown> rank and you get promoted up <unknown> rank each week, up to <unknown> rank, for <unknown> ranks in total'),
            ('dream_id_213362', 'content', 'starting from (<unknown>, <unknown>) as I venture'),
            ('dream_id_211807', 'content', 'looking like <unknown>-point font'),
            ('dream_id_211807', 'content', 'the first is for <unknown> months then onwards'),
            ('dream_id_211306', 'content', 'guessing random numbers such as <unknown>, probably meant to say <unknown>'),
            ('dream_id_210212', 'content', 'as my watch reads <unknown>'),
            ('dream_id_209699', 'content', 'as I have thousands of light, the energy in the game'),
            ('dream_id_210955', 'content', 'a Marco fucking star girl'),
        ]
        for rid, field, phrase in expected:
            with self.subTest(rid=rid, phrase=phrase):
                item = readable[(rid, field)]
                self.assertIn(phrase, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
        pending = {(e['record_id'], e['field']) for e in edition.load_json(edition.PROPOSALS)['entries']}
        resolved_ids = {'dream_id_203260', 'dream_id_213362', 'dream_id_211807',
                        'dream_id_211306', 'dream_id_210212', 'dream_id_209699', 'dream_id_210955'}
        self.assertTrue(all((rid, 'content') not in pending for rid in resolved_ids))
        resolutions = edition.load_json(edition.RESOLUTIONS)
        batch = [e for e in resolutions['items']
                 if e.get('batch') == 'author-review-unknown-values-and-readings']
        self.assertEqual(len(batch), 7)
        self.assertEqual(sum(len(e['unresolved']) for e in batch), 8)
        self.assertEqual(len(edition.load_json(edition.PROPOSALS)['entries']), 0)
        self.assertEqual(sum(len(e['unresolved']) for e in edition.load_json(edition.PROPOSALS)['entries']), 0)
        self.assertIn('such asaorai', archive['dream_id_211306']['content'])
        self.assertIn('a marco f king star girl', archive['dream_id_210955']['content'])

    def test_author_current_low_confidence_followup_is_attributed_and_unknowns_are_marked(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = [
            ('dream_id_197625', 'additional_author_text', 'the promise of something amazing'),
            ('dream_id_197627', 'additional_author_text', '<unknown> is the usual time I get home'),
            ('dream_id_197727', 'content', "I'm <something> name and she's <something> name"),
            ('dream_id_202551', 'content', 'went to sleep at <unknown>'),
            ('dream_id_203633', 'content', 'warring with someone because'),
            ('dream_id_203698', 'additional_author_text', 'my actual birthday is <censored>'),
            ('dream_id_203904', 'content', 'the font looks like <unknown>'),
            ('dream_id_204036', 'content', 'my watch already said <unknown>'),
            ('dream_id_204036', 'content', 'back around <unknown>'),
            ('dream_id_204036', 'content', 'I wake up at <unknown>'),
            ('dream_id_197690', 'content', 'alarm showing <unknown> and beeping'),
            ('dream_id_208764', 'content', 'my <unknown>-step goal'),
            ('dream_id_205479', 'content', '<unknown> steps are necessary'),
        ]
        for rid, field, phrase in expected:
            with self.subTest(record_id=rid, phrase=phrase):
                item = items[(rid, field)]
                self.assertIn(phrase, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
                self.assertTrue(archive[rid][field], 'the immutable archive source remains present')
        open_keys = {(e['record_id'], e['field']) for e in edition.load_json(edition.PROPOSALS)['entries']}
        self.assertTrue(all((rid, field) not in open_keys for rid, field, _ in expected))
        batch = [e for e in edition.load_json(edition.RESOLUTIONS)['items']
                 if e.get('batch') == 'author-review-current-low-confidence-10-followup']
        self.assertEqual(len(batch), 11)
        self.assertEqual(sum(len(e['unresolved']) for e in batch), 13)
        for row in batch:
            self.assertTrue(row['resolution'])
            self.assertTrue(all(span.get('after') for span in row['fill_spans']))

    def test_author_current_low_confidence_followup_preserves_supplied_readings(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = [
            ('dream_id_204443', 'content', 'in lower case glass, as well as an extra screen welcoming me with nonsense English “LSVCM”'),
            ('dream_id_204479', 'content', 'first name “Sigglename”'),
            ('dream_id_204859', 'additional_author_text', 'Link for The Suspense.'),
            ('dream_id_206797', 'additional_author_text', 'found to be false.'),
            ('dream_id_203977', 'content', 'Even the man named Needs seemed'),
            ('dream_id_204185', 'content', 'noting it with a “re”'),
            ('dream_id_204504', 'content', 'then went across a barbed wire'),
            ('dream_id_208655', 'content', "good time, soul sister, she was mine, I'm yours, you're going to go far kid, complicated"),
        ]
        for rid, field, phrase in expected:
            with self.subTest(record_id=rid):
                item = items[(rid, field)]
                self.assertIn(phrase, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
        self.assertNotIn('https', items[('dream_id_204859', 'additional_author_text')]['text'])
        proposals = edition.load_json(edition.PROPOSALS)['entries']
        self.assertFalse(any(e['record_id'] == 'dream_id_202848' for e in proposals))
        self.assertTrue(any('model model' in e['text'] for e in [items[('dream_id_202848', 'content')]]))
        self.assertFalse(any(e['record_id'] == 'dream_id_211601' for e in proposals))
        abby_text = items[('dream_id_211601', 'content')]['text']
        self.assertIn('found a room better than her current one', abby_text)
        self.assertIn("my brother's room is not a closet exactly, but it is pretty small.", abby_text)
        resolutions = edition.load_json(edition.RESOLUTIONS)['items']
        first_batch = [e for e in resolutions if e.get('batch') == 'author-review-next-low-confidence-10']
        self.assertEqual(len(first_batch), 9)
        self.assertEqual(sum(len(e['unresolved']) for e in first_batch), 9)
        followup = next(e for e in resolutions if e['record_id'] == 'dream_id_211601'
                        and e.get('batch') == 'author-review-current-low-confidence-10-author-answers')
        self.assertTrue(followup['unresolved'])
        self.assertIn('exactly, but it is pretty small', followup['resolution'])
        ignored = next(e for e in first_batch if e['record_id'] == 'dream_id_202848')
        self.assertIn('accepted', ignored['resolution'])

    def test_author_next_low_confidence_answers_are_recorded_and_verified(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = [
            ('dream_id_211601', 'content', 'found a room better than her current one'),
            ('dream_id_211601', 'content', "my brother's room is not a closet exactly, but it is pretty small."),
            ('dream_id_197678', 'additional_author_text', 'better than perfect vision. But it’s arguably just normal vision. So my vision could be sharper.'),
            ('dream_id_197689', 'additional_author_text', 'I could intentionally change how I sang'),
            ('dream_id_198889', 'content', "dances with her boyfriends. It's complicated."),
            ('dream_id_202479', 'content', 'I/my presentation remembered this detail'),
            ('dream_id_203087', 'content', 'https://www.pointlesssites.com'),
            ('dream_id_204887', 'content', 'turn into the message on top:'),
            ('dream_id_204981', 'content', 'suitcases leading through a shifting black mat'),
            ('dream_id_207526', 'content', 'the first time I get the chance to.'),
            ('dream_id_209257', 'content', 'I watch Saturday Night Live which makes fun of'),
        ]
        for rid, field, phrase in expected:
            with self.subTest(record_id=rid, phrase=phrase):
                item = items[(rid, field)]
                self.assertIn(phrase, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
        open_ids = {e['record_id'] for e in edition.load_json(edition.PROPOSALS)['entries']}
        for rid in {'dream_id_211601', 'dream_id_197678', 'dream_id_197689', 'dream_id_198889',
                    'dream_id_202479', 'dream_id_203087', 'dream_id_204887', 'dream_id_204981',
                    'dream_id_207526', 'dream_id_209257'}:
            self.assertNotIn(rid, open_ids)
        batch = [e for e in edition.load_json(edition.RESOLUTIONS)['items']
                 if e.get('batch') == 'author-review-current-low-confidence-10-author-answers']
        self.assertEqual(len(batch), 10)
        self.assertEqual(sum(len(e['unresolved']) for e in batch), 10)

    def test_author_closes_final_pronoun_question_after_clarifying_referent(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = [
            ('dream_id_209700', 'content', 'as a step to go up'),
            ('dream_id_205193', 'content', 'I slip past the light and guards'),
            ('dream_id_205069', 'content', 'Each is shown inside a box'),
            ('dream_id_203474', 'content', 'the entire scenery, which concludes with my voice'),
            ('dream_id_203436', 'content', 'I doubted whoever the partner would choose'),
            ('dream_id_202554', 'content', 'named Cory/Corey'),
            ('dream_id_212525', 'content', 'thinking her daughter had disappeared'),
            ('dream_id_207031', 'content', "would alert me to this man's locations or actions"),
        ]
        for rid, field, phrase in expected:
            with self.subTest(record_id=rid):
                self.assertIn(phrase, items[(rid, field)]['text'])
                self.assertEqual(edition.verify_item(items[(rid, field)], archive), [])
        self.assertEqual(edition.load_json(edition.PROPOSALS)['entries'], [])
        self.assertIn('The aforementioned daughter also gave off the illusion',
                      items[('dream_id_212525', 'content')]['text'])
        resolutions = edition.load_json(edition.RESOLUTIONS)['items']
        batch = [e for e in resolutions if e.get('batch') == 'author-review-final-queue']
        self.assertEqual(len(batch), 9)
        self.assertEqual(sum(len(e['unresolved']) for e in batch), 8)
        closure = next(e for e in resolutions if e.get('batch') == 'author-review-final-referent')
        self.assertEqual(closure['record_id'], 'dream_id_212525')
        self.assertIn('aforementioned daughter', closure['resolution'])
        self.assertEqual(closure['unresolved'][0]['span'], 'Her daughter also gave off the illusion')

    def test_five_star_l2_repairs_are_recorded_and_verified(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        texts = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        cases = [
            ('dream_id_197694', 'additional_author_text', 'referring the drink as to', 'referring to the drink as'),
            ('dream_id_198619', 'content', 'all the complex switch and gears on the door', 'all the complex switches and gears on the door'),
            ('dream_id_200069', 'content', 'another wave of warriors come,', 'another wave of warriors comes,'),
            ('dream_id_200362', 'content', 'He took out pack of cards.', 'He took out a pack of cards.'),
            ('dream_id_201165', 'content', 'resulting in his win of the third win.', 'resulting in his win of the third round.'),
            ('dream_id_201446', 'content', 'who seemed to have hold a man captive', 'who seemed to have held a man captive'),
            ('dream_id_202803', 'content', 'A deep sea angler shown its light', 'A deep sea angler shone its light'),
            ('dream_id_202823', 'content', 'I backup until I reach', 'I back up until I reach'),
            ('dream_id_204223', 'content', 'so I begun bending a river', 'so I began bending a river'),
            ('dream_id_204802', 'content', 'to which I respond to by putting', 'to which I respond by putting'),
            ('dream_id_205642', 'content', 'some other dream character question about my intentions', 'some other dream character questions about my intentions'),
            ('dream_id_210297', 'content', 'all who ask him how he managed', 'all of whom ask him how he managed'),
            ('dream_id_210776', 'content', 'A gigantic suit loom over,', 'A gigantic suit looms over,'),
        ]
        for rid, field, before, after in cases:
            with self.subTest(record_id=rid, field=field):
                self.assertEqual(archive[rid]['rating'], '5/5')
                item = texts[(rid, field)]
                self.assertIn(after, item['text'])
                self.assertNotIn(before, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
                if edition.letters(before) != edition.letters(after):
                    self.assertTrue(any(f['after'] == after and 'L2 grammar repair' in f['reason']
                                        for f in item.get('fixes', [])))
        self.assertIn('the <unknown> of clubs or spades', texts[('dream_id_200362', 'content')]['text'])
        self.assertIn('I have only done it <unknown> times', texts[('dream_id_210776', 'content')]['text'])
        self.assertIn("A past teacher that I didn't have in real life", texts[('dream_id_202823', 'content')]['text'])

    def test_author_reviewed_five_star_l3_changes_and_unanswered_questions(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        cases = [
            ('dream_id_198942', "my dream's the romantic and action dreams seem to actually overlap",
             'my dreams — the romantic and action dreams — seem to actually overlap'),
            ('dream_id_200812', "Her expression right after she wakes up pretty much just pretend that she's in bed.",
             'After she wakes up, she seems to be pretending to be in bed.'),
            ('dream_id_202596', 'show me this dream front your point of view',
             'show me this dream from your point of view'),
            ('dream_id_202823', 'A past teacher I have none in real life',
             "A past teacher that I didn't have in real life"),
        ]
        for rid, before, after in cases:
            with self.subTest(record_id=rid):
                item = items[(rid, 'content')]
                self.assertIn(before, archive[rid]['content'])
                self.assertIn(after, item['text'])
                self.assertNotIn(before, item['text'])
                self.assertTrue(any(f['after'] == after and 'L3 author clarification' in f['reason']
                                    for f in item.get('fixes', [])))
                self.assertEqual(edition.verify_item(item, archive), [])
        unresolved = {e['record_id']: e for e in edition.load_json(edition.PROPOSALS)['entries']}
        self.assertNotIn('dream_id_209086', unresolved)
        self.assertNotIn('dream_id_201179', unresolved)
        self.assertNotIn('dream_id_203633', unresolved)  # author later answered this question
        self.assertIn('with the sheet music measures shown', items[('dream_id_203873', 'content')]['text'])
        self.assertIn('all beginning with "I love the way." and as the dream almost ends',
                      items[('dream_id_204326', 'content')]['text'])
        reason = next(f['reason'] for f in items[('dream_id_198942', 'content')]['fixes']
                      if 'romantic and action dreams' in f['after'])
        self.assertIn('not independently verified', reason)

    def test_author_sheet_music_recast_and_accept_as_is_resolutions(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        sheet = items[('dream_id_203873', 'content')]
        before = 'with the sheet music shown measures and others use it'
        after = 'with the sheet music measures shown'
        self.assertIn(before, archive['dream_id_203873']['content'])
        self.assertNotIn(before, sheet['text'])
        self.assertIn(after, sheet['text'])
        self.assertTrue(any(f['after'] == after and 'author-supplied recast' in f['reason']
                            for f in sheet['fixes']))
        self.assertEqual(edition.verify_item(sheet, archive), [])
        # The author accepted these three passages exactly as they were, not
        # as a source recovery or as permission to guess the missing wording.
        unchanged = {
            'dream_id_204326': 'all beginning with "I love the way." and as the dream almost ends',
            'dream_id_209086': 'and greets me back with a smile, who is inferred',
            'dream_id_201179': 'this dream started off is all green flowery place',
        }
        for rid, span in unchanged.items():
            self.assertIn(span, items[(rid, 'content')]['text'])
        self.assertIn('this except no water', items[('dream_id_209086', 'content')]['text'])
        log = edition.load_json(edition.RESOLUTIONS)
        for rid, spans in [('dream_id_209086', 2), ('dream_id_201179', 1)]:
            resolution = next(row for row in log['items'] if row['record_id'] == rid
                              and row.get('batch') == 'author-accepted-existing-wording')
            self.assertEqual(len(resolution['unresolved']), spans)
            self.assertEqual(resolution['fill_spans'], [])
            self.assertIn('not a source recovery', resolution['resolution'])
        proposals = edition.load_json(edition.PROPOSALS)
        self.assertEqual(proposals['entry_count'], len(proposals['entries']))
        self.assertEqual(log['item_count'], len(log['items']))
        self.assertEqual(proposals['resolved_queue_count'], log['item_count'])

    def test_author_leagues_and_unknown_stubs_preserve_source_and_archive_questions(self):
        archive = {e['record_id']: e for e in edition.load_json(edition.ARCHIVE)['entries']
                   if e.get('record_id')}
        items = {(e['record_id'], e['field']): e for e in edition.load_readable()['entries']}
        expected = {
            'dream_id_202803': ['Get me to 20,000 leagues under the sea!', 'link to article <unknown>'],
            'dream_id_198619': ['the time was changed from <unknown> to <unknown>'],
            'dream_id_200362': ['the <unknown> of clubs or spades', 'the <unknown> of clubs was folded', '[Original formatting: <unknown>]'],
            'dream_id_210776': ['I have only done it <unknown> times'],
            'dream_id_205246': ['dating her for <unknown> years', 'I am <unknown> years old'],
            'dream_id_202465': ['[Original formatting: <unknown>]'],
            'dream_id_209200': ['original melody here: <unknown>', 'I remember <unknown> bpm'],
            'dream_id_203872': ['going back to sleep from <unknown> am'],
            'dream_id_204520': ['as a kind of back cushion to absorb <unknown>'],
            'dream_id_200690': ["I don't even know his name."],
        }
        for rid, spans in expected.items():
            with self.subTest(record_id=rid):
                item = items[(rid, 'content')]
                for span in spans:
                    self.assertIn(span, item['text'])
                self.assertEqual(edition.verify_item(item, archive), [])
        restored = items[('dream_id_202803', 'content')]
        self.assertIn('Get me to leagues under the sea!', archive['dream_id_202803']['content'])
        self.assertTrue(any('20,000 leagues' in f['after'] and 'author confirmed' in f['reason']
                            and 'not independently recovered' in f['reason'] for f in restored['fixes']))
        self.assertIn('https www noteFlight com scores view abdfbfabcefa', archive['dream_id_209200']['content'])
        self.assertIn("I don't even know his name p.", archive['dream_id_200690']['content'])
        unresolved = edition.load_json(edition.PROPOSALS)['entries']
        for rid in ('dream_id_209200', 'dream_id_203872', 'dream_id_204520', 'dream_id_200690'):
            self.assertFalse(any(row['record_id'] == rid for row in unresolved))
        self.assertFalse(any(row['record_id'] == 'dream_id_203633' for row in unresolved))
        self.assertIn('warring with someone because',
                      next(e['text'] for e in edition.load_readable()['entries']
                           if e['record_id'] == 'dream_id_203633' and e['field'] == 'content'))
        log = edition.load_json(edition.RESOLUTIONS)['items']
        for rid, count in [('dream_id_209200', 2), ('dream_id_203872', 1),
                           ('dream_id_204520', 1), ('dream_id_200690', 1)]:
            row = next(row for row in log if row['record_id'] == rid
                       and row.get('batch') == 'author-unknown-stubs')
            self.assertEqual(len(row['unresolved']), count)
            self.assertIn('not a source recovery', row['resolution'])
        self.assertNotIn(('dream_id_228521', 'content'), items)  # locked partial excerpt
        metadata = next(e for e in archive.values() if e.get('rating') == '5/5'
                        and e.get('content_status') == 'metadata_only')
        self.assertFalse(metadata.get('content'))  # no invented body
        self.assertNotIn((metadata['record_id'], 'content'), items)

    def test_author_requested_trailing_p_markers_are_removed(self):
        archive = edition.load_json(edition.ARCHIVE)
        readable = edition.load_readable()
        texts = {(e['record_id'], e['field']): e['text'] for e in readable['entries']}
        source = {e['record_id']: e for e in archive['entries'] if e.get('record_id')}
        self.assertTrue(source['dream_id_200690']['content'].endswith("I don't even know his name p."))
        self.assertTrue(source['dream_id_204599']['content'].endswith('just that it was great. P.'))
        self.assertTrue(texts[('dream_id_200690', 'content')].endswith("I don't even know his name."))
        self.assertTrue(texts[('dream_id_204599', 'content')].endswith('just that it was great.'))
        self.assertNotIn('<unknown>', texts[('dream_id_200690', 'content')])
        # The whole effective corpus was searched; genuine embedded abbreviations
        # are not treated as standalone p. (e.g. p.m.).
        pattern = re.compile(r'(?<![A-Za-z0-9])[pP]\.(?![A-Za-z0-9])')
        self.assertIsNone(pattern.search('at 3 p.m.'))
        for record in archive['entries']:
            for field in edition.PROSE_FIELDS:
                effective = texts.get((record.get('record_id'), field), record.get(field) or '')
                self.assertIsNone(pattern.search(effective), (record.get('record_id'), field))
        queue = edition.load_json(edition.PROPOSALS)
        self.assertFalse(any(e['record_id'] in ('dream_id_204599', 'dream_id_200690')
                             for e in queue['entries']))
        log = edition.load_json(edition.RESOLUTIONS)['items']
        entry = next(e for e in log if e.get('record_id') == 'dream_id_204599'
                     and e.get('batch') == 'author-remove-trailing-p')
        self.assertEqual(entry['fill_spans'], [{'before': 'just that it was great. P.',
                                                'after': 'just that it was great.'}])
        previous = next(e for e in log if e.get('record_id') == 'dream_id_200690'
                        and e.get('batch') == 'author-unknown-stubs')
        self.assertEqual(previous['subsequent_action']['after'], "I don't even know his name.")

    def test_five_star_triage_inventory_covers_each_rated_record_once(self):
        archive = edition.load_json(edition.ARCHIVE)
        expected = {e['record_id'] for e in archive['entries'] if e.get('rating') == '5/5'}
        report = read_review_history('five-star-l2-l4-review.md')
        inventory = report.split('## Per-record inventory', 1)[1]
        rows = [line.split('|')[1].strip().strip('`') for line in inventory.splitlines()
                if line.startswith('| `')]
        self.assertEqual(len(rows), 113)
        self.assertEqual(len(set(rows)), len(rows))
        self.assertEqual(set(rows), expected)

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
        # Pinned to the archive after the 763 agent-chosen titles of
        # 2026-12-08. That change touched titles and provenance only — no prose
        # field — so the review checkpoint still holds.
        self.assertEqual(edition.archive_sha(), '0afae5b0755452cd7db62d81da30d7a9e28dc9e5099245e8591ab10b9cf4a6e8')
        self.assertFalse(any(e['record_id'] == 'dream_id_228521' for e in edition.load_readable()['entries']))


if __name__ == '__main__':
    unittest.main()
