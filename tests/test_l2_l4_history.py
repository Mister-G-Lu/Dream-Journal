"""The consolidated review is reproducible and its history remains linkable."""
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import consolidate_l2_l4 as review


class ConsolidatedReviewTests(unittest.TestCase):
    def test_archive_hashes_and_expected_members(self):
        manifest = json.loads((ROOT / 'reports/archive/l2-l4-review-history-manifest.json').read_text())
        expected = {name for name, _, _ in review.BATCHES}
        self.assertEqual(set(manifest), expected)
        with ZipFile(review.ARCHIVE) as history:
            self.assertEqual(set(history.namelist()), expected)
            self.assertEqual(len(history.namelist()), len(expected))
            self.assertIsNone(history.testzip())
            for name in expected:
                raw = history.read(name)
                self.assertEqual(len(raw), manifest[name]['bytes'])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), manifest[name]['sha256'])

    def test_consolidation_and_compatibility_links(self):
        consolidated = review.OUTPUT.read_text(encoding='utf-8')
        self.assertEqual(consolidated, review.build_review())
        self.assertIn('no nonempty prose fields remain outside the review passes', consolidated)
        self.assertIn('The 153 records without prose still need', consolidated)
        with ZipFile(review.ARCHIVE) as history:
            for name, anchor, _ in review.BATCHES:
                original = history.read(name).decode('utf-8')
                stub = (ROOT / 'reports' / name).read_text(encoding='utf-8')
                self.assertIn(f'<a id="{anchor}"></a>', consolidated)
                self.assertIn(f'(l2-l4-review.md#{anchor})', stub)
                self.assertIn('(archive/l2-l4-review-history.zip)', stub)
                self.assertIn(f'`{name}`', stub)
                # Keep old second-level heading anchors reachable at their paths.
                self.assertEqual(re.findall(r'^## .+$', stub, re.M),
                                 re.findall(r'^## .+$', original, re.M))
                if '## Per-record inventory' in original:
                    self.assertNotIn('## Per-record inventory', consolidated)
        self.assertIn('## L4: archived decisions',
                      (ROOT / 'reports/five-star-l2-l4-review.md').read_text())
        self.assertIn('<a id="l4-archived-decisions"></a>', consolidated)


if __name__ == '__main__':
    unittest.main()
