import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', 'scripts')
RENDER = os.path.join(SCRIPTS, 'render.py')


def card(**over):
    base = dict(person='Carol Reyes', subject='Q3 numbers', ask='Confirm.', action='Reply.', confidence='High',
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed')
    base.update(over)
    return base


def board(**over):
    base = dict(mode='morning', asOf='Oct 23, 2026',
                must=[card(), card(person='Al Vo', subject='Budget'), card(person='Jo Kim', subject='Audit')],
                waitingYou=[], waiting=[], review=[],
                commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress')], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- open point one'], unsummarized=[]),
                notes=[], summary='ok', ignored=[], hidden=0)
    base.update(over)
    return base


def run_chat(data, *extra):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
    with open(src, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_mail_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no_gate.py'))
    proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'chat', *extra], capture_output=True, text=True, env=env)
    html = None
    if os.path.exists(out):
        with open(out, encoding='utf-8') as fh:
            html = fh.read()
    summary = json.loads(proc.stdout) if proc.returncode == 0 else None
    with open(src, encoding='utf-8') as fh:
        after = json.load(fh)
    return proc, html, summary, after


class ChatMode(unittest.TestCase):
    def test_page_has_buttons_checkboxes_live_link_no_tiles(self):
        proc, html, summary, _ = run_chat(board())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('<!doctype html>', html)
        self.assertIn('<script>', html)
        self.assertIn('data-act="ignore"', html)
        self.assertIn('data-n="1"', html)
        self.assertIn('class="cb"', html)
        self.assertIn('id="ignsel"', html)
        self.assertIn('app.glean.com/chat/agents/9953', html)
        self.assertNotIn('class="kpi"', html)

    def test_summary_lists_the_card_numbers_for_ignore(self):
        _, _, summary, _ = run_chat(board())
        self.assertEqual(summary['numbers'], [{'n': 1, 'subject': 'Q3 numbers', 'section': 'must'},
                                              {'n': 2, 'subject': 'Budget', 'section': 'must'},
                                              {'n': 3, 'subject': 'Audit', 'section': 'must'}])

    def test_sections_use_shared_fragments_not_raw_markdown(self):
        _, html, _, _ = run_chat(board())
        self.assertIn('Ship the deck', html)
        self.assertIn('Weekly sync', html)
        self.assertNotIn('<p>Weekly sync', html)
        self.assertIn('Commitments', html)
        self.assertIn('Meeting prep', html)

    def test_ignore_then_undo_rewrites_board(self):
        proc, html, summary, after = run_chat(board(), '--ignore', '2')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(summary['cards'], 2)
        self.assertEqual(len(after['must']), 2)
        self.assertEqual(after['hidden'], 1)
        self.assertEqual(len(after['ignored']), 1)
        # restore
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, 'board.json'), os.path.join(d, 'board.html')
            with open(src, 'w', encoding='utf-8') as f:
                json.dump(after, f)
            env = dict(os.environ, BOARD_WIDGET_MAIL_GLOB=os.path.join(d, 'no_*.json'), BOARD_WIDGET_GATE=os.path.join(d, 'no.py'))
            p2 = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', 'chat', '--undo', '1'], capture_output=True, text=True, env=env)
            with open(src, encoding='utf-8') as fh:
                restored = json.load(fh)
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertEqual(len(restored['must']), 3)
        self.assertEqual(restored['hidden'], 0)

    def test_empty_board_no_live_link(self):
        proc, html, summary, _ = run_chat(board(must=[], commitments=dict(mine=[], others=[]), meetings=dict(entries=[], unsummarized=[])))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('Inbox is clear.', html)
        self.assertNotIn('app.glean.com/chat/agents/9953', html)


if __name__ == '__main__':
    unittest.main()
