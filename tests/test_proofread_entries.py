import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import proofread_entries as proofreader


class ConservativeProofreadTest(unittest.TestCase):
    def test_capitalizes_initials_pronouns_and_known_names_without_inventing_breaks(self):
        result, _ = proofreader.format_prose(
            "i see jamie and then i walk away", None, "dream_id_test", "content"
        )
        self.assertEqual(result, "I see Jamie and then I walk away.")

    def test_splits_reviewed_spacing_seams(self):
        result, stats = proofreader.format_prose(
            "i see youi then i wake upin the dream", None, "dream_id_test", "content"
        )
        self.assertEqual(result, "I see you I then I wake up in the dream.")
        self.assertEqual(stats["spacing_repairs"], 2)

    def test_record_specific_spacing_repairs(self):
        result, stats = proofreader.format_prose(
            "i knowthe car is in thenew lane", None, "dream_id_203850", "content"
        )
        self.assertEqual(result, "I know the car is in the new lane.")
        self.assertEqual(stats["spacing_repairs"], 2)

    def test_copies_punctuation_and_caps_only_inside_a_verified_run(self):
        excerpt = "I see a small bird. Then I walk toward a bright blue hill."
        result, stats = proofreader.format_prose(
            "i see a small bird then i walk toward a bright blue hill and turn around",
            excerpt,
            "dream_id_test",
            "content",
        )
        self.assertEqual(result, "I see a small bird. Then I walk toward a bright blue hill and turn around.")
        self.assertGreater(stats["source_punctuation_marks"], 0)

    def test_copies_only_balanced_quote_pairs_inside_the_matched_run(self):
        excerpt = 'I looked at the "blue room" and then ran away.'
        result, _ = proofreader.format_prose(
            "i looked at the blue room and then ran away quickly",
            excerpt,
            "dream_id_test",
            "content",
        )
        self.assertEqual(result, 'I looked at the "blue room" and then ran away quickly.')

    def test_ignores_punctuation_at_a_clipped_excerpt_edge(self):
        excerpt = "The cat ran quickly."
        result, stats = proofreader.format_prose(
            "the cat ran quickly to the window", excerpt, "dream_id_test", "content"
        )
        self.assertEqual(result, "The cat ran quickly to the window.")
        self.assertEqual(stats["source_punctuation_marks"], 0)

    def test_skips_terminal_period_on_known_upstream_truncation(self):
        result, stats = proofreader.format_prose(
            "with this dream's result in mind there have been three dream",
            None,
            "dream_id_205388",
            "additional_author_text",
        )
        self.assertEqual(result, "With this dream's result in mind there have been three dream")
        self.assertEqual(stats["terminal_periods"], 0)

    def test_titles_get_no_terminal_punctuation(self):
        result, _ = proofreader.format_title("my heroine", "dream_id_test")
        self.assertEqual(result, "My heroine")

    def test_all_uppercase_source_titles_keep_their_casing(self):
        result, _ = proofreader.format_title("OZ&SHIOM", "dream_id_test")
        self.assertEqual(result, "OZ&SHIOM")

    def test_formatting_is_idempotent_after_source_marks(self):
        excerpt = "I felt very tired.... and then I went inside the quiet room."
        source = "i felt very tired and then i went inside the quiet room before sleeping"
        first, _ = proofreader.format_prose(source, excerpt, "dream_id_test", "content")
        second, _ = proofreader.format_prose(first, excerpt, "dream_id_test", "content")
        self.assertEqual(first, second)
        self.assertIn(".... and then", first)


if __name__ == "__main__":
    unittest.main()
