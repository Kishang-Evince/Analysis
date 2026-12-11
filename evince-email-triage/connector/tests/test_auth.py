import os
import stat
import sys
import tempfile
import unittest
from urllib.parse import parse_qs

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import fake_graph  # noqa: E402
from board_graph_mcp import auth, store  # noqa: E402

CFG = {'tenantId': 'tid', 'clientId': 'cid'}


class Auth(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.environ.get('BOARD_HOME')
        os.environ['BOARD_HOME'] = self.tmp.name
        self.sent = []

    def tearDown(self):
        if self.old is None:
            os.environ.pop('BOARD_HOME', None)
        else:
            os.environ['BOARD_HOME'] = self.old
        self.tmp.cleanup()

    def post(self, *replies):
        queue = list(replies)

        def fn(url, form):
            self.sent.append((url, form))
            return queue.pop(0)
        return fn

    def test_start_returns_code_and_url(self):
        post = self.post((200, {'user_code': 'ABCD', 'verification_uri': 'https://microsoft.com/devicelogin',
                                'device_code': 'dc', 'interval': 5, 'expires_in': 900, 'message': 'm'}))
        r = auth.start_device_flow(CFG, post)
        self.assertEqual(r['user_code'], 'ABCD')
        self.assertEqual(r['verification_uri'], 'https://microsoft.com/devicelogin')
        url, form = self.sent[0]
        self.assertTrue(url.endswith('/tid/oauth2/v2.0/devicecode'))
        self.assertEqual(form['client_id'], 'cid')
        self.assertIn('Mail.ReadWrite', form['scope'])
        self.assertIn('offline_access', form['scope'])
        self.assertNotIn('Mail.Send', form['scope'])

    def test_send_scope_added_only_when_allowsend(self):
        post = self.post((200, {'user_code': 'A', 'verification_uri': 'u', 'device_code': 'd', 'interval': 5, 'expires_in': 9}))
        auth.start_device_flow(dict(CFG, allowSend=True), post)
        self.assertIn('Mail.Send', self.sent[0][1]['scope'])

    def test_poll_pending_returns_none(self):
        self.assertIsNone(auth.poll_device_flow(CFG, 'dc', self.post((400, {'error': 'authorization_pending'}))))

    def test_poll_success_saves_private_token_file_and_returns_no_token(self):
        post = self.post((200, {'access_token': 'AT', 'refresh_token': 'RT', 'expires_in': 3600}))
        r = auth.poll_device_flow(CFG, 'dc', post, now=lambda: 1000)
        self.assertEqual(r, {'signedIn': True})
        tok = store.load('graph-token.json', None)
        self.assertEqual((tok['access_token'], tok['refresh_token'], tok['expires_at']), ('AT', 'RT', 4600))
        mode = stat.S_IMODE(os.stat(os.path.join(store.home(), 'graph-token.json')).st_mode)
        self.assertEqual(mode, 0o600)

    def test_poll_hard_error_raises_signinneeded(self):
        with self.assertRaises(auth.SignInNeeded):
            auth.poll_device_flow(CFG, 'dc', self.post((400, {'error': 'expired_token', 'error_description': 'gone'})))

    def test_access_token_uses_cached_token_when_fresh(self):
        store.save('graph-token.json', {'access_token': 'AT', 'refresh_token': 'RT', 'expires_at': 5000}, private=True)
        self.assertEqual(auth.access_token(CFG, post=self.post(), now=lambda: 1000), 'AT')
        self.assertEqual(self.sent, [])

    def test_access_token_refreshes_when_near_expiry(self):
        store.save('graph-token.json', {'access_token': 'old', 'refresh_token': 'RT', 'expires_at': 1050}, private=True)
        post = self.post((200, {'access_token': 'new', 'expires_in': 3600}))
        self.assertEqual(auth.access_token(CFG, post=post, now=lambda: 1000), 'new')
        self.assertEqual(self.sent[0][1]['grant_type'], 'refresh_token')
        tok = store.load('graph-token.json', None)
        self.assertEqual((tok['access_token'], tok['refresh_token'], tok['expires_at']), ('new', 'RT', 4600))

    def test_revoked_refresh_token_raises_signinneeded_without_token_text(self):
        store.save('graph-token.json', {'access_token': 'old', 'refresh_token': 'RT-SECRET', 'expires_at': 0}, private=True)
        with self.assertRaises(auth.SignInNeeded) as cm:
            auth.access_token(CFG, post=self.post((400, {'error': 'invalid_grant'})), now=lambda: 1000)
        self.assertNotIn('RT-SECRET', str(cm.exception))
        self.assertIn('brief_sign_in', str(cm.exception))

    def test_no_token_file_raises_signinneeded(self):
        with self.assertRaises(auth.SignInNeeded) as cm:
            auth.access_token(CFG, post=self.post(), now=lambda: 1)
        self.assertIn('brief_sign_in', str(cm.exception))

    def test_missing_config_raises_with_setup_hint(self):
        with self.assertRaises(auth.SetupNeeded) as cm:
            auth.start_device_flow({}, self.post())
        self.assertIn('graph-config.json', str(cm.exception))

    def test_default_post_form_encodes_against_local_server(self):
        srv, base, calls = fake_graph.start({('POST', '/tid/oauth2/v2.0/devicecode'):
                                             (200, {'user_code': 'X', 'verification_uri': 'u', 'device_code': 'd',
                                                    'interval': 5, 'expires_in': 9})})
        try:
            r = auth.start_device_flow(dict(CFG, authority=base))
        finally:
            srv.shutdown()
        self.assertEqual(r['user_code'], 'X')
        sent = parse_qs(calls[0]['body'])
        self.assertEqual(sent['client_id'], ['cid'])


if __name__ == '__main__':
    unittest.main()
