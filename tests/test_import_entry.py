import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_static_site import is_stale
from import_entry import import_entry


class ImportEntryTest(unittest.TestCase):
    def test_import_rebuilds_and_rejects_duplicate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset, download, output = (root / name for name in ('dataset.json', 'entry.json', 'docs'))
            dataset.write_text(json.dumps({'account_username': 'tester', 'entries': []}))
            entry = dict(record_id='local_' + 'a' * 32, title='A dream', date='2024-02-29',
                         content='Dream text', additional_author_text='My comments')
            download.write_text(json.dumps(entry))
            self.assertEqual(import_entry(download, dataset, output), entry['record_id'])
            saved = dataset.read_text()
            self.assertEqual(json.loads(saved)['entries'][0]['additional_author_text'], 'My comments')
            self.assertFalse(is_stale(output=output, dataset_path=dataset))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                import_entry(download, dataset, output)
            download.write_text(json.dumps(dict(entry, date='2023-02-29')))
            with self.assertRaises(ValueError):
                import_entry(download, dataset, output)
            self.assertEqual(dataset.read_text(), saved)
