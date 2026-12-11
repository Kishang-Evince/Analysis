import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from board_graph_mcp import server  # noqa: E402


def tool(fn, write=False):
    return {'description': 'Does a thing.', 'schema': {'type': 'object', 'properties': {}}, 'write': write, 'fn': fn}


def call(name, args=None, mid=1):
    return {'jsonrpc': '2.0', 'id': mid, 'method': 'tools/call', 'params': {'name': name, 'arguments': args or {}}}


class Handle(unittest.TestCase):
    def test_initialize_returns_server_info_and_tools_capability(self):
        r = server.handle({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}}, {})
        self.assertEqual(r['id'], 1)
        self.assertEqual(r['result']['serverInfo']['name'], 'board-graph')
        self.assertIn('tools', r['result']['capabilities'])
        self.assertEqual(r['result']['protocolVersion'], '2024-11-05')

    def test_tools_list_names_and_marks_write_tools(self):
        tools = {'read_it': tool(lambda a: {}), 'change_it': tool(lambda a: {}, write=True)}
        r = server.handle({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'}, tools)
        by = {t['name']: t for t in r['result']['tools']}
        self.assertEqual(set(by), {'read_it', 'change_it'})
        self.assertNotIn('Changes your mailbox.', by['read_it']['description'])
        self.assertIn('Changes your mailbox.', by['change_it']['description'])
        self.assertEqual(by['read_it']['inputSchema']['type'], 'object')

    def test_tools_call_returns_text_content_of_json_result(self):
        r = server.handle(call('t', {'x': 2}), {'t': tool(lambda a: {'double': a['x'] * 2})})
        self.assertFalse(r['result']['isError'])
        c = r['result']['content'][0]
        self.assertEqual(c['type'], 'text')
        self.assertEqual(json.loads(c['text']), {'double': 4})

    def test_unknown_tool_returns_error_result(self):
        r = server.handle(call('nope'), {})
        self.assertTrue(r['result']['isError'])
        self.assertIn('nope', r['result']['content'][0]['text'])

    def test_tool_exception_becomes_is_error_without_crashing(self):
        def boom(a):
            raise ValueError('bad input')
        r = server.handle(call('t'), {'t': tool(boom)})
        self.assertTrue(r['result']['isError'])
        self.assertIn('bad input', r['result']['content'][0]['text'])
        self.assertNotIn('Traceback', r['result']['content'][0]['text'])

    def test_notification_gets_no_reply(self):
        self.assertIsNone(server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {}))

    def test_unknown_method_gets_method_not_found(self):
        r = server.handle({'jsonrpc': '2.0', 'id': 9, 'method': 'resources/list'}, {})
        self.assertEqual(r['error']['code'], -32601)


class Run(unittest.TestCase):
    def go(self, text, tools=None):
        out = io.StringIO()
        server.run(io.StringIO(text), out, tools or {})
        return [json.loads(x) for x in out.getvalue().splitlines()]

    def test_malformed_line_gets_parse_error_and_loop_continues(self):
        ping = json.dumps({'jsonrpc': '2.0', 'id': 5, 'method': 'ping'})
        replies = self.go('{not json\n' + ping + '\n')
        self.assertEqual(replies[0]['error']['code'], -32700)
        self.assertIsNone(replies[0]['id'])
        self.assertEqual(replies[1]['id'], 5)
        self.assertIn('result', replies[1])

    def test_line_over_1mb_is_rejected_and_loop_continues(self):
        ping = json.dumps({'jsonrpc': '2.0', 'id': 6, 'method': 'ping'})
        replies = self.go('x' * 1_100_000 + '\n' + ping + '\n')
        self.assertEqual(replies[0]['error']['code'], -32600)
        self.assertEqual(replies[1]['id'], 6)


if __name__ == '__main__':
    unittest.main()
