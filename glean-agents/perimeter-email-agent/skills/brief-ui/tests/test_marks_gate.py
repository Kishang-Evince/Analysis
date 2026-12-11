import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
RENDER = os.path.join(SCRIPTS, 'render.py')
sys.path.insert(0, SCRIPTS)
import render as rd  # noqa: E402

IGN = 'Brief: Ignored'
NEW_REPLY = 'New reply since ignored.'


def card(**over):
    base = dict(person='Carol', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High', ownership='Direct',
                messages='1', why='Direct ask.', due='Oct 16, 2026, passed')
    base.update(over)
    return base


def board(**over):
    base = dict(asOf='Oct 23, 2026', must=[card()], waitingYou=[], waiting=[], review=[],
                commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]), notes=[], summary='ok',
                ignored=[], hidden=0)
    base.update(over)
    return base


def msg(cid, when, cats, mid=None, **extra):
    m = {'id': mid or f'{cid}-{when}', 'conversationId': cid, 'receivedDateTime': when, 'categories': cats, 'subject': 'S'}
    m.update(extra)
    return m


def mail_file(directory, name, messages):
    with open(os.path.join(directory, name), 'w', encoding='utf-8') as f:
        json.dump([{'content': [{'type': 'text', 'text': {'successfull': True, 'data': {'value': messages}}}]}], f)


def run(data, *extra, mode='chat', gate=None, mail=None):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    if mail:
        mail_file(d, 'OUTLOOK_LIST_MESSAGES_a.json', mail)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'OUTLOOK_LIST_MESSAGES_*.json'),
               BOARD_WIDGET_GATE=gate or os.path.join(d, 'no_gate.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', mode, *extra], capture_output=True, text=True, env=env)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    with open(src, encoding='utf-8') as fh:
        after = json.load(fh)
    return proc, html, after, d


class Gate(unittest.TestCase):
    def gate_file(self, body):
        path = os.path.join(tempfile.mkdtemp(), 'gate.py')
        with open(path, 'w') as f:
            f.write(body)
        return path

    def test_refuses_to_draw_when_gate_fails(self):
        gate = self.gate_file("import os, sys\nprint('missing 1 of 2 rows ' + os.environ['BOARD_GATE_BOARD'])\nsys.exit(1)\n")
        proc, html, _, _ = run(board(must=[card(cid='C1')]), gate=gate)
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn('missing 1 of 2 rows', proc.stdout)
        self.assertIn('board was not drawn', proc.stdout)
        self.assertIsNone(html)

    def test_draws_when_gate_passes(self):
        gate = self.gate_file("print('ok 2 of 2 rows accounted')\n")
        proc, html, _, _ = run(board(), gate=gate)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIsNotNone(html)

    def test_ignore_does_not_run_gate(self):
        gate = self.gate_file("import sys\nprint('missing')\nsys.exit(1)\n")
        proc, _, after, _ = run(board(), '--ignore', '1', gate=gate)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(after['hidden'], 1)

    def test_email_mode_never_runs_gate(self):
        gate = self.gate_file("import sys\nprint('missing')\nsys.exit(1)\n")
        proc, html, _, _ = run(board(), mode='email', gate=gate)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIsNotNone(html)


class Marks(unittest.TestCase):
    def test_older_marked_newest_unmarked_adds_label_once(self):
        mail = [msg('C1', '2026-11-04T13:48:12Z', [IGN]), msg('C1', '2026-11-04T13:49:08Z', [])]
        data, labeled, dropped = rd.apply_marks(board(must=[card(cid='C1', why='Still open.')]), mail)
        self.assertEqual((labeled, dropped), (1, 0))
        self.assertEqual(data['must'][0]['why'], 'Still open. ' + NEW_REPLY)
        data2, labeled2, _ = rd.apply_marks(data, mail)
        self.assertEqual(labeled2, 0)
        self.assertEqual(data2['must'][0]['why'].count(NEW_REPLY), 1)

    def test_newest_marked_drops_card_and_counts_hidden(self):
        mail = [msg('C1', '2026-11-04T13:48:12Z', []), msg('C1', '2026-11-04T13:49:08Z', [IGN, 'Blue category'])]
        data, labeled, dropped = rd.apply_marks(board(must=[card(cid='C1', subject='Gone'), card(cid='C2', subject='Stays')], hidden=1), mail)
        self.assertEqual(dropped, 1)
        self.assertEqual(data['hidden'], 2)
        self.assertEqual([c['subject'] for c in data['must']], ['Stays'])

    def test_only_exact_category_counts(self):
        mail = [msg('C1', '2026-11-04T13:48:12Z', ['brief: ignored', 'Brief: Ignored later']), msg('C1', '2026-11-04T13:49:08Z', [])]
        _, labeled, dropped = rd.apply_marks(board(must=[card(cid='C1')]), mail)
        self.assertEqual((labeled, dropped), (0, 0))

    def test_card_without_cid_matched_by_subject_ignoring_re_prefix(self):
        mail = [msg('C1', '2026-11-04T13:48:12Z', [IGN], subject='Board deck inputs'),
                msg('C1', '2026-11-04T13:49:08Z', [], subject='Re: Board deck inputs')]
        _, labeled, _ = rd.apply_marks(board(must=[card(subject='Board deck inputs')]), mail)
        self.assertEqual(labeled, 1)

    def test_cli_rewrites_board_with_label(self):
        mail = [msg('C1', '2026-11-04T13:48:12Z', [IGN]), msg('C1', '2026-11-04T13:49:08Z', [])]
        proc, html, after, _ = run(board(must=[card(cid='C1', why='Still open.')]), mail=mail)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['labeled'], 1)
        self.assertIn(NEW_REPLY, html)
        self.assertEqual(after['must'][0]['why'], 'Still open. ' + NEW_REPLY)


