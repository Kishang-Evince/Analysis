import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
sys.path.insert(0, HERE)

import board_server as bs  # noqa: E402
import render as rd  # noqa: E402
from test_phases_design import board  # noqa: E402

TOKEN = 'tok-123'


def four_card_board():
    b = board()
    b['review'] = [dict(person='Yusuf Demir', subject='Pricing FAQ', ask='Check the refund wording.', action='Review', confidence='Low',
                        ownership='Shared', messages=1, why='On Cc only.', due='No due date', original='o', latest='l',
                        link='https://outlook.office.com/r', cid='r1')]
    return b


class Server:
    def __init__(self, data=None):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, 'board.json')
        self.data_path = os.path.join(self.dir.name, 'data.json')
        self.old_env = os.environ.get('BOARD_DATA')
        os.environ['BOARD_DATA'] = self.data_path
        if data is not None:
            self.write(data)
        self.srv = bs.make_server(self.dir.name, TOKEN)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.srv.server_address[1]

    def write(self, data):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(data, f)

    def read(self):
        with open(self.path, encoding='utf-8') as f:
            return json.load(f)

    def local(self):
        if not os.path.exists(self.data_path):
            return {'ignored': [], 'drafts': []}
        with open(self.data_path, encoding='utf-8') as f:
            return json.load(f)

    def req(self, method, path, body=None, headers=None, token=True):
        h = {'X-Board-Token': TOKEN} if token else {}
        h.update(headers or {})
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        payload = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
        if payload is not None:
            h.setdefault('Content-Type', 'application/json')
        conn.request(method, path, payload, h)
        r = conn.getresponse()
        data = r.read()
        conn.close()
        return r.status, data

    def rev(self):
        status, data = self.req('GET', '/state')
        assert status == 200, (status, data)
        return json.loads(data)['rev']

    def close(self):
        try:
            self.srv.shutdown()
        except Exception:
            pass
        self.srv.server_close()
        self.dir.cleanup()
        if self.old_env is None:
            os.environ.pop('BOARD_DATA', None)
        else:
            os.environ['BOARD_DATA'] = self.old_env


class BoardServer(unittest.TestCase):
    def setUp(self):
        self.s = Server(four_card_board())
        self.addCleanup(self.s.close)

    def test_get_root_returns_board_page(self):
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 200)
        self.assertIn('Daily brief', data.decode())

    def test_served_page_is_interactive_and_carries_the_current_rev(self):
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        page = data.decode()
        self.assertEqual(page.count('class="pick"'), 4)
        self.assertIn(json.dumps(self.s.rev()), page)
        self.assertIn(json.dumps(TOKEN), page)

    def test_negative_content_length_is_400_and_does_not_hang(self):
        status, _ = self.s.req('POST', '/ignore', None, headers={'Content-Length': '-1'})
        self.assertEqual(status, 400)

    def test_data_file_that_is_not_json_gives_a_json_500_not_an_empty_reply(self):
        with open(self.s.data_path, 'w', encoding='utf-8') as f:
            f.write('{not json')
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 500)
        self.assertFalse(json.loads(data)['ok'])

    def test_a_card_that_is_not_an_object_gives_a_json_500(self):
        b = self.s.read()
        b['must'][0] = 'oops'
        self.s.write(b)
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 500)
        self.assertIn('error', json.loads(data))

    def test_get_root_without_token_is_403(self):
        status, _ = self.s.req('GET', '/', token=False)
        self.assertEqual(status, 403)

    def test_ignore_saves_the_card_id_to_the_data_file_and_leaves_board_json(self):
        before = self.s.read()
        status, data = self.s.req('POST', '/ignore', {'numbers': [2], 'rev': self.s.rev()})
        self.assertEqual(status, 200, data)
        self.assertEqual(self.s.read(), before)
        ignored = self.s.local()['ignored']
        self.assertEqual([(e['cid'], e['subject']) for e in ignored], [('c2', 'PO 4471')])
        self.assertEqual(json.loads(data)['rev'], self.s.rev())

    def test_ignored_card_is_hidden_on_the_next_load(self):
        self.s.req('POST', '/ignore', {'numbers': [2], 'rev': self.s.rev()})
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 200)
        self.assertEqual(data.decode().count('class="pick"'), 3)

    def test_undo_removes_the_entry_from_the_data_file(self):
        self.s.req('POST', '/ignore', {'numbers': [2], 'rev': self.s.rev()})
        status, data = self.s.req('POST', '/undo', {'numbers': [1], 'rev': self.s.rev()})
        self.assertEqual(status, 200, data)
        self.assertEqual(self.s.local()['ignored'], [])

    def test_post_without_token_is_403(self):
        status, _ = self.s.req('POST', '/ignore', {'numbers': [1], 'rev': self.s.rev()}, token=False)
        self.assertEqual(status, 403)
        self.assertEqual(self.s.local()['ignored'], [])

    def test_wrong_host_header_is_403(self):
        status, _ = self.s.req('POST', '/ignore', {'numbers': [1], 'rev': 'x'}, headers={'Host': 'evil.example'})
        self.assertEqual(status, 403)

    def test_foreign_origin_is_403(self):
        status, _ = self.s.req('POST', '/ignore', {'numbers': [1], 'rev': self.s.rev()}, headers={'Origin': 'https://evil.example'})
        self.assertEqual(status, 403)

    def test_bad_numbers_are_400(self):
        rev = self.s.rev()
        for bad in ('a', [], [0], [1.5], [True], [99], ['1'], None):
            status, _ = self.s.req('POST', '/ignore', {'numbers': bad, 'rev': rev})
            self.assertEqual(status, 400, bad)
        self.assertEqual(self.s.local()['ignored'], [])

    def test_malformed_json_is_400(self):
        status, _ = self.s.req('POST', '/ignore', b'{not json')
        self.assertEqual(status, 400)

    def test_oversize_body_is_413(self):
        status, _ = self.s.req('POST', '/ignore', b'{"numbers": [1], "pad": "' + b'x' * 5000 + b'"}')
        self.assertEqual(status, 413)

    def test_stale_rev_is_409(self):
        status, _ = self.s.req('POST', '/ignore', {'numbers': [1], 'rev': 'deadbeef0000'})
        self.assertEqual(status, 409)
        self.assertEqual(self.s.local()['ignored'], [])

    def test_two_simultaneous_clicks_one_wins_one_gets_409(self):
        rev = self.s.rev()
        out = []

        def click(n):
            out.append(self.s.req('POST', '/ignore', {'numbers': [n], 'rev': rev})[0])
        ts = [threading.Thread(target=click, args=(n,)) for n in (1, 2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(sorted(out), [200, 409])
        self.assertEqual(len(self.s.local()['ignored']), 1)

    def test_chat_edit_is_seen_on_next_get(self):
        b = self.s.read()
        b['summary'] = 'Edited by a typed command.'
        self.s.write(b)
        status, data = self.s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertIn('Edited by a typed command.', data.decode())

    def test_state_lists_ignored_rows(self):
        self.s.req('POST', '/ignore', {'numbers': [2], 'rev': self.s.rev()})
        status, data = self.s.req('GET', '/state')
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(data)['ignored']), 1)

    def test_quit_stops_the_server(self):
        status, _ = self.s.req('POST', '/quit', {})
        self.assertEqual(status, 200)
        self.s.thread.join(timeout=3)
        self.assertFalse(self.s.thread.is_alive())


