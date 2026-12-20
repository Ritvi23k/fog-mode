"""Serve the bundled V5 app on loopback only."""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from app import assess
from tester import lookup

SITE = Path(__file__).resolve().parents[1] / 'frontend/dist'


class Planner(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def reply(self, value, code=200):
        data = json.dumps(value, default=lambda dt: dt.isoformat()).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/api/config':
            return self.reply(dict(live=False, v5=True))
        super().do_GET()

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 4096 or self.headers.get_content_type() != 'application/json':
                raise ValueError('Expected a small JSON request.')
            q = json.loads(self.rfile.read(size))
            if self.path == '/api/assess' and q.get('mode') == 'offline':
                return self.reply(assess(q))
            if self.path == '/api/forecast':
                return self.reply(lookup(dict(number=q['number'], date=q['date'],
                                              station=q['station'], offline=True, v5=True)))
            raise ValueError('Only V5 offline forecasts are available.')
        except (KeyError, TypeError, AttributeError, IndexError, OverflowError, ValueError) as exc:
            self.reply(dict(error=str(exc) if type(exc) is ValueError else 'Check the journey details.'), 400)


if __name__ == '__main__':
    port = int(os.environ.get('FOG_PORT', '8765'))
    server = ThreadingHTTPServer(('127.0.0.1', port), Planner)
    print(f'Open http://127.0.0.1:{port}/', flush=True)
    server.serve_forever()