class LinkBackfill(unittest.TestCase):
    """The model sometimes leaves link out of a card. The saved mail has the webLink, so the script fills it in by conversation id."""

    def test_a_card_without_a_link_gets_the_newest_message_weblink_in_chat_and_in_the_saved_board(self):
        mail = [msg('C1', '2026-10-20T08:00:00Z', [], webLink='https://outlook.office.com/old'),
                msg('C1', '2026-10-22T08:00:00Z', [], webLink='https://outlook.office.com/new')]
        proc, html, after, _ = run(board(must=[card(cid='C1')]), mail=mail)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('href="https://outlook.office.com/new"', html)
        self.assertEqual(after['must'][0]['link'], 'https://outlook.office.com/new')

    def test_a_link_the_model_wrote_is_never_replaced(self):
        mail = [msg('C1', '2026-10-22T08:00:00Z', [], webLink='https://outlook.office.com/saved')]
        _, html, after, _ = run(board(must=[card(cid='C1', link='https://outlook.office.com/mine')]), mail=mail)
        self.assertIn('href="https://outlook.office.com/mine"', html)
        self.assertNotIn('outlook.office.com/saved', html)
        self.assertEqual(after['must'][0]['link'], 'https://outlook.office.com/mine')

    def test_a_non_https_weblink_is_not_used_and_a_card_with_no_mail_stays_without_a_link(self):
        mail = [msg('C1', '2026-10-22T08:00:00Z', [], webLink='http://insecure.example/x')]
        _, html, after, _ = run(board(must=[card(cid='C1'), card(cid='C9', subject='Other')]), mail=mail)
        self.assertNotIn('Open in Outlook', html)
        self.assertNotIn('link', after['must'][0])
        self.assertNotIn('link', after['must'][1])


class HeaderExtras(unittest.TestCase):
    def test_email_never_shows_highlights(self):
        _, html, _, _ = run(board(highlights='Three things matter today'), mode='email')
        self.assertNotIn('Three things matter today', html)
        self.assertNotIn('Highlights', html)

    def test_chat_shows_vip_line_and_open_email_link_but_no_highlights(self):
        _, html, _, _ = run(board(highlights='Three things matter today', vipLine='VIPs: Dana',
                                  must=[card(link='https://outlook.office.com/mail/x')]))
        self.assertIn('VIPs: Dana', html)
        self.assertNotIn('Three things matter today', html)
        self.assertIn('href="https://outlook.office.com/mail/x"', html)
        self.assertIn('rel="noopener noreferrer"', html)

    def test_non_https_link_is_dropped(self):
        _, html, _, _ = run(board(must=[card(link='javascript:alert(1)')]))
        self.assertNotIn('javascript:', html)

    def test_hostile_subject_cannot_break_out_of_the_button(self):
        _, html, _, _ = run(board(must=[card(subject='x" onclick="evil()')]))
        self.assertNotIn('onclick="evil()"', html)


if __name__ == '__main__':
    unittest.main()


class CommitmentMarks(unittest.TestCase):
    """A commitment row whose conversation has the ignore category on its newest message is dropped, like a card."""

    def with_rows(self):
        return board(commitments=dict(
            mine=[dict(who='Dan Lee', what='Send the plan', due='Oct 25', status='Open', cid='K1'),
                  dict(who='Eve Fox', what='Ship the deck', due='Oct 26', status='Open', cid='K2')], others=[]))

    def test_newest_marked_drops_the_commitment_and_counts_hidden(self):
        mail = [msg('K1', '2026-10-20T08:00:00Z', [IGN]), msg('K2', '2026-10-20T09:00:00Z', [])]
        _, html, after, _ = run(self.with_rows(), mail=mail)
        self.assertEqual([r['what'] for r in after['commitments']['mine']], ['Ship the deck'])
        self.assertEqual(after['hidden'], 1)
        self.assertNotIn('Send the plan', html)

    def test_a_commitment_with_an_older_marked_message_stays(self):
        mail = [msg('K1', '2026-10-20T08:00:00Z', [IGN]), msg('K1', '2026-10-21T08:00:00Z', [])]
        _, _, after, _ = run(self.with_rows(), mail=mail)
        self.assertEqual(len(after['commitments']['mine']), 2)
        self.assertEqual(after['hidden'], 0)

    def test_a_commitment_without_cid_is_never_dropped(self):
        b = self.with_rows()
        del b['commitments']['mine'][0]['cid']
        _, _, after, _ = run(b, mail=[msg('K1', '2026-10-20T08:00:00Z', [IGN])])
        self.assertEqual(len(after['commitments']['mine']), 2)
