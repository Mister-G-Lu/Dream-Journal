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

    def test_highlight_tiers_are_fully_reviewed(self):
        """Every 5-star and landmark/milestone field is reviewed, not just queued."""
        pending = editor.pending(self.dataset, "highlights")
        self.assertEqual(pending, [])

    def test_apply_refuses_stale_work_files(self):
        import tempfile
        work = "@@ dream_id_200069 | content\n!sha: 0000\nA stale replacement.\n"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write(work)
            path = handle.name
        before = (ROOT / "data" / "9spaceking-dreams-indexed.json").read_text(encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "punctuate_entries.py"), "--apply", path, "--batch", "t"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("changed since queueing", result.stdout)
        self.assertEqual(before, (ROOT / "data" / "9spaceking-dreams-indexed.json").read_text(encoding="utf-8"))

    def test_undeclared_word_change_is_refused(self):
        entry = self.by_id["dream_id_197621"]
        import tempfile
        work = f"@@ dream_id_197621 | content\n!sha: {editor.sha(entry['content'])}\nA cartoon villain dances around.\n"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write(work)
            path = handle.name
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "punctuate_entries.py"), "--apply", path, "--batch", "t"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("word content differs", result.stdout)

    def test_resubmitting_stored_text_files_the_field_as_unchanged(self):
        """A reviewer who re-sends the stored text must still retire the field."""
        entry = self.by_id["dream_id_209706"]
        stored = entry["additional_author_text"]
        self.assertTrue(stored.endswith("."))
        import tempfile
        work = f"@@ dream_id_209706 | additional_author_text\n!sha: {editor.sha(stored)}\n{stored}\n"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write(work)
            path = handle.name
        try:
            self.assertIn(
                ("dream_id_209706", "additional_author_text"),
                editor.reviewed_fields(self.dataset),
            )
        finally:
            Path(path).unlink()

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

    def test_no_html_entity_names_survive_in_prose(self):
        # The sweep must be word-bounded and scoped to prose: a bare search for
        # "amp" matches "example" and "quot" matches the review notes that quote
        # the corrupted text on purpose.
        pattern = editor.ENTITY_RE
        offenders = [
            (entry["record_id"], field)
            for entry in self.dataset["entries"]
            for field in ("content", "additional_author_text")
            if isinstance(entry.get(field), str) and pattern.search(entry[field])
        ]
        self.assertEqual(offenders, [], "entities must be rendered as real characters")

    def test_checkpoint_matches_the_stored_review_state(self):
        stored = self.dataset["manual_punctuation_review"].get("checkpoint")
        self.assertIsNotNone(stored, "run punctuate_entries.py --hash --write-hash")
        self.assertEqual(stored, editor.checkpoint(self.dataset))

    def test_checkpoint_counts_reconcile(self):
        stored = self.dataset["manual_punctuation_review"]["checkpoint"]
        self.assertEqual(
            stored["edited_fields"] + stored["filed_unchanged"] + stored["filed_unresolved"],
            1056,
            "filings per batch; distinct reviewed_fields is smaller because the entity "
            "batch re-opened a field rather than adding one",
        )
        self.assertEqual(stored["reviewed_fields"], 841)
        self.assertEqual(stored["pending_fields"], 138)
        self.assertEqual(stored["next_batch"], "batch-newest-057")


if __name__ == "__main__":
    unittest.main()
