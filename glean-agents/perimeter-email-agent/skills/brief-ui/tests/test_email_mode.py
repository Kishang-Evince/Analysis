import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(HERE, '..', 'scripts', 'render.py')


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High', ownership='Direct',
                messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed', original='O1', latest='L1')
    base.update(over)
    return base


def board(**over):
    base = dict(mode='end-of-day', asOf='Oct 23, 2026',
                must=[card(link='https://outlook.office.com/mail/a'), card(person='Al Vo', subject='Budget')],
                waitingYou=[], review=[card(person='Jo Kim', subject='Audit')],
                waiting=[dict(recipients='Bob Singh', subject='Quote', daysWaiting=9, asked='Send it.', sent='Oct 14', staleness='Overdue', followUp='Nudge.')],
                commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress', overdue=True)], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- open point one'], unsummarized=[]), notes=['A note.'], summary='ok')
    base.update(over)
    return base


def run_email(data):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'b.json'), os.path.join(d, 'b.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'email'], capture_output=True, text=True)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    return proc, html, (json.loads(proc.stdout) if proc.returncode == 0 else None)


class EmailPage(unittest.TestCase):
    def setUp(self):
        self.proc, self.html, self.summary = run_email(board())

    def test_email_safe(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        for bad in ('<script', '<iframe', '<form', '<button', '<input', 'onclick', 'GleanBridge'):
            self.assertNotIn(bad, self.html)
        for css in ('var(--', 'color-mix', 'display:grid', 'backdrop-filter'):
            self.assertNotIn(css, self.html)

    def test_title_is_the_brief_type(self):
        self.assertIn('>End-of-day <span', self.html)
        self.assertIn('>brief</span></h1>', self.html)
        self.assertIn('<title>Email Brief: End-of-day, Oct 23, 2026</title>', self.html)

    def test_kpi_tiles_are_static_and_correct(self):
        for label, value in (('Must do overdue', 2), ('Overdue sent asks', 1), ('Oldest overdue', 7), ('Longest wait', 9)):
            self.assertRegex(self.html, rf'{label}</span></td></tr><tr><td[^>]*>{value}')
        self.assertNotIn('href="#', self.html)

    def test_the_email_has_a_per_card_outlook_link_when_the_card_has_one(self):
        # only the first must-do card is given a link in board(); every other seeded card has none
        self.assertIn('href="https://outlook.office.com/mail/a"', self.html)
        self.assertEqual(self.html.count('Open in Outlook'), 1)

    def test_no_outlook_link_on_a_card_without_one(self):
        _, html, _ = run_email(board(must=[card(link='')]))
        self.assertNotIn('Open in Outlook', html)

    def test_live_board_button_and_no_ignore_controls(self):
        self.assertEqual(self.html.count('Open in Glean Agent'), 1)
        self.assertEqual(self.html.count('app.glean.com'), 1)
        for gone in ('>Ignore<', 'Select all', 'Select this section', 'Ignored this session', 'type="checkbox"'):
            self.assertNotIn(gone, self.html)

    def test_detail_fields_are_always_shown(self):
        for label in ('Action', 'Confidence', 'Ownership', 'Messages', 'Updates', 'Why', 'Due'):
            self.assertIn(label, self.html)
        self.assertIn('Original: O1 · Latest: L1', self.html)
        self.assertIn('Follow-up', self.html)

    def test_sections_commitments_meeting_notes(self):
        for t in ('Must do today', 'Waiting on others', 'Review quickly', 'Commitments', 'Meeting prep', 'Ship the deck', 'Weekly sync', 'A note.'):
            self.assertIn(t, self.html)
        self.assertIn('<li style="margin:0 0 3px 0">open point one</li>', self.html)
        self.assertNotIn('**', self.html)
        self.assertNotIn('Waiting on your response', self.html)

    def test_summary_counts(self):
        self.assertEqual(self.summary['cards'], 4)
        self.assertEqual(self.summary['sections'], {'must': 2, 'waitingYou': 0, 'waiting': 1, 'review': 1})
        self.assertEqual((self.summary['commitment_rows'], self.summary['meeting_cards']), (1, 1))
        self.assertEqual(self.summary['kpis'][0], {'label': 'Must do overdue', 'value': 2})


class LeftOut(unittest.TestCase):
    def test_the_left_out_list_is_shown_with_subjects_reasons_and_outlook_links(self):
        proc, html, summary = run_email(board(must=[card(link='')], review=[], waiting=[],
          excluded=[{'subject': 'Newsletter', 'from': 'news@x.com', 'code': 'INFO', 'reason': 'newsletter with no ask', 'link': 'https://o.example/news'},
          {'subject': 'Old ask', 'from': 'a@x.com', 'code': 'IGNORED', 'reason': 'Ignored earlier', 'link': ''}]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for need in ('Left out of this brief', 'Newsletter', 'news@x.com', 'No ask', 'newsletter with no ask', 'Old ask', 'Ignored'):
            self.assertIn(need, html)
        self.assertIn('href="https://o.example/news"', html)
        # the excluded list links the subject only, it never gets the per-card Open in Outlook button
        self.assertEqual(html.count('Open in Outlook'), 0)
        self.assertEqual(summary['excluded'], 2)

    def test_no_list_when_nothing_was_left_out(self):
        self.assertNotIn('Left out of this brief', run_email(board())[1])


class Variants(unittest.TestCase):
    def test_morning_title_and_tiles(self):
        _, html, _ = run_email(board(mode='morning'))
        self.assertIn('>Morning <span', html)
        self.assertIn('>brief</span></h1>', html)
        for label in ('Open items', 'Must do today', 'Waiting on others', 'Oldest overdue'):
            self.assertIn(label, html)

    def test_highlights_and_vip_pills_only_when_given(self):
        _, html, _ = run_email(board(highlights='Three things matter', vipLine='VIP: dana | VIP: alice'))
        self.assertIn('Three things matter', html)
        self.assertIn('VIP: dana', html)
        self.assertIn('VIP: alice', html)
        _, plain, _ = run_email(board())
        self.assertNotIn('Highlights', plain)

    def test_empty_board_has_message_and_no_tiles_or_button(self):
        empty = board(must=[], review=[], waiting=[], commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[]))
        proc, html, _ = run_email(empty)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('All clear for the rest of today.', html)
        for gone in ('Must do overdue', 'Open in Glean Agent'):
            self.assertNotIn(gone, html)

    def test_weekly_is_rejected(self):
        proc, html, _ = run_email(board(mode='weekly'))
        self.assertEqual(proc.returncode, 2)
        self.assertIn('mode', proc.stderr)

    def test_hostile_values_are_escaped(self):
        _, html, _ = run_email(board(must=[card(subject='<b>x</b>', link='https://x" onmouseover="evil()')]))
        self.assertNotIn('<b>x</b>', html)
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', html)
        self.assertNotIn('onmouseover="evil()"', html)


if __name__ == '__main__':
    unittest.main()
