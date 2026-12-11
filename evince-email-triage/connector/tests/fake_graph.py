"""A tiny fake Graph and token endpoint on a local port, for offline tests."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _serve(self):
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n).decode('utf-8') if n else ''
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = raw
        call = {'method': self.command, 'path': self.path, 'body': body,
                'auth': self.headers.get('Authorization')}
        self.server.calls.append(call)
        route = self.server.routes.get((self.command, self.path.split('?')[0]))
        if callable(route):
            route = route(call)
        status, payload = route if route else (404, {'error': {'message': 'no route'}})
        out = json.dumps(payload).encode('utf-8') if payload is not None else b''
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_PATCH = do_DELETE = _serve


def start(routes=None):
    """Return (server, base_url, calls). server.routes maps (METHOD, path) to
    (status, json) or a callable(call) returning that. Call server.shutdown() when done."""
    srv = HTTPServer(('127.0.0.1', 0), _Handler)
    srv.routes = dict(routes or {})
    srv.calls = []
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}', srv.calls
