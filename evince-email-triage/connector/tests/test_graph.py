import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import fake_graph  # noqa: E402
from board_graph_mcp import graph  # noqa: E402


class GraphClient(unittest.TestCase):
    def tearDown(self):
        self.srv.shutdown()

    def make(self, routes):
        self.srv, base, self.calls = fake_graph.start(routes)
        return graph.Graph(base, lambda: 'SECRET-TOKEN')

    def test_request_sends_bearer_token_and_json_body(self):
        g = self.make({('PATCH', '/me/messages/m1'): (200, {'id': 'm1'})})
        r = g.request('PATCH', '/me/messages/m1', {'categories': ['A']})
        self.assertEqual(r, {'id': 'm1'})
        self.assertEqual(self.calls[0]['auth'], 'Bearer SECRET-TOKEN')
        self.assertEqual(self.calls[0]['body'], {'categories': ['A']})

    def test_request_url_quotes_ids(self):
        g = self.make({('GET', '/me/messages/a%2Fb%2Bc%3D'): (200, {'ok': True})})
        self.assertEqual(g.request('GET', '/me/messages/' + graph.q('a/b+c=')), {'ok': True})
        self.assertEqual(self.calls[0]['path'], '/me/messages/a%2Fb%2Bc%3D')

    def test_http_error_raises_grapherror_with_status(self):
        g = self.make({('GET', '/me'): (403, {'error': {'message': 'Access denied'}})})
        with self.assertRaises(graph.GraphError) as cm:
            g.request('GET', '/me')
        self.assertEqual(cm.exception.status, 403)
        self.assertIn('Access denied', cm.exception.message)

    def test_token_never_appears_in_error_text(self):
        g = self.make({('GET', '/me'): (401, {'error': {'message': 'bad'}})})
        with self.assertRaises(graph.GraphError) as cm:
            g.request('GET', '/me')
        self.assertNotIn('SECRET-TOKEN', str(cm.exception))

    def test_empty_success_body_returns_empty_dict(self):
        g = self.make({('POST', '/me/sendMail'): (202, None)})
        self.assertEqual(g.request('POST', '/me/sendMail', {}), {})

    def test_unreachable_server_raises_grapherror(self):
        g = graph.Graph('http://127.0.0.1:9', lambda: 't')
        self.srv, _, _ = fake_graph.start()
        with self.assertRaises(graph.GraphError):
            g.request('GET', '/me')


if __name__ == '__main__':
    unittest.main()
