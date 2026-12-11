import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'resolve.py')
IGN = 'Brief: Ignored'


def msg(mid, cid, when, subject='S', sender='a@x.com', cats=None, sent=False):
    m = {'id': mid, 'conversationId': cid, 'subject': subject, 'from': {'emailAddress': {'address': sender}}, 'categories': cats or []}
    m['sentDateTime' if sent else 'receivedDateTime'] = when
    return m


def run(board, mail, args):
    d = tempfile.mkdtemp()
    bp = os.path.join(d, 'board.json')
    with open(bp, 'w', encoding='utf-8') as f:
        json.dump(board, f)
    os.makedirs(os.path.join(d, 'tool_output', 'OUTLOOK_LIST_MESSAGES_1'))
    with open(os.path.join(d, 'tool_output', 'OUTLOOK_LIST_MESSAGES_1', 'OUTLOOK_LIST_MESSAGES_1.json'), 'w', encoding='utf-8') as f:
        json.dump([{'content': [{'type': 'text', 'text': {'data': {'value': mail}}}]}], f)
    env = dict(os.environ, RESOLVE_BOARD=bp, RESOLVE_MAIL_GLOB=os.path.join(d, 'tool_output', 'OUTLOOK_LIST_MESSAGES_*', 'OUTLOOK_LIST_MESSAGES_*.json'))
    proc = subprocess.run([sys.executable, '-I', SCRIPT, *args], capture_output=True, text=True, env=env)
    return proc, (json.loads(proc.stdout) if proc.returncode == 0 else None)


BOARD = dict(mode='morning', asOf='Oct 1, 2026',
             must=[dict(subject='Board slides', cid='C1'), dict(subject='Hotfix', cid='C2')],
             waitingYou=[dict(subject='No cid here', person='A')], waiting=[dict(subject='Quote', cid='W1')], review=[])


class Resolve(unittest.TestCase):
    def test_key_message_is_the_newest_of_the_conversation_numbered_like_the_board(self):
        mail = [msg('m1', 'C1', '2026-10-01T08:00:00Z', 'Board slides'), msg('m2', 'C1', '2026-10-01T09:00:00Z', 'Board slides', cats=['Blue']),
                msg('m3', 'C2', '2026-10-01T07:00:00Z', 'Hotfix'), msg('w1', 'W1', '2026-09-30T07:00:00Z', 'Quote', sent=True)]
        proc, out = run(BOARD, mail, ['1,2,4'])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        by = {i['n']: i for i in out['items']}
        self.assertEqual(by[1]['messages'], [{'id': 'm2', 'categories': ['Blue']}])
        self.assertEqual(by[2]['messages'], [{'id': 'm3', 'categories': []}])
        self.assertEqual(by[4]['messages'], [{'id': 'w1', 'categories': []}])

    def test_already_ignored_is_flagged_and_not_listed(self):
        proc, out = run(BOARD, [msg('m1', 'C1', '2026-10-01T08:00:00Z', cats=[IGN])], ['1'])
        self.assertTrue(out['items'][0]['already'])
        self.assertEqual(out['items'][0]['messages'], [])

    def test_unmarked_twin_of_the_same_ask_is_included(self):
        mail = [msg('m1', 'C1', '2026-10-01T08:00:00Z', subject='Board slides'), msg('t1', 'CX', '2026-10-01T09:30:00Z', subject='Board slides')]
        _, out = run(BOARD, mail, ['1'])
        self.assertEqual(sorted(m['id'] for m in out['items'][0]['messages']), ['m1', 't1'])

    def test_card_without_cid_is_found_by_subject_and_unknown_numbers_are_reported(self):
        mail = [msg('n1', 'CN', '2026-10-01T08:00:00Z', subject='Re: No cid here')]
        _, out = run(BOARD, mail, ['3,9'])
        by = {i['n']: i for i in out['items']}
        self.assertEqual(by[3]['messages'], [{'id': 'n1', 'categories': []}])
        self.assertFalse(by[9]['found'])

    def test_conversation_missing_from_saved_mail_is_not_found(self):
        _, out = run(BOARD, [], ['1'])
        self.assertFalse(out['items'][0]['found'])

    def test_bad_argument_exits_2(self):
        proc, _ = run(BOARD, [], ['x'])
        self.assertEqual(proc.returncode, 2)


class ResolveUndo(unittest.TestCase):
    def board(self):
        b = dict(BOARD)
        b['ignored'] = [dict(n=1, subject='Board slides', cards=[dict(section='must', index=0, card=dict(subject='Board slides', cid='C1'))]),
                        dict(n=2, subject='Hotfix', cards=[dict(section='must', index=1, card=dict(subject='Hotfix', cid='C2'))])]
        return b

    def test_undo_returns_the_key_message_with_the_ignore_category_taken_out(self):
        mail = [msg('m1', 'C1', '2026-10-01T08:00:00Z', 'Board slides', cats=['Blue', IGN]), msg('m3', 'C2', '2026-10-01T07:00:00Z', 'Hotfix')]
        proc, out = run(self.board(), mail, ['--undo', '1,2'])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        by = {i['n']: i for i in out['items']}
        self.assertEqual(by[1]['messages'], [{'id': 'm1', 'categories': ['Blue']}])
        self.assertEqual(by[2]['messages'], [{'id': 'm3', 'categories': []}])
        self.assertTrue(by[1]['found'] and by[2]['found'])

    def test_undo_of_an_unknown_row_is_not_found(self):
        _, out = run(self.board(), [], ['--undo', '5'])
        self.assertFalse(out['items'][0]['found'])


if __name__ == '__main__':
    unittest.main()


COMMIT_BOARD = dict(BOARD, commitments=dict(
    mine=[dict(who='Dan Lee', what='Ship the deck', status='Completed', cid='K0'), dict(who='Dan Lee', what='Send the plan', status='Open', cid='K1')],
    others=[dict(who='Ravi Rao', what='Approve the budget', status='Open', cid='K2')]))


class ResolveCommitments(unittest.TestCase):
    """Open commitment rows are numbered after the four cards, mine first, a completed row has no number (the board script does the same)."""

    def test_a_commitment_resolves_to_the_newest_message_of_its_conversation(self):
        mail = [msg('k1a', 'K1', '2026-10-01T08:00:00Z', 'Plan'), msg('k1b', 'K1', '2026-10-01T10:00:00Z', 'Re: Plan', sent=True),
                msg('k2', 'K2', '2026-10-01T09:00:00Z', 'Budget')]
        proc, out = run(COMMIT_BOARD, mail, ['5,6'])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        by = {i['n']: i for i in out['items']}
        self.assertEqual(by[5]['subject'], 'Send the plan')
        self.assertEqual([m['id'] for m in by[5]['messages']], ['k1b'])
        self.assertEqual([m['id'] for m in by[6]['messages']], ['k2'])

    def test_card_numbers_do_not_move_when_commitments_exist(self):
        mail = [msg('m1', 'C1', '2026-10-01T08:00:00Z', 'Board slides')]
        _, out = run(COMMIT_BOARD, mail, ['1'])
        self.assertEqual(out['items'][0]['messages'], [{'id': 'm1', 'categories': []}])

    def test_a_number_past_the_last_commitment_is_not_found(self):
        _, out = run(COMMIT_BOARD, [], ['7'])
        self.assertFalse(out['items'][0]['found'])