class BoardServerEdges(unittest.TestCase):
    def test_missing_board_is_404(self):
        s = Server(None)
        self.addCleanup(s.close)
        status, _ = s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 404)

    def test_invalid_board_json_is_500_with_a_message(self):
        s = Server(None)
        self.addCleanup(s.close)
        with open(s.path, 'w', encoding='utf-8') as f:
            f.write('{broken')
        status, data = s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 500)
        self.assertIn('board.json', data.decode())

    def test_refused_gate_board_is_422(self):
        b = four_card_board()
        b['gate'] = 'refused'
        s = Server(b)
        self.addCleanup(s.close)
        status, _ = s.req('GET', f'/?t={TOKEN}', token=False)
        self.assertEqual(status, 422)


class AtomicWrite(unittest.TestCase):
    def test_roundtrip_keeps_non_ascii_text(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'board.json')
            rd.write_json_atomic(path, {'who': 'Zoë Müller'})
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f), {'who': 'Zoë Müller'})
            self.assertEqual(os.listdir(d), ['board.json'])

    def test_failed_write_keeps_the_old_file_and_leaves_no_tmp(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'board.json')
            rd.write_json_atomic(path, {'ok': 1})
            with self.assertRaises(TypeError):
                rd.write_json_atomic(path, {'bad': object()})
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f), {'ok': 1})
            self.assertEqual(os.listdir(d), ['board.json'])

    def test_typed_ignore_leaves_no_tmp_file(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'board.json')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(four_card_board(), f)
            r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'scripts', 'render.py'), src, os.path.join(d, 'out.html'),
                                '--mode', 'chat', '--view-only', '--design', 'phases', '--ignore', '1'],
                               capture_output=True, text=True, env=dict(os.environ, TRIAGE_WORKDIR=d))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([x for x in os.listdir(d) if x.endswith('.tmp')], [])
            with open(src, encoding='utf-8') as f:
                self.assertEqual(len(json.load(f)['ignored']), 1)


class BoardServerCli(unittest.TestCase):
    SCRIPT = os.path.join(HERE, '..', 'scripts', 'board_server.py')

    def start(self, *extra):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        with open(os.path.join(d.name, 'board.json'), 'w', encoding='utf-8') as f:
            json.dump(four_card_board(), f)
        p = subprocess.Popen([sys.executable, self.SCRIPT, '--workdir', d.name, *extra], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.kill)
        timer = threading.Timer(10, p.kill)
        timer.start()
        self.addCleanup(timer.cancel)
        return p, json.loads(p.stdout.readline())

    def test_cli_prints_url_line_and_serves_then_quits(self):
        p, info = self.start('--idle', '60')
        self.assertEqual(set(info), {'url', 'port', 'pid'})
        self.assertTrue(info['url'].startswith(f'http://127.0.0.1:{info["port"]}/?t='))
        token = info['url'].split('?t=')[1]
        conn = http.client.HTTPConnection('127.0.0.1', info['port'], timeout=5)
        conn.request('GET', '/?t=' + token)
        self.assertEqual(conn.getresponse().status, 200)
        conn.close()
        conn = http.client.HTTPConnection('127.0.0.1', info['port'], timeout=5)
        conn.request('POST', '/quit', b'{}', {'X-Board-Token': token, 'Content-Type': 'application/json'})
        self.assertEqual(conn.getresponse().status, 200)
        conn.close()
        self.assertEqual(p.wait(timeout=5), 0)

    def test_cli_exits_after_idle_time(self):
        p, info = self.start('--idle', '1')
        self.assertEqual(p.wait(timeout=8), 0)


if __name__ == '__main__':
    unittest.main()
