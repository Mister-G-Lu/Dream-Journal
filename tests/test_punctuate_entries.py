import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import punctuate_entries as editor


class ManualPunctuationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = json.loads((ROOT / "data" / "9spaceking-dreams-indexed.json").read_text(encoding="utf-8"))
        cls.by_id = {entry.get("record_id"): entry for entry in cls.dataset["entries"]}

    def test_compare_ignores_marks_but_not_letters(self):
        self.assertEqual(
            editor.normalize_for_compare("I see Jamie, and I smile."),
            editor.normalize_for_compare("i see jamie and i smile"),
        )
        self.assertNotEqual(
            editor.normalize_for_compare("I see Jamie"),
            editor.normalize_for_compare("I saw Jamie"),
        )

    def test_verify_passes_on_the_stored_batches(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "punctuate_entries.py"), "--verify"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_reviewed_fields_are_never_queued_again(self):
        pending = {(entry["record_id"], field) for entry, field, _ in editor.pending(self.dataset, "all")}
        reviewed = editor.reviewed_fields(self.dataset)
        self.assertFalse(pending & reviewed)

    def test_batches_only_touch_normalized_prose(self):
        for batch in self.dataset["manual_punctuation_review"].get("batches", []):
            for item in batch.get("fields", []):
                entry = self.by_id[item["record_id"]]
                self.assertEqual(entry["content_status"], editor.SCOPE_STATUS)
                self.assertIn(item["field"], editor.PROSE_FIELDS)

    def test_first_batch_reads_as_prose(self):
        # A five-star draft's reconstruction is not the author's prose; the
        # punctuated originals should be capitalized sentences with terminals.
        entry = self.by_id["dream_id_200069"]
        self.assertTrue(entry["content"].startswith("I am in a war, and I am on the losing side"))
        self.assertIn("hinting my invincibility.", entry["content"])
        self.assertTrue(entry["content"].endswith("."))

    def test_unchanged_and_unresolved_fields_are_recorded_not_rewritten(self):
        batches = self.dataset["manual_punctuation_review"].get("batches", [])
        unresolved = {
            item["record_id"]: item
            for batch in batches
            for item in batch.get("unresolved", [])
        }
        # The ordinal digits were deleted upstream; the review must not invent one.
        self.assertIn("dream_id_200069", unresolved)
        self.assertIn("th favorite", self.by_id["dream_id_200069"]["additional_author_text"])
        self.assertNotIn("1st", self.by_id["dream_id_200069"]["additional_author_text"])


if __name__ == "__main__":
    unittest.main()
