import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import fake_graph  # noqa: E402
from board_graph_mcp import graph, tools  # noqa: E402


class Tools(unittest.TestCase):
    def setUp(self):
        self.state = {'categories': []}
        self.srv = None

    def tearDown(self):
        if self.srv:
            self.srv.shutdown()

    def make(self, mid='m1', extra=None):
        path = '/me/messages/' + graph.q(mid)

        def patch(call):
            if 'categories' in call['body']:
                self.state['categories'] = call['body']['categories']
            return 200, {'id': mid}
        routes = {('GET', path): lambda c: (200, {'categories': list(self.state['categories']),
                                                   'isDraft': self.state.get('isDraft', True)}),
                  ('PATCH', path): patch}
        routes.update(extra or {})
        self.srv, base, self.calls = fake_graph.start(routes)
        return graph.Graph(base, lambda: 't')

    def patches(self):
        return [c for c in self.calls if c['method'] == 'PATCH']

    def test_set_category_adds_when_absent_and_keeps_others(self):
        self.state['categories'] = ['Red category']
        g = self.make()
        tools.set_category(g, 'm1')
        self.assertEqual(self.patches()[0]['body'], {'categories': ['Red category', 'Brief: Ignored']})

    def test_set_category_twice_does_not_duplicate(self):
        g = self.make()
        tools.set_category(g, 'm1')
        r = tools.set_category(g, 'm1')
        self.assertEqual(self.state['categories'], ['Brief: Ignored'])
        self.assertEqual(len(self.patches()), 1)
        self.assertFalse(r['changed'])

    def test_clear_category_removes_only_ours(self):
        self.state['categories'] = ['Red category', 'Brief: Ignored']
        g = self.make()
        tools.clear_category(g, 'm1')
        self.assertEqual(self.state['categories'], ['Red category'])

    def test_clear_when_absent_sends_no_patch(self):
        self.state['categories'] = ['Red category']
        g = self.make()
        self.assertFalse(tools.clear_category(g, 'm1')['changed'])
        self.assertEqual(self.patches(), [])

    def test_ids_with_special_characters_are_quoted(self):
        g = self.make('a/b+c=')
        tools.set_category(g, 'a/b+c=')
        self.assertTrue(all('/me/messages/a%2Fb%2Bc%3D' in c['path'] for c in self.calls))

    def test_empty_message_id_is_refused_before_any_call(self):
        g = self.make()
        with self.assertRaises(ValueError):
            tools.set_category(g, '')
        self.assertEqual(self.calls, [])

    def test_create_reply_draft_posts_createreply_then_patches_body(self):
        g = self.make('m1', {('POST', '/me/messages/m1/createReply'): (201, {'id': 'd/1', 'webLink': 'https://w'}),
                              ('PATCH', '/me/messages/d%2F1'): (200, {})})
        r = tools.create_reply_draft(g, 'm1', '<p>Hi</p>')
        self.assertEqual(r, {'draftId': 'd/1', 'webLink': 'https://w'})
        self.assertEqual([c['method'] for c in self.calls], ['POST', 'PATCH'])
        self.assertEqual(self.calls[1]['body'], {'body': {'contentType': 'HTML', 'content': '<p>Hi</p>'}})

    def test_update_draft_refused_when_not_a_draft_and_no_patch_sent(self):
        self.state['isDraft'] = False
        g = self.make('d1')
        with self.assertRaises(ValueError):
            tools.update_draft(g, 'd1', '<p>x</p>')
        self.assertEqual(self.patches(), [])

    def test_update_draft_patches_body_when_it_is_a_draft(self):
        g = self.make('d1')
        tools.update_draft(g, 'd1', '<p>new</p>')
        self.assertEqual(self.patches()[0]['body']['body']['content'], '<p>new</p>')

    def test_body_over_200kb_refused_before_any_call(self):
        g = self.make()
        big = 'x' * 200_001
        with self.assertRaises(ValueError):
            tools.create_reply_draft(g, 'm1', big)
        with self.assertRaises(ValueError):
            tools.update_draft(g, 'm1', big)
        self.assertEqual(self.calls, [])

    def test_write_tools_are_flagged_write_and_have_no_category_parameter(self):
        g = self.make()
        t = tools.build_tools(g, {})
        for name in ('brief_set_category', 'brief_clear_category', 'brief_create_reply_draft', 'brief_update_draft'):
            self.assertTrue(t[name]['write'], name)
        self.assertNotIn('category', t['brief_set_category']['schema']['properties'])
        self.assertEqual(t['brief_set_category']['schema']['required'], ['messageId'])

    def test_tool_fn_runs_through_build_tools(self):
        g = self.make()
        out = tools.build_tools(g, {})['brief_set_category']['fn']({'messageId': 'm1'})
        self.assertTrue(out['changed'])


if __name__ == '__main__':
    unittest.main()
