import json
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import search_server as app


class SearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries, cls.index = app.load_entries(app.ROOT / 'data' / '9spaceking-dreams-indexed.json')
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), app.make_handler(cls.entries, cls.index))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = 'http://127.0.0.1:' + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def get(self, path):
        with urlopen(self.base + path) as response:
            return json.load(response)

    def test_browse_and_bounds(self):
        first = self.get('/api/search')
        self.assertEqual(first['total'], len(self.entries))
        self.assertEqual(len(first['results']), app.PAGE_SIZE)
        self.assertNotIn('content', first['results'][0])
        last = self.get('/api/search?page=999999')
        self.assertEqual(last['page'], last['pages'])
        self.assertLessEqual(len(last['results']), app.PAGE_SIZE)

    def test_search_and_detail(self):
        result = self.get('/api/search?q=JIMMY+NEUTRON')
        self.assertTrue(any(x['id'] == 'dream_id_215117' for x in result['results']))
        detail = self.get('/api/dream?id=dream_id_215117')
        self.assertIn('Jimmy Neutron', detail['content'])
        self.assertEqual(self.get('/api/search?q=notarealdreamwordxyz')['total'], 0)

    def test_errors(self):
        for path, code in [('/api/search?page=oops', 400), ('/api/dream?id=missing', 404), ('/../README.md', 404)]:
            with self.assertRaises(HTTPError) as error:
                urlopen(self.base + path)
            self.assertEqual(error.exception.code, code)


if __name__ == '__main__':
    unittest.main()
