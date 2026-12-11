"""Minimal Microsoft Graph client over urllib. Never puts a token in an error."""
import json
import urllib.error
import urllib.parse
import urllib.request

BASE = 'https://graph.microsoft.com/v1.0'


class GraphError(Exception):
    def __init__(self, status, message):
        super().__init__(f'Graph {status}: {message}')
        self.status = status
        self.message = message


def q(value):
    """Quote an id for a path segment. Graph ids can hold = / and +."""
    return urllib.parse.quote(str(value), safe='')


class Graph:
    def __init__(self, base_url, get_token):
        self.base = base_url.rstrip('/')
        self.get_token = get_token

    def request(self, method, path, body=None):
        data = json.dumps(body).encode('utf-8') if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header('Authorization', 'Bearer ' + self.get_token())
        req.add_header('Accept', 'application/json')
        if data is not None:
            req.add_header('Content-Type', 'application/json')
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode('utf-8'))['error']['message']
            except (ValueError, KeyError, TypeError):
                msg = e.reason or 'request failed'
            raise GraphError(e.code, str(msg)) from None
        except (urllib.error.URLError, OSError):
            raise GraphError(0, 'network error') from None
        return json.loads(raw.decode('utf-8')) if raw else {}
