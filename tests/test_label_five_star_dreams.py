"""Guard rails for scripts that rewrite the archive.

`label_five_star_dreams.py` used to take no arguments at all and rewrote
`data/9spaceking-dreams-indexed.json` on every invocation -- including
`python3 scripts/label_five_star_dreams.py --help`. These tests pin the
report-first behaviour so a full 3 MB dataset cannot be rewritten by accident.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / 'scripts'))

import label_five_star_dreams as labels

DATASET = REPO_ROOT / 'data' / '9spaceking-dreams-indexed.json'


def run(*args):
    """Run the script as a user would, from the repo root."""
    return subprocess.run([sys.executable, str(REPO_ROOT / 'scripts' / 'label_five_star_dreams.py'), *args],
                          cwd=REPO_ROOT, capture_output=True, text=True)


class LabelFiveStarDreamsTest(unittest.TestCase):
    def test_help_exits_without_touching_the_dataset(self):
        before = DATASET.read_bytes()
        result = run('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--apply', result.stdout)
        self.assertEqual(DATASET.read_bytes(), before, '--help must not rewrite the dataset')

    def test_bare_invocation_is_a_dry_run(self):
        before = DATASET.read_bytes()
        result = run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Dry run', result.stdout)
        self.assertIn('--apply', result.stdout)
        self.assertEqual(DATASET.read_bytes(), before, 'a bare run must not rewrite the dataset')

    def test_dataset_labels_are_applied(self):
        result = run('--check')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('applied', result.stdout)

    def test_output_flag_writes_elsewhere(self):
        before = DATASET.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'labeled.json'
            result = run('--apply', '--output', str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(out.is_file())
            self.assertIn('entries', json.loads(out.read_text(encoding='utf-8')))
        self.assertEqual(DATASET.read_bytes(), before, '--output must not touch the dataset')

    def test_check_fails_when_a_label_is_missing(self):
        raw = json.loads(DATASET.read_text(encoding='utf-8'))
        stripped = json.loads(json.dumps(raw))
        for entry in stripped['entries']:
            entry.pop('five_star_spreadsheet', None)
            if entry.get('rating') == '5/5':
                entry.pop('rating')
        missing = labels.missing_labels(json.dumps(stripped))
        self.assertTrue(missing, 'removing the labels should be detected')


if __name__ == '__main__':
    unittest.main()
