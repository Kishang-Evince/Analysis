import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_board_server import Server, four_card_board  # noqa: E402

DRAFT_LIMIT = 32 * 1024


class Drafts(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.TemporaryDirectory()
        self.old = os.environ.get('BOARD_DATA')
        os.environ['BOARD_DATA'] = os.path.join(self.data_dir.name, 'data.json')
        self.s = Server(four_card_board())

    def tearDown(self):
        self.s.srv.shutdown()
        self.s.srv.server_close()
        self.data_dir.cleanup()
        if self.old is None:
            os.environ.pop('BOARD_DATA', None)
        else:
            os.environ['BOARD_DATA'] = self.old

    def saved(self):
        with open(os.environ['BOARD_DATA'], encoding='utf-8') as f:
            return json.load(f)

    def test_save_draft_writes_the_data_file(self):
        status, body = self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 'Re: Audit evidence', 'bodyHtml': '<p>Here.</p>'})
        self.assertEqual(status, 200, body)
        drafts = self.saved()['drafts']
        self.assertEqual([d['messageId'] for d in drafts], ['m1'])
        self.assertEqual(drafts[0]['bodyHtml'], '<p>Here.</p>')
        self.assertTrue(drafts[0]['revised'])

    def test_saving_the_same_message_again_replaces_the_draft(self):
        self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 'Re: x', 'bodyHtml': '<p>one</p>'})
        self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 'Re: x', 'bodyHtml': '<p>two</p>'})
        self.assertEqual([d['bodyHtml'] for d in self.saved()['drafts']], ['<p>two</p>'])

    def test_delete_draft_removes_it(self):
        self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 'Re: x', 'bodyHtml': '<p>one</p>'})
        status, _ = self.s.req('POST', '/draft/delete', {'messageId': 'm1'})
        self.assertEqual(status, 200)
        self.assertEqual(self.saved()['drafts'], [])

    def test_draft_without_token_is_403(self):
        status, _ = self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 's', 'bodyHtml': 'b'}, token=False)
        self.assertEqual(status, 403)

    def test_draft_needs_message_id_subject_and_body(self):
        self.assertEqual(self.s.req('POST', '/draft', {'subject': 's', 'bodyHtml': 'b'})[0], 400)
        self.assertEqual(self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 's'})[0], 400)
        self.assertEqual(self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 's', 'bodyHtml': '  '})[0], 400)

    def test_draft_body_over_the_limit_is_413(self):
        status, _ = self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 's', 'bodyHtml': 'x' * (DRAFT_LIMIT + 1)})
        self.assertEqual(status, 413)

    def test_saved_draft_shows_on_the_page(self):
        self.s.req('POST', '/draft', {'messageId': 'm1', 'subject': 'Re: Audit evidence', 'bodyHtml': '<p>x</p>'})
        status, body = self.s.req('GET', '/')
        self.assertEqual(status, 200)
        self.assertIn('Re: Audit evidence', body.decode('utf-8'))


if __name__ == '__main__':
    unittest.main()
