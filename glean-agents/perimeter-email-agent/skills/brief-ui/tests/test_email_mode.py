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
                ownership='Direct', messages='1', why='Direct ask.', due='Oct 16, 2026 (Fri), passed',
                original='Oct 15', latest='Oct 16')
    base.update(over)
    return base


def waiting(**over):
    base = dict(recipients='Bob Singh', subject='Quote', daysWaiting=3, asked='Send it.', sent='Oct 20',
                staleness='Quiet', followUp='Nudge.')
    base.update(over)
    return base


def board(**over):
    base = dict(mode='morning', asOf='Oct 23, 2026', must=[card()], waitingYou=[card(person='Al Vo')],
                waiting=[waiting()], review=[card(person='Jo Kim')],
                commitments=dict(mine=[dict(who='Dan Lee', what='Ship the deck', due='Oct 24', status='In progress')], others=[]),
                meetings=dict(entries=['Weekly sync, 10am\n- open point one'], unsummarized=[]),
                notes=[], summary='ok')
    base.update(over)
    return base


def run_cli(data, mode='email'):
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 'b.json'), os.path.join(d, 'b.html')
        with open(src, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        proc = subprocess.run([sys.executable, '-I', RENDER, src, out, '--mode', mode], capture_output=True, text=True)
        html = None
        if os.path.exists(out):
            with open(out, encoding='utf-8') as fh:
                html = fh.read()
        summary = json.loads(proc.stdout) if proc.returncode == 0 else None
        return proc, html, summary


class EmailMode(unittest.TestCase):
    def test_email_is_safe_no_tiles_has_sections_and_link(self):
        proc, html, summary = run_cli(board())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for bad in ('<script', '<iframe', '<form', '<button'):
            self.assertNotIn(bad, html)
        self.assertNotIn('class="kpi"', html)
        self.assertIn('app.glean.com/chat/agents/9953', html)
        self.assertIn('Commitments', html)
        self.assertIn('Ship the deck', html)
        self.assertIn('Meeting prep', html)
        self.assertIn('Weekly sync', html)
        self.assertEqual(summary['cards'], 4)
        self.assertEqual(summary['sections'], {'must': 1, 'waitingYou': 1, 'waiting': 1, 'review': 1})

    def test_weekly_rejected(self):
        proc, html, summary = run_cli(board(mode='weekly'))
        self.assertEqual(proc.returncode, 2)
        self.assertIn('mode', proc.stderr)


if __name__ == '__main__':
    unittest.main()
