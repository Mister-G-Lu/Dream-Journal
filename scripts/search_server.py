#!/usr/bin/env python3
"""Serve the journal as a small, paginated search app (standard library only)."""
import argparse
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
PAGE_SIZE = 20


def load_entries(path):
    with open(path, encoding='utf-8') as f:
        entries = json.load(f)['entries']
    # Keep the source order, and search only reader-facing fields.
    index = []
    for entry in entries:
        fields = [entry.get(k) or '' for k in ('record_id', 'title', 'date', 'date_text', 'content', 'additional_author_text')]
        fields.extend(str(v) for v in (entry.get('dreamjournal_metadata') or {}).values() if v is not None)
        index.append(' '.join(fields).casefold())
    return entries, index


def search(entries, index, query, page):
    terms = query.casefold().split()
    matches = [i for i, text in enumerate(index) if all(term in text for term in terms)]
    total = len(matches)
    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = max(1, min(page, pages))
    results = []
    for i in matches[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]:
        e = entries[i]
        body = e.get('content') or e.get('additional_author_text') or ''
        # Show context around the first term found in the body when possible.
        position = body.casefold().find(terms[0]) if terms else -1
        start = max(0, position - 70) if position >= 0 else 0
        excerpt = ('…' if start else '') + body[start:start + 200] + ('…' if len(body) > start + 200 else '')
        results.append({'id': e['record_id'], 'title': e.get('title'), 'date': e.get('date') or e.get('date_text'), 'status': e.get('content_status'), 'excerpt': excerpt})
    return {'results': results, 'total': total, 'page': page, 'pages': pages}


def make_handler(entries, index):
    by_id = {e['record_id']: e for e in entries}

    class Handler(BaseHTTPRequestHandler):
        def send_data(self, data, content_type, status=200):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(data)

        def json_response(self, obj, status=200):
            self.send_data(json.dumps(obj, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8', status)

        def do_GET(self):
            url = urlsplit(self.path)
            params = parse_qs(url.query)
            if url.path == '/api/search':
                try:
                    page = int(params.get('page', ['1'])[0])
                except ValueError:
                    return self.json_response({'error': 'Invalid page'}, 400)
                return self.json_response(search(entries, index, params.get('q', [''])[0][:500], page))
            if url.path == '/api/dream':
                entry = by_id.get(params.get('id', [''])[0])
                return self.json_response(entry if entry else {'error': 'Dream not found'}, 200 if entry else 404)
            files = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
            if url.path in files:
                name, kind = files[url.path]
                return self.send_data((ROOT / 'web' / name).read_bytes(), kind + '; charset=utf-8')
            self.json_response({'error': 'Not found'}, 404)

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1', help='Bind address (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data' / '9spaceking-dreams-indexed.json')
    args = parser.parse_args()
    entries, index = load_entries(args.dataset)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(entries, index))
    print(f'Serving {len(entries)} dreams on http://{args.host}:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
